# /// script
# requires-python = "==3.11.*"
# dependencies = [
#     "beautifulsoup4==4.15.0",
#     "lxml==6.1.3",
#     "markdownify==1.2.3",
# ]
# ///
"""Save one source for a kazi dig: the whole page, unchanged, as Markdown under a fixed header.

Usage (from any folder; uv keeps the environment in its own cache):
  uv run <kazi folder>/scripts/save_source.py --url <URL> --dir <topic folder> --name <kind>-<publisher>-<subject>
  uv run <kazi folder>/scripts/save_source.py --file <local file> --dir <topic folder> --name <...>
  uv run <kazi folder>/scripts/save_source.py --html <page saved by hand> --source <its URL> --dir <topic folder> --name <...>
  uv run <kazi folder>/scripts/save_source.py --sections <saved source>
  uv run <kazi folder>/scripts/save_source.py --cut <saved source> --keep <section numbers, such as 0,3-5,12>
  uv run <kazi folder>/scripts/save_source.py --cut <page in whole/> --keep <section numbers> --dir <another topic folder>

<kind> is official, repo, forum, paper, article or other. The file is <topic folder>/<name>.md.
An existing file is never overwritten: a source is not edited after it is saved.

Sections, --sections and --cut:
- A section runs from a heading of level 1 to 3, outside code blocks, to the next one. Section 0
  is the text before the first heading. After a save the script prints every section with its
  number and its size. --sections prints the same list for a source that is saved already, and
  changes nothing.
- --cut keeps the named sections of a saved source in a topic folder. The whole page moves to
  <sources folder of the dig>/whole/<NN>-<topic>/<name>.md, unchanged, and the topic folder gets
  the kept sections under the same name, in the page's order, with nothing added between them.
  The part's header gives part_of (the whole page's path from the dig's sources folder),
  whole_sha256 and kept (the section numbers). check_dig.py cuts the whole page again and
  compares. A part cannot be cut again; cut from the whole page.
- --cut with --dir takes a page that is in whole/ already and writes a part of it into another
  topic folder of the same dig. The page stays where it is.

What is saved:
- A response that is Markdown or plain text is saved as it came.
- A github.com "blob" link is saved from the raw file at its commit; `source` becomes the permalink.
- A code file is saved as it came, inside one fenced block.
- An HTML page is converted to Markdown. Its content is <main>, else <article>, else
  [role=main], else <body>. Only scripts, styles, navigation, forms, buttons, SVGs and
  iframes are dropped; when the content is <body>, its top-level header and footer too.

The header is YAML frontmatter with string values in double quotes:
  source    the URL, the permalink, or the local path
  final_url the URL after redirects, only when it differs from source
  fetched   the date the page was saved, YYYY-MM-DD
  method    as-is, github, code, html, file or html-file
  title     the page's title, when it has one
  lines     the number of lines of the text below the header
  sha256    the hash of the text below the header; check_dig.py compares it
  saved_by  this script and its version

Requests use an honest User-Agent ("kazi-fetch"). A page that is blocked, missing or almost
empty is not saved: the script prints the reason and exits with code 1.
Prints a JSON summary to stdout. Errors go to stderr as JSON.
"""

import argparse
import datetime
import hashlib
import json
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

from bs4 import BeautifulSoup
from markdownify import MarkdownConverter

VERSION = "0.14"
HEADERS = {"User-Agent": "kazi-fetch", "Accept": "text/markdown, text/html;q=0.9, */*;q=0.5"}
DROP = ["script", "style", "noscript", "nav", "form", "button", "svg", "iframe", "template"]
BODY_CHROME = ["header", "footer"]
NAME = re.compile(r"^(official|repo|forum|paper|article|other)-[a-z0-9]+(-[a-z0-9]+)*$")
GITHUB_BLOB = re.compile(r"^https://github\.com/([^/]+)/([^/]+)/blob/([^/]+)/(.+?)(?:[?#].*)?$")
TEXT_SUFFIXES = {"", ".md", ".markdown", ".mdx", ".txt", ".rst"}
MIN_CHARS = 200
TOPIC = re.compile(r"^\d{2}-[a-z0-9]+(-[a-z0-9]+)*$")
FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})")
HEADING = re.compile(r"^#{1,3} ")


def utf8_output():
    """Print in UTF-8 whatever the console's code page is, so a character it lacks cannot stop the script."""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="backslashreplace")


