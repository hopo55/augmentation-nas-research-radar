"""학회 공식 OA 사이트의 목차를 받아 제목으로 PDF를 찾는다.

S2/OpenAlex가 CVF 링크를 갖고 있지 않은 CVPR/ICCV 논문이 꽤 있다. 목차 페이지는
venue-year당 한 번만 받으면 되므로 개별 조회보다 훨씬 싸고, 제목 정규화 비교로
정확히 매칭할 수 있다.

    python3 -m radar.proceedings --out papers
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

from .common import Client, load_env, norm_title
from .harvest import target_path, write_index
from .oa import Downloader

CVF_VENUES = {"CVPR", "ICCV", "WACV"}

# <dt class="ptitle"><a href="/content/CVPR2025/html/Foo_Bar_CVPR_2025_paper.html">Title</a>
_PTITLE = re.compile(
    r'<dt[^>]*class="ptitle"[^>]*>\s*(?:<br\s*/?>)?\s*<a[^>]+href="(?P<href>[^"]+)"[^>]*>(?P<title>.*?)</a>',
    re.I | re.S,
)
_TAGS = re.compile(r"<[^>]+>")


class CVFIndex:
    """openaccess.thecvf.com의 venue-year 목차. 정규화 제목 -> PDF URL."""

    BASE = "https://openaccess.thecvf.com"

    def __init__(self):
        self.c = Client(min_interval=2.0, email=os.environ.get("CROSSREF_EMAIL", ""), timeout=120)
        self._cache: dict[str, dict[str, str]] = {}

    def index(self, venue: str, year: int) -> dict[str, str]:
        key = f"{venue}{year}"
        if key in self._cache:
            return self._cache[key]
        mapping: dict[str, str] = {}
        # 큰 학회는 day별로 나뉘어 있어 ?day=all이 필요하고, 작은 해는 단일 페이지다.
        for url in (f"{self.BASE}/{key}?day=all", f"{self.BASE}/{key}"):
            r = self.c.get(url, tries=2)
            if r is None or r.status_code != 200 or "ptitle" not in r.text:
                continue
            for m in _PTITLE.finditer(r.text):
                title = _TAGS.sub("", m.group("title"))
                href = m.group("href")
                if not href.endswith(".html"):
                    continue
                pdf = href.replace("/html/", "/papers/")[:-5] + ".pdf"
                mapping[norm_title(title)] = self.BASE + pdf
            if mapping:
                break
        self._cache[key] = mapping
        print(f"  [cvf] {key}: 목차 {len(mapping)}건", flush=True)
        return mapping

    def find(self, title: str, venue: str, year: int) -> str | None:
        return self.index(venue, year).get(norm_title(title))


def main(argv: list[str] | None = None) -> int:
    load_env()
    p = argparse.ArgumentParser(description="학회 공식 OA 목차로 실패분 회수")
    p.add_argument("--out", default=os.environ.get("PAPERS_DIR", "papers"))
    a = p.parse_args(argv)

    root = Path(a.out).expanduser().resolve()
    index_path = root / "index.json"
    if not index_path.is_file():
        print(f"인덱스가 없다: {index_path}", file=sys.stderr)
        return 1

    records = json.loads(index_path.read_text(encoding="utf-8"))
    targets = [
        r for r in records
        if r.get("status") not in ("ok", "not-downloaded")
        and r.get("venue") in CVF_VENUES
        and isinstance(r.get("year"), int)
    ]
    print(f"[cvf] 대상 {len(targets)}건", flush=True)
    if not targets:
        return 0

    cvf = CVFIndex()
    dl = Downloader(email=os.environ.get("CROSSREF_EMAIL", ""))
    ok = 0
    for i, rec in enumerate(targets, 1):
        url = cvf.find(rec.get("title", ""), rec["venue"], rec["year"])
        if not url:
            continue
        dest = target_path(root, rec)
        rec["path"] = str(dest.relative_to(root))
        got, used = dl.fetch([url], dest)
        if got:
            rec["status"], rec["pdf_url"], rec["rescued_via"] = "ok", used, "cvf-index"
            ok += 1
        print(f"  [{i}/{len(targets)}] {'OK ' if got else '실패'} {rec['title'][:55]}", flush=True)

    write_index(root, records)
    print(f"\n=== CVF 회수 완료: {ok}/{len(targets)}건 ===")
    return 0


if __name__ == "__main__":
    sys.exit(main())
