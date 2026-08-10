"""매니페스트에 적힌 파일이 실제로 존재하고 올바른 논문인지 최종 점검."""
import json, os, re, subprocess, unicodedata

BASE = '/home/hspark/dev/augmentation-nas-research-radar/papers/latent_prototype/'
R = json.load(open(BASE + 'MANIFEST.json'))


def norm(s):
    return re.sub(r'[^a-z0-9]', ' ', unicodedata.normalize('NFKD', s or '').lower())


missing_file, bad_title, ok = [], [], 0
for r in R:
    if r['pdf_status'] == '미확보(구독필요)':
        continue
    p = BASE + r['file']
    if not os.path.exists(p):
        missing_file.append(r['title'])
        continue
    src = p.replace('.pdf', '.fulltext.txt')
    if not os.path.exists(src):
        src = p
    if src.endswith('.txt'):
        head = open(src, errors='ignore').read(3000)
    else:
        head = subprocess.run(['pdftotext', '-f', '1', '-l', '2', '-q', p, '-'],
                              capture_output=True, text=True, timeout=120).stdout
    head = ' '.join(head.split())
    toks = [t for t in norm(r['title']).split() if len(t) > 3][:8]
    hit = sum(1 for t in toks if t in norm(head))
    if toks and hit / len(toks) < 0.5:
        bad_title.append((r['title'][:60], f'{hit}/{len(toks)}'))
    else:
        ok += 1

pdfs = sum(len([f for f in fs if f.endswith('.pdf')]) for _, _, fs in os.walk(BASE))
txts = sum(len([f for f in fs if f.endswith('.fulltext.txt')]) for _, _, fs in os.walk(BASE))
print(f'매니페스트 {len(R)}편 / 디스크 PDF {pdfs}편 / 전문 txt {txts}편')
print('제목 대조 통과:', ok)
print('파일 없음:', missing_file)
print('제목 불일치(수동 확인 필요):', bad_title)