def fail(message, **extra):
    print(json.dumps({"ok": False, "error": message, **extra}, ensure_ascii=False), file=sys.stderr)
    sys.exit(1)


def fetch(url, accept=None):
    headers = dict(HEADERS)
    if accept:
        headers["Accept"] = accept
    request = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=60) as resp:
            raw = resp.read()
            ctype = resp.headers.get("Content-Type", "")
            charset = resp.headers.get_content_charset() or "utf-8"
            return raw.decode(charset, errors="replace"), ctype, resp.geturl(), resp.status
    except urllib.error.HTTPError as err:
        return None, f"HTTP {err.code}", url, err.code
    except urllib.error.URLError as err:
        return None, f"cannot reach page: {err.reason}", url, 0
    except TimeoutError:
        return None, "timed out", url, 0


def normalize(text):
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    return text if text.endswith("\n") else text + "\n"


def pick_root(soup):
    for finder, name in ((lambda: soup.find("main"), "main"),
                         (lambda: soup.find("article"), "article"),
                         (lambda: soup.find(attrs={"role": "main"}), "role=main"),
                         (lambda: soup.body, "body")):
        node = finder()
        if node is not None:
            return node, name
    return soup, "document"


def html_to_markdown(html):
    soup = BeautifulSoup(html, "lxml")
    title = soup.title.get_text(strip=True) if soup.title else ""
    root, root_name = pick_root(soup)
    for tag in root.find_all(DROP):
        tag.decompose()
    if root_name == "body":
        for tag in root.find_all(BODY_CHROME, recursive=False):
            tag.decompose()
    text = MarkdownConverter(heading_style="ATX", bullets="-").convert_soup(root)
    text = re.sub(r"[ \t]+\n", "\n", text)
    text = re.sub(r"^#{1,6}[ \t]*$", "", text, flags=re.M)
    text = re.sub(r"\n{3,}", "\n\n", text).strip() + "\n"
    return text, title, root_name


def fence(text, suffix):
    longest = max((len(run) for run in re.findall(r"`+", text)), default=0)
    ticks = "`" * max(3, longest + 1)
    return f"{ticks}{suffix.lstrip('.')}\n{normalize(text)}{ticks}\n"


def as_text(body, suffix):
    """Text or code that came as it is: Markdown stays, code goes inside one fence."""
    if suffix.lower() in TEXT_SUFFIXES:
        return normalize(body), "as-is"
    return fence(body, suffix.lower()), "code"


def from_github(match):
    owner, repo, ref, path = match.groups()
    sha, _, _, status = fetch(f"https://api.github.com/repos/{owner}/{repo}/commits/{ref}",
                              accept="application/vnd.github.sha")
    commit = sha.strip() if sha and status == 200 and re.fullmatch(r"[0-9a-f]{40}", sha.strip()) else ref
    raw_url = f"https://raw.githubusercontent.com/{owner}/{repo}/{commit}/{path}"
    body, info, _, status = fetch(raw_url)
    if body is None:
        fail(info, url=raw_url, status=status)
    text, method = as_text(body, Path(path).suffix)
    source = f"https://github.com/{owner}/{repo}/blob/{commit}/{path}"
    return text, ("github" if method == "as-is" else "code"), "", source, None


def from_url(url):
    match = GITHUB_BLOB.match(url)
    if match:
        return from_github(match)
    body, info, final_url, status = fetch(url)
    if body is None:
        fail(info, url=url, status=status)
    ctype = info.lower()
    final = final_url if final_url != url else None
    if "html" in ctype or (not ctype and body.lstrip().lower().startswith(("<!doctype", "<html"))):
        text, title, _ = html_to_markdown(body)
        return text, "html", title, url, final
    suffix = Path(url.split("?")[0].split("#")[0]).suffix
    if "markdown" in ctype or ctype.startswith("text/plain"):
        text, method = as_text(body, suffix if suffix.lower() not in {".html", ".htm"} else "")
        return text, method, "", url, final
    fail(f"not a text page: {info or 'no content type'}", url=url, status=status)


def from_file(path, as_html):
    if not path.is_file():
        fail("file not found", file=str(path))
    body = path.read_text(encoding="utf-8", errors="replace")
    if as_html or path.suffix.lower() in {".html", ".htm"}:
        text, title, _ = html_to_markdown(body)
        return text, "html-file", title
    text, method = as_text(body, path.suffix)
    return text, ("file" if method == "as-is" else "code"), ""


