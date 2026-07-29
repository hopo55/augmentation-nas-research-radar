"""오픈액세스 PDF 경로 해석 및 다운로드.

합법적인 OA 경로만 사용한다: arXiv, OpenReview, CVF Open Access, ACL Anthology,
PMC, 그리고 Unpaywall이 알려주는 OA 링크(출판사 공식 OA 포함).
페이월 우회는 하지 않는다.
"""

from __future__ import annotations

import os
import re
import threading
from pathlib import Path
from urllib.parse import urlparse

from .common import Client, RateLimiter, norm_title

# OA로 신뢰 가능한 호스트. 여기 없는 링크는 Unpaywall이 OA라고 확인해 준 경우만 사용.
TRUSTED = re.compile(
    r"arxiv\.org|openreview\.net|openaccess\.thecvf\.com|aclanthology\.org|"
    r"ncbi\.nlm\.nih\.gov/pmc|europepmc\.org|proceedings\.mlr\.press|"
    r"jmlr\.org|papers\.nips\.cc|proceedings\.neurips\.cc|ojs\.aaai\.org|"
    r"ijcai\.org|link\.springer\.com/content/pdf|mdpi\.com|nature\.com/articles/.*\.pdf|"
    r"biorxiv\.org|hal\.science|zenodo\.org|dl\.acm\.org/doi/pdf",
    re.I,
)


class Resolver:
    def __init__(self):
        self.email = os.environ.get("UNPAYWALL_EMAIL") or os.environ.get("CROSSREF_EMAIL", "")
        self.unpaywall = Client(min_interval=0.15, email=self.email)
        self.openreview = Client(min_interval=0.5, email=self.email)
        self._or_cache: dict[str, str | None] = {}

    def candidates(self, rec: dict) -> list[str]:
        """우선순위 순으로 PDF 후보 URL 목록을 만든다."""
        urls: list[str] = []

        # 1) arXiv가 가장 안정적.
        if rec.get("arxiv"):
            urls.append(f"https://arxiv.org/pdf/{rec['arxiv']}")

        # 2) S2/OpenAlex가 준 OA 링크 중 신뢰 호스트.
        for u in rec.get("pdf_hints") or []:
            if u and TRUSTED.search(u):
                urls.append(u)

        # 3) Unpaywall (DOI 기반 공식 OA 사본).
        if rec.get("doi"):
            for u in self._unpaywall_pdfs(rec["doi"]):
                urls.append(u)

        # 4) OpenReview (NeurIPS/ICLR 등).
        if rec.get("title"):
            u = self._openreview_pdf(rec["title"])
            if u:
                urls.append(u)

        # 5) 신뢰 호스트는 아니지만 소스가 OA라고 표시한 나머지 링크.
        for u in rec.get("pdf_hints") or []:
            if u:
                urls.append(u)

        seen, out = set(), []
        for u in urls:
            if u not in seen:
                seen.add(u)
                out.append(u)
        return out

    def _unpaywall_pdfs(self, doi: str) -> list[str]:
        r = self.unpaywall.get(f"https://api.unpaywall.org/v2/{doi}", params={"email": self.email}, tries=2)
        if r is None or r.status_code != 200:
            return []
        try:
            js = r.json()
        except ValueError:
            return []
        out = []
        best = js.get("best_oa_location") or {}
        if best.get("url_for_pdf"):
            out.append(best["url_for_pdf"])
        for loc in js.get("oa_locations") or []:
            if loc.get("url_for_pdf"):
                out.append(loc["url_for_pdf"])
        return out

    def _openreview_pdf(self, title: str) -> str | None:
        if title in self._or_cache:
            return self._or_cache[title]
        url = None
        r = self.openreview.get(
            "https://api2.openreview.net/notes/search",
            params={"term": title, "type": "terms", "content": "all", "group": "all", "limit": 3},
            tries=2,
        )
        if r is not None and r.status_code == 200:
            try:
                notes = (r.json() or {}).get("notes") or []
            except ValueError:
                notes = []
            for n in notes:
                content = n.get("content") or {}
                t = (content.get("title") or {})
                t = t.get("value") if isinstance(t, dict) else t
                if t and norm_title(t) == norm_title(title):
                    fid = n.get("forum") or n.get("id")
                    if fid:
                        url = f"https://openreview.net/pdf?id={fid}"
                    break
        self._or_cache[title] = url
        return url


class Downloader:
    """PDF 다운로더. 호스트별로 독립 레이트 리밋을 건다.

    스레드 풀로 여러 논문을 동시에 받아도 arXiv 같은 단일 호스트에는
    권장 간격(3초)을 지키고, 서로 다른 호스트끼리는 병렬로 진행된다.
    """

    MIN_BYTES = 20_000  # 20KB 미만은 에러 페이지일 가능성이 높다.
    HOST_INTERVAL = {"arxiv.org": 3.0, "export.arxiv.org": 3.0, "openreview.net": 1.0}
    DEFAULT_INTERVAL = 0.7

    def __init__(self, email: str = ""):
        self.email = email
        self.c = Client(min_interval=0.0, email=email, timeout=120)
        self._limiters: dict[str, RateLimiter] = {}
        self._lock = threading.Lock()

    def _limiter(self, url: str) -> RateLimiter:
        host = (urlparse(url).hostname or "").lower()
        with self._lock:
            if host not in self._limiters:
                interval = self.HOST_INTERVAL.get(host, self.DEFAULT_INTERVAL)
                self._limiters[host] = RateLimiter(interval)
            return self._limiters[host]

    def fetch(self, urls: list[str], dest: Path) -> tuple[bool, str]:
        """후보 URL을 순서대로 시도. 성공 시 (True, 사용한 URL)."""
        for u in urls:
            self._limiter(u).wait()
            r = self.c.get(u, tries=2, allow_redirects=True)
            if r is None or r.status_code != 200:
                continue
            body = r.content
            ctype = (r.headers.get("Content-Type") or "").lower()
            if not body.lstrip()[:5].startswith(b"%PDF"):
                continue
            if len(body) < self.MIN_BYTES and "pdf" not in ctype:
                continue
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(body)
            return True, u
        return False, ""
