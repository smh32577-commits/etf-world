"""조회 상위 ETF: 평일 10:10 · 15:10(KST) 이후 첫 실행에서 한 번씩 수집 → data/popular.json

출처
  네이버   m.stock.naver.com/api/stocks/searchTop/{all,KOSPI,KOSDAQ} (조회 상위 100) 에서 ETF만
  야후     query1.finance.yahoo.com/v1/finance/trending/US 에서 ETF만 (search API의 quoteType 으로 판별)
           ETF가 5개 미만이면 '거래량 상위 ETF'(screener most_actives_etfs)로 채운다
  인베스팅 investing.com 은 자동 접속을 막아(HTTP 403) 수집하지 않는다

  python -X utf8 popular.py          # 수집 시각이 됐을 때만
  python -X utf8 popular.py --force  # 지금 바로
"""
import sys
import urllib.parse

from common import get_json, load, now_kst, pmap, save

SLOTS = ("10:10", "15:10")
N = 10


def num(s):
    try:
        return float(str(s).replace(",", ""))
    except (TypeError, ValueError):
        return None


def naver():
    universe = {e["c"]: e for e in (load("universe.json") or {}).get("etfs", [])}
    out, seen = [], set()
    for cat in ("all", "KOSPI", "KOSDAQ"):
        try:
            stocks = get_json(f"https://m.stock.naver.com/api/stocks/searchTop/{cat}?page=1&pageSize=100")["stocks"]
        except Exception as e:  # noqa: BLE001
            print("네이버", cat, "실패:", e, flush=True)
            continue
        for i, s in enumerate(stocks, 1):
            c = s.get("itemCode")
            if c in seen or not (s.get("stockEndType") == "etf" or c in universe):
                continue
            seen.add(c)
            out.append({"c": c, "n": s.get("stockName"), "p": num(s.get("closePrice")),
                        "ch": num(s.get("fluctuationsRatio")), "srank": i, "cat": cat})
    # 'all' 목록 순위가 우선, 그다음 코스피·코스닥 목록 순위
    order = {"all": 0, "KOSPI": 1, "KOSDAQ": 2}
    out.sort(key=lambda x: (order[x["cat"]], x["srank"]))
    return out[:N]


def yahoo_quote(sym):
    try:
        m = get_json(f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(sym)}?range=1d&interval=1d")["chart"]["result"][0]["meta"]
        p, pc = m.get("regularMarketPrice"), m.get("chartPreviousClose") or m.get("previousClose")
        ch = m.get("regularMarketChangePercent")
        if ch is None and p and pc:
            ch = (p / pc - 1) * 100
        return p, (round(ch, 2) if ch is not None else None)
    except Exception:  # noqa: BLE001
        return None, None


def yahoo():
    syms = [q["symbol"] for q in get_json("https://query1.finance.yahoo.com/v1/finance/trending/US?count=50")["finance"]["result"][0]["quotes"]]
    syms = [s for s in syms if s.isalpha()]                       # 지수(^)·선물(=F)·환율·해외 상장(.KS) 제외

    def kind(s):
        try:
            qs = get_json(f"https://query2.finance.yahoo.com/v1/finance/search?q={s}&quotesCount=1&newsCount=0")["quotes"]
            q = next((q for q in qs if q.get("symbol") == s), None)
            return (s, q.get("quoteType"), q.get("longname") or q.get("shortname")) if q else (s, None, None)
        except Exception:  # noqa: BLE001
            return (s, None, None)

    out = [{"s": s, "n": n, "src": "trend"} for s, t, n in pmap(kind, syms) if t == "ETF"][:N]
    if len(out) < 5:                                               # 트렌딩에 ETF가 적은 날은 거래량 상위로 채움
        try:
            r = get_json(f"https://query1.finance.yahoo.com/v1/finance/screener/predefined/saved?scrIds=most_actives_etfs&count={N}")["finance"]["result"][0]["quotes"]
            have = {x["s"] for x in out}
            out += [{"s": q["symbol"], "n": q.get("longName") or q.get("shortName"), "src": "active"}
                    for q in r if q["symbol"] not in have][: N - len(out)]
        except Exception as e:  # noqa: BLE001
            print("야후 거래량 상위 실패:", e, flush=True)
    for x, (p, ch) in zip(out, pmap(lambda x: yahoo_quote(x["s"]), out)):
        x["p"], x["ch"] = p, ch
    return out


def main():
    now = now_kst()
    force = "--force" in sys.argv
    prev = load("popular.json") or {}
    if not force:
        if now.weekday() >= 5:
            return
        hm = now.strftime("%H:%M")
        slot = max((s for s in SLOTS if s <= hm), default=None)
        if not slot:
            return
        key = f"{now:%Y-%m-%d} {slot}"
        if prev.get("key") == key:
            return
    else:
        key = f"{now:%Y-%m-%d} {now:%H:%M}"
    res = {"at": now.isoformat(timespec="minutes"), "key": key}
    for name, fn in (("naver", naver), ("yahoo", yahoo)):
        try:
            res[name] = fn()
        except Exception as e:  # noqa: BLE001
            print(name, "실패:", e, flush=True)
            res[name] = prev.get(name) or []
    res["investing"] = None                                        # 403 차단
    save("popular.json", res)
    print(f"조회 상위 저장 {key} · 네이버 {len(res['naver'])} · 야후 {len(res['yahoo'])}", flush=True)


if __name__ == "__main__":
    main()
