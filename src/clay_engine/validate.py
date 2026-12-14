"""Validate the mdBook project.

Usage:
    uv run validate            # build, then check sources and output
    uv run validate --no-build # check the current build output

Checks:
- every markdown file has parseable frontmatter with a title
- every relative link resolves
- code fences are balanced
- mermaid fences start with a known diagram keyword
- built HTML has no KaTeX errors, no unresolved page titles, and one
  rendered mermaid block per source fence

Mermaid *layout* and diagram readability still need a human eye in the
browser; this only catches syntax and wiring mistakes.
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

import frontmatter

from .make_files import get_booksrc, read_toml

FENCE_RE = re.compile(r"^(?P<fence>`{3,}|~{3,})(?P<info>.*)$")
LINK_RE = re.compile(r"\[([^\]]*)\]\(([^)]+)\)")
MERMAID_STARTERS = re.compile(
    r"^(flowchart|graph|sequenceDiagram|classDiagram(-v2)?|stateDiagram(-v2)?|"
    r"erDiagram|journey|gantt|pie|quadrantChart|requirementDiagram|gitGraph|"
    r"C4(Context|Container|Component|Dynamic|Deployment)|mindmap|timeline|"
    r"zenuml|sankey-beta|xychart-beta|block-beta|packet-beta|architecture-beta|"
    r"radar-beta|treemap-beta)\b"
)
SKIP_PREFIXES = ("http://", "https://", "mailto:", "#")


def iter_fences(text: str):
    """Yield (line_number, language, body, closed) for each fenced block."""
    lines = text.splitlines()
    i = 0
    while i < len(lines):
        m = FENCE_RE.match(lines[i])
        if not m:
            i += 1
            continue
        fence = m.group("fence")
        info = m.group("info").strip()
        lang = info.split()[0] if info else ""
        closer = re.compile(rf"^{re.escape(fence[0])}{{{len(fence)},}}\s*$")
        body = []
        start = i + 1
        i += 1
        closed = False
        while i < len(lines):
            if closer.match(lines[i]):
                closed = True
                break
            body.append(lines[i])
            i += 1
        yield start, lang, "\n".join(body), closed
        i += 1


def strip_fences(text: str) -> str:
    out = []
    lines = text.splitlines()
    i = 0
    while i < len(lines):
        m = FENCE_RE.match(lines[i])
        if not m:
            out.append(lines[i])
            i += 1
            continue
        fence = m.group("fence")
        closer = re.compile(rf"^{re.escape(fence[0])}{{{len(fence)},}}\s*$")
        i += 1
        while i < len(lines) and not closer.match(lines[i]):
            i += 1
        i += 1
    return "\n".join(out)


def summary_links(src: Path) -> set[Path]:
    summary = src / "SUMMARY.md"
    linked: set[Path] = set()
    if not summary.is_file():
        return linked
    for _, target in LINK_RE.findall(strip_fences(summary.read_text(encoding="utf-8"))):
        if target.startswith(SKIP_PREFIXES):
            continue
        path = target.split("#", 1)[0]
        if path:
            linked.add((summary.parent / path).resolve())
    return linked


def check_sources(src: Path, errors: list[str], warnings: list[str]) -> dict[Path, int]:
    """Check markdown sources. Returns mermaid fence count per source file."""
    mermaid_counts: dict[Path, int] = {}
    for md in sorted(src.rglob("*.md")):
        rel = md.relative_to(src)
        text = md.read_text(encoding="utf-8")

        if md.name != "SUMMARY.md":
            try:
                post = frontmatter.loads(text)
                if not post.metadata.get("title"):
                    errors.append(f"{rel}: frontmatter has no title")
            except Exception as e:
                errors.append(f"{rel}: invalid frontmatter: {e}")

        for line, lang, body, closed in iter_fences(text):
            if not closed:
                errors.append(f"{rel}:{line}: unclosed code fence")
                continue
            if lang == "mermaid":
                first = next((ln.strip() for ln in body.splitlines() if ln.strip()), "")
                if not MERMAID_STARTERS.match(first):
                    errors.append(f"{rel}:{line}: mermaid does not start with a known diagram type: {first!r}")
                if first.startswith(("flowchart", "graph")):
                    opens = sum(1 for ln in body.splitlines() if ln.strip().startswith("subgraph"))
                    ends = sum(1 for ln in body.splitlines() if ln.strip() == "end")
                    if opens != ends:
                        errors.append(f"{rel}:{line}: mermaid has {opens} subgraph(s) but {ends} end(s)")
                mermaid_counts[md] = mermaid_counts.get(md, 0) + 1

        for title, target in LINK_RE.findall(strip_fences(text)):
            if target.startswith(SKIP_PREFIXES):
                continue
            path = target.split("#", 1)[0]
            if not path:
                continue
            resolved = (md.parent / path).resolve()
            if not resolved.exists():
                errors.append(f"{rel}: link does not resolve: [{title}]({target})")

    return mermaid_counts


def check_html(
    build_dir: Path,
    src: Path,
    linked: set[Path],
    mermaid_counts: dict[Path, int],
    errors: list[str],
) -> None:
    if not build_dir.is_dir():
        errors.append(f"build output not found: {build_dir} (run without --no-build)")
        return

    for md in sorted(linked):
        if not md.is_file():
            continue  # already reported as a broken link
        count = mermaid_counts.get(md, 0)
        html = build_dir / md.relative_to(src).with_suffix(".html")
        if not html.is_file():
            errors.append(f"no built page for {md.relative_to(src)}")
            continue
        if count:
            text = html.read_text(encoding="utf-8", errors="replace")
            # Browser-side mdbook-mermaid or build-time fence-render SVG.
            rendered = text.count('class="mermaid"') + text.count("data:image/svg+xml")
            if rendered != count:
                errors.append(
                    f"{html.relative_to(build_dir)}: {count} mermaid fence(s) in source, "
                    f"{rendered} rendered block(s)"
                )

    livereload_pages = 0
    for html in sorted(build_dir.rglob("*.html")):
        text = html.read_text(encoding="utf-8", errors="replace")
        if "katex-error" in text:
            errors.append(f"{html.relative_to(build_dir)}: KaTeX rendering error")
        if "{{ page.title }}" in text:
            errors.append(f"{html.relative_to(build_dir)}: unresolved {{{{ page.title }}}}")
        if "__livereload" in text:
            livereload_pages += 1

    if livereload_pages:
        errors.append(
            f"build output contains the livereload script ({livereload_pages} page(s)): "
            "the local `mdbook serve` is running and overwrote the build. "
            "Stop it and rebuild before deploying."
        )


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate the mdBook project.")
    parser.add_argument("--no-build", action="store_true", help="skip mdbook build")
    args = parser.parse_args()

    if not args.no_build:
        result = subprocess.run(["mdbook", "build"], text=True)
        if result.returncode != 0:
            print("mdbook build failed", file=sys.stderr)
            return result.returncode

    src_name = get_booksrc()
    if not src_name:
        print("book.toml or src in book.toml missing.", file=sys.stderr)
        return 2
    src = Path(src_name).resolve()

    config = read_toml(Path("book.toml")) or {}
    build_dir = Path(config.get("build", {}).get("build-dir", "book"))

    errors: list[str] = []
    warnings: list[str] = []

    linked = summary_links(src)
    for md in sorted(src.rglob("*.md")):
        if md.name != "SUMMARY.md" and md.resolve() not in linked:
            errors.append(f"{md.relative_to(src)}: not listed in SUMMARY.md")

    mermaid_counts = check_sources(src, errors, warnings)
    check_html(build_dir, src, linked, mermaid_counts, errors)

    for warning in warnings:
        print(f"warning: {warning}")
    for error in errors:
        print(f"error: {error}")

    if errors:
        print(f"\nFAILED: {len(errors)} error(s)")
        return 1

    print(f"OK: {len(mermaid_counts)} file(s) with mermaid, all checks passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
