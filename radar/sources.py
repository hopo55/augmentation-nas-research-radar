"""메타데이터 소스: Semantic Scholar, OpenAlex, arXiv.

세 소스 모두 공통 dict 스키마로 정규화해서 반환한다:
    title, year, venue_raw, doi, arxiv, s2_id, oa_id, authors, abstract,
    citations, pdf_hints (list[str]), source
"""

from __future__ import annotations

import os
import xml.etree.ElementTree as ET
from urllib.parse import quote

from .common import Client, arxiv_base, clean_doi

S2_FIELDS = (
    "title,year,venue,publicationVenue,externalIds,openAccessPdf,"
    "authors,abstract,citationCount,publicationTypes"
)


class SemanticScholar:
    BASE = "https://api.semanticscholar.org/graph/v1"

    def __init__(self):
        self.key = os.environ.get("S2_API_KEY", "")
        # 키가 있어도 공유 풀이라 1 req/s 이하로 유지.
        self.c = Client(min_interval=1.3, email=os.environ.get("CROSSREF_EMAIL", ""))
        if self.key:
            self.c.session.headers["x-api-key"] = self.key

    def bulk_search(self, query: str, year: str, limit: int = 4000) -> list[dict]:
        """bulk 검색 (페이지당 1000건, token 기반 페이징)."""
        out, token = [], None
        while len(out) < limit:
            params = {"query": query, "year": year, "fields": S2_FIELDS}
            if token:
                params["token"] = token
            r = self.c.get(f"{self.BASE}/paper/search/bulk", params=params)
            if r is None or r.status_code != 200:
                break
            js = r.json()
            data = js.get("data") or []
            out.extend(data)
            token = js.get("token")
            if not token or not data:
                break
        return [self._norm(p) for p in out[:limit]]

    def match_title(self, title: str) -> dict | None:
        """제목으로 단일 논문 매칭 (landmark 해석용)."""
        r = self.c.get(
            f"{self.BASE}/paper/search/match",
            params={"query": title, "fields": S2_FIELDS},
        )
        if r is None or r.status_code != 200:
            return None
        data = (r.json() or {}).get("data") or []
        return self._norm(data[0]) if data else None

    def by_id(self, ident: str) -> dict | None:
        """DOI:/ ARXIV: 등 S2가 이해하는 식별자로 조회."""
        r = self.c.get(f"{self.BASE}/paper/{quote(ident, safe=':/')}", params={"fields": S2_FIELDS})
        if r is None or r.status_code != 200:
            return None
        return self._norm(r.json())

    @staticmethod
    def _norm(p: dict) -> dict:
        ext = p.get("externalIds") or {}
        pv = p.get("publicationVenue") or {}
        hints = []
        oa = p.get("openAccessPdf") or {}
        if oa.get("url"):
            hints.append(oa["url"])
        return {
            "title": (p.get("title") or "").strip(),
            "year": p.get("year"),
            "venue_raw": p.get("venue") or pv.get("name") or "",
            "venue_alt": pv.get("name") or "",
            "doi": clean_doi(ext.get("DOI")),
            "arxiv": arxiv_base(ext.get("ArXiv")),
            "s2_id": p.get("paperId"),
            "oa_id": None,
            "authors": [a.get("name") for a in (p.get("authors") or []) if a.get("name")],
            "abstract": p.get("abstract") or "",
            "citations": p.get("citationCount") or 0,
            "pub_types": p.get("publicationTypes") or [],
            "pdf_hints": hints,
            "source": "s2",
        }


