"""수집 오케스트레이션: 검색 -> 중복제거 -> venue 필터 -> OA PDF 다운로드 -> 인덱스."""

from __future__ import annotations

import argparse
import csv
import json
import os
import re
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from .common import first_author_last, load_env, norm_title, slug
from .oa import Downloader, Resolver
from .sources import ArXiv, OpenAlex, SemanticScholar
from .venues import match_venue

# 2025+ 수집에 쓰는 검색 구문. S2 bulk / OpenAlex 양쪽에 동일하게 던진다.
QUERIES = [
    "data augmentation",
    "image augmentation",
    "augmentation policy",
    "automatic data augmentation",
    "augmentation search",
    "test-time augmentation",
    "mixup",
    "cutmix",
    "synthetic data augmentation",
    "augmentation strategy",
]

# 검색 노이즈 제거용. 제목/초록에 실제 augmentation 신호가 있어야 통과.
RELEVANT = re.compile(
    r"augment|mixup|cut ?mix|cutout|random erasing|copy[- ]paste|"
    r"specaugment|grid ?mask|synthetic (data|image|sample)|"
    r"data expansion|sample generation",
    re.I,
)


# --------------------------------------------------------------------------
# 중복 제거 / 병합
# --------------------------------------------------------------------------

def dedupe_key(rec: dict) -> str:
    """DOI > arXiv > 정규화 제목 순으로 안정적인 식별 키를 만든다."""
    if rec.get("doi"):
        return f"doi:{rec['doi']}"
    if rec.get("arxiv"):
        return f"arxiv:{rec['arxiv']}"
    return f"title:{norm_title(rec.get('title', ''))}"


def merge(a: dict, b: dict) -> dict:
    """같은 논문의 두 레코드를 병합 (빈 값은 상대 값으로 채움)."""
    out = dict(a)
    for k, v in b.items():
        if k == "pdf_hints":
            seen, hints = set(), []
            for u in (a.get("pdf_hints") or []) + (b.get("pdf_hints") or []):
                if u and u not in seen:
                    seen.add(u)
                    hints.append(u)
            out["pdf_hints"] = hints
        elif k == "citations":
            out["citations"] = max(a.get("citations") or 0, b.get("citations") or 0)
        elif k == "source":
            out["source"] = "+".join(sorted({a.get("source", ""), b.get("source", "")} - {""}))
        elif not out.get(k) and v:
            out[k] = v
    return out


def collapse(records: list[dict]) -> list[dict]:
    """키 기준 병합. 제목만 있는 레코드가 DOI 레코드와 합쳐지도록 2패스로 처리."""
    by_key: dict[str, dict] = {}
    for r in records:
        if not (r.get("title") or "").strip():
            continue
        k = dedupe_key(r)
        by_key[k] = merge(by_key[k], r) if k in by_key else r

    by_title: dict[str, dict] = {}
    for r in by_key.values():
        t = norm_title(r["title"])
        if not t:
            continue
        by_title[t] = merge(by_title[t], r) if t in by_title else r
    return list(by_title.values())


# --------------------------------------------------------------------------
# Landmark 해석
# --------------------------------------------------------------------------

def resolve_landmark(entry: dict, s2: SemanticScholar, oa: OpenAlex, ax: ArXiv) -> dict | None:
    """시드 엔트리(제목/연도/venue + 선택적 arxiv,doi)를 완전한 레코드로 해석."""
    cands: list[dict] = []

    if entry.get("arxiv"):
        r = ax.by_id(entry["arxiv"])
        if r:
            cands.append(r)
        r = s2.by_id(f"ARXIV:{entry['arxiv']}")
        if r:
            cands.append(r)
    if entry.get("doi"):
        for r in (s2.by_id(f"DOI:{entry['doi']}"), oa.by_doi(entry["doi"])):
            if r:
                cands.append(r)
    if not cands:
        # 식별자가 없으면 제목으로 찾되, 제목이 실제로 일치하는지 검증한다.
        want = norm_title(entry["title"])
        for r in (s2.match_title(entry["title"]), oa.by_title(entry["title"]), ax.by_title(entry["title"])):
            if r and norm_title(r.get("title", "")) == want:
                cands.append(r)
        if not cands:
            # 완전 일치가 없으면 부분 포함이라도 허용 (부제/표기 차이 흡수).
            for r in (s2.match_title(entry["title"]), oa.by_title(entry["title"])):
                if r and want[:45] and want[:45] in norm_title(r.get("title", "")):
                    cands.append(r)

    if not cands:
        return None

    rec = cands[0]
    for extra in cands[1:]:
        rec = merge(rec, extra)

    # arXiv에만 있어 OA 링크가 비어 있는 경우 보강.
    if not rec.get("arxiv") and entry.get("arxiv"):
        rec["arxiv"] = entry["arxiv"]
    if not rec.get("doi") and entry.get("doi"):
        rec["doi"] = entry["doi"]

    # arXiv 이전 시대 고전은 DOI가 ACM 스텁이라 자동 해석이 실패한다.
    # 시드에 공식 OA URL을 직접 적어 둔 경우 그것을 최우선으로 쓴다.
    if entry.get("pdf"):
        rec["pdf_hints"] = [entry["pdf"], *(rec.get("pdf_hints") or [])]

    rec["group"] = entry.get("group", "misc")
    rec["seed_title"] = entry["title"]
    rec["venue"] = entry.get("venue") or rec.get("venue_raw") or "unknown"
    # 시드의 연도는 "정식 출판 연도"라 arXiv 프리프린트 연도보다 우선한다
    # (예: mixup은 arXiv 2017이지만 ICLR 2018).
    rec["arxiv_year"] = rec.get("year")
    rec["year"] = entry.get("year") or rec.get("year")
    rec["kind"] = "landmark"
    return rec


