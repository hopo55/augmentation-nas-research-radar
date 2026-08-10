"""MANIFEST.json → papers/latent_prototype/README.md (PDF 옆에 두는 요약본)."""
import json, collections, os

BASE = '/home/hspark/dev/augmentation-nas-research-radar/papers/latent_prototype/'
R = json.load(open(BASE + 'MANIFEST.json'))

TITLES = {
    '01_feature_space_foundations': '특징공간 증강의 원전',
    '02_implicit_semantic': '암묵적 의미 증강 (ISDA 계보)',
    '03_prototype_aug': '프로토타입 증강',
    '04_feature_statistics_style': '특징 통계·스타일 교란',
    '05_latent_policy_search': '잠재공간 자동증강 탐색',
    '06_feature_mixup': '표현 보간·믹싱',
    '07_ssl_contrastive': '자기지도·대조학습 특징증강',
    '08_nlp_hidden': 'NLP 은닉표현·임베딩 증강',
    '09_timeseries_rl_latent': '시계열·강화학습 잠재 증강',
    '10_latent_generative': '잠재 생성 증강',
    '11_applications_misc': '응용',
    '12_edge_cases': '경계 사례 (기준 미충족 사유 포함)',
}

out = []
out.append('# 잠재공간 · 프로토타입 증강 선별 모음\n')
out.append('`papers/landmark`(52) + `papers/recent`(430) = 482편을 검토해, **학습된 표현공간에서 '
           '샘플·통계·프로토타입을 생성/교란/보간하는 논문**만 선별하고 누락된 계보 원전을 추가 수집한 결과다.\n')
n_new = sum(1 for r in R if r['origin'] == '신규 수집')
n_pdf = sum(1 for r in R if r['pdf_status'] != '미확보(구독필요)')
out.append(f'- 총 **{len(R)}편** = 컬렉션 선별 {len(R) - n_new}편 + 신규 수집 {n_new}편\n')
out.append(f'- PDF 확보 {n_pdf}편 / 구독 전용 미확보 {len(R) - n_pdf}편\n')
out.append('- Elsevier 논문 11편은 API가 1페이지 프리뷰만 제공 → 같은 이름의 `.fulltext.txt`에 전문 저장\n')
out.append('- 전체 표·연구사·트렌드 정리: `docs/latent-prototype-research-map.html`\n')
out.append('\n판정 기준 — **포함**: 표현공간(특징·잠재·임베딩·은닉·접평면)에서 새 샘플을 만들거나 보간·교란 / '
           '클래스 프로토타입·통계를 증강 / 무한 증강의 손실 상계로 대체(암묵적) / 생성모델 잠재코드 조작. '
           '**제외**: 입력공간 전용 증강, 표현공간 정렬·정규화만 하는 것, 프로토타입을 쓰기만 하는 것.\n')

for cat in sorted(TITLES):
    rows = [r for r in R if r['category'] == cat]
    if not rows:
        continue
    rows.sort(key=lambda r: (r['tier'] != 'core', -(r['year'] or 0), r['title']))
    out.append(f'\n## {cat[:2]}. {TITLES[cat]}  ({len(rows)}편)\n')
    for r in rows:
        mark = '🆕' if r['origin'] == '신규 수집' else '·'
        tier = '' if r['tier'] == 'core' else ' _(경계)_'
        pdf = '' if r['pdf_status'] == '전문' else (
            ' _(프리뷰+전문txt)_' if r['pdf_status'] == '프리뷰1p+전문txt' else ' _(PDF 미확보)_')
        cite = f"{r['citations']:,}회" if isinstance(r['citations'], int) else '—'
        out.append(f'- {mark} **{r["title"]}** — {r["venue"]} {r["year"]}, 인용 {cite}{tier}{pdf}  \n'
                   f'  {r["mechanism"]}\n')

miss = [r for r in R if r['pdf_status'] == '미확보(구독필요)']
out.append(f'\n## 미확보 {len(miss)}편 (IEEE/ACM 구독 전용)\n')
for r in miss:
    out.append(f'- {r["title"]} — {r["venue"]} {r["year"]} · doi:{r["doi"]}\n')

open(BASE + 'README.md', 'w').write(''.join(out))
print('wrote', BASE + 'README.md')
print(collections.Counter(r['category'] for r in R))