def quote(value):
    return json.dumps(value, ensure_ascii=False)


# The four functions below are the same in check_dig.py, which cuts a whole page again to check a part.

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


def section_list(lines, only=None):
    """One string for each section: its number, its size and its heading."""
    out = []
    for number, heading, chunk in section_chunks(lines):
        if number == 0 and not any(line.strip() for line in chunk):
            continue
        if only is not None and number not in only:
            continue
        size = sum(len(line.encode("utf-8")) + 1 for line in chunk)
        out.append(f"{number}  {size / 1024:.1f} KB  {heading or '(before the first heading)'}")
    return out


def keep_spec(numbers):
    """A sorted list of numbers as "0,3-5,12"."""
    runs = []
    for number in numbers:
        if runs and number == runs[-1][1] + 1:
            runs[-1][1] = number
        else:
            runs.append([number, number])
    return ",".join(str(low) if low == high else f"{low}-{high}" for low, high in runs)


def read_saved(path):
    """Return (header lines, header, body) of a saved source whose text matches its sha256."""
    if not path.is_file():
        fail("file not found", file=str(path))
    text = path.read_text(encoding="utf-8").replace("\r\n", "\n").replace("\r", "\n")
    end = text.find("\n---\n", 4)
    if not text.startswith("---\n") or end == -1:
        fail("no header: not saved by save_source.py", file=str(path))
    header_lines = text[4:end].split("\n")
    header = {}
    for line in header_lines:
        key, sep, value = line.partition(": ")
        try:
            header[key] = json.loads(value) if sep else None
        except json.JSONDecodeError:
            fail("bad header line", file=str(path), line=line[:60])
    body = text[end + 5:]
    body = body[1:] if body.startswith("\n") else body
    if "part_of" in header:
        fail("this source is a part; use its whole page", file=str(path), whole=header["part_of"])
    if hashlib.sha256(body.encode("utf-8")).hexdigest() != header.get("sha256"):
        fail("the text does not match its sha256: edited after saving", file=str(path))
    return header_lines, header, body


def show_sections(path):
    """Print the sections of a saved source and change nothing."""
    _, _, body = read_saved(path)
    print(json.dumps({"ok": True, "file": str(path), "kb": round(len(body.encode("utf-8")) / 1024, 1),
                      "sections": section_list(body.splitlines())}, ensure_ascii=False))


def cut(path, spec, dest):
    """Keep some sections of a saved source.

    dest is None: the source is in a topic folder; its whole page moves to whole/<topic>/ and the
    part takes its place. dest is a topic folder: the source is a page in whole/, which stays
    where it is, and the part is written into dest.
    """
    header_lines, header, body = read_saved(path)
    path = path.resolve()
    if dest is None:
        topic, dig = path.parent.name, path.parent.parent
        if not TOPIC.match(topic):
            fail("the source is not in a topic folder <NN>-<topic>", file=str(path))
        whole, out = dig / "whole" / topic / path.name, path
        if whole.exists():
            fail("a whole page with this name exists", file=str(whole))
    else:
        dig = path.parent.parent.parent
        if path.parent.parent.name != "whole" or not TOPIC.match(path.parent.name):
            fail("with --dir, --cut takes a page in whole/<NN>-<topic>/", file=str(path))
        dest = dest.resolve()
        if dest.parent != dig or not TOPIC.match(dest.name):
            fail("--dir must be a topic folder <NN>-<topic> of the same dig", dir=str(dest))
        whole, out = path, dest / path.name
        if out.exists():
            fail("a source with this name exists in that topic", file=str(out))

    lines = body.splitlines()
    count = len(section_starts(lines))
    keep = parse_keep(spec, count)
    if keep is None:
        fail("--keep must be section numbers such as 0,3-5,12; "
             f"this source has the sections 0 to {count - 1}", keep=spec)
    part = cut_text(lines, keep)
    if not part.strip():
        fail("the kept sections are empty", keep=spec)
    if part == cut_text(lines, list(range(count))):
        fail("nothing would be cut: --keep names every section that has text", keep=spec)

    if dest is None:
        whole.parent.mkdir(parents=True, exist_ok=True)
        path.replace(whole)
    else:
        out.parent.mkdir(parents=True, exist_ok=True)

    part_lines = part.splitlines()
    new_header = ["---"] + [line for line in header_lines
                            if line.partition(": ")[0] not in ("lines", "sha256", "saved_by")]
    new_header.append(f"lines: {len(part_lines)}")
    new_header.append(f"sha256: {quote(hashlib.sha256(part.encode('utf-8')).hexdigest())}")
    new_header.append(f"saved_by: {quote('kazi save_source.py ' + VERSION)}")
    new_header.append(f"part_of: {quote(whole.relative_to(dig).as_posix())}")
    new_header.append(f"whole_sha256: {quote(header['sha256'])}")
    new_header.append(f"kept: {quote(keep_spec(keep))}")
    new_header.append("---")
    out.write_text("\n".join(new_header) + "\n\n" + part, encoding="utf-8", newline="\n")

    gone = [number for number in range(count) if number not in keep]
    print(json.dumps({"ok": True, "file": str(out), "whole": str(whole),
                      "kb": round(len(part.encode("utf-8")) / 1024, 1),
                      "whole_kb": round(len(body.encode("utf-8")) / 1024, 1),
                      "kept": section_list(lines, keep), "cut": section_list(lines, gone)},
                     ensure_ascii=False))


