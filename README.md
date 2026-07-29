# Augmentation Research

**📄 [읽기 (GitHub Pages)](https://hopo55.github.io/augmentation-nas-research-radar/)**

데이터 증강 연구가 어떤 순서로 무엇을 해결하며 발전했는지를 **대표 논문 52편**을 근거로
여섯 시대와 열 개 범주로 정리한 survey다. 논문 목록은 손으로 고른 것이 아니라
저장소의 수집기가 실제로 찾아 내려받은 것이다.

## 이 문서가 다른 점

- **손에 있는 논문만 근거로 삼았다.** 수집기가 Semantic Scholar · OpenAlex · arXiv로
  대표 논문 52편을 찾아 오픈액세스 PDF 51편을 내려받았다. 받지 못한 1편(Simard 외, 2003)은
  참고문헌에서 `[미확보]`로 구분해, 서지만 확인하고 본문은 읽지 못했음을 밝혔다.
- **인용수를 두 색인에서 교차 확인했다.** Semantic Scholar와 OpenAlex 모두 같은 논문을
  프리프린트와 게재본으로 쪼개는 일이 있어 한쪽만 보면 실제보다 작게 나온다.
  실제로 Manifold Mixup은 S2에서 39, OpenAlex에서 477이었고 mixup은 반대로 S2가 더 컸다.
  둘 중 큰 값을 쓰되 **참값이 아니라 하한**임을 본문에 적어 두었다.
- **연도는 정식 게재 연도를 쓴다.** mixup은 arXiv 2017이지만 ICLR 2018로 적었다.
  원래의 프리프린트 연도는 수집 메타데이터에 `arxiv_year`로 남는다.

## 무엇을 정리했나

시대는 끊어지지 않고 겹친다. 새 흐름이 나타나도 앞 흐름이 사라지지 않고,
오늘의 학습 코드에는 여섯 시대의 산물이 동시에 들어 있다.

| 시대 | 무엇을 풀려 했나 | 대표 |
|---|---|---|
| 1 · 불변성을 손으로 넣다 | 데이터가 모자란다 | SMOTE, elastic distortion, AlexNet |
| 2 · 정규화 이론과 만나다 | 왜 효과가 있는지 설명할 수 없다 | Dropout, Cutout, Random Erasing |
| 3 · 표본을 섞다 | 변환이 사람의 상상력에 갇혀 있다 | mixup, CutMix, Manifold Mixup |
| 4 · 정책을 탐색하고, 곧 버리다 | 무엇을 얼마나 세게 쓸지 손으로 고른다 | AutoAugment → RandAugment → TrivialAugment |
| 5 · 증강이 학습 목적이 되다 | 라벨 없는 데이터를 못 쓴다 | UDA, FixMatch, SimCLR, MoCo, BYOL |
| 6 · 생성 모델이 증강기가 되다 | 변환으로는 새 내용을 못 만든다 | DiffAugment, StyleGAN2-ADA, 확산 합성, Self-Instruct |

범주는 `무엇을 바꾸나` × `라벨을 어떻게 처리하나`로 나눴다.
이 분야의 분기점이 대부분 라벨 열에서 일어났기 때문이다.

관통하는 세 흐름은 **① 탐색 비용의 붕괴 ② 라벨 보존 가정의 폐기 ③ 전처리에서 목적함수로의 이동**이다.

## 구조

```
index.html                            # 표지 — 세 가지 흐름 · 목차 · 근거
pages/15-augmentation-research.html   # 본문 (8개 절)
assets/style.css                      # 디자인 시스템 (라이트/다크, 인쇄 대응)
assets/app.js                         # 테마 토글 · 목차 자동 생성 · 스크롤 스파이

radar/                                # 논문 수집기 (아래 참조)
seeds/landmarks.json                  # 대표 논문 시드
docs/harvester.md                     # 수집기 문서
```

모든 그림은 외부 라이브러리·CDN 없이 **손으로 쓴 인라인 SVG**이고,
색은 CSS 변수를 참조하므로 테마 전환에 자동으로 따라간다.

> 이전 판(Augmentation × NAS Research Radar의 허브와 14개 항목 페이지, 인쇄용 `full.html`,
> `archive/`의 초기 두 판)은 이 판에서 제거했다. 원문은 **git 이력에 그대로 남아 있다.**

## 논문 수집기

`radar/`는 이 survey의 근거가 되는 논문 코퍼스를 만든다.

```bash
python3 -m radar.harvest all --out papers          # 대표 논문 + 2025년 이후 top-tier
python3 -m radar.rescue      --out papers          # 실패분을 제목으로 arXiv 재검색
python3 -m radar.proceedings --out papers          # CVF 공식 목차로 회수
```

**오픈액세스 경로만 쓴다** (arXiv → S2/OpenAlex OA 링크 → Unpaywall → OpenReview → CVF).
페이월 우회는 하지 않으므로 `.env`의 출판사 키는 사용하지 않는다.
자세한 사용법과 한계는 [`docs/harvester.md`](docs/harvester.md)에 있다.

수집 결과는 `papers/index.csv`에 남는다. PDF는 대용량 바이너리라 저장소에 포함하지 않는다(`.gitignore`).

## 재현

API 키는 `.env`에 두며 저장소에 포함하지 않는다 — 필요한 키 이름은 [`.env.example`](.env.example)에 있다.
OpenAlex와 Crossref는 키 없이도(메일 주소만으로) 대부분의 조회가 가능하다.

## 한계

- **논문 수치는 각 저자의 보고값이며 재현하지 않았다.** 이 문서는 문헌을 정리한 것이지 실험을 한 것이 아니다.
- **인용수는 하한이다.** 색인이 레코드를 쪼개므로 순위가 아니라 자릿수만 의미가 있다.
- **52편은 분야 전체가 아니다.** 시대·범주를 대표하도록 고른 표본이고, 특히 영상 분야에 치우쳐 있다.
  연표의 레인 길이도 분야의 시작·종료가 아니라 이 표본이 분포한 구간이다.
- **오픈액세스 사본이 없는 논문은 본문을 읽지 못했다.** 해당 1편은 `[미확보]`로 표시했다.

## 라이선스

문서 본문은 [CC BY 4.0](LICENSE)을 따른다. 인용된 논문의 권리는 각 저자·출판사에 있다.
