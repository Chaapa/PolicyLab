"""Offline search of the 2026 Colorado Revised Statutes and Constitution.

The source ZIP stays intact. The derived FTS database is a reading aid, not
an official edition. Markup, page furniture and images are never executed.
"""
from datetime import datetime, timezone
from pathlib import Path
import hashlib
import html
import json
import re
import sqlite3
import zipfile

from .regions import ACTIVE, ROOT

DATA = ACTIVE.laws
LANDING = "https://content.leg.colorado.gov/agencies/office-legislative-legal-services/2026-crs-titles-download"
ORIGIN = "https://olls.info/crs/"
ARCHIVE = "crs2026-htm.zip"
EDITION_SHA = "3445412303f7d3c07d20de0bee5c36ae8424dab948a046fd392ec1db6330915e"
INDEX = DATA / "library.sqlite"
TITLE_SET = {"00", "25.5", "26.5", *[f"{i:02}" for i in range(1, 45)]}
BLOCK = re.compile(r"<(?:p|h[1-6])\b[^>]*>.*?</(?:p|h[1-6])>", re.I | re.S)
TAG = re.compile(r"<[^>]+>")
SECTION = re.compile(r"^(\d+(?:\.\d+)?-[\w.]+-[\w.-]+)\.(?:\s|$)")
ARTICLE = re.compile(r"ARTICLE ([IVXLCDM]+)(?:\s|$)")
CONSTITUTION = re.compile(r"^Section ([\d.]+[a-zA-Z]?)\.(?:\s|$)")


def digest(path):
    with Path(path).open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def write_json(path, obj):
    Path(path).write_text(json.dumps(obj, indent=2, ensure_ascii=False, sort_keys=True) + "\n",
                          encoding="utf-8")


def clean(markup):
    return " ".join(html.unescape(TAG.sub("", markup)).replace("\u200b", "").split())


def sections(source, number):
    """Distinguish bold statutory headings from the unbolded table of contents.

    Keep commentary and unclassified paragraphs in the search corpus too.
    """
    article, ref, title = "", "", "Contents and introductory material"
    lines = []
    first = 0
    for i, block in enumerate(BLOCK.finditer(source), 1):
        p = block.group()
        txt = clean(p)
        if not txt:
            continue
        new = None
        bold = "<b>" in p[:210] or "font-weight:bold" in p[:210]
        if number == "00":
            if match := ARTICLE.match(txt):
                article = match[1]
                new = f"Art. {article}"
            elif bold and article and (match := CONSTITUTION.match(txt)):
                new = f"Art. {article} §{match[1]}"
        elif bold and (match := SECTION.match(txt)):
            if match[1].split("-")[0] == number.lstrip("0"):
                new = match[1]
        if new or len(lines) >= 450:
            if lines:
                yield ref, title, first, "\n".join(lines)
            lines = []
            if new:
                ref = new
                title = txt[:280]
        if not lines:
            first = i
        lines.append(txt)
    if lines:
        yield ref, title, first, "\n".join(lines)


