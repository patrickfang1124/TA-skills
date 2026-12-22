#!/usr/bin/env python3
"""Check a customer-bound file, ZIP or .xlsx for content to remove.

    python3 check_customer_safe.py <file> [--accounts <account list>] [--customer <name>]...

It scans the page, every text file in a ZIP (HTML, Markdown, SVG, CSS, JSON),
the text and link targets of spreadsheets, and
text embedded as data: URIs. It flags internal links and
addresses, local file paths, template placeholders, token patterns, links to
internal notes, and the names of the TA's other customers. Pictures cannot be
read, so it lists them for the TA to look at.

Exit 0 means the automated checks passed. That is not the same as customer
safe: the TA still looks at every picture and reads the page once.
Exit 1 means it found something. Exit 2 means the input could not be read.
Python 3.9 or newer, standard library only.
"""
import argparse
import base64
import html
import re
import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from urllib.parse import unquote

TEXT_TYPES = {".html", ".htm", ".md", ".txt", ".svg", ".css", ".json", ".csv", ".xml", ".rels", ".excalidraw"}
PACKAGES = {".zip", ".xlsx"}
IMAGE_TYPES = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp", ".tif", ".tiff", ".heic", ".pdf"}

RULES = [
    ("Slack link", re.compile(r"(?i)\b[a-z0-9-]+\.slack\.com\b|\bslack://")),
    ("internal Zendesk address (zende.sk)", re.compile(r"(?i)\b(?:[a-z0-9-]+\.)*zende\.sk\b")),
    ("internal instance zdtechservices", re.compile(r"(?i)\bzdtechservices\b")),
    ("Zendesk email address", re.compile(r"(?i)\b[a-z0-9._%+-]+@zendesk\.com\b")),
    ("local file path", re.compile(
        r"(?i:\bfile://)|(?<![\w.])/(?:Users|home)/[A-Za-z0-9._-]+/|(?i:\b[a-z]:\\users\\)")),
    ("template placeholder", re.compile(r"\{\{[^{}]*\}\}")),
    ("link to internal notes", re.compile(r"(?i)internal[-_ ]notes")),
    ("token or secret", re.compile(
        r"\b(?:sk-[A-Za-z0-9_-]{12,}|ghp_[A-Za-z0-9]{10,}|github_pat_[A-Za-z0-9_]{10,}|xox[baprs]-[A-Za-z0-9-]{8,})"
        r"|\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}"
        r"|(?i:\bbearer\s+[A-Za-z0-9._~+/=-]{12,})"
        r"|(?i:\b(?:api[_ -]?key|access[_ -]?token|client[_ -]?secret|password)[\"']?\s*[:=]\s*[\"']?[^\s<\"',;]{4,})"
        r"|-----BEGIN [A-Z ]*PRIVATE KEY-----"
        r"|\b(?:AKIA|ASIA)[0-9A-Z]{16}\b"
        r"|(?i:\bauthorization\s*:\s*basic\s+[A-Za-z0-9+/=]{8,})"
        r"|(?i:\b(?:set-)?cookie\s*:\s*[^\s<]{6,})")),
]
# Angle-bracket prompts such as "<recipient's role>" left in Markdown or text.
PROMPT = re.compile(r"<[A-Za-z][^<>\n]*[\s'][^<>\n]*>")
DATA_URI = re.compile(r"data:([a-z0-9.+/-]*)((?:;[a-z0-9=.-]+)*?)(?:(;base64),([A-Za-z0-9+/=\s]+)|,([A-Za-z0-9+/=%._~!$&'()*:@-]+))", re.I)


def spreadsheet_text(xml):
    """Reassemble rich text within each shared string, inline cell or comment."""
    root = ET.fromstring(xml)
    return "\n".join(
        "".join(node.text or "" for node in item.findall(".//{*}t"))
        for item in root.iter() if item.tag.rsplit("}", 1)[-1] in ("si", "is", "comment")
    )


def account_rows(path):
    """The account rows of a Markdown table: a list of cell lists, without the heading rows."""
    rows = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 2 or not line.lstrip().startswith("|") or set(cells[0]) <= set("-: "):
            continue
        if cells[0].lower() in ("account", ""):
            continue
        rows.append(cells)
    return rows


def account_names(path, customer):
    """Names and aliases from the first two columns of an account list table."""
    own = {c.strip().lower() for c in customer if c.strip()}
    names = set()
    for cells in account_rows(path):
        blank = cells[1].strip().lower()
        aliases = "" if blank in ("na", "-", "--") or blank.startswith(("none", "n/a")) else cells[1]
        row = [cells[0]] + [a.strip() for a in re.split(r"[,;/]", aliases) if a.strip()]
        if own & {n.lower() for n in row}:
            continue  # this customer's own row
        names.update(n for n in row if len(n) >= 2 and n.lower() not in ("-", "--", "none", "n/a", "na"))
    return sorted(names)


