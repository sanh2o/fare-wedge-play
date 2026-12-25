#!/usr/bin/env python3
"""Publish, privacy, neutrality, and mandatory YMMV disclaimer guard for FareWedgePlay.

Disclaimer — YMMV (Your Mileage May Vary): Trip-wedge distributions and spatial dispatch equilibria model aggregate statistical patterns from official public NYC TLC trip records and SEC filings, not individual driver earnings, rider quotes, or legal/financial advice. Real-world ride-hail fares and payouts vary widely by exact minute, traffic, multi-app incentives, tips, vehicle costs, and street conditions — YMMV. Independent computational economics and market-design research; zero private user data.
"""
from __future__ import annotations

import argparse
import os
import re
import sys
from pathlib import Path

DISCLAIMER = (
    "Disclaimer — YMMV (Your Mileage May Vary): Trip-wedge distributions and spatial "
    "dispatch equilibria model aggregate statistical patterns from official public NYC TLC "
    "trip records and SEC filings, not individual driver earnings, rider quotes, or "
    "legal/financial advice. Real-world ride-hail fares and payouts vary widely by exact "
    "minute, traffic, multi-app incentives, tips, vehicle costs, and street conditions — "
    "YMMV. Independent computational economics and market-design research; zero private "
    "user data."
)

SKIP_DIRS = {".git", ".venv", "venv", "__pycache__", ".pytest_cache", ".hypothesis", "node_modules"}
BLOCKED_FILENAMES = {
    ".env",
    ".write_token",
    ".salt",
    "public_url.txt",
    "feedback.jsonl",
}
STRICT_PUBLIC_BLOCKED_FILENAMES = {
    "HANDOFF.md",
    "RUNNING.md",
    "STORAGE.md",
    "AGENTS.md",
    "CLAUDE.md",
    "GEMINI.md",
}
BLOCKED_EXTS = {".log", ".pid", ".gguf", ".pem", ".key", ".sqlite", ".parquet", ".npy", ".npz"}
TEXT_EXTS = {
    ".py", ".js", ".mjs", ".ts", ".tsx", ".html", ".htm", ".css",
    ".md", ".json", ".jsonc", ".yaml", ".yml", ".toml", ".sh", ".sql", ".txt", ".tex",
}
PROSE_EXTS = {".md", ".html", ".htm", ".tex", ".py"}

ALWAYS_FORBIDDEN_PATTERNS = [
    ("HuggingFace token", re.compile(r"\bhf_[A-Za-z0-9]{15,}\b")),
    ("OpenAI/API key", re.compile(r"\bsk-[A-Za-z0-9]{20,}\b")),
    ("Cloudflare token/secret", re.compile(r"CLOUDFLARE_API_TOKEN\s*=\s*['\"]?[A-Za-z0-9_-]{16,}")),
    ("Tailscale IP", re.compile(r"\b100\.(?:6[4-9]|[7-9]\d|1[0-1]\d|12[0-7])\.\d+\.\d+\b")),
    ("personal Gmail", re.compile(r"(?<![A-Za-z0-9._%+-])[A-Za-z0-9._%+-]+@gmail\.com", re.I)),
    ("quick tunnel URL", re.compile(r"https://[a-z0-9-]+\.trycloudflare\.com")),
]
STRICT_PUBLIC_PATTERNS = [
    ("local home path", re.compile("/" + "home/dev/")),
]

# Non-polemical neutrality guard: blocks accusatory fraud/illegality claims while
# allowing rigorous computational-economics, market-design, and SEC 10-K terminology.
NEUTRALITY_PATTERNS = [
    ("polemical phrasing (rigged scam)", re.compile(r"\brigged\s+scams?\b", re.I)),
    ("polemical phrasing (criminal scheme)", re.compile(r"\bcriminal\s+(?:pricing|dispatch|matching|fare|ride-?hail\s+)?schemes?\b", re.I)),
    ("polemical phrasing (wage theft ring)", re.compile(r"\bwage\s+theft\s+rings?\b", re.I)),
    ("polemical phrasing (predatory scam)", re.compile(r"\bpredatory\s+scams?\b", re.I)),
    ("polemical phrasing (stealing from drivers/riders)", re.compile(r"\bstealing\s+from\s+(?:drivers|riders|passengers)\b", re.I)),
    (
        "accusatory phrasing (company fraud/illegality)",
        re.compile(
            r"\b(?:Uber|Lyft|[A-Z][A-Za-z0-9&.-]+)\s+(?:is|are)\s+(?:a\s+)?(?:criminal|fraudulent|illegal)\s+(?:scam|fraud|cartel|scheme)\b",
            re.I,
        ),
    ),
]

