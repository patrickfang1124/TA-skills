#!/usr/bin/env python3
"""Check a finished design-document page against the template's rules.

Usage: python3 check_page.py path/to/page.html
Prints one line per problem and exits 1 when any are found. It reads the file
only; it never changes it. Python 3.9 or newer, standard library only.
"""
import re
import sys
from html import unescape
from pathlib import Path

PALETTE = {
    "coconut": "#FFFFFF", "licorice": "#11110D", "matcha": "#D1F470", "fern": "#203524",
    "shamrock": "#2D4C33", "cactus": "#A1D78F", "pineapple": "#FEEB7E", "sesame": "#F5F5F2",
}


def text_of(fragment):
    return " ".join(unescape(re.sub(r"<[^>]+>", " ", fragment)).split())


def check(html):
    problems = []
    body = re.sub(r"<style.*?</style>", "", html, flags=re.S)

    if "{{" in html:
        problems.append("Unfilled {{PLACEHOLDER}} text remains.")
    if re.search(r"<!--[^>]*SLOT", html):
        problems.append("SLOT comments remain; delete them once the slot is filled.")
    for name, value in PALETTE.items():
        if not re.search(rf"--zd-{name}:\s*{value}\s*;", html, flags=re.I):
            problems.append(f"Zendesk color --zd-{name} is missing or changed; it must be {value}.")
    if not re.search(r"--customer-accent:\s*#[0-9A-Fa-f]{3,8}\s*;", html):
        problems.append("--customer-accent is missing or is not a hex color.")
    html = unescape(html) if "&#" in html or "&colon;" in html else html   # an encoded address is still an address
    if re.search(r"<script\b", html, flags=re.I):
        problems.append("The page contains a <script>; the template uses none.")
    if (re.search(r"""<[a-z][^>]*\s+on[a-z]+\s*=""", html, flags=re.I)
            or re.search(r"""(?:href|src|action|formaction)\s*=\s*["']?\s*javascript:""", html, flags=re.I)):
        problems.append("The page contains script in an attribute (an on... handler or a javascript: address); "
                        "remove it. Check a pasted logo or picture for it.")
    # A link the reader clicks (<a href>) is fine. Anything the page itself fetches or posts to is not.
    fetched = re.search(r"""<(?!a\b)[a-z][^>]*\s(?:src|srcset|href|action|poster|data)\s*=\s*["']?\s*(?:https?:)?//""", html, flags=re.I)
    styled = re.search(r"""url\(\s*["']?\s*(?:https?:)?//""", html, flags=re.I)
    # A link may not report its click elsewhere, and nothing may redirect the reader or post a form.
    quiet = re.search(r"""<[a-z][^>]*\s(?:ping|formaction)\s*=\s*["']?\s*(?:https?:)?//""", html, flags=re.I)
    redirect = re.search(r"""<meta\b[^>]*http-equiv\s*=\s*["']?refresh""", html, flags=re.I)
    if fetched or styled or quiet or redirect or "@import" in html:
        problems.append("The page loads a file from the network or sends a form to it; embed the file or remove it.")

    title = re.search(r"<h1[^>]*>(.*?)</h1>", body, flags=re.S)
    if title and len(text_of(title.group(1))) > 60:
        problems.append("The title is longer than 60 characters; shorten it and put the detail in the sentence under it.")

    if 'class="diagram"' in body:
        wide, tall = (len(re.findall(rf"<svg\b[^>]*class=\"[^\"]*\b{variant}\b", body))
                      for variant in ("diagram-wide", "diagram-tall"))
        if wide < 1 or wide != tall:
            problems.append("Each diagram needs one <svg class=\"diagram-wide\"> and one <svg class=\"diagram-tall\"> "
                            f"(found {wide} wide and {tall} tall). "
                            "Draw the same flow in both: wide for desktop and print, tall for phones.")
        # Drawings made by the visualize-architecture script size their own text and boxes.
        # Other pictures in the page, such as the customer's logo, are not diagrams and are left alone.
        drawn = re.sub(r"<svg\b[^>]*data-generated=.*?</svg>", "", body, flags=re.S)
        pictures = [match.group(0) for match in
                    re.finditer(r"<svg\b[^>]*class=\"[^\"]*\bdiagram-(?:wide|tall)\b.*?</svg>", drawn, flags=re.S)]
        for picture in pictures:
            if "diagram-wide" in picture.split(">", 1)[0]:
                for label in re.findall(r"<text\b[^>]*>(.*?)</text>", picture, flags=re.S):
                    if len(text_of(label)) > 16:
                        problems.append(f"Diagram text \"{text_of(label)}\" is longer than 16 characters and will crowd its box; shorten it.")
        if any("font-size" in picture for picture in pictures):
            problems.append("The diagram sets its own font size; remove it and shorten the text instead.")

    for row in re.findall(r"<tr\b(?![^>]*class=\"group\")[^>]*>(.*?)</tr>", body, flags=re.S):
        for cell in re.findall(r"<td\b([^>]*)>", row):
            if "col-status" not in cell and "data-label=" not in cell:
                problems.append("A table cell has no data-label; phones show that label above the cell. "
                                "Give every <td> the text of its column heading.")
                break
        else:
            continue
        break

    # On phones each cell shows its data-label above it, so the label must be the column's heading.
    for table in re.findall(r"<table\b.*?</table>", body, flags=re.S):
        head = re.search(r"<thead\b.*?</thead>", table, flags=re.S)
        headings = [text_of(cell) for cell in re.findall(r"<th\b[^>]*>(.*?)</th>", head.group(0) if head else "", flags=re.S)]
        rows = re.sub(r"<thead\b.*?</thead>", "", table, flags=re.S)
        wrong = None
        for row in re.findall(r"<tr\b(?![^>]*class=\"group\")[^>]*>(.*?)</tr>", rows, flags=re.S):
            # A row's first cell is often a <th scope="row">, so count both kinds, in column order.
            cells = re.findall(r"<(th|td)\b([^>]*)>", row)
            if len(cells) != len(headings):
                continue
            for heading, (tag, cell) in zip(headings, cells):
                if tag == "th" or "col-status" in cell:
                    continue
                label = re.search(r"data-label=\"([^\"]*)\"", cell)
                if label and heading and unescape(label.group(1)).strip() != heading:
                    wrong = (unescape(label.group(1)).strip(), heading)
        if wrong:
            problems.append(f"A table cell is labeled \"{wrong[0]}\" but sits under the heading \"{wrong[1]}\"; "
                            "make each data-label the text of its column heading.")

    nav = re.search(r"<nav\b[^>]*class=\"rail\".*?</nav>", body, flags=re.S)
    if nav:
        if re.search(r"<details\b[^>]*\bopen\b", nav.group(0)):
            problems.append("The contents <details> has the \"open\" attribute; remove it so phones show it closed.")
        links = re.findall(r"<a\b[^>]*href=\"#([^\"]+)\"[^>]*>(.*?)</a>", nav.group(0), flags=re.S)
        sections = re.findall(r"<section\b[^>]*id=\"([^\"]+)\"[^>]*>.*?<h2[^>]*>(.*?)</h2>", body, flags=re.S)
        headings = {ident: text_of(title) for ident, title in sections}
        if [ident for ident, _ in links] != [ident for ident, _ in sections]:
            problems.append("The contents links and the sections are not the same list in the same order.")
        for ident, label in links:
            if ident in headings and text_of(label) != headings[ident]:
                problems.append(f"Contents link \"{text_of(label)}\" does not match its heading \"{headings[ident]}\".")

    for group, rows in re.findall(r"<tr class=\"group\">(.*?)</tr>((?:(?!<tr class=\"group\">|</tbody>).)*)", body, flags=re.S):
        shown = re.search(r"class=\"count\">\s*(\d+)\s*<", group)
        actual = len(re.findall(r"<tr\b", rows))
        if shown and int(shown.group(1)) != actual:
            problems.append(f"Group \"{text_of(re.sub(r'<span class=.count.*', '', group, flags=re.S))}\" "
                            f"shows {shown.group(1)} but has {actual} rows.")
        shared = "class=\"pill" in group
        tagged = len(re.findall(r"class=\"col-status\">\s*<span", rows))
        if shared and tagged:
            problems.append("A group row carries a shared status tag, so its rows' status cells must be empty.")
        if not shared and tagged != actual and "col-status" in rows:
            problems.append("A group has no shared status tag, so every one of its rows needs its own tag.")
    return problems


def main():
    if len(sys.argv) != 2:
        sys.exit("usage: check_page.py path/to/page.html")
    problems = check(Path(sys.argv[1]).read_text(encoding="utf-8"))
    for problem in problems:
        print("- " + problem)
    if problems:
        sys.exit(1)
    print("Page checks passed.")


if __name__ == "__main__":
    main()
