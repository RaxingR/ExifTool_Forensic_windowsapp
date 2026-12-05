"""Chunked file hashing (never loads whole files into memory)."""
from __future__ import annotations

import hashlib
import re
from pathlib import Path
from typing import Callable, Iterable, Optional

CHUNK_SIZE = 1024 * 1024
HASH_LENGTHS = {32: "md5", 40: "sha1", 64: "sha256"}
LABELS = {"sha256": "SHA-256", "md5": "MD5 (legacy)", "sha1": "SHA-1 (legacy)"}


class HashCancelled(Exception):
    pass


def hash_file(path, algorithms: Iterable[str] = ("sha256",),
              progress: Optional[Callable[[int, int], None]] = None,
              cancelled: Optional[Callable[[], bool]] = None,
              chunk_size: int = CHUNK_SIZE) -> dict[str, str]:
    algos = list(dict.fromkeys(a.lower() for a in algorithms))
    if not algos:
        return {}
    hashers = {a: hashlib.new(a, usedforsecurity=False) for a in algos}
    p = Path(path)
    total = p.stat().st_size
    done = 0
    buf = bytearray(chunk_size)
    view = memoryview(buf)
    with open(p, "rb", buffering=0) as fh:          # read-only
        while True:
            if cancelled and cancelled():
                raise HashCancelled()
            n = fh.readinto(buf)
            if not n:
                break
            chunk = view[:n]
            for h in hashers.values():
                h.update(chunk)
            done += n
            if progress:
                progress(done, total)
    if progress:
        progress(total, total)
    return {a: h.hexdigest() for a, h in hashers.items()}


def normalize_hash(text: str) -> str:
    """Strip whitespace / 'sha256:' prefixes / separators; lower-case."""
    t = (text or "").strip().lower()
    t = re.sub(r"^(sha-?256|sha-?1|md5)\s*[:=]\s*", "", t)
    return re.sub(r"[\s:\-]", "", t)


def identify_algorithm(hex_text: str) -> Optional[str]:
    t = normalize_hash(hex_text)
    if re.fullmatch(r"[0-9a-f]+", t or ""):
        return HASH_LENGTHS.get(len(t))
    return None


def compare_hashes(a: dict[str, str], b: dict[str, str]) -> dict[str, bool]:
    return {algo: a[algo] == b[algo] for algo in a if algo in b}


# ------------------------------------------------------------- hash reports
def render_hash_report(items: list, fmt: str, comparison: dict | None = None) -> str:
    """items: [{'path','size','hashes':{algo:hex},'computed_at'}]; comparison: {'a','b','results'}."""
    import csv
    import io
    import json

    note = ("A matching hash shows two files are byte-identical. It does not show where, when or by whom a file "
            "was created. MD5 and SHA-1 are legacy identifiers; SHA-256 is the primary integrity hash.")
    fmt = fmt.lower()
    if fmt == "json":
        return json.dumps({"items": items, "comparison": comparison, "note": note}, indent=2, ensure_ascii=False)
    if fmt == "csv":
        buf = io.StringIO()
        w = csv.writer(buf, lineterminator="\r\n")
        w.writerow(["File Path", "Size (bytes)", "Algorithm", "Hash", "Computed At"])
        for it in items:
            for algo, digest in it["hashes"].items():
                w.writerow([it["path"], it["size"], LABELS.get(algo, algo), digest, it.get("computed_at", "")])
        return buf.getvalue()
    lines = ["HASH / INTEGRITY REPORT", "=" * 60]
    for it in items:
        lines += [f"File     : {it['path']}", f"Size     : {it['size']} bytes", f"Computed : {it.get('computed_at', '')}"]
        for algo, digest in it["hashes"].items():
            lines.append(f"{LABELS.get(algo, algo):<17}: {digest}")
        lines.append("")
    if comparison:
        lines += ["COMPARISON", "-" * 60, f"File A: {comparison['a']}", f"File B: {comparison['b']}"]
        for algo, same in comparison["results"].items():
            lines.append(f"{LABELS.get(algo, algo):<17}: {'MATCH' if same else 'DIFFERENT'}")
        lines.append("")
    lines += ["NOTE", "-" * 60, note]
    return "\n".join(lines) + "\n"
