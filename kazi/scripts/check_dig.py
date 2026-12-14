# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Check one kazi dig. Exit code 0 when everything passes, 1 when anything fails.

Usage:
  uv run <kazi folder>/scripts/check_dig.py <folder of index.md>
  uv run <kazi folder>/scripts/check_dig.py <folder of index.md> --no-reference   (before the references are written)

The folder of index.md is <target>/references/<YYYY-MM-DD>-<subject>/. The sources are looked
for at <target>/sources/<YYYY-MM-DD>-<subject>/<NN>-<topic>/.

Checks:
- index.md exists and has the headings Work, Sources, Topics, Alternatives, Left out, Proposed,
  Not saved, Not found.
- The sources folder holds only topic folders named <NN>-<topic>, each with a source, and at
  most two other folders: unused/, for the sources taken out of the scope, and whole/, which
  holds in <NN>-<topic>/ folders the whole page of each source that was cut to some sections.
- Every .md file in a topic folder, in unused/ or in whole/ is a source saved by save_source.py:
  it has the header, its name follows <kind>-<publisher>-<subject>, its text has the number of
  lines and the sha256 the header gives (so it was not edited), it is not empty, and a converted
  HTML page is not almost empty.
- A source whose header has part_of is a part: its whole page is where part_of says, has the
  sha256 the part gives as whole_sha256, and gives exactly the part's text when the sections
  under kept are cut from it again. Every page in whole/ has such a part.
- Unless --no-reference: each topic folder has a reference <NN>-<topic>.md beside index.md, and
  each reference has a topic folder. A reference has a "Left out" heading. A source name written
  in backticks in a reference must be a source of its topic; naming sources is not required.

Information, never a failure:
- The number of sources and the size of each topic folder. A folder over --limit-kb (300) is
  marked LARGE: SKILL.md says to propose a split. The sources in unused/ and the pages in
  whole/ are listed apart and are not counted in any total.
- The size of each reference, its share of its sources' size, and its number of
  "Contradiction:" lines.

A dig of kazi 0.8 or older has another layout and is not checked by this script.
Prints one line per file and a JSON summary last.
"""

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

NAME = re.compile(r"^(official|repo|forum|paper|article|other)-[a-z0-9]+(-[a-z0-9]+)*$")
TOPIC = re.compile(r"^\d{2}-[a-z0-9]+(-[a-z0-9]+)*$")
INDEX_HEADINGS = ["Work", "Sources", "Topics", "Alternatives", "Left out", "Proposed", "Not saved", "Not found"]
REQUIRED = ["source", "fetched", "method", "lines", "sha256", "saved_by"]
MIN_CHARS = 200
CITED = re.compile(r"`([a-z0-9-]+)(?:\.md)?`")
FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})")
HEADING = re.compile(r"^#{1,3} ")


def utf8_output():
    """Print in UTF-8 whatever the console's code page is, so a character it lacks cannot stop the script."""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="backslashreplace")


def read(path):
    return path.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n").replace("\r", "\n")


def kb(size):
    return f"{size / 1024:.0f} KB"


def parse(text):
    """Return (header dict, body) or (None, reason)."""
    if not text.startswith("---\n"):
        return None, "no header"
    end = text.find("\n---\n", 4)
    if end == -1:
        return None, "header is not closed"
    header = {}
    for line in text[4:end].split("\n"):
        key, sep, value = line.partition(": ")
        if not sep:
            return None, f"bad header line: {line[:40]}"
        try:
            header[key] = json.loads(value)
        except json.JSONDecodeError:
            return None, f"bad header value for {key}"
    body = text[end + 5:]
    return header, body[1:] if body.startswith("\n") else body


def check_source(path):
    problems = []
    if not NAME.match(path.stem):
        problems.append("name is not <kind>-<publisher>-<subject>")
    header, body = parse(read(path))
    if header is None:
        return [body + " (not saved by save_source.py?)"]
    missing = [key for key in REQUIRED if key not in header]
    if missing:
        return problems + ["header lacks " + ", ".join(missing)]
    if not str(header["saved_by"]).startswith("kazi save_source.py"):
        problems.append("not saved by save_source.py")
    if len(body.splitlines()) != header["lines"]:
        problems.append(f"has {len(body.splitlines())} lines, header says {header['lines']}: edited after saving")
    elif hashlib.sha256(body.encode("utf-8")).hexdigest() != header["sha256"]:
        problems.append("text does not match its sha256: edited after saving")
    if not body.strip():
        problems.append("empty")
    elif header["method"] in ("html", "html-file") and len(body.strip()) < MIN_CHARS:
        problems.append(f"under {MIN_CHARS} characters: too short to be a page")
    return problems


