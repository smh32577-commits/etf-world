"""조회 상위 ETF 출처가 Actions에서 열리는지 시험 (임시)."""
import json, urllib.request, ssl
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36",
      "Accept-Language": "ko-KR,ko;q=0.9,en;q=0.8"}
URLS = [
  "https://finance.naver.com/sise/lastsearch2.naver",
  "https://m.stock.naver.com/api/stocks/searchTop/all?page=1&pageSize=50",
  "https://m.stock.naver.com/api/stocks/searchTop/ETF?page=1&pageSize=50",
  "https://m.stock.naver.com/front-api/etf/searchTop?page=1&pageSize=30",
  "https://m.stock.naver.com/api/home/searchTop",
  "https://stock.naver.com/api/domestic/market/searchTop?pageSize=50",
  "https://query1.finance.yahoo.com/v1/finance/trending/US?count=50",
  "https://query1.finance.yahoo.com/v1/finance/screener/predefined/saved?scrIds=top_etfs_us&count=25",
  "https://query1.finance.yahoo.com/v1/finance/screener/predefined/saved?scrIds=most_actives_etfs&count=25",
  "https://query2.finance.yahoo.com/v1/finance/screener/predefined/saved?scrIds=top_etfs&count=25",
  "https://www.investing.com/etfs/usa-etfs",
  "https://www.investing.com/etfs/major-etfs",
  "https://kr.investing.com/etfs/usa-etfs",
  "https://kr.investing.com/etfs/south-korea-etfs",
]
for u in URLS:
    try:
        r = urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=20)
        b = r.read()
        enc = "cp949" if "finance.naver.com" in u else "utf-8"
        t = b.decode(enc, "replace")
        print(f"OK {r.status} {len(b)}B {u}\n   {t[:600]!r}\n", flush=True)
    except Exception as e:
        print(f"ERR {u} -> {e}\n", flush=True)