# --------------------------------------------------------------------------
# 2025+ top-tier 수집
# --------------------------------------------------------------------------

def harvest_recent(s2: SemanticScholar, oa: OpenAlex, years: str, per_query: int) -> list[dict]:
    s2_year = years
    oa_years = "|".join(
        str(y) for y in range(int(years.split("-")[0]), int(years.split("-")[1]) + 1)
    )

    raw: list[dict] = []
    for q in QUERIES:
        got_s2 = s2.bulk_search(q, s2_year, limit=per_query)
        got_oa = oa.search(q, oa_years, limit=per_query)
        print(f"  [search] {q!r}: s2={len(got_s2)} openalex={len(got_oa)}", flush=True)
        raw.extend(got_s2)
        raw.extend(got_oa)

    merged = collapse(raw)
    print(f"  [dedupe] {len(raw)} -> {len(merged)} unique", flush=True)

    kept = []
    for r in merged:
        hit = match_venue(r.get("venue_raw"), r.get("venue_alt"))
        if not hit:
            continue
        # 제목에서 잡히면 augmentation이 주제일 가능성이 높고(2점),
        # 초록에서만 잡히면 보조적으로 쓴 경우가 많다(1점).
        in_title = bool(RELEVANT.search(r.get("title") or ""))
        in_abs = bool(RELEVANT.search(r.get("abstract") or ""))
        if not (in_title or in_abs):
            continue
        r["relevance"] = 2 if in_title else 1
        r["venue"], r["field"] = hit
        r["group"] = hit[0]
        r["kind"] = "recent"
        kept.append(r)

    kept.sort(key=lambda r: (-r["relevance"], -(r.get("citations") or 0), r.get("title", "")))
    n_title = sum(1 for r in kept if r["relevance"] == 2)
    print(f"  [filter] tier-1 venue + augmentation 관련: {len(kept)}건 "
          f"(제목 매칭 {n_title} / 초록만 {len(kept) - n_title})", flush=True)
    return kept


# --------------------------------------------------------------------------
# 다운로드 + 인덱스
# --------------------------------------------------------------------------

def target_path(root: Path, rec: dict) -> Path:
    year = rec.get("year") or "0000"
    venue = slug(str(rec.get("venue") or "unknown"), 16)
    name = f"{year}_{venue}_{first_author_last(rec.get('authors') or [])}_{slug(rec.get('title', ''), 60)}.pdf"
    sub = rec["kind"] + "/" + str(rec.get("group") or "misc")
    return root / sub / name


def download_all(records: list[dict], root: Path, workers: int = 6) -> tuple[list[dict], list[dict]]:
    resolver = Resolver()
    dl = Downloader(email=os.environ.get("CROSSREF_EMAIL", ""))
    ok, fail = [], []

    def job(rec: dict) -> dict:
        dest = target_path(root, rec)
        rec["path"] = str(dest.relative_to(root))
        if dest.exists() and dest.stat().st_size > Downloader.MIN_BYTES:
            rec["pdf_url"], rec["status"] = "(cached)", "ok"
            return rec
        urls = resolver.candidates(rec)
        if not urls:
            rec["status"], rec["pdf_url"] = "no-oa-source", ""
            return rec
        got, used = dl.fetch(urls, dest)
        rec["status"] = "ok" if got else "download-failed"
        rec["pdf_url"] = used
        rec["tried"] = len(urls)
        return rec

    with ThreadPoolExecutor(max_workers=workers) as ex:
        futs = {ex.submit(job, r): r for r in records}
        for i, f in enumerate(as_completed(futs), 1):
            try:
                rec = f.result()
            except Exception as e:  # 개별 실패가 전체를 막지 않도록.
                rec = dict(futs[f], status=f"error: {type(e).__name__}", pdf_url="")
            (ok if rec.get("status") == "ok" else fail).append(rec)
            if i % 10 == 0 or i == len(futs):
                print(f"  [download] {i}/{len(futs)} (성공 {len(ok)} / 실패 {len(fail)})", flush=True)
    return ok, fail


INDEX_COLS = [
    "kind", "group", "venue", "year", "title", "authors", "citations", "relevance",
    "doi", "arxiv", "status", "path", "pdf_url", "source",
]