def decoded_data(text):
    """Yield the text inside data: URIs; count the pictures for review."""
    pictures = 0
    found = []
    for match in DATA_URI.finditer(text):
        mime = match.group(1).lower()
        if not (mime.startswith("text/") or mime in ("image/svg+xml", "application/json", "application/xml", "")):
            pictures += 1
            continue
        payload = "".join(match.group(4).split()) if match.group(3) else match.group(5)
        try:
            raw = base64.b64decode(payload + "=" * (-len(payload) % 4)) if match.group(3) else unquote(payload).encode()
            found.append(raw.decode("utf-8", errors="replace"))
        except (ValueError, base64.binascii.Error):
            found.append(unquote(payload))
    return found, pictures


def scan_text(name, text, others, problems, depth=0):
    variants = [text]
    plain = unquote(html.unescape(text))
    if plain != text:
        variants.append(plain)
    rules = list(RULES)
    longer = [n for n in others if len(n) > 2]
    short = [n for n in others if len(n) <= 2]
    if longer:
        rules.append(("another customer's name", re.compile(
            r"(?i)(?<!\w)(?:" + "|".join(re.escape(n) for n in longer) + r")(?!\w)")))
    if short:   # a short alias such as "ET" is matched in its own capitals only, to avoid ordinary words
        rules.append(("another customer's short name (check whether it is the customer)", re.compile(
            r"(?<!\w)(?:" + "|".join(re.escape(n) for n in short) + r")(?!\w)")))
    if Path(name).suffix.lower() in (".md", ".txt"):
        rules.append(("unfilled prompt in angle brackets", PROMPT))
    seen = set()
    for variant in variants:
        for label, pattern in rules:
            for match in pattern.finditer(variant):
                line = variant.count("\n", 0, match.start()) + 1
                short = (label, match.group(0).lower())
                if short in seen:
                    continue
                seen.add(short)
                where = name if depth == 0 else name + " (embedded data)"
                shown = "(value not shown)" if label == "token or secret" else match.group(0)[:80]
                problems.append("{}:{}: {}: {}".format(where, line, label, shown))
    pictures = 0
    if depth == 0:
        inner, pictures = decoded_data(text)
        for piece in inner:
            pictures += scan_text(name, piece, others, problems, depth + 1)
    return pictures


def check(path, others):
    """Return problems and pictures to review. Invalid XML raises ET.ParseError."""
    path = Path(path)
    problems, review = [], []
    if path.suffix.lower() in PACKAGES:
        with zipfile.ZipFile(path) as archive:
            for member in archive.infolist():
                if member.is_dir():
                    continue
                # Path("_rels/.rels").suffix is empty, so match the ending instead.
                suffix = ".rels" if member.filename.lower().endswith(".rels") else Path(member.filename).suffix.lower()
                scan_text("(file name) " + member.filename, member.filename, others, problems, depth=1)
                if suffix in TEXT_TYPES:
                    text = archive.read(member).decode("utf-8", errors="replace")
                    count = scan_text(member.filename, text, others, problems)
                    if count:
                        review.append("{}: {} embedded picture(s)".format(member.filename, count))
                    if suffix == ".xml" and member.filename.startswith("xl/"):
                        visible = spreadsheet_text(text)
                        found = []
                        scan_text(member.filename + " (document text)", visible, others, found)
                        reported = {problem.split(": ", 1)[1] for problem in problems if ": " in problem}
                        problems.extend(p for p in found if p.split(": ", 1)[1] not in reported)
                elif suffix in IMAGE_TYPES:
                    review.append(member.filename)
                else:
                    problems.append("{}: file type not checked; leave it out or check it by hand".format(member.filename))
    else:
        if path.suffix.lower() in IMAGE_TYPES:
            return [], [path.name]
        text = path.read_text(encoding="utf-8", errors="replace")
        count = scan_text(path.name, text, others, problems)
        if count:
            review.append("{}: {} embedded picture(s)".format(path.name, count))
    return problems, review


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("path", help="the document, workbook, questionnaire or ZIP to check")
    parser.add_argument("--accounts", help="the TA's active-accounts list (Markdown table)")
    parser.add_argument("--customer", action="append", default=[],
                        help="this document's customer name or alias; repeat for each")
    args = parser.parse_args(argv)
    try:
        others = account_names(args.accounts, args.customer) if args.accounts else []
        if args.accounts and not args.customer:
            print("Give --customer with this document's customer name, so its own row is not flagged.")
            return 2
        if args.accounts and not account_rows(args.accounts):
            print("No accounts could be read from the account list, so other customers' names could not be "
                  "checked. It must be a Markdown table with the columns Account and Aliases. Fix the list, "
                  "or leave --accounts out.")
            return 2
        problems, review = check(args.path, others)
    except (OSError, zipfile.BadZipFile, UnicodeDecodeError, ET.ParseError) as error:
        print("Could not read the input: {}".format(error))
        return 2
    for problem in problems:
        print(problem)
    if not args.accounts:
        print("Note: other customers' names were not checked, because no account list was given.")
    elif not others:
        print("Note: the account list names no customer other than this one, so there were no other names to check.")
    if review:
        print("Pictures to look at by eye before sending:")
        for item in review:
            print("  " + item)
    if problems:
        print("{} problem(s) found. Fix them and run the check again.".format(len(problems)))
        return 1
    print("Automated checks passed. This is not proof the file is customer safe: "
          "look at every picture and read the page once before sending.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
