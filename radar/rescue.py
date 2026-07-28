"""2차 패스: 1차에서 실패한 논문을 제목 기반 arXiv 검색으로 되살린다.

페이월 저널(TPAMI/TIP/Pattern Recognition 등) 논문은 저자가 arXiv에 프리프린트를
올려두고도 출판사 메타데이터에 그 링크가 없는 경우가 많다. 제목으로 arXiv를 직접
검색해 정규화 제목이 일치할 때만 채택한다.

    python3 -m radar.rescue --out papers
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from .common import load_env, norm_title
from .harvest import target_path, write_index
from .oa import Downloader, Resolver
from .sources import ArXiv

RETRY_STATUSES = {"no-oa-source", "download-failed"}


def find_arxiv(rec: dict, ax: ArXiv) -> str | None:
    """제목으로 arXiv를 찾되, 제목이 실제로 일치할 때만 ID를 반환."""
    title = (rec.get("title") or "").strip()
    if not title or rec.get("arxiv"):
        return rec.get("arxiv")
    hit = ax.by_title(title)
    if not hit:
        return None
    # 부분 일치는 다른 논문일 위험이 크므로 완전 일치만 받는다.
    return hit["arxiv"] if norm_title(hit.get("title", "")) == norm_title(title) else None


def main(argv: list[str] | None = None) -> int:
    load_env()
    p = argparse.ArgumentParser(description="실패한 논문 2차 수집")
    p.add_argument("--out", default=os.environ.get("PAPERS_DIR", "papers"))
    p.add_argument("--workers", type=int, default=4)
    a = p.parse_args(argv)

    root = Path(a.out).expanduser().resolve()
    index_path = root / "index.json"
    if not index_path.is_file():
        print(f"인덱스가 없다: {index_path}", file=sys.stderr)
        return 1

    records = json.loads(index_path.read_text(encoding="utf-8"))
    targets = [r for r in records if r.get("status") in RETRY_STATUSES]
    print(f"[rescue] 재시도 대상 {len(targets)}건 / 전체 {len(records)}건", flush=True)
    if not targets:
        return 0

    ax = ArXiv()
    resolver = Resolver()
    dl = Downloader(email=os.environ.get("CROSSREF_EMAIL", ""))

    # arXiv API는 3초 간격 권장이라 단일 스레드로 훑는다.
    found = 0
    for i, rec in enumerate(targets, 1):
        aid = find_arxiv(rec, ax)
        if aid and not rec.get("arxiv"):
            rec["arxiv"] = aid
            rec["rescued_via"] = "arxiv-title-search"
            found += 1
        if i % 25 == 0 or i == len(targets):
            print(f"  [arxiv 조회] {i}/{len(targets)} (신규 발견 {found})", flush=True)

    retry = [r for r in targets if r.get("arxiv")]
    print(f"[rescue] arXiv 경로 확보 {len(retry)}건, 다운로드 시작", flush=True)

    def job(rec: dict) -> dict:
        dest = target_path(root, rec)
        rec["path"] = str(dest.relative_to(root))
        if dest.exists() and dest.stat().st_size > Downloader.MIN_BYTES:
            rec["status"], rec["pdf_url"] = "ok", "(cached)"
            return rec
        got, used = dl.fetch(resolver.candidates(rec), dest)
        if got:
            rec["status"], rec["pdf_url"] = "ok", used
        return rec

    ok = 0
    with ThreadPoolExecutor(max_workers=a.workers) as ex:
        futs = [ex.submit(job, r) for r in retry]
        for i, f in enumerate(as_completed(futs), 1):
            try:
                if f.result().get("status") == "ok":
                    ok += 1
            except Exception:
                pass
            if i % 25 == 0 or i == len(futs):
                print(f"  [download] {i}/{len(futs)} (복구 {ok})", flush=True)

    write_index(root, records)
    still = sum(1 for r in records if r.get("status") != "ok" and r.get("status") != "not-downloaded")
    print(f"\n=== rescue 완료: {ok}건 복구, 남은 실패 {still}건 ===")
    return 0


if __name__ == "__main__":
    sys.exit(main())
