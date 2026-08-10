"""MANIFEST.json + docs/page17.template.html → pages/17-latent-prototype-augmentation.html"""
import json, re, html, os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
R = json.load(open('/home/hspark/dev/augmentation-nas-research-radar/papers/latent_prototype/MANIFEST.json'))

VMAP = [('International Conference on Learning Representations', 'ICLR'),
        ('IEEE/CVF Conference on Computer Vision and Pattern Recognition', 'CVPR'),
        ('Computer Vision and Pattern Recognition', 'CVPR'),
        ('International Conference on Computer Vision', 'ICCV'),
        ('European Conference on Computer', 'ECCV'),
        ('Neural Information Processing Systems', 'NeurIPS'),
        ('International Conference on Machine Learning', 'ICML'),
        ('Annual Meeting of the Association', 'ACL'),
        ('IEEE Transactions on Pattern Analysis', 'TPAMI'),
        ('IEEE Transactions on Neural Networks', 'TNNLS'),
        ('IEEE Transactions on Image Processing', 'TIP'),
        ('Winter Conference', 'WACV'), ('Proceedings of the ACM on Interactive', 'IMWUT'),
        ('AAAI Conference', 'AAAI'), ('Medical Image Analysis', 'MedIA'),
        ('Pattern Recognition', 'PR'), ('Journal of Artificial Intelligence', 'JAIR')]

GROUPS = [
    ('01_feature_space_foundations', '특징공간 증강의 원전', '표현공간에서 샘플을 만든다는 발상 자체'),
    ('02_implicit_semantic', '암묵적 의미 증강', 'ISDA 계보 · 생성 없이 손실 상계로'),
    ('03_prototype_aug', '프로토타입 증강', '클래스당 한 점에서 분포를 복원한다'),
    ('04_feature_statistics_style', '특징 통계 · 스타일 교란', '평균과 표준편차를 도메인의 대리물로'),
    ('05_latent_policy_search', '잠재공간 자동증강 탐색', 'AutoAugment 계열과의 유일한 교차점'),
    ('06_feature_mixup', '표현 보간 · 믹싱', '어떤 기하 위에서 섞느냐'),
    ('07_ssl_contrastive', '자기지도 · 대조학습', '어려운 표본을 특징공간에서 합성한다'),
    ('08_nlp_hidden', 'NLP 은닉표현 · 임베딩', '토큰이 아니라 은닉층을 섞는다'),
    ('09_timeseries_rl_latent', '시계열 · 강화학습 잠재 증강', '원시 상태 대신 잠재 전이를'),
    ('10_latent_generative', '잠재 생성 증강', 'VAE · GAN · Diffusion의 잠재코드를 제어'),
    ('11_applications_misc', '응용', '적대적 전이성 · 파인튜닝 · 테스트타임'),
    ('12_edge_cases', '경계 사례', '기준 밖으로 분류한 이유를 함께 적는다'),
]


def ven(v):
    v = v or ''
    for k, s in VMAP:
        if k.lower() in v.lower():
            return s
    return re.sub(r'\s*\(.*?\)', '', v)[:16]


def e(s):
    return html.escape(str(s) if s is not None else '')


def li(r, how=True):
    new = ' <span class="ev-new">신규</span>' if r['origin'] == '신규 수집' else ''
    edge = ' <span class="ev-new">경계</span>' if r['tier'] == 'edge' else ''
    tail = f' <span class="ev-how">— {e(r["mechanism"])}</span>' if how else ''
    return (f'<li><span class="ev-venue">{e(ven(r["venue"]))} {e(r["year"])}</span>'
            f'{e(r["title"])}{new}{edge}{tail}</li>')


def ref(r):
    mark = '[검증]' if r['pdf_status'] != '미확보(구독필요)' else '[미확보]'
    cite = f' · 인용 {r["citations"]:,}' if isinstance(r['citations'], int) else ''
    links = []
    if r['arxiv']:
        links.append(f'<a href="https://arxiv.org/abs/{e(r["arxiv"])}">arXiv</a>')
    if r['doi']:
        links.append(f'<a href="https://doi.org/{e(r["doi"])}">DOI</a>')
    link = (' ' + ' · '.join(links)) if links else ''
    badges = []
    if r['origin'] == '신규 수집':
        badges.append('<span class="pill p-amber">신규</span>')
    if r['tier'] == 'edge':
        badges.append('<span class="pill p-grey">경계</span>')
    badge = (' ' + ' '.join(badges)) if badges else ''
    return (f'<p class="ref"><b>{mark} {e(r["title"])}.</b> <b>{e(ven(r["venue"]))} {e(r["year"])}</b>{cite}.'
            f'{link}{badge}<br><span class="ev-how">{e(r["mechanism"])}</span></p>')