def main():
    utf8_output()
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    origin = parser.add_mutually_exclusive_group(required=True)
    origin.add_argument("--url")
    origin.add_argument("--file", type=Path, help="a local text, Markdown or code file")
    origin.add_argument("--html", type=Path, help="a page saved by hand as HTML")
    origin.add_argument("--cut", type=Path, help="a saved source, to keep only some sections")
    origin.add_argument("--sections", type=Path, help="a saved source, to list its sections")
    parser.add_argument("--source", help="with --html: the page's URL")
    parser.add_argument("--dir", type=Path, help="the topic folder; with --cut: the topic folder for a part of a page in whole/")
    parser.add_argument("--name", help="<kind>-<publisher>-<subject>, without .md")
    parser.add_argument("--keep", help="with --cut: the section numbers to keep, such as 0,3-5,12")
    args = parser.parse_args()

    if args.sections:
        show_sections(args.sections)
        return
    if args.cut:
        if not args.keep:
            fail("--cut needs --keep <section numbers, such as 0,3-5,12>")
        cut(args.cut, args.keep, args.dir)
        return
    if args.dir is None or not args.name:
        fail("--dir and --name are needed")
    if not NAME.match(args.name):
        fail("name must be <kind>-<publisher>-<subject> in lowercase kebab-case; "
             "kind is official, repo, forum, paper, article or other", name=args.name)
    out = args.dir / f"{args.name}.md"
    if out.exists():
        fail("a source with this name exists; a saved source is not overwritten", file=str(out))

    final_url = None
    if args.url:
        text, method, title, source, final_url = from_url(args.url)
    elif args.file:
        text, method, title = from_file(args.file, as_html=False)
        source = args.file.as_posix()
    else:
        if not args.source:
            fail("--html needs --source <the page's URL>")
        text, method, title = from_file(args.html, as_html=True)
        source = args.source

    if not text.strip():
        fail("the source is empty", source=source)
    if method in ("html", "html-file") and len(text.strip()) < MIN_CHARS:
        fail(f"the page has under {MIN_CHARS} characters of text; it may need a browser to render. "
             "Save it by hand and use --html", source=source, chars=len(text.strip()))

    lines = text.splitlines()
    header = ["---", f"source: {quote(source)}"]
    if final_url:
        header.append(f"final_url: {quote(final_url)}")
    header.append(f"fetched: {quote(datetime.date.today().isoformat())}")
    header.append(f"method: {quote(method)}")
    if title:
        header.append(f"title: {quote(title)}")
    header.append(f"lines: {len(lines)}")
    header.append(f"sha256: {quote(hashlib.sha256(text.encode('utf-8')).hexdigest())}")
    header.append(f"saved_by: {quote('kazi save_source.py ' + VERSION)}")
    header.append("---")

    args.dir.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(header) + "\n\n" + text, encoding="utf-8", newline="\n")

    print(json.dumps({"ok": True, "file": str(out), "source": source, "method": method,
                      "title": title, "lines": len(lines), "chars": len(text),
                      "kb": round(len(text.encode("utf-8")) / 1024, 1),
                      "sections": section_list(lines)},
                     ensure_ascii=False))


if __name__ == "__main__":
    main()
