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

## 구조

```
index.html   # 단일 정본. 갱신은 이 파일에 직접 반영한다
archive/     # 이전 두 판을 원문 그대로 보존
  augmentation_nas_research_report_2026.html      # 최초본
  augmentation_nas_research_report_2026_v2.html   # API 검증 통합본
```

파일명에 버전을 붙이지 않는다. **판 관리는 git 커밋 이력이 담당**하고, `archive/`는 과거 두 판의 스냅숏만 보관한다.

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
