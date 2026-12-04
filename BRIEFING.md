# 브리핑 작성 절차 (Claude용)

`site/briefs/latest.json`을 갱신해 사이트의 "오늘의 브리핑" 카드, `#/brief` 페이지, 관련 ETF 상세의 "오늘 왜 움직였나"에 반영한다.
API 키 없이 Claude Code 세션(또는 예약 실행)이 직접 뉴스를 찾아 읽고 작성한다.

## 언제
| 회차 | 시각(KST) | session 값 | 초점 |
|---|---|---|---|
| 장 마감 종합 | 16:05 | `장 마감 종합` | 오늘 하루 국내 ETF 흐름 정리 (종가 기준) |
| 장 전 | 08:00 | `장 전` | 밤사이 미국장 + 내일의 HOT(추정 iNAV) 상·하위가 시초가에 줄 영향 |
| 장중 | 11:00 · 14:00 | `장중 11시` · `장중 14시` | 장 시작부터 지금까지 흐름 (id `YYYY-MM-DD-mid-HHMM`) |
| 수시 | 요청 시 | `장중` | 지금까지의 흐름 |

## 순서
1. 최신 데이터 준비: 로컬은 `cd pipeline && python -X utf8 live.py` (daily 데이터가 없으면 `daily.py` 먼저). 네이버가 막힌 클라우드 환경은 `git fetch --depth 1 origin gh-pages && git archive FETCH_HEAD data | tar -x -C site/` 로 배포된 데이터를 받는다
2. `python -X utf8 brief_targets.py 8` → 대상 ETF와 재료(JSON). 같은 이야기의 ETF는 한 항목으로 묶는다 (`codes`에 여러 개)
3. `site/data/news.json`(10분마다 모으는 증권 헤드라인)으로 실마리를 잡고, 대상마다 뉴스 검색: 국내 종목은 한국어 기사, 미국 종목은 영문 기사. 당일 기사를 우선하고 날짜를 반드시 확인
4. 아래 형식으로 `site/briefs/YYYY-MM-DD-{pre|mid|close}.json` 작성 (장 전 pre, 장중 mid, 장 마감 close)
   - 같은 내용을 `site/briefs/latest.json`에도 저장
   - `site/briefs/index.json`의 `briefs` 맨 앞에 `{id, date, session, generatedAt}` 추가 (같은 id가 있으면 교체)
5. 커밋·푸시 → 다음 10분 주기 배포에 반영

## 요즘 트렌드 (site/briefs/trends.json)
매 영업일 오전 10시(KST) 기준으로 갱신한다. 전용 예약 작업 "ETF 요즘 트렌드 오전 10시 갱신"이 live.json(10시 이후 데이터)으로 매일 작성한다.
1. `site/data/live.json`의 `rank.trend.w1 / m1`(최근 1주·1개월 수익률 상·하위 ETF, 테마별 시총가중 평균)을 확인
2. 상위·하위에 몰린 테마를 4~6개 이야기로 묶고, 각 이야기의 원인을 기사로 확인
3. 형식: `{generatedAt, dataAsOf, note, items:[{codes, period:"1주"|"1개월"|"1주 · 1개월", title, tone, summary, points, sources}]}`
   - `codes`에는 순위에 오른 ETF 코드를 모두 넣는다 (홈에서 해당 ETF 옆에 이유가 표시됨)

