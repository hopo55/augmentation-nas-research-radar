"""생성된 HTML의 태그 균형/플레이스홀더/테마 토큰을 점검한다."""
import re, os
from html.parser import HTMLParser

HERE = os.path.dirname(os.path.abspath(__file__))
p = os.path.join(HERE, 'latent-prototype-research-map.html')
s = open(p).read()


class Check(HTMLParser):
    def __init__(self):
        super().__init__()
        self.stack = []
        self.err = []

    def handle_starttag(self, t, a):
        if t in ('br', 'hr', 'img', 'input', 'meta', 'link', 'source'):
            return
        self.stack.append((t, self.getpos()))

    def handle_startendtag(self, t, a):
        pass

    def handle_endtag(self, t):
        if not self.stack:
            self.err.append(('extra-close', t, self.getpos()))
            return
        if self.stack[-1][0] != t:
            self.err.append(('mismatch', 'closing=' + t, 'open=' + self.stack[-1][0], self.getpos()))
            for i in range(len(self.stack) - 1, -1, -1):
                if self.stack[i][0] == t:
                    del self.stack[i:]
                    return
            return
        self.stack.pop()


c = Check()
c.feed(s)
print('unclosed:', c.stack)
print('errors:', c.err[:10])
print('placeholders left:', re.findall(r'<!--[A-Z_]+-->', s))
print('rows:', s.count('<tr>'), '| tables:', s.count('<table'), '| svg:', s.count('<svg'))
print('body has token background:', bool(re.search(r'body\{[^}]*background:var\(--ground\)', s)))
# 색상 리터럴이 미디어/[data-theme] 블록에만 정의되지 않았는지: :root 기본 블록에 모든 토큰이 있는지 확인
root = re.search(r':root\{(.*?)\}', s, re.S).group(1)
dark = re.search(r':root\[data-theme="dark"\]\{(.*?)\}', s, re.S).group(1)
rt = set(re.findall(r'(--[\w-]+):', root))
dk = set(re.findall(r'(--[\w-]+):', dark))
print('dark-only tokens (must be empty):', sorted(dk - rt))
print('light tokens:', len(rt), '| dark redefines:', len(dk))
