#!/usr/bin/env python3
"""Independent reproducibility and text-preservation audit for Tolstoy Markdown."""
from __future__ import annotations

import argparse
import hashlib
import html
import importlib.util
import json
import re
import sys
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

TEI_NS = "http://www.tei-c.org/ns/1.0"
NS = {"tei": TEI_NS}
WORD_RE = re.compile(r"[^\W_]+(?:['’][^\W_]+)?|\d+", re.UNICODE)


def local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1] if "}" in tag else tag


def tokens(text: str) -> list[str]:
    return [x.casefold() for x in WORD_RE.findall(html.unescape(text))]


def selected_text(element: ET.Element, *, include_notes: bool = False) -> str:
    """Read normalized/corrected TEI branches without using converter code."""
    pieces: list[str] = []

    def walk(node: ET.Element) -> None:
        tag = local(node.tag)
        if tag in {"pb", "graphic", "img"}:
            return
        if tag in {"note", "noteGrp"} and not include_notes:
            return
        if tag in {"ref", "a"}:
            target = node.get("target") or node.get("href") or ""
            typ = node.get("type", "")
            if target.startswith("#note") or target.startswith("#backn") or (
                typ == "note" and target.startswith("#n")
            ):
                return
        if tag == "choice":
            children = {local(child.tag): child for child in node}
            chosen = None
            if "corr" in children or "sic" in children:
                chosen = children.get("corr")
                if chosen is None:
                    chosen = children.get("sic")
            else:
                chosen = children.get("reg")
                if chosen is None:
                    chosen = children.get("orig")
            if chosen is not None:
                walk(chosen)
            return
        if node.text:
            pieces.append(node.text)
        for child in node:
            walk(child)
            if child.tail:
                pieces.append(child.tail)

    walk(element)
    return " ".join(pieces)


def is_subsequence(needles: list[str], haystack: list[str]) -> tuple[bool, int]:
    at = 0
    for word in needles:
        try:
            at = haystack.index(word, at) + 1
        except ValueError:
            return False, at
    return True, at


def output_path(category: str, xml_path: Path) -> Path:
    name = xml_path.with_suffix(".md").name
    if category == "comments":
        return Path("editorial/comments") / name
    return Path("corpus") / category / name


