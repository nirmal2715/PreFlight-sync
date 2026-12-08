#!/usr/bin/env python3
"""Build the GitBook copy of the docs from the Fumadocs source.

GitBook Git Sync reads plain Markdown, while the docs site is written in MDX
(``docs/content/docs/*.mdx``) with Fumadocs components. This script writes a
GitBook-ready copy to ``gitbook/``:

- ``README.md`` (from ``index.mdx``) and one ``<page>.md`` per page
- ``SUMMARY.md`` in the sidebar order and groups of ``meta.json``
- ``<Callout>`` -> ``{% hint %}``, ``<Tabs>/<Tab>`` -> ``{% tabs %}/{% tab %}``,
  ``<Cards>/<Card>`` -> link lists, ``<TypeTable>`` -> Markdown tables,
  ``<KeyFeatures />`` and ``<FrameworkIntegrations />`` -> link lists
- ``/docs/<page>`` links -> ``<page>.md``, ``/assets/...`` -> ``.gitbook/assets/...``

The MDX files stay the source of truth: edit them, then run

    python scripts/build_gitbook.py

and commit ``gitbook/``. ``--check`` exits non-zero when ``gitbook/`` is stale.
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "docs" / "content" / "docs"
ASSETS = ROOT / "docs" / "public" / "assets"
MARKETING = ROOT / "docs" / "components" / "marketing.tsx"
OUT = ROOT / "gitbook"

HINT_STYLES = {
    "info": "info",
    "note": "info",
    "warn": "warning",
    "warning": "warning",
    "error": "danger",
    "danger": "danger",
    "success": "success",
    "tip": "success",
}

FENCE_RE = re.compile(r"^(\s*)(`{3,}|~{3,})(.*)$")
ATTR_RE = re.compile(r'(\w+)="([^"]*)"')


def page_file(slug: str) -> str:
    return "README.md" if slug in ("", "index") else f"{slug}.md"


def rewrite_links(text: str) -> str:
    """Point /docs/... links at sibling .md files and /assets/... at .gitbook/assets."""

    def doc_link(match: re.Match[str]) -> str:
        slug, anchor = match.group(1) or "", match.group(2) or ""
        return f"]({page_file(slug.strip('/'))}{anchor})"

    text = re.sub(r"\]\(/docs/?([\w./-]*?)(#[^)\s]*)?\)", doc_link, text)
    text = re.sub(r"\]\(/assets/", "](.gitbook/assets/", text)
    return text


def split_frontmatter(source: str) -> tuple[dict[str, str], str]:
    match = re.match(r"^---\n(.*?)\n---\n?", source, re.S)
    if not match:
        return {}, source
    meta: dict[str, str] = {}
    for line in match.group(1).splitlines():
        key, sep, value = line.partition(":")
        if sep and not line.startswith((" ", "\t")):
            meta[key.strip()] = value.strip().strip("'\"")
    return meta, source[match.end() :]


def type_table(block: str) -> list[str]:
    """Turn a <TypeTable type={{ name: { type: '...', ... } }} /> into a Markdown table."""
    rows = []
    for line in block.splitlines():
        entry = re.match(r"^\s*['\"]?([\w$.-]+)['\"]?\s*:\s*\{(.*)\}\s*,?\s*$", line)
        if not entry:
            continue
        fields = {
            key: value.replace("\\'", "'")
            for key, value in re.findall(r"(\w+)\s*:\s*'((?:[^'\\]|\\.)*)'", entry.group(2))
        }
        fields.update(re.findall(r'(\w+)\s*:\s*"((?:[^"\\]|\\.)*)"', entry.group(2)))
        rows.append((entry.group(1), fields))
    has_default = any("default" in f for _, f in rows)

    def cell(value: str) -> str:
        return value.replace("|", "\\|")

    header = ["Name", "Type"] + (["Default"] if has_default else []) + ["Description"]
    out = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    for name, f in rows:
        values = [f"`{name}`", f"`{cell(f.get('type', ''))}`"]
        if has_default:
            values.append(f"`{cell(f['default'])}`" if f.get("default") else "")
        values.append(cell(f.get("description", "")))
        out.append("| " + " | ".join(values) + " |")
    return out


def marketing_list(component: str) -> list[str]:
    """Render KeyFeatures / FrameworkIntegrations from their data in marketing.tsx."""
    source = MARKETING.read_text(encoding="utf-8")
    array = {"KeyFeatures": r"const features", "FrameworkIntegrations": r"const integrations"}[
        component
    ]
    start = re.search(array, source)
    if not start:
        return []
    body = source[start.end() : source.index("];", start.end())]
    items = []
    for obj in re.findall(r"\{(.*?)\n\s*\},?", body, re.S):
        fields = {}
        for key in ("title", "description", "href"):
            m = re.search(rf"{key}:\s*((?:'(?:[^'\\]|\\.)*'\s*\+?\s*)+)", obj)
            if m:
                fields[key] = "".join(re.findall(r"'((?:[^'\\]|\\.)*)'", m.group(1)))
        if "title" in fields and "href" in fields:
            link = page_file(fields["href"].removeprefix("/docs").strip("/"))
            desc = f" — {fields['description']}" if fields.get("description") else ""
            items.append(f"* [**{fields['title']}**]({link}){desc}")
    return items


def convert(body: str) -> str:
    out: list[str] = []
    lines = body.splitlines()
    fence: str | None = None
    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()
        fence_match = FENCE_RE.match(line)
        if fence_match:
            marker = fence_match.group(2)
            if fence is None:
                fence = marker[0] * 3
                info = fence_match.group(3).strip().split(" ")[0]
                out.append(f"{fence_match.group(1)}{marker}{info}")
            elif marker.startswith(fence):
                fence = None
                out.append(line)
            else:
                out.append(line)
            i += 1
            continue
        if fence is not None:
            out.append(line)
            i += 1
            continue

        if stripped.startswith("<TypeTable"):
            block = [line]
            while not lines[i].rstrip().endswith("/>"):
                i += 1
                block.append(lines[i])
            out.extend(type_table("\n".join(block)))
            i += 1
            continue
        component = re.fullmatch(r"<(KeyFeatures|FrameworkIntegrations)\s*/>", stripped)
        if component:
            out.extend(marketing_list(component.group(1)))
            i += 1
            continue
        callout = re.fullmatch(r"<Callout\b([^>]*)>(.*)", stripped)
        if callout:
            attrs = dict(ATTR_RE.findall(callout.group(1)))
            style = HINT_STYLES.get(attrs.get("type", "info"), "info")
            out.append(f'{{% hint style="{style}" %}}')
            if attrs.get("title"):
                out.append(f"**{attrs['title']}**")
                out.append("")
            rest = callout.group(2).strip()
            if rest.endswith("</Callout>"):
                rest = rest[: -len("</Callout>")].strip()
                if rest:
                    out.append(rest)
                out.append("{% endhint %}")
            elif rest:
                out.append(rest)
            i += 1
            continue
        if stripped == "</Callout>":
            out.append("{% endhint %}")
        elif re.fullmatch(r"<Tabs\b[^>]*>", stripped):
            out.append("{% tabs %}")
        elif stripped == "</Tabs>":
            out.append("{% endtabs %}")
        elif re.fullmatch(r"<Tab\b[^>]*>", stripped):
            title = dict(ATTR_RE.findall(stripped)).get("value", "")
            out.append(f'{{% tab title="{title}" %}}')
        elif stripped == "</Tab>":
            out.append("{% endtab %}")
        elif stripped in ("<Cards>", "</Cards>"):
            pass
        elif stripped.startswith("<Card "):
            attrs = dict(ATTR_RE.findall(stripped))
            href = attrs.get("href", "")
            if href.startswith("/docs"):
                href = page_file(href.removeprefix("/docs").strip("/"))
            out.append(f"* [{attrs.get('title', href)}]({href})")
        else:
            out.append(re.sub(r"\{/\*.*?\*/\}", "", line))
        i += 1
    text = rewrite_links("\n".join(out))
    return re.sub(r"\n{3,}", "\n\n", text).strip() + "\n"


def build(dest: Path) -> None:
    meta = json.loads((SRC / "meta.json").read_text(encoding="utf-8"))
    titles: dict[str, str] = {}
    for mdx in sorted(SRC.glob("*.mdx")):
        front, body = split_frontmatter(mdx.read_text(encoding="utf-8"))
        title = front.get("title") or mdx.stem.replace("-", " ").title()
        titles[mdx.stem] = title
        header = []
        if front.get("description"):
            header += ["---", f"description: {json.dumps(front['description'])}", "---", ""]
        header += [f"# {title}", ""]
        (dest / page_file(mdx.stem)).write_text(
            "\n".join(header) + "\n" + convert(body), encoding="utf-8"
        )

    summary = ["# Table of contents", ""]
    listed = set()
    for entry in meta["pages"]:
        group = re.fullmatch(r"---(.+)---", entry)
        if group:
            summary += ["", f"## {group.group(1)}", ""]
            continue
        listed.add(entry)
        summary.append(f"* [{titles[entry]}]({page_file(entry)})")
    extra = sorted(set(titles) - listed)
    if extra:
        summary += ["", "## More", ""] + [f"* [{titles[s]}]({page_file(s)})" for s in extra]
    summary_text = re.sub(r"\n{3,}", "\n\n", "\n".join(summary)).strip() + "\n"
    (dest / "SUMMARY.md").write_text(summary_text, encoding="utf-8")

    if ASSETS.is_dir():
        shutil.copytree(ASSETS, dest / ".gitbook" / "assets")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="fail if gitbook/ is stale")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        fresh = Path(tmp) / "gitbook"
        fresh.mkdir()
        build(fresh)
        if args.check:
            old = {}
            if OUT.is_dir():
                old = {p.relative_to(OUT): p.read_bytes() for p in OUT.rglob("*") if p.is_file()}
            new = {p.relative_to(fresh): p.read_bytes() for p in fresh.rglob("*") if p.is_file()}
            if old != new:
                print("gitbook/ is stale: run python scripts/build_gitbook.py", file=sys.stderr)
                return 1
            print("gitbook/ is up to date")
            return 0
        if OUT.exists():
            shutil.rmtree(OUT)
        shutil.copytree(fresh, OUT)
    print(f"wrote {sum(1 for p in OUT.rglob('*.md'))} Markdown files to {OUT.relative_to(ROOT)}/")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
