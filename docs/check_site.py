"""사이트 전체의 태그 균형과 내부 링크(파일 · 앵커)를 점검한다."""
import os, re, sys
from html.parser import HTMLParser

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VOID = {'br', 'hr', 'img', 'input', 'meta', 'link', 'source', 'area', 'base', 'col', 'embed', 'param', 'track', 'wbr'}
FILES = ['index.html'] + sorted('pages/' + f for f in os.listdir(os.path.join(ROOT, 'pages')) if f.endswith('.html'))


class Check(HTMLParser):
    def __init__(self):
        super().__init__()
        self.stack, self.err, self.ids, self.links = [], [], set(), []

    def handle_starttag(self, t, attrs):
        d = dict(attrs)
        if d.get('id'):
            if d['id'] in self.ids:
                self.err.append(('dup-id', d['id']))
            self.ids.add(d['id'])
        if t == 'a' and d.get('href'):
            self.links.append(d['href'])
        if t in VOID:
            return
        self.stack.append((t, self.getpos()))

    def handle_startendtag(self, t, attrs):
        self.handle_starttag(t, attrs)
        if t not in VOID and self.stack and self.stack[-1][0] == t:
            self.stack.pop()

    def handle_endtag(self, t):
        if not self.stack:
            self.err.append(('extra-close', t, self.getpos()))
            return
        if self.stack[-1][0] != t:
            self.err.append(('mismatch', 'close=' + t, 'open=' + self.stack[-1][0], self.getpos()))
            for i in range(len(self.stack) - 1, -1, -1):
                if self.stack[i][0] == t:
                    del self.stack[i:]
                    return
            return
        self.stack.pop()


parsed = {}
fail = False
for rel in FILES:
    c = Check()
    c.feed(open(os.path.join(ROOT, rel)).read())
    parsed[rel] = c
    bad = [x for x in c.stack if x[0] != 'html']
    print(f'{rel:48s} unclosed={len(bad)} errors={len(c.err)} ids={len(c.ids)} links={len(c.links)}')
    if bad:
        print('   unclosed:', bad)
        fail = True
    if c.err:
        print('   errors:', c.err[:6])
        fail = True

print('\n--- 내부 링크 점검 ---')
for rel, c in parsed.items():
    base = os.path.dirname(os.path.join(ROOT, rel))
    for href in c.links:
        if href.startswith(('http://', 'https://', 'mailto:')):
            continue
        path, _, frag = href.partition('#')
        if path:
            target = os.path.normpath(os.path.join(base, path))
            if not os.path.exists(target):
                print(f'  [파일없음] {rel} -> {href}')
                fail = True
                continue
            trel = os.path.relpath(target, ROOT)
            if frag and trel in parsed and frag not in parsed[trel].ids:
                print(f'  [앵커없음] {rel} -> {href}')
                fail = True
        elif frag and frag not in c.ids:
            print(f'  [앵커없음] {rel} -> #{frag}')
            fail = True
print('\n결과:', 'FAIL' if fail else 'OK — 태그 균형·링크·앵커 모두 정상')
sys.exit(1 if fail else 0)
