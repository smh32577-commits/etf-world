"""증권 뉴스 헤드라인 수집: 언론사 RSS → site/data/news.json (10분마다, ops/loop.py가 실행)

제목·링크·시각·출처만 저장한다. 기사 본문은 가져오지 않는다(저작권).
피드가 하나 실패해도 나머지로 계속하고, 전부 실패하면 직전 news.json을 그대로 둔다.
"""
import html
import re
from datetime import datetime, timedelta
from email.utils import parsedate_to_datetime

from common import KST, THEMES, get, now_kst, save

# (출처, 주소, 형식). 한 곳이 막혀도 나머지로 채운다. 2026-12 한국경제 피드가 Actions에서 403(네이버 Referer 탓일 수 있어 빼고 요청)
FEEDS = [
    ("네이버 주요뉴스", "https://finance.naver.com/news/mainnews.naver", "naver"),   # 증권 주요 뉴스(언론사 여러 곳)
    ("한국경제", "https://www.hankyung.com/feed/finance", "rss"),                    # 증권
    ("매일경제", "https://www.mk.co.kr/rss/50200011/", "rss_kst"),                   # 증권. 한국 시각을 +0000 으로 표기
    ("연합뉴스", "https://www.yna.co.kr/rss/market.xml", "rss"),                     # 마켓+
    ("서울경제", "https://www.sedaily.com/rss/finance", "rss"),                      # 금융
]
KEEP_HOURS = 36
MAX_ITEMS = 80

# 테마 키워드(common.THEMES)에 더해, 헤드라인에서 자주 쓰는 표현
EXTRA = {
    "반도체": ["삼성전자", "SK하이닉스", "하이닉스", "엔비디아", "마이크론", "TSMC"],
    "AI": ["오픈AI", "OpenAI"],
    "2차전지": ["에코프로", "LG에너지솔루션", "LG엔솔", "포스코퓨처엠"],
    "조선": ["HD현대중공업", "한화오션", "삼성중공업"],
    "방산·우주": ["한화에어로스페이스", "LIG넥스원", "현대로템"],
    "금·원자재": ["금값", "국제유가", "유가"],
    "채권": ["기준금리", "국고채", "금통위", "연준", "FOMC"],
}
MARKET = ["코스피", "코스닥", "증시", "외국인", "기관", "환율", "원·달러", "원달러", "나스닥", "S&P", "뉴욕증시", "ETF"]

TAG_RE = re.compile(r"<[^>]+>")


def text(s):
    s = re.sub(r"<!\[CDATA\[(.*?)\]\]>", r"\1", s or "", flags=re.S)
    return html.unescape(TAG_RE.sub("", s)).strip()


def field(item, tag):
    m = re.search(rf"<{tag}[^>]*>(.*?)</{tag}>", item, re.S)
    return text(m.group(1)) if m else ""


def tags_of(title):
    tags = []
    for tag, kws in THEMES:
        if any(k in title for k in kws + EXTRA.get(tag, [])):
            tags.append(tag)
    if "ETF" in title.upper():
        tags.insert(0, "ETF")
    return tags


NAVER_LINK = re.compile(r'<a\b[^>]*href="([^"]*(?:article_id=\d+[^"]*|/article/\d+/\d+[^"]*))"[^>]*>(.*?)</a>', re.S)
NAVER_DATE = re.compile(r"(\d{4}[-.]\d{2}[-.]\d{2})\.?\s+(\d{2}:\d{2})")


def fetch_naver(url):
    """네이버 증권 '주요뉴스' 목록. 기사 링크마다 뒤쪽에서 언론사·시각을 찾는다(HTML 구조가 바뀌어도 버티게 느슨하게)."""
    page = get(url, encoding="cp949", timeout=15, retries=2, referer="https://finance.naver.com/")
    out, seen = [], set()
    for m in NAVER_LINK.finditer(page):
        href, t = html.unescape(m.group(1)), text(m.group(2))
        if len(t) < 8:                                            # 사진 링크·"더보기" 등
            continue
        p = re.search(r"/article/(\d+)/(\d+)", href)
        if p:
            oid, aid = p.group(1), p.group(2)
        else:
            a_, o_ = re.search(r"article_id=(\d+)", href), re.search(r"office_id=(\d+)", href)
            if not (a_ and o_):
                continue
            oid, aid = o_.group(1), a_.group(1)
        if aid in seen:
            continue
        tail = page[m.end(): m.end() + 1500]
        d = NAVER_DATE.search(tail)
        if not d:
            continue
        try:
            at = datetime.strptime(f"{d.group(1).replace('.', '-')} {d.group(2)}", "%Y-%m-%d %H:%M").replace(tzinfo=KST)
        except ValueError:
            continue
        pr = re.search(r'class="press"[^>]*>(.*?)</', tail, re.S)
        seen.add(aid)
        out.append({"t": t, "u": f"https://n.news.naver.com/mnews/article/{oid}/{aid}",
                    "s": text(pr.group(1)) if pr else "네이버", "at": at.isoformat(timespec="minutes"), "tags": tags_of(t), "mkt": True})
    return out


def fetch(source, url, kind="rss"):
    if kind == "naver":
        return fetch_naver(url)
    xml = get(url, timeout=15, retries=2, referer=None)
    kst_label = kind == "rss_kst"
    out = []
    # 피드가 </rss> 없이 끝나는 경우가 있어 XML 파서 대신 item 단위로 읽는다
    for item in re.findall(r"<item\b.*?</item>", xml, re.S):
        title, link, pub = field(item, "title"), field(item, "link"), field(item, "pubDate")
        if not title or not link.startswith("http"):
            continue
        try:
            at = parsedate_to_datetime(pub)
            at = at.replace(tzinfo=KST) if kst_label else at.astimezone(KST)
        except (TypeError, ValueError):
            continue
        if at > now_kst() + timedelta(minutes=15):              # 시간대 표기가 틀린 피드 대비(미래 시각이면 9시간 당김)
            at -= timedelta(hours=9)
        out.append({"t": title, "u": link, "s": source, "at": at.isoformat(timespec="minutes"), "tags": tags_of(title)})
    return out


def is_market(it):
    return it.pop("mkt", False) or bool(it["tags"]) or any(k in it["t"] for k in MARKET)


def main():
    since = now_kst() - timedelta(hours=KEEP_HOURS)
    items, ok = [], []
    for source, url, kind in FEEDS:
        try:
            got = fetch(source, url, kind)
            items += got
            ok.append(source)
            print(f"  {source}: {len(got)}건")
        except Exception as e:  # noqa: BLE001
            print(f"  ! {source}: {e}")
    if not ok:
        print("뉴스 피드 전부 실패 · news.json 유지")
        return 1
    seen, uniq = set(), []
    for it in sorted(items, key=lambda x: x["at"], reverse=True):
        key = re.sub(r"\W", "", it["t"])[:30]
        if key in seen or datetime.fromisoformat(it["at"]) < since or not is_market(it):
            continue
        seen.add(key)
        uniq.append(it)
    # 화면 부제에는 실제로 실린 언론사 이름을 보여준다(네이버 주요뉴스는 여러 언론사)
    shown = list(dict.fromkeys(it["s"] for it in uniq[:MAX_ITEMS]))
    save("news.json", {"updated": now_kst().isoformat(timespec="seconds"), "sources": shown[:4] + (["외"] if len(shown) > 4 else []),
                       "feeds": ok, "items": uniq[:MAX_ITEMS]})
    print(f"news.json {len(uniq[:MAX_ITEMS])}건")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
