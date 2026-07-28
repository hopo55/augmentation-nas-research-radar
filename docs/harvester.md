# 논문 수집기 (`radar/`)

리포트의 근거가 되는 논문 코퍼스를 만든다. Augmentation 분야의 **대표(landmark) 논문**과
**2025년 이후 top-tier 학회/저널 논문**을 메타데이터 API로 찾아 오픈액세스 PDF를 내려받는다.

## 동작 방식

```
검색(S2 bulk + OpenAlex)  ->  중복제거  ->  tier-1 venue 필터  ->  OA PDF 해석  ->  다운로드  ->  index.csv
```

- **메타데이터**: Semantic Scholar Graph API(bulk search), OpenAlex, arXiv Atom API
- **PDF 경로 해석** (`radar/oa.py`) — 우선순위 순:
  1. arXiv (`arxiv.org/pdf/<id>`)
  2. S2 `openAccessPdf` / OpenAlex `best_oa_location` 중 신뢰 호스트
  3. Unpaywall (DOI 기반 공식 OA 사본)
  4. OpenReview (NeurIPS/ICLR 등)
- **오픈액세스만 받는다.** 페이월 우회는 하지 않는다. `.env`의 Elsevier/IEEE/Springer 키는
  이 수집기에서 사용하지 않으며, 필요하면 기관 구독 범위 안에서 별도로 붙여야 한다.

## 사용법

```bash
# 대표 논문만
python3 -m radar.harvest landmarks --out papers

# 2025년 이후 top-tier만
python3 -m radar.harvest recent --years 2025-2026 --out papers

# 둘 다
python3 -m radar.harvest all --out papers --max-recent 500
```

| 옵션 | 기본값 | 설명 |
|---|---|---|
| `--out` | `$PAPERS_DIR` 또는 `papers` | PDF 저장 루트 |
| `--years` | `2025-2026` | `recent` 모드 연도 범위 |
| `--per-query` | `2000` | 검색어당 **소스별** 최대 수집 건수 |
| `--max-recent` | `500` | 다운로드 상한. 초과분은 `status=not-downloaded`로 인덱스에만 기록 |
| `--workers` | `6` | 다운로드 동시성 (호스트별 레이트 리밋은 별도 적용) |

`.env`는 cwd에서 상위로 올라가며 자동 탐색한다(워크트리에서 실행해도 메인 체크아웃의 `.env`를 찾음).
사용하는 키: `S2_API_KEY`, `OPENALEX_API_KEY`, `OPENALEX_EMAIL`, `UNPAYWALL_EMAIL`, `CROSSREF_EMAIL`.

## 출력 구조

```
papers/
├── landmark/
│   ├── 01_foundations/      02_mixing/           03_erasing/
│   ├── 04_policy_search/    05_consistency_ssl/  06_detection_seg/
│   └── 07_nlp/ 08_speech/ 09_generative/ 10_surveys/
├── recent/
│   └── <VENUE>/             # CVPR, NeurIPS, ICLR, TPAMI, ...
├── index.csv                # kind, group, venue, year, title, authors, citations, doi, arxiv, status, path, pdf_url
└── index.json               # 전체 메타데이터 원본
```

파일명: `<year>_<venue>_<제1저자성>_<제목슬러그>.pdf`

`index.csv`의 `status`:

| status | 의미 |
|---|---|
| `ok` | PDF 저장 완료 |
| `no-oa-source` | 오픈액세스 PDF 경로를 찾지 못함 (페이월 전용) |
| `download-failed` | 후보 URL은 있었으나 모두 실패 |
| `not-downloaded` | `--max-recent` 상한에 걸려 메타데이터만 기록 |

## Tier-1 venue 정의

`radar/venues.py`의 `TIER1`에서 관리한다. 소스마다 학회 표기가 달라
(`NeurIPS` / `Advances in Neural Information Processing Systems` /
`2025 IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR)`)
정규식으로 canonical 약어에 매핑한다. 워크숍 · ACL Findings · 데모 트랙은 제외한다.

- **ML/AI**: NeurIPS, ICML, ICLR, AAAI, IJCAI
- **CV**: CVPR, ICCV, ECCV, WACV
- **NLP**: ACL, EMNLP, NAACL
- **기타**: KDD, MICCAI
- **저널**: TPAMI, IJCV, TIP, JMLR, TMLR, TNNLS, Nature Machine Intelligence, Pattern Recognition, Medical Image Analysis

venue를 추가/삭제하려면 `TIER1` dict만 고치면 된다.

## Landmark 시드

`seeds/landmarks.json`에 주제별로 정리했다. 각 엔트리는 `title` + `year` + `venue`가 필수이고,
`arxiv` / `doi`는 **확신하는 경우에만** 기입한다. 식별자가 없으면 제목으로
S2 `search/match` → OpenAlex → arXiv 순으로 해석하되, 정규화한 제목이 일치하는지 검증한 뒤 채택한다.
(잘못된 arXiv ID를 하드코딩해서 엉뚱한 논문을 받는 사고를 막기 위한 설계다.)

`year`는 시드 값(정식 출판 연도)이 arXiv 프리프린트 연도보다 우선한다 — mixup은 arXiv 2017이지만 ICLR 2018이다.
원래의 프리프린트 연도는 `index.json`의 `arxiv_year`에 남는다.

## 재실행

이미 받은 PDF는 건너뛴다(파일 존재 + 최소 크기 확인). 실패분만 다시 시도하려면 같은 명령을 다시 실행하면 된다.