def load_converter(repo: Path):
    path = repo / "tools/tei_to_md.py"
    spec = importlib.util.spec_from_file_location("audited_tei_to_md", path)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("tei_root", type=Path)
    parser.add_argument("repo", type=Path)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()

    tei_root = args.tei_root.resolve()
    repo = args.repo.resolve()
    converter = load_converter(repo)
    categories = ["azbuka", "comments", "diaries", "krug_chtenija", "letters", "notes", "works"]
    xml_files = sorted(p for category in categories for p in (tei_root / category).glob("*.xml"))

    category_counts: Counter[str] = Counter()
    exact_failures: list[dict] = []
    text_failures: list[dict] = []
    page_source = 0
    page_markdown = 0
    source_words = 0
    note_source_words = 0
    source_notes = 0
    manifest_expected: list[dict] = []

    for index, xml_path in enumerate(xml_files, 1):
        category = xml_path.parent.name
        category_counts[category] += 1
        rel = output_path(category, xml_path)
        md_path = repo / rel
        source_rel = f"texts/{category}/{xml_path.name}"
        source_bytes = xml_path.read_bytes()
        root = ET.fromstring(source_bytes)
        body = root.find(".//tei:text/tei:body", NS)
        if body is None:
            text_failures.append({"source": source_rel, "reason": "missing TEI body"})
            continue

        generated = converter.convert_bytes(source_bytes, xml_path.name, source_rel, category, "reg")
        existing = md_path.read_text(encoding="utf-8-sig") if md_path.exists() else ""
        if generated != existing:
            exact_failures.append({
                "source": source_rel,
                "output": rel.as_posix(),
                "generated_chars": len(generated),
                "existing_chars": len(existing),
            })

        source_tokens = tokens(selected_text(body, include_notes=False))
        markdown_tokens = tokens(existing)
        ok, matched_at = is_subsequence(source_tokens, markdown_tokens)
        source_words += len(source_tokens)
        if not ok:
            text_failures.append({
                "source": source_rel,
                "output": rel.as_posix(),
                "source_words": len(source_tokens),
                "matched_through_markdown_token": matched_at,
            })

        notes = root.findall(".//tei:text/tei:body//tei:note", NS)
        source_notes += len(notes)
        note_source_words += sum(len(tokens(selected_text(note, include_notes=True))) for note in notes)
        page_source += len(root.findall(".//tei:text/tei:body//tei:pb", NS))
        page_markdown += len(re.findall(r"<!--\s*(?:vol\.\s*\d+,\s*)?p\.\s*[^>]+-->", existing))

        front = converter.metadata(root, xml_path.name, source_rel, category)
        manifest_expected.append({
            "output_path": rel.as_posix(),
            "source_path": source_rel,
            "category": category,
            "title": front.get("title", ""),
            "subtitle": front.get("subtitle", ""),
            "language": front.get("language", ""),
            "volume": front.get("volume", ""),
            "source_pages": front.get("source_pages", ""),
            "creation": front.get("creation", ""),
            "sender": front.get("sender", ""),
            "correspondence_date": front.get("correspondence_date", ""),
            "recipient": front.get("recipient", ""),
        })
        if index % 1000 == 0:
            print(f"audited {index}/{len(xml_files)}", flush=True)

    manifest_actual = [json.loads(line) for line in (repo / "manifest.jsonl").read_text(encoding="utf-8-sig").splitlines() if line]
    manifest_actual_sorted = sorted(manifest_actual, key=lambda row: row["source_path"])
    manifest_expected_sorted = sorted(manifest_expected, key=lambda row: row["source_path"])
    manifest_matches = manifest_actual_sorted == manifest_expected_sorted
    manifest_first_difference = None
    if not manifest_matches:
        for index, (actual, expected) in enumerate(zip(manifest_actual_sorted, manifest_expected_sorted)):
            if actual != expected:
                manifest_first_difference = {"index": index, "actual": actual, "expected": expected}
                break
        if manifest_first_difference is None and len(manifest_actual_sorted) != len(manifest_expected_sorted):
            manifest_first_difference = {"actual_count": len(manifest_actual), "expected_count": len(manifest_expected)}

    checksum_failures = []
    for line in (repo / "SHA256SUMS.txt").read_text(encoding="utf-8-sig").splitlines():
        if not line.strip():
            continue
        expected, rel = line.split("  ", 1)
        path = repo / rel
        actual = sha256(path) if path.exists() else None
        if actual != expected:
            checksum_failures.append({"path": rel, "expected": expected, "actual": actual})

    report = {
        "tei_root": str(tei_root),
        "repo": str(repo),
        "documents_source": len(xml_files),
        "documents_markdown": len(list((repo / "corpus").rglob("*.md"))) + len(list((repo / "editorial/comments").glob("*.md"))),
        "category_counts": dict(sorted(category_counts.items())),
        "exact_regeneration_failures": exact_failures,
        "independent_order_preservation_failures": text_failures,
        "independent_source_words_checked": source_words,
        "source_notes_seen": source_notes,
        "source_note_words_seen": note_source_words,
        "source_page_breaks": page_source,
        "markdown_page_markers": page_markdown,
        "manifest_matches_rebuilt": manifest_matches,
        "manifest_first_difference": manifest_first_difference,
        "checksum_failures": checksum_failures,
    }
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in report.items() if k not in {"exact_regeneration_failures", "independent_order_preservation_failures", "checksum_failures"}}, ensure_ascii=False, indent=2))
    print("exact_regeneration_failures", len(exact_failures))
    print("independent_order_preservation_failures", len(text_failures))
    print("checksum_failures", len(checksum_failures))
    return 1 if exact_failures or text_failures or not manifest_matches or checksum_failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