# The four functions below are the same in save_source.py, which makes the parts.

def section_starts(lines):
    """Return [(index of the first line, heading)]. Section 0 starts at line 0 and has no heading."""
    starts = [(0, "")]
    fence = None
    for index, line in enumerate(lines):
        match = FENCE.match(line)
        if match:
            run = match.group(1)
            if fence is None:
                # By CommonMark the text after an opening run of backticks holds no backtick:
                # a line such as ```code``` is a code span and opens no block.
                if run[0] != "`" or "`" not in line[match.end():]:
                    fence = run
            elif run[0] == fence[0] and len(run) >= len(fence) and line.strip() == run:
                fence = None
        elif fence is None and HEADING.match(line):
            starts.append((index, line.strip()))
    return starts


def section_chunks(lines):
    """Return [(number, heading, the section's lines)] for every section, section 0 included."""
    starts = section_starts(lines)
    chunks = []
    for number, (first, heading) in enumerate(starts):
        last = starts[number + 1][0] if number + 1 < len(starts) else len(lines)
        chunks.append((number, heading, lines[first:last]))
    return chunks


def parse_keep(spec, count):
    """Turn "0,3-5,12" into a sorted list of section numbers, or return None when it is not valid."""
    numbers = set()
    for part in str(spec).split(","):
        match = re.fullmatch(r"\s*(\d+)(?:\s*-\s*(\d+))?\s*", part)
        if not match:
            return None
        low = int(match.group(1))
        high = int(match.group(2) or low)
        if low > high or high >= count:
            return None
        numbers.update(range(low, high + 1))
    return sorted(numbers)


def cut_text(lines, keep):
    """The kept sections in the page's order, with nothing added between them."""
    kept = [line for number, _, chunk in section_chunks(lines) if number in keep for line in chunk]
    return "\n".join(kept) + "\n" if kept else ""


def check_part(path, dig):
    """Problems of a source that is a part of a whole page, and the whole page's path. ([], None) if it is no part."""
    header, body = parse(read(path))
    if header is None or "part_of" not in header:
        return [], None
    whole = dig / str(header["part_of"])
    if not whole.is_file():
        return [f"its whole page {header['part_of']} is missing"], None
    whole_header, whole_body = parse(read(whole))
    if whole_header is None:
        return [f"its whole page {header['part_of']} has no header"], whole
    if whole_header.get("sha256") != header.get("whole_sha256"):
        return ["its whole page is not the page it was cut from"], whole
    lines = whole_body.splitlines()
    keep = parse_keep(header.get("kept", ""), len(section_starts(lines)))
    if keep is None:
        return ["its kept sections are not valid for its whole page"], whole
    if cut_text(lines, keep) != body:
        return ["its text is not the kept sections of its whole page"], whole
    return [], whole


def check_index(refs):
    index = refs / "index.md"
    if not index.is_file():
        return ["index.md is missing"]
    found = set(re.findall(r"^## (.+?)\s*$", read(index), flags=re.M))
    missing = [h for h in INDEX_HEADINGS if h not in found]
    return ["index.md lacks the heading " + ", ".join(missing)] if missing else []


def check_reference(path, sources):
    text = read(path)
    problems = []
    if not text.strip():
        return ["empty"], text
    if not re.search(r"^#{1,3} Left out\s*$", text, flags=re.M):
        problems.append('no "Left out" heading')
    known = {p.stem for p in sources}
    unknown = sorted({m for m in CITED.findall(text) if NAME.match(m)} - known)
    if unknown:
        problems.append("names a source that is not in its topic folder: " + ", ".join(unknown))
    return problems, text


