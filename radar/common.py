"""공통 유틸: .env 로딩, 레이트 리밋 HTTP 세션, 문자열 정규화."""

from __future__ import annotations

import os
import re
import threading
import time
import unicodedata
from pathlib import Path

import requests

UA = "augmentation-research-radar/0.1 (mailto:{email})"


def load_env(start: Path | None = None) -> dict[str, str]:
    """cwd에서 위로 올라가며 첫 .env를 찾아 os.environ에 병합한다.

    워크트리(.claude/worktrees/*)에서 실행해도 메인 체크아웃의 .env를 찾는다.
    """
    start = (start or Path.cwd()).resolve()
    for d in [start, *start.parents]:
        candidate = d / ".env"
        if candidate.is_file():
            for line in candidate.read_text(encoding="utf-8").splitlines():
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, _, v = line.partition("=")
                os.environ.setdefault(k.strip(), v.strip())
            break
    return dict(os.environ)


class RateLimiter:
    """호출 간 최소 간격을 강제하는 스레드 세이프 리미터."""

    def __init__(self, min_interval: float):
        self.min_interval = min_interval
        self._lock = threading.Lock()
        self._last = 0.0

    def wait(self) -> None:
        with self._lock:
            delta = time.monotonic() - self._last
            if delta < self.min_interval:
                time.sleep(self.min_interval - delta)
            self._last = time.monotonic()


class Client:
    """재시도 + 레이트 리밋을 갖춘 얇은 requests 래퍼."""

    def __init__(self, min_interval: float = 1.0, email: str = "", timeout: int = 60):
        self.limiter = RateLimiter(min_interval)
        self.session = requests.Session()
        self.session.headers["User-Agent"] = UA.format(email=email or "research@example.org")
        self.timeout = timeout

    def get(self, url: str, *, tries: int = 4, backoff: float = 3.0, **kw) -> requests.Response | None:
        kw.setdefault("timeout", self.timeout)
        for attempt in range(tries):
            self.limiter.wait()
            try:
                r = self.session.get(url, **kw)
            except requests.RequestException:
                time.sleep(backoff * (attempt + 1))
                continue
            if r.status_code in (429, 500, 502, 503, 504):
                # 429는 넉넉히 쉬어준다 (S2 bulk가 특히 민감).
                time.sleep(backoff * (attempt + 1) * (3 if r.status_code == 429 else 1))
                continue
            return r
        return None


_WS = re.compile(r"\s+")
_NONALNUM = re.compile(r"[^a-z0-9]+")


def norm_title(t: str) -> str:
    """제목 비교용 정규화 키 (대소문자/구두점/공백 무시)."""
    t = unicodedata.normalize("NFKD", t or "")
    t = t.encode("ascii", "ignore").decode("ascii").lower()
    return _NONALNUM.sub(" ", t).strip()


def slug(t: str, maxlen: int = 70) -> str:
    s = _NONALNUM.sub("-", norm_title(t)).strip("-")
    return s[:maxlen].rstrip("-") or "untitled"


def first_author_last(authors: list) -> str:
    """저자 리스트에서 제1저자 성(last name)을 뽑아 슬러그로."""
    if not authors:
        return "anon"
    a = authors[0]
    name = a.get("name") if isinstance(a, dict) else str(a)
    parts = (name or "").split()
    return slug(parts[-1], 24) if parts else "anon"


def clean_doi(doi: str | None) -> str | None:
    if not doi:
        return None
    doi = doi.strip().lower()
    doi = re.sub(r"^(https?://(dx\.)?doi\.org/|doi:)", "", doi)
    return doi or None


def arxiv_base(aid: str | None) -> str | None:
    """arXiv ID에서 버전 접미사를 제거한 기본 ID."""
    if not aid:
        return None
    aid = aid.strip().lower()
    aid = re.sub(r"^(arxiv:|https?://arxiv\.org/(abs|pdf)/)", "", aid)
    aid = re.sub(r"\.pdf$", "", aid)
    return re.sub(r"v\d+$", "", aid) or None