def yrs(lo, hi):
    rows = [r for r in R if lo <= (r['year'] or 0) <= hi]
    rows.sort(key=lambda r: (r['year'], r['title']))
    return rows


proto = sorted([r for r in R if r['category'] == '03_prototype_aug' and r['origin'] == '기존 컬렉션'
                and r['tier'] == 'core'], key=lambda r: (-(r['year'] or 0), r['title']))
impl = sorted([r for r in R if r['category'] == '02_implicit_semantic' and r['origin'] == '기존 컬렉션'],
              key=lambda r: (-(r['year'] or 0), r['title']))
lgen = sorted([r for r in R if r['category'] == '10_latent_generative'],
              key=lambda r: (-(r['year'] or 0), r['title']))
mix = sorted([r for r in R if r['category'] == '06_feature_mixup' and (r['year'] or 0) >= 2025
              and 'CAARMA' not in r['title']], key=lambda r: (-(r['year'] or 0), r['title']))
sty = sorted([r for r in R if r['category'] == '04_feature_statistics_style' and (r['year'] or 0) >= 2025],
             key=lambda r: (-(r['year'] or 0), r['title']))
oth = sorted([r for r in R if r['category'] in ('09_timeseries_rl_latent', '11_applications_misc')
              and (r['year'] or 0) >= 2025 and r['tier'] == 'core']
             + [r for r in R if 'CAARMA' in r['title']], key=lambda r: (-(r['year'] or 0), r['title']))
miss = [r for r in R if r['pdf_status'] == '미확보(구독필요)']

refs = []
for cat, name, blurb in GROUPS:
    rows = [r for r in R if r['category'] == cat]
    if not rows:
        continue
    rows.sort(key=lambda r: (r['year'] or 0, r['title']))
    refs.append(f'<div class="refgroup"><h3>{name} <span class="count">· {len(rows)}편 · {blurb}</span></h3>'
                + ''.join(ref(r) for r in rows) + '</div>')

rep = {
    '<!--EV_ERA1-->': ''.join(li(r) for r in yrs(2002, 2002)),
    '<!--EV_ERA2-->': ''.join(li(r) for r in yrs(2016, 2018)),
    '<!--EV_ERA3-->': ''.join(li(r) for r in yrs(2019, 2020)),
    '<!--EV_ERA4-->': ''.join(li(r) for r in yrs(2021, 2022)),
    '<!--EV_ERA5-->': ''.join(li(r) for r in yrs(2023, 2024)),
    '<!--EV_T1-->': ''.join(li(r) for r in proto),
    '<!--EV_T2-->': ''.join(li(r) for r in impl),
    '<!--EV_T3-->': ''.join(li(r) for r in lgen),
    '<!--EV_T4-->': ''.join(li(r) for r in mix),
    '<!--EV_T5-->': ''.join(li(r) for r in sty),
    '<!--EV_T6-->': ''.join(li(r) for r in oth),
    '<!--EV_MISSING-->': ''.join(li(r, how=False) for r in miss),
    '<!--REFS-->': ''.join(refs),
}
t = open(os.path.join(HERE, 'page17.template.html')).read()
for k, v in rep.items():
    assert k in t, k
    t = t.replace(k, v)
out = os.path.join(ROOT, 'pages', '17-latent-prototype-augmentation.html')
open(out, 'w').write(t)
print('eras:', [len(yrs(*p)) for p in ((2002, 2002), (2016, 2018), (2019, 2020), (2021, 2022), (2023, 2024))])
print('trends:', len(proto), len(impl), len(lgen), len(mix), len(sty), len(oth), '| missing', len(miss))
print('refs groups:', len(refs), '| total refs', sum(len([r for r in R if r['category'] == c]) for c, _, _ in GROUPS))
print('wrote', out, len(t), 'bytes')