def main():
    utf8_output()
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("refs", type=Path, help="the folder of index.md")
    parser.add_argument("--no-reference", action="store_true")
    parser.add_argument("--limit-kb", type=int, default=300)
    args = parser.parse_args()
    refs = args.refs.resolve()
    if not refs.is_dir():
        print(json.dumps({"ok": False, "error": "folder of index.md not found", "folder": str(refs)}))
        sys.exit(1)
    dig = refs.parent.parent / "sources" / refs.name

    failures = 0

    def report(label, problems):
        nonlocal failures
        if problems:
            failures += 1
            print(f"FAIL  {label}: " + "; ".join(problems))
        else:
            print(f"ok    {label}")

    report("index.md", check_index(refs))

    topics = {}
    unused = []
    wholes = []
    if not dig.is_dir():
        report(f"sources/{refs.name}/", ["folder is missing"])
    else:
        for entry in sorted(dig.iterdir()):
            if entry.is_dir() and TOPIC.match(entry.name):
                topics[entry.name] = sorted(entry.glob("*.md"))
            elif entry.is_dir() and entry.name == "unused":
                unused = sorted(entry.glob("*.md"))
            elif entry.is_dir() and entry.name == "whole":
                for sub in sorted(entry.iterdir()):
                    if sub.is_dir() and TOPIC.match(sub.name):
                        wholes.extend(sorted(sub.glob("*.md")))
                    else:
                        report(f"whole/{sub.name}", ["not a folder named <NN>-<topic>"])
            elif entry.is_dir():
                report(f"{entry.name}/", ["folder name is not <NN>-<topic>"])
            else:
                report(entry.name, ["file outside a topic folder"])
        if not topics:
            report(f"sources/{refs.name}/", ["no topic folder"])

    count = 0
    large = []
    sizes = {}
    parts = 0
    cut_from = set()

    def check(path):
        nonlocal parts
        problems = check_source(path)
        part_problems, whole = check_part(path, dig)
        if whole is not None:
            cut_from.add(whole.resolve())
            parts += 1
        return problems + part_problems

    for topic, sources in topics.items():
        if not sources:
            report(f"{topic}/", ["no source"])
        for path in sources:
            report(f"{topic}/{path.name}", check(path))
        size = sum(path.stat().st_size for path in sources)
        sizes[topic] = size
        count += len(sources)
        mark = ""
        if size > args.limit_kb * 1024:
            large.append(topic)
            mark = f"  LARGE: over {args.limit_kb} KB"
        print(f"size  {topic}/: {len(sources)} sources, {kb(size)}{mark}")

    for path in unused:
        report(f"unused/{path.name}", check(path))
    if unused:
        size = sum(path.stat().st_size for path in unused)
        print(f"size  unused/: {len(unused)} sources, {kb(size)}, not counted")

    for path in wholes:
        problems = check_source(path)
        if path.resolve() not in cut_from:
            problems.append("no source is a part of this page")
        report(f"whole/{path.parent.name}/{path.name}", problems)
    if wholes:
        size = sum(path.stat().st_size for path in wholes)
        print(f"size  whole/: {len(wholes)} pages, {kb(size)}, not counted; {parts} sources are parts")

    references = 0
    if not args.no_reference:
        found = {p.stem: p for p in sorted(refs.glob("*.md")) if p.name != "index.md"}
        for topic in topics:
            if topic not in found:
                report(f"reference {topic}.md", ["missing"])
        for stem, path in found.items():
            if stem not in topics:
                report(f"reference {path.name}", ["has no topic folder"])
                continue
            problems, text = check_reference(path, topics[stem])
            report(f"reference {path.name}", problems)
            references += 1
            size = path.stat().st_size
            share = f", {100 * size / sizes[stem]:.0f}% of its sources" if sizes[stem] else ""
            marks = len(re.findall(r"^\W*Contradiction:", text, flags=re.M))
            print(f"size  {path.name}: {kb(size)}{share}, {marks} contradiction lines")

    print(json.dumps({"ok": failures == 0, "topics": len(topics), "sources": count,
                      "source_kb": round(sum(sizes.values()) / 1024), "large": large,
                      "unused": len(unused), "whole": len(wholes), "parts": parts,
                      "references": references, "failures": failures}))
    sys.exit(0 if failures == 0 else 1)


if __name__ == "__main__":
    main()