## 이번 주 추천 ETF (site/briefs/picks.json)
매주 첫 영업일 오전 10시(KST)에 새로 고른다. 그 주 중간이라도 picks.json 이 없거나 generatedAt 이 이번 주(월~일, KST)가 아니면 그날 10시 회차에서 만든다.
- **매주 다른 종목**: `site/briefs/picks_history.json` 의 최근 4주(weeks 앞 4개) 안에 나온 코드는 한국·미국 모두 후보에서 뺀다. 새로 고르면 weeks 맨 앞에 `{week: 그 주 월요일 YYYY-MM-DD, generatedAt, picks:[{market, code}]}` 를 넣는다(같은 week 면 교체, 최근 26주만 유지). 지난주와 같은 코드가 나오면 잘못된 것이다
- 한국 1개: universe.json 의 tab 1·2(국내 시장지수·업종/테마) 주식형
- 미국 1개: live.json rank.us 대상과 같은 기준(미국 상장 종목 비중 50% 이상이거나 이름에 '미국')
- 공통 제외: 레버리지·인버스·합성·선물형, 금리·채권형, 시가총액(live.json etfs[].mc, 억) 1,000억 미만, 오늘 거래대금이 너무 적은 ETF
- 고르는 근거: 10시 스냅샷 1주·1개월 흐름(rank.trend, rank.us.d10, rank.kr), 테마 흐름, 그리고 기사로 확인한 이번 주 재료. 지난주와 같은 ETF는 되도록 피한다
- 형식: `{generatedAt, week:"MM/DD 주", dataAsOf, note, picks:[{market:"한국"|"미국", code, title, summary, points(2~3개), watch, p0, sources}]}`
  - `p0`: 선정 시점 live.json 가격(화면의 '선정 이후' 수익률 기준)
  - `title`은 고른 이유 한 줄, `summary`는 무엇에 투자하는 ETF인지 한 문장. 운용사·보수·편입비율·차트는 화면이 데이터로 채운다
- '추천'은 화면 이름일 뿐이다. 문장에는 매수·매도 권유 표현을 쓰지 않고, 근거와 확인할 위험만 쓴다

## 신규 ETF 출시 예정 (site/briefs/upcoming.json)
홈의 세 번째 별 버튼 '신규 ETF 인기 순위' 아래 '출시 예정 · 최근 출시 소식'에 나온다. 국내·미국 신규 상장 순위 자체는 데이터(universe.json 상장일 + 오늘 거래대금, popular.json usNew)로 자동 계산되고, 이 파일만 AI가 쓴다.
- 매 영업일 10시 회차에서 갱신한다. 기사(한국어: "ETF 상장 예정", "신규 상장 ETF", 거래소 신규 상장 안내 / 영문: "ETF launch", "Nasdaq lists new ETFs")로 앞으로 2주 안에 상장할 ETF와 최근 1주 안에 상장한 ETF를 찾는다
- 상장일이 지난 항목은 status 를 '상장'(미국은 '출시')으로 바꾸고, 상장 후 14일이 지나면 뺀다. 항목은 국내 우선 3~8개, 미국 1~4개
- 형식: `{generatedAt, note, items:[{market:"국내"|"미국", date:"M/D", status:"상장 예정"|"상장"|"출시 예정"|"출시", name, issuer, summary(한 문장), source:{t:"매체 · 제목", u}}]}`
- 정렬: 상장 예정(날짜 빠른 순) → 최근 상장(최근 순). 레버리지·인버스는 넣지 않는다
- 출처는 실제로 읽은 기사 1개. 기사로 확인 안 된 내용은 "(추정)". 매수·매도 권유 표현 금지

## 작성 원칙
- 수치(등락률, 거래대금, 비중)는 우리 데이터 기준, 원인은 기사 기준. 둘을 섞지 않는다
- 기사로 확인되지 않은 해석은 문장 끝에 `(추정)`
- 매수·매도 권유 표현 금지. "볼 포인트"는 확인할 이벤트·지표만
- 문장은 짧은 해요체, 항목당 points 2~3개
- 출처는 항목당 1~3개, 실제로 읽은 기사만

## 형식
```json
{
  "generatedAt": "ISO8601+09:00",
  "dataAsOf": "live.json의 updated",
  "session": "장 마감 종합 | 장 전 | 장중",
  "market": { "headline": "한 줄 제목", "points": ["시황 3~4줄"] },
  "items": [{
    "codes": ["069500"], "title": "표시 이름", "tone": "up | down | flat",
    "summary": "한 문장", "points": ["2~3개"], "watch": "볼 포인트",
    "sources": [{ "t": "매체 · 기사 제목", "u": "URL" }]
  }]
}
```