def write_index(root: Path, records: list[dict], *, merge_existing: bool = True) -> None:
    """인덱스를 쓴다. 기존 index.json이 있으면 병합한다.

    `landmarks`만 재실행해도 앞서 수집한 `recent` 기록이 날아가지 않도록,
    같은 논문은 새 레코드로 갱신하고 나머지는 보존한다.
    """
    root.mkdir(parents=True, exist_ok=True)

    if merge_existing:
        prev_path = root / "index.json"
        if prev_path.is_file():
            try:
                previous = json.loads(prev_path.read_text(encoding="utf-8"))
            except (ValueError, OSError):
                previous = []
            # 재실행 때 DOI가 새로 해석되면 dedupe_key가 바뀌므로, 식별자와
            # 정규화 제목 양쪽으로 대조해야 같은 논문이 중복 등록되지 않는다.
            fresh_ids = {dedupe_key(r) for r in records}
            fresh_titles = {norm_title(r.get("title", "")) for r in records if r.get("title")}
            keep = [
                r for r in previous
                if dedupe_key(r) not in fresh_ids
                and norm_title(r.get("title", "")) not in fresh_titles
            ]
            records = keep + records

    rows = []
    for r in sorted(records, key=lambda x: (x.get("kind", ""), x.get("group", ""), -(x.get("year") or 0))):
        rows.append({
            "kind": r.get("kind", ""),
            "group": r.get("group", ""),
            "venue": r.get("venue", ""),
            "year": r.get("year", ""),
            "title": r.get("title", ""),
            "authors": "; ".join(r.get("authors") or [])[:300],
            "citations": r.get("citations", 0),
            "relevance": r.get("relevance", ""),
            "doi": r.get("doi") or "",
            "arxiv": r.get("arxiv") or "",
            "status": r.get("status", ""),
            "path": r.get("path", ""),
            "pdf_url": r.get("pdf_url", ""),
            "source": r.get("source", ""),
        })
    with (root / "index.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=INDEX_COLS)
        w.writeheader()
        w.writerows(rows)
    (root / "index.json").write_text(
        json.dumps(records, ensure_ascii=False, indent=2, default=str), encoding="utf-8"
    )


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------

def main(argv: list[str] | None = None) -> int:
    load_env()
    p = argparse.ArgumentParser(description="Augmentation 논문 수집기")
    p.add_argument("mode", choices=["landmarks", "recent", "all"])
    p.add_argument("--out", default=os.environ.get("PAPERS_DIR", "papers"))
    p.add_argument("--years", default="2025-2026", help="recent 모드 연도 범위 (예: 2025-2026)")
    p.add_argument("--per-query", type=int, default=2000, help="검색어당 소스별 최대 수집 건수")
    p.add_argument("--max-recent", type=int, default=500, help="다운로드할 최근 논문 상한")
    p.add_argument("--workers", type=int, default=6)
    p.add_argument("--seeds", default="seeds/landmarks.json")
    a = p.parse_args(argv)

    root = Path(a.out).expanduser().resolve()
    s2, oa, ax = SemanticScholar(), OpenAlex(), ArXiv()
    all_records: list[dict] = []

    if a.mode in ("landmarks", "all"):
        seeds = json.loads(Path(a.seeds).read_text(encoding="utf-8"))["papers"]
        print(f"[landmarks] 시드 {len(seeds)}건 해석 중...", flush=True)
        resolved, missing = [], []
        with ThreadPoolExecutor(max_workers=3) as ex:
            futs = {ex.submit(resolve_landmark, s, s2, oa, ax): s for s in seeds}
            for f in as_completed(futs):
                seed = futs[f]
                try:
                    r = f.result()
                except Exception:
                    r = None
                (resolved.append(r) if r else missing.append(seed["title"]))
        print(f"[landmarks] 해석 성공 {len(resolved)} / 실패 {len(missing)}", flush=True)
        for m in missing:
            print(f"    - 미해석: {m}", flush=True)
        all_records.extend(resolved)

    if a.mode in ("recent", "all"):
        print(f"[recent] {a.years} top-tier 검색 시작...", flush=True)
        rec = harvest_recent(s2, oa, a.years, a.per_query)
        if len(rec) > a.max_recent:
            print(f"  [cap] {len(rec)}건 중 인용수 상위 {a.max_recent}건만 다운로드 "
                  f"(나머지 {len(rec) - a.max_recent}건은 index.csv에 status=not-downloaded로 기록)", flush=True)
            for r in rec[a.max_recent:]:
                r["status"], r["path"], r["pdf_url"] = "not-downloaded", "", ""
            all_records.extend(rec[a.max_recent:])
            rec = rec[: a.max_recent]
        all_records.extend(rec)

    to_download = [r for r in all_records if r.get("status") != "not-downloaded"]
    print(f"[download] 대상 {len(to_download)}건 -> {root}", flush=True)
    ok, fail = download_all(to_download, root, workers=a.workers)

    write_index(root, all_records)
    print(f"\n=== 완료: 성공 {len(ok)} / 실패 {len(fail)} / 전체 기록 {len(all_records)} ===")
    print(f"인덱스: {root / 'index.csv'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