def build_index(folder=DATA):
    folder = Path(folder)
    source_path = folder / ARCHIVE
    if digest(source_path) != EDITION_SHA:
        raise ValueError("The OLLS archive changed. Review the edition and mappings before indexing.")
    dest = folder / "library.sqlite"
    tmp = dest.with_suffix(".building")
    docs = []
    with zipfile.ZipFile(source_path) as z:
        if z.testzip() is not None:
            raise ValueError("Invalid archive checksum")
        files = {m[1]: n for n in z.namelist()
                 if (m := re.fullmatch(r"crs2026-title-([\d.]+)\.htm", n))}
        if set(files) != TITLE_SET or "crs2026-index.htm" not in z.namelist():
            raise ValueError("Incomplete Colorado statute archive")
        db = sqlite3.connect(tmp)
        try:
            db.executescript("""
            PRAGMA journal_mode=OFF;
            PRAGMA synchronous=OFF;
            DROP TABLE IF EXISTS pages;
            DROP TABLE IF EXISTS books;
            CREATE VIRTUAL TABLE pages USING fts5(book UNINDEXED, citation, caption,
                paragraph UNINDEXED, body, tokenize='unicode61');
            CREATE TABLE books (book TEXT PRIMARY KEY, title TEXT, url TEXT, blocks INTEGER,
                                headings INTEGER, sha256 TEXT);
            """)
            for number in sorted(files, key=float):
                name = files[number]
                original = z.read(name)
                text = original.decode("cp1252", errors="replace")
                title = clean(re.search(r"<title>.*?</title>", text, flags=re.S | re.I)[0])
                title = title.split(" - Colorado Revised Statutes")[0]
                parts = list(sections(text, number))
                count = len(set(p[0] for p in parts if p[0]))
                if not count:
                    raise ValueError(f"No recognized headings for {name}")
                db.executemany("INSERT INTO pages VALUES(?,?,?,?,?)",
                               ((number, *item) for item in parts))
                doc = dict(book=number, title=title, url=ORIGIN + name, blocks=len(parts),
                           headings=count, sha256=hashlib.sha256(original).hexdigest())
                db.execute("INSERT INTO books VALUES(?,?,?,?,?,?)", tuple(doc.values()))
                docs.append(doc)
            db.commit()
        finally:
            db.close()
    tmp.replace(dest)
    manifest = dict(source=LANDING, archive=ORIGIN + ARCHIVE, sha256=digest(source_path),
                    indexed_utc=datetime.now(timezone.utc).isoformat(),
                    scope="2026 Second Regular Session · Colorado Revised Statutes and Constitution",
                    titles=len(docs)-1, constitution=True, index_in_archive=True,
                    headings=sum(d["headings"] for d in docs), documents=docs)
    # Rebuilding a disposable search cache must preserve the evidence manifest
    # used by an archived simulation when all source and derived hashes agree.
    manifest_path = folder / "statutes.json"
    if manifest_path.exists():
        old = json.loads(manifest_path.read_text(encoding="utf-8"))
        if "indexed_utc" in old and old == {**manifest, "indexed_utc": old["indexed_utc"]}:
            return old
    write_json(manifest_path, manifest)
    return manifest


def connect(path=INDEX):
    db = sqlite3.connect(Path(path).resolve().as_uri() + "?mode=ro", uri=True)
    db.row_factory = sqlite3.Row
    return db


def search(query, book="", limit=30, path=INDEX):
    """Only literal terms reach FTS. Support direct lookup of citations."""
    terms = re.findall(r"[\w]+", query, flags=re.UNICODE)[:12]
    ref = re.sub(r"^(?:C\.R\.S\.\s*)?§?\s*", "", query.strip(), flags=re.I)
    ref = ref.split("(")[0].strip().rstrip(".")
    exact = bool(re.fullmatch(r"\d+(?:\.\d+)?-[\w.]+-[\w.-]+|Art\. [IVXLCDM]+ §[\w.]+", ref))
    clauses, params = [], []
    if book:
        clauses.append("book=?")
        params.append(book)
    order = "rowid"
    if exact:
        clauses.append("citation=?")
        params.append(ref)
    elif terms:
        clauses.append("pages MATCH ?")
        params.append(" AND ".join(f'"{term}"' for term in terms))
        order = "rank"
    where = (" WHERE " + " AND ".join(clauses)) if clauses else ""
    db = connect(path)
    try:
        sql = "SELECT rowid,book,citation,caption,paragraph FROM pages" + where
        return [dict(row) for row in db.execute(sql + f" ORDER BY {order} LIMIT ?",
                                                  (*params, min(max(limit, 1), 100)))]
    finally:
        db.close()


def read_block(rowid, path=INDEX):
    db = connect(path)
    try:
        row = db.execute("SELECT * FROM pages WHERE rowid=?", (int(rowid),)).fetchone()
        return dict(row) if row else None
    finally:
        db.close()


def texts_for(citations, path=INDEX):
    """Scan FTS once for all requested exact references, preserving page order."""
    parts = {citation: [] for citation in citations}
    if not parts:
        return {}
    placeholders = ",".join("?" for _ in parts)
    db = connect(path)
    try:
        query = f"SELECT citation,body FROM pages WHERE citation IN ({placeholders}) ORDER BY rowid"
        for citation, body in db.execute(query, tuple(parts)):
            parts[citation].append(body)
        return {key: "\n".join(rows) for key,rows in parts.items()}
    finally:
        db.close()


def text_for(citation, path=INDEX):
    return texts_for([citation], path)[citation]


if __name__ == "__main__":
    report = build_index()
    print(report["scope"], report["titles"], report["headings"], flush=True)
