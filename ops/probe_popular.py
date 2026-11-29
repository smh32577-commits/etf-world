import json, urllib.request, collections
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/130.0 Safari/537.36"}
def get(u):
    return json.loads(urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=20).read())
for ps in (100,):
    try:
        d = get(f"https://m.stock.naver.com/api/stocks/searchTop/all?page=1&pageSize={ps}")
        s = d["stocks"]; print("naver n", len(s), collections.Counter(x.get("stockEndType") for x in s))
        print("keys", list(s[0].keys()))
        for x in s:
            if x.get("stockEndType") == "etf": print(" ETF", x["itemCode"], x["stockName"], x["closePrice"], x["fluctuationsRatio"])
    except Exception as e: print("naver err", e)
for cat in ("KOSPI","KOSDAQ","ETF","etf"):
    try:
        d = get(f"https://m.stock.naver.com/api/stocks/searchTop/{cat}?page=1&pageSize=20"); print("cat", cat, len(d.get("stocks",[])))
    except Exception as e: print("cat", cat, e)
for u in ["https://m.stock.naver.com/api/stocks/searchTop/all?page=2&pageSize=100",
          "https://query2.finance.yahoo.com/v1/finance/search?q=SOXL&quotesCount=1&newsCount=0",
          "https://query1.finance.yahoo.com/v8/finance/chart/QQQ?range=1d&interval=1d"]:
    try:
        d = get(u); print("OK", u, json.dumps(d)[:500])
    except Exception as e: print("ERR", u, e)