class OpenAlex:
    BASE = "https://api.openalex.org/works"

    def __init__(self):
        self.mailto = os.environ.get("OPENALEX_EMAIL") or os.environ.get("CROSSREF_EMAIL", "")
        self.key = os.environ.get("OPENALEX_API_KEY", "")
        self.c = Client(min_interval=0.2, email=self.mailto)

    def _params(self, **kw) -> dict:
        p = {"mailto": self.mailto, **kw}
        if self.key:
            p["api_key"] = self.key
        return p

    def search(self, phrase: str, years: str, limit: int = 3000) -> list[dict]:
        """제목+초록 구문 검색 + 연도 필터, cursor 페이징."""
        out, cursor = [], "*"
        flt = f"publication_year:{years},title_and_abstract.search:{phrase},type:article"
        while len(out) < limit and cursor:
            r = self.c.get(self.BASE, params=self._params(filter=flt, **{"per-page": 200, "cursor": cursor}))
            if r is None or r.status_code != 200:
                break
            js = r.json()
            results = js.get("results") or []
            out.extend(results)
            cursor = (js.get("meta") or {}).get("next_cursor")
            if not results:
                break
        return [self._norm(w) for w in out[:limit]]

    def by_title(self, title: str) -> dict | None:
        r = self.c.get(self.BASE, params=self._params(search=title, **{"per-page": 3}))
        if r is None or r.status_code != 200:
            return None
        res = (r.json() or {}).get("results") or []
        return self._norm(res[0]) if res else None

    def by_doi(self, doi: str) -> dict | None:
        r = self.c.get(f"{self.BASE}/https://doi.org/{doi}", params=self._params())
        if r is None or r.status_code != 200:
            return None
        return self._norm(r.json())

    @staticmethod
    def _norm(w: dict) -> dict:
        loc = w.get("primary_location") or {}
        src = loc.get("source") or {}
        best = w.get("best_oa_location") or {}
        ids = w.get("ids") or {}
        hints = [u for u in (best.get("pdf_url"), loc.get("pdf_url")) if u]
        for l in w.get("locations") or []:
            if l.get("pdf_url"):
                hints.append(l["pdf_url"])
        arxiv = None
        for l in w.get("locations") or []:
            landing = (l.get("landing_page_url") or "")
            if "arxiv.org/abs/" in landing:
                arxiv = arxiv_base(landing)
                break
        # 초록은 역색인 형태로 오므로 복원.
        inv = w.get("abstract_inverted_index") or {}
        abstract = ""
        if inv:
            pos = [(i, tok) for tok, idxs in inv.items() for i in idxs]
            abstract = " ".join(t for _, t in sorted(pos))[:4000]
        return {
            "title": (w.get("title") or w.get("display_name") or "").strip(),
            "year": w.get("publication_year"),
            "venue_raw": src.get("display_name") or "",
            "venue_alt": (src.get("host_organization_name") or ""),
            "doi": clean_doi(w.get("doi")),
            "arxiv": arxiv,
            "s2_id": None,
            "oa_id": ids.get("openalex") or w.get("id"),
            "authors": [
                (a.get("author") or {}).get("display_name")
                for a in (w.get("authorships") or [])
                if (a.get("author") or {}).get("display_name")
            ],
            "abstract": abstract,
            "citations": w.get("cited_by_count") or 0,
            "pub_types": [w.get("type") or ""],
            "pdf_hints": hints,
            "source": "openalex",
        }


class ArXiv:
    BASE = "https://export.arxiv.org/api/query"
    NS = {"a": "http://www.w3.org/2005/Atom"}

    def __init__(self):
        # arXiv API 권장 간격은 3초.
        self.c = Client(min_interval=3.0, email=os.environ.get("CROSSREF_EMAIL", ""))

    def by_title(self, title: str) -> dict | None:
        q = f'ti:"{title}"'
        r = self.c.get(self.BASE, params={"search_query": q, "max_results": 5})
        if r is None or r.status_code != 200:
            return None
        entries = self._parse(r.text)
        return entries[0] if entries else None

    def by_id(self, aid: str) -> dict | None:
        r = self.c.get(self.BASE, params={"id_list": aid, "max_results": 1})
        if r is None or r.status_code != 200:
            return None
        entries = self._parse(r.text)
        return entries[0] if entries else None

    def _parse(self, xml: str) -> list[dict]:
        try:
            root = ET.fromstring(xml)
        except ET.ParseError:
            return []
        out = []
        for e in root.findall("a:entry", self.NS):
            idurl = (e.findtext("a:id", "", self.NS) or "")
            aid = arxiv_base(idurl)
            if not aid:
                continue
            title = " ".join((e.findtext("a:title", "", self.NS) or "").split())
            authors = [
                " ".join((a.findtext("a:name", "", self.NS) or "").split())
                for a in e.findall("a:author", self.NS)
            ]
            published = e.findtext("a:published", "", self.NS) or ""
            doi = e.findtext("{http://arxiv.org/schemas/atom}doi", "", self.NS)
            out.append({
                "title": title,
                "year": int(published[:4]) if published[:4].isdigit() else None,
                "venue_raw": e.findtext("{http://arxiv.org/schemas/atom}journal_ref", "", self.NS) or "arXiv",
                "venue_alt": "",
                "doi": clean_doi(doi),
                "arxiv": aid,
                "s2_id": None,
                "oa_id": None,
                "authors": authors,
                "abstract": " ".join((e.findtext("a:summary", "", self.NS) or "").split()),
                "citations": 0,
                "pub_types": ["preprint"],
                "pdf_hints": [f"https://arxiv.org/pdf/{aid}"],
                "source": "arxiv",
            })
        return out