MAX_FILE_BYTES = 50 * 1024 * 1024
REQUIRED_DISCLAIMER_DOCS = ("README.md", "PROJECT_SPEC.md")


def scan(root: Path, *, strict_public: bool = False) -> tuple[list[str], int, int]:
    """Scan a project tree and return (issues, file_count, total_bytes)."""
    root = Path(root).resolve()
    issues: list[str] = []

    for doc in REQUIRED_DISCLAIMER_DOCS:
        p = root / doc
        if p.is_file():
            txt = p.read_text(encoding="utf-8", errors="ignore")
            if DISCLAIMER not in txt:
                issues.append(f"MISSING mandatory YMMV disclaimer in {doc}")
        else:
            issues.append(f"MISSING required document: {doc}")

    file_count = 0
    total_bytes = 0
    self_path = Path(__file__).resolve()

    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        cur = Path(dirpath)
        for fname in sorted(filenames):
            fp = cur / fname
            rel_path = fp.relative_to(root)
            rel = str(rel_path)
            file_count += 1

            if strict_public and fp.is_symlink():
                issues.append(f"SYMLINK not allowed in strict public mode: {rel}")
                continue
            if fp.is_symlink():
                continue

            sz = fp.stat().st_size
            total_bytes += sz
            if sz > MAX_FILE_BYTES:
                issues.append(f"LARGE FILE ({sz / 1024 / 1024:.1f} MB > 50 MB): {rel}")

            if fname in BLOCKED_FILENAMES or fp.suffix.lower() in BLOCKED_EXTS:
                issues.append(f"BLOCKED FILE: {rel}")
            if strict_public and fname in STRICT_PUBLIC_BLOCKED_FILENAMES:
                issues.append(f"BLOCKED FILE (strict public): {rel}")

            # Every published HTML page under web/ must carry the YMMV disclaimer.
            if (
                fp.suffix.lower() in {".html", ".htm"}
                and len(rel_path.parts) >= 2
                and rel_path.parts[0] == "web"
            ):
                html_txt = fp.read_text(encoding="utf-8", errors="ignore")
                if DISCLAIMER not in html_txt:
                    issues.append(f"MISSING mandatory YMMV disclaimer in {rel}")

            if fp.suffix.lower() in TEXT_EXTS and sz < 2 * 1024 * 1024:
                if fp.resolve() == self_path:
                    continue
                is_test_fixture = "tests" in rel_path.parts and fname.startswith("test_")
                txt = fp.read_text(encoding="utf-8", errors="ignore")
                if not is_test_fixture:
                    for label, pat in ALWAYS_FORBIDDEN_PATTERNS:
                        m = pat.search(txt)
                        if m:
                            snippet = m.group(0)[:60]
                            if label in ("HuggingFace token", "OpenAI/API key", "Cloudflare token/secret"):
                                snippet = "[redacted]"
                            issues.append(f"FORBIDDEN PATTERN ({label}) in {rel}: {snippet}")
                    if strict_public:
                        for label, pat in STRICT_PUBLIC_PATTERNS:
                            m = pat.search(txt)
                            if m:
                                issues.append(f"FORBIDDEN PATTERN ({label}) in {rel}: {m.group(0)[:60]}")
                    if fp.suffix.lower() in PROSE_EXTS:
                        for label, pat in NEUTRALITY_PATTERNS:
                            m = pat.search(txt)
                            if m:
                                issues.append(f"NEUTRALITY VIOLATION ({label}) in {rel}: {m.group(0)[:60]}")

    return issues, file_count, total_bytes


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", type=Path, required=True, help="Root directory to scan")
    ap.add_argument("--strict-public", action="store_true", help="Enable public-release checks")
    args = ap.parse_args(argv)

    root = args.root.resolve()
    if not root.is_dir():
        print(f"Not a directory: {root}", file=sys.stderr)
        return 2

    issues, file_count, total_bytes = scan(root, strict_public=args.strict_public)
    mode = "strict-public" if args.strict_public else "local"
    print(f"publish_guard ({mode}) scanned {root}: {file_count} files, {total_bytes / 1024 / 1024:.2f} MB")
    if issues:
        print(f"FAILED ({len(issues)} issue(s)):")
        for item in issues:
            print(f"  - {item}")
        return 1
    print("PASS: zero privacy, neutrality, disclaimer, or hygiene violations.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
