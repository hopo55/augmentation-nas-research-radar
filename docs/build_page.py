"""papers/latent_prototype/MANIFEST.json + 템플릿 → 최종 HTML 페이지 생성.

사용: python3 docs/build_page.py
"""
import json, re, html, collections, os

HERE = os.path.dirname(os.path.abspath(__file__))
MANIFEST = '/home/hspark/dev/augmentation-nas-research-radar/papers/latent_prototype/MANIFEST.json'
R = json.load(open(MANIFEST))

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
        ('Winter Conference', 'WACV'),
        ('Proceedings of the ACM on Interactive', 'IMWUT'),
        ('AAAI Conference', 'AAAI'),
        ('Medical Image Analysis', 'MedIA'),
        ('Pattern Recognition', 'PR'),
        ('Journal of Artificial Intelligence', 'JAIR')]


def ven(v):
    v = v or ''
    for k, s in VMAP:
        if k.lower() in v.lower():
            return s
    return re.sub(r'\s*\(.*?\)', '', v)[:16]


def e(s):
    return html.escape(str(s) if s is not None else '')


def tag(r):
    return ('<span class="tag new">신규</span>' if r['origin'] == '신규 수집'
            else '<span class="tag have">보유</span>')


def cit(r):
    return f"{r['citations']:,}" if isinstance(r['citations'], int) else '—'


def row_hist(r):
    return (f"<tr><td class='n v'>{e(r['year'])}</td><td class='t'>{e(r['title'])} {tag(r)}</td>"
            f"<td class='v'>{e(ven(r['venue']))}</td><td class='n'>{cit(r)}</td>"
            f"<td class='m'>{e(r['mechanism'])}</td></tr>")


def row_trend(r):
    return (f"<tr><td class='t'>{e(r['title'])}</td><td class='v'>{e(ven(r['venue']))}</td>"
            f"<td class='n v'>{e(r['year'])}</td><td class='m'>{e(r['mechanism'])}</td></tr>")


def row_all(r):
    tier = ('<span class="tag core">core</span>' if r['tier'] == 'core'
            else '<span class="tag edge">edge</span>')
    pdf = {'전문': '전문', '프리뷰1p+전문txt': '전문 txt', '미확보(구독필요)': '미확보'}[r['pdf_status']]
    return (f"<tr><td class='v'>{e(r['category'][:2])} · {e(r['category'][3:].replace('_', ' '))}<br>{tier} {tag(r)}</td>"
            f"<td class='t'>{e(r['title'])}</td><td class='v'>{e(ven(r['venue']))}</td>"
            f"<td class='n v'>{e(r['year'])}</td><td class='n'>{cit(r)}</td><td class='v'>{pdf}</td>"
            f"<td class='m'>{e(r['mechanism'])}</td></tr>")


def row_miss(r):
    return (f"<tr><td class='t'>{e(r['title'])}</td><td class='v'>{e(ven(r['venue']))}</td>"
            f"<td class='n v'>{e(r['year'])}</td><td class='v'>{e(r['doi'])}</td></tr>")


hist = sorted([r for r in R if (r['year'] or 0) <= 2024], key=lambda r: (r['year'], r['title']))
proto = [r for r in R if r['category'] == '03_prototype_aug' and r['origin'] == '기존 컬렉션' and r['tier'] == 'core']
impl = [r for r in R if r['category'] == '02_implicit_semantic' and r['origin'] == '기존 컬렉션']
lgen = [r for r in R if r['category'] == '10_latent_generative']
mix = [r for r in R if r['category'] == '06_feature_mixup' and (r['year'] or 0) >= 2025 and 'CAARMA' not in r['title']]
sty = [r for r in R if r['category'] == '04_feature_statistics_style' and (r['year'] or 0) >= 2025]
oth = ([r for r in R if r['category'] in ('09_timeseries_rl_latent', '11_applications_misc')
        and (r['year'] or 0) >= 2025 and r['tier'] == 'core']
       + [r for r in R if 'CAARMA' in r['title']])
miss = [r for r in R if r['pdf_status'] == '미확보(구독필요)']
for lst in (proto, impl, lgen, mix, sty, oth):
    lst.sort(key=lambda r: (-(r['year'] or 0), r['title']))
allr = sorted(R, key=lambda r: (r['category'], r['tier'] != 'core', -(r['year'] or 0)))

cnt = collections.Counter(r['year'] for r in R)
years = list(range(2016, 2027))
mx = max(cnt[y] for y in years)
bars = ''.join(f"<div class='bar{' gap' if y in (2022, 2023, 2024) else ''}'><b>{cnt[y]}</b>"
               f"<i style='height:{cnt[y] / mx * 100:.1f}%'></i></div>" for y in years)
axis = ''.join(f"<span>{str(y)[2:]}</span>" for y in years)

t = open(os.path.join(HERE, 'latent-prototype-research-map.template.html')).read()
rep = {'<!--T_HISTORY-->': ''.join(row_hist(r) for r in hist),
       '<!--T_PROTO-->': ''.join(row_trend(r) for r in proto),
       '<!--T_IMPLICIT-->': ''.join(row_trend(r) for r in impl),
       '<!--T_LATENTGEN-->': ''.join(row_trend(r) for r in lgen),
       '<!--T_MIXUP-->': ''.join(row_trend(r) for r in mix),
       '<!--T_STYLE-->': ''.join(row_trend(r) for r in sty),
       '<!--T_OTHER-->': ''.join(row_trend(r) for r in oth),
       '<!--T_MISSING-->': ''.join(row_miss(r) for r in miss),
       '<!--T_ALL-->': ''.join(row_all(r) for r in allr),
       '<!--YEARBARS-->': bars, '<!--YEARAXIS-->': axis}
for k, v in rep.items():
    assert k in t, k
    t = t.replace(k, v)
out = os.path.join(HERE, 'latent-prototype-research-map.html')
open(out, 'w').write(t)
print('rows: hist', len(hist), 'proto', len(proto), 'impl', len(impl), 'lgen', len(lgen),
      'mix', len(mix), 'sty', len(sty), 'oth', len(oth), 'miss', len(miss), 'all', len(allr))
print('year counts', [(y, cnt[y]) for y in years])
print('wrote', out, len(t), 'bytes')
