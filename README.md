# Augmentation × NAS — Research Radar

**📄 [리포트 읽기 (GitHub Pages)](https://hopo55.github.io/augmentation-nas-research-radar/)**

Augmentation과 Neural Architecture Search의 교차 지점을 VLA · VLM · World Model · Foundation Model ·
양자화 · on-device AI로 확장해 정리한 연구 지도다. 판정 기준 장비는 **NVIDIA DGX Spark (GB10) 단일 노드**다.

## 이 문서가 다른 점

- **인용을 전수 검증했다.** 모든 서지 항목을 OpenAlex · Crossref · Elsevier · OpenReview API로 재조회해
  실존과 연도·venue를 확인했고, 확인한 항목만 `[검증]`으로 표기했다. 확인하지 못한 것은 그렇다고 적었다.
- **`augment`를 열 가지로 다시 읽었다.** 데이터 증강 해석은 이미 포화 상태다.
  같은 키워드를 유지한 채 해석만 바꿨을 때 무엇이 비어 있는지를 42개 구문 질의로 직접 세어 정리했다.
  → 리포트의 [augment 재해석](https://hopo55.github.io/augmentation-nas-research-radar/#semantics) 절
- **빈 구역에서 제안을 도출했다.** 특히 세 가지가 비어 있었다.

| 발견 | 내용 | 파생 제안 |
|---|---|---|
| 제약 증강 | ADMM은 augmented Lagrangian 계열로 압축에서 표준(ADMM‑NN 165회 인용)인데, NAS의 하드웨어 제약은 여전히 가중합 스칼라화다 | **12** Augmented‑Lagrangian NAS |
| 구조 증강 × 데이터 증강 | 두 문헌이 같은 단어를 쓰면서 한 번도 교차하지 않았다 | **13** Doubly‑Augmented NAS Predictor |
| 검색 증강의 역방향 | RAG를 탐색 *대상*으로 본 연구(RAISE, 2026‑05)는 나왔으나, 탐색기를 retrieval로 보강한 연구는 0건 | **14** Retrieval‑Augmented Architecture Search |
| 생성 증강 | world model을 증강기로 쓰는 흐름(RoboDream 2026‑06)은 있으나 탐색 문제로 세운 적이 없다 | **15** World‑Model‑as‑Augmenter |

항목별 페이지로 재구성했고, 모든 그림은 외부 의존 없는 인라인 SVG로 만들었다.

## 구조

한 장짜리 문서는 밀도가 너무 높아 읽기 어려웠다. **항목별 페이지 14개**로 나누고,
각 페이지가 **질문 하나**만 답하도록 재구성했다. 전문용어는 처음 나올 때 그 자리에서 풀어 쓴다.

```
index.html        # 허브 — 핵심 결론 + 인터랙티브 연구 지도 + 14개 항목 카드
full.html         # 전체 보기 (인쇄·PDF용 한 장)
pages/
  01-summary.html        결론 요약        무엇이 유효하고 무엇이 바뀌었나
  02-verification.html   검증 로그        인용을 어떻게 전수 확인했나
  03-machine.html        장비 한계        GB10으로 어디까지 가능한가
  04-signals.html        트렌드 신호      2025-2026에 실제로 바뀐 여덟 가지
  05-literature.html     문헌 지도        7개 축으로 나눈 경쟁 지형
  06-collision.html      신규성 충돌      어떤 아이디어가 이미 선점됐나
  07-semantics.html      augment 재해석   같은 단어의 열 가지 뜻과 빈 구역  (핵심)
  08-ideas.html          연구 제안        15건의 제안과 우선순위
  09-domains.html        적합 도메인      어떤 방법이 어디에 맞나
  10-manufacturing.html  제조 데이터      실제로 쓸 수 있는 데이터셋
  11-feasibility.html    실행 가능성      이 장비에서 어디까지
  12-roadmap.html        90일 로드맵      무엇을 먼저 하나
  13-method.html         조사 방법과 한계 무엇을 확인했고 못 했나
  14-sources.html        출처             검증 상태를 표기한 참고문헌
assets/style.css  # 공통 디자인 시스템 (라이트/다크, 인쇄 대응)
assets/app.js     # 테마 토글 · 목차 자동 생성 · 스크롤 스파이 · 읽기 진행 바
archive/          # 이전 두 판을 원문 그대로 보존
```

파일명에 버전을 붙이지 않는다. **판 관리는 git 커밋 이력이 담당**한다.

### 시각자료

모든 그림은 **손으로 쓴 인라인 SVG**이고 외부 라이브러리·CDN을 쓰지 않는다.
색은 CSS 변수를 그대로 참조하므로 테마 전환에 자동으로 따라간다.
인터랙티브 요소는 마우스와 **키보드 양쪽**으로 조작할 수 있고, JS 없이도 정적으로 읽힌다.

- `index.html` — augment의 열 가지 해석과 NAS 결합 상태를 펼친 인터랙티브 방사형 연구 지도
- `pages/03-machine.html` — GB10의 통합 메모리 121 GiB 중 116 GiB 가용, 저장공간 전체 3.7 TiB 중 3.5 TiB 여유를 그린 리소스 막대
- `pages/04-signals.html` — 2025–2026년 여덟 가지 연구 신호를 선택해 설명을 보는 인터랙티브 타임라인
- `pages/05-literature.html` — 문헌 축 A–G의 경쟁 밀도를 원문 서술에 따라 나타낸 정성 막대
- `pages/07-semantics.html` — 정확 구문 검색 0건과 ADMM‑NN 165회 인용의 이름 불일치를 보여 주는 겹침 그림
- `pages/08-ideas.html` — 정보가 있는 14개 연구 제안의 우선순위와 착수 난이도를 배치한 정성 산점도
- `pages/10-manufacturing.html` — 네 제조 실험과 탐색·검증 데이터셋 사이의 연결도
- `pages/12-roadmap.html` — 계측 기반부터 확장까지 1–13주의 선후 관계를 표시한 인터랙티브 간트 차트

> 정성 판정에 근거한 그림(경쟁 밀도, 우선순위 산점도 등)은
> **측정값이 아님을 각 그림의 범례와 캡션에 명시**했다.

## 재현

인용 검증은 공개 API로 수행했다. 키는 `.env`에 두며 저장소에 포함하지 않는다 —
필요한 키 이름은 [`.env.example`](.env.example)에 있다.
OpenAlex와 Crossref는 키 없이도(메일 주소만으로) 대부분의 조회가 가능하다.

## 한계

리포트 본문의 **조사 방법과 한계** 절에 무엇을 확인했고 무엇을 못 했는지 그대로 적어 두었다. 요약하면:

- 논문 수치는 **각 저자의 보고값**이며 재현하지 않았다.
- 구문 검색의 **“0건”은 부재의 증명이 아니다.** 같은 개념이 다른 이름으로 존재할 수 있으며,
  실제로 제약 증강(ADMM)이 그 사례였다. 착수 전 동의어 재검색이 필요하다.
- 실행 가능성 판정은 GB10 실측과 공개 요구사항에 근거한 **공학적 추정**이다.
- 일부 preprint(SSRN·Research Square)는 peer review를 통과하지 않았으므로 보조 인용으로만 쓴다.

## 라이선스

문서 본문은 [CC BY 4.0](LICENSE)을 따른다. 인용된 논문의 권리는 각 저자·출판사에 있다.
