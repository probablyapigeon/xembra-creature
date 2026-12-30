"""Fetch the public language files and build an offline English ConceptNet index."""
import csv
import hashlib
import json
import os
from pathlib import Path
import shutil
import sqlite3
import tempfile
from urllib.request import urlopen

ROOT = Path(os.environ["LOCALAPPDATA"]) / "XembraUnited"
FILES = json.loads(Path(__file__).with_name("resources.json").read_text("utf8"))
RELATIONS = {"UsedFor","IsA","CapableOf","AtLocation","HasProperty","PartOf",
             "HasA","Causes","RelatedTo","Antonym","Synonym"}


def verify(path, expected):
    with path.open("rb") as data:
        return hashlib.file_digest(data, "sha256").hexdigest() == expected


def fetch(name, cache=None):
    url, expected = FILES[name]
    dest = ROOT / name
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and verify(dest, expected):
        return dest
    print("Preparing", name, flush=True)
    with tempfile.TemporaryDirectory(dir=ROOT) as temp:
        part = Path(temp) / "download"
        if cache and (cache / name).is_file():
            shutil.copyfile(cache / name, part)
        else:
            with urlopen(url, timeout=180) as response, part.open("wb") as out:
                shutil.copyfileobj(response, out, 1024 * 1024)
        if not verify(part, expected):
            raise ValueError(f"Unexpected checksum for {name}. Check the upstream version before updating resources.json.")
        part.replace(dest)
    return dest


def prepare(cache=None):
    ROOT.mkdir(parents=True, exist_ok=True)
    for name in FILES:
        if name != "conceptnet.csv":
            fetch(name, cache)
    index = ROOT / "commonsense.db"
    if not index.exists():
        source = fetch("conceptnet.csv", cache)
        print("Indexing ConceptNet...", flush=True)
        with tempfile.TemporaryDirectory(dir=ROOT) as temp:
            path = Path(temp) / index.name
            db = sqlite3.connect(path)
            try:
                with db, source.open(encoding="utf8", newline="") as stream:
                    db.execute("CREATE TABLE edges(s,v,o)")
                    rows = ((r[0].lower(),r[1],r[2].lower()) for r in csv.reader(stream)
                            if len(r)==7 and r[6].startswith("/c/en/") and r[1] in RELATIONS)
                    db.executemany("INSERT INTO edges VALUES(?,?,?)", rows)
                    db.execute("CREATE INDEX subj ON edges(s,v)")
                    count = db.execute("SELECT COUNT(*) FROM edges").fetchone()[0]
                    if count != 2275455:
                        raise ValueError(f"Unexpected edge count {count}")
            finally:
                db.close()
            path.replace(index)
    print("Xembra United resources ready.")


if __name__ == "__main__":
    prepare()

