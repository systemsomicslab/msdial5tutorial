"""Tests the parameter reference against parameters/parameters.json (Python 3.8 or later, standard library only).

    python parameters/check_parameters.py                 the sources
    python parameters/check_parameters.py --site _site    the rendered site as well (run "quarto render" first)

Every setting of the list must have exactly one entry, on the page and under the address that the list gives, because
the program can link to these addresses.
"""
import argparse
import collections
import html.parser
import json
import pathlib
import re
import sys
import urllib.parse

HERE = pathlib.Path(__file__).resolve().parent
FIELDS = ("slug", "page", "file", "url", "title", "label", "projects", "default", "tier", "since", "works")
COLUMNS = ("LC-MS lipidomics", "LC-MS metabolomics")  # of the LC-MS table in index.qmd


def check_marks(settings, index):
    """The marks of the LC-MS table and the field needed_for have to say the same."""
    marks = {}
    for row in re.findall(r"^\|.*\|$", index.split("{#lc-ms}")[1].split("\n### ")[0], re.M):
        name, _, *columns = [cell.strip() for cell in row.strip("|").split("|")]
        for link in re.findall(r"\]\(([^)]+)\)", name):
            marks[link] = [c for c, mark in zip(COLUMNS, columns) if mark == "●"]
    return [f"index.qmd: the marks of {s['slug']} do not fit its needed_for in parameters.json" for s in settings
            if marks.get(f"{s['file']}.qmd#{s['slug']}", []) != s["needed_for"]]


def check_sources(settings):
    problems = []
    slugs = collections.Counter(s["slug"] for s in settings)
    problems += [f"parameters.json: {g} appears {n} times" for g, n in slugs.items() if n > 1]
    for s in settings:
        problems += [f"parameters.json: {s['slug']} has no {f}" for f in FIELDS if not s.get(f)]
        if s["url"] != f"parameters/{s['file']}.html#{s['slug']}":
            problems.append(f"parameters.json: the url of {s['slug']} does not fit its file")
        if s.get("unit") == "of 1000" and s.get("method_file_key") and "takes a fraction" not in (s.get("method_file_note") or ""):
            problems.append(f"parameters.json: {s['slug']} does not say that its key takes a fraction of 1, not of 1000")
    index = (HERE / "index.qmd").read_text(encoding="utf-8")
    pages = {s["file"]: s["page"] for s in settings}
    for file, page in pages.items():
        path = HERE / f"{file}.qmd"
        if not path.exists():
            problems.append(f"{path.name} is missing")
            continue
        text = path.read_text(encoding="utf-8")
        if f'title: "{page}"' not in text:
            problems.append(f"{path.name}: the title is not the name of the settings page, {page}")
        entries = re.findall(r"^### .*\{#([\w-]+)\}\n\n\{\{< setting ([\w-]+) >\}\}$", text, re.M)
        problems += [f"{path.name}: the entry {a} shows the facts of {b}" for a, b in entries if a != b]
        found = collections.Counter(re.findall(r"^### .*\{#([\w-]+)\}", text, re.M))
        wanted = {s["slug"] for s in settings if s["file"] == file}
        problems += [f"{path.name}: no entry for {g}" for g in sorted(wanted - set(found))]
        problems += [f"{path.name}: {g} is not in parameters.json for this page" for g in sorted(set(found) - wanted)]
        problems += [f"{path.name}: {g} has {n} entries" for g, n in found.items() if n > 1]
        problems += [f"{path.name}: {g} has no facts line" for g in sorted(wanted - {a for a, _ in entries})]
    for s in settings:
        if s["tier"] == "basic" and f"({s['file']}.qmd#{s['slug']})" not in index:
            problems.append(f"index.qmd: no link to {s['slug']}, which is usually needed")
    return problems + check_marks(settings, index)


class Page(html.parser.HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.ids, self.links, self.sources = collections.Counter(), [], []
        text = path.read_text(encoding="utf-8")
        self.raw = "{{<" in re.sub(r"<(pre|code)\b.*?</\1>", "", text, flags=re.S) or "?@" in text
        self.feed(text)

    def handle_starttag(self, tag, attributes):
        a = dict(attributes)
        if a.get("id"):
            self.ids[a["id"]] += 1
        if tag == "a" and a.get("href"):
            self.links.append(a["href"])
        if tag == "img" and a.get("src"):
            self.sources.append(a["src"])


def check_site(settings, site):
    problems, pages = [], {}

    def page(path):
        if path not in pages:
            pages[path] = Page(path)
        return pages[path]

    if not (site / "parameters" / "parameters.json").exists():
        problems.append("the site has no parameters/parameters.json")
    where = collections.defaultdict(list)
    for path in sorted((site / "parameters").glob("*.html")):
        for i, n in page(path).ids.items():
            where[i] += [path.stem] * n
        if page(path).raw:
            problems.append(f"{path.name}: a shortcode or a reference was not resolved")
    for s in settings:
        if where[s["slug"]] != [s["file"]]:
            problems.append(f"{s['slug']}: expected once in {s['file']}.html, found in {where[s['slug']] or 'no page'}")
    links = 0
    for path in sorted((site / "parameters").glob("*.html")) + sorted(site.glob("Explanation*.html")):
        for target in page(path).links + page(path).sources:
            url = urllib.parse.urlsplit(target)
            if url.scheme or url.netloc or target.startswith("data:"):
                continue
            links += 1
            file = (path.parent / urllib.parse.unquote(url.path)).resolve() if url.path else path
            if file.is_dir():
                file = file / "index.html"
            if not file.exists():
                problems.append(f"{path.name}: {target} does not exist")
            elif url.fragment and file.suffix == ".html" and urllib.parse.unquote(url.fragment) not in page(file).ids:
                problems.append(f"{path.name}: {target} has no such place")
    print(f"{links} links inside the site checked")
    return problems


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--site", type=pathlib.Path, help="folder of the rendered site")
    arguments = parser.parse_args()
    settings = json.loads((HERE / "parameters.json").read_text(encoding="utf-8"))["settings"]
    problems = check_sources(settings)
    if arguments.site:
        problems += check_site(settings, arguments.site.resolve())
    for problem in problems:
        print(problem)
    print(f"{len(settings)} settings, {len(problems)} problems")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
