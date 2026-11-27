"""Shared helpers for the MongoDB side of the benchmark (Python standard library + pymongo)."""
import json
import os
import pathlib
import time

import pymongo

HOME = pathlib.Path(os.environ.get("MONGO_BENCH", pathlib.Path.home() / "mongo_bench"))
DATA = pathlib.Path(os.environ.get("VFTS_DATA", pathlib.Path.home() / "vfts_data"))
SETS = ["enron", "pubmed", "msmarco", "wiki_he", "wiki_ar"]
LANG = {"enron": "en", "pubmed": "en", "msmarco": "en", "wiki_he": "he", "wiki_ar": "ar"}
DB = "bench"


def client(**kw):
    """A client as the admin user, over 127.0.0.1 (the password is read from the secrets directory)."""
    pw = (HOME / "secrets" / "admin.pw").read_text()
    return pymongo.MongoClient("mongodb://127.0.0.1:27017/?directConnection=true",
                               username="admin", password=pw, **kw)


def records(path, start=0, end=None):
    """(doc_id, lang, body) of the records whose first byte is in [start, end) of a docs.dat file:
    doc_id \\x01 lang \\x01 body \\x02."""
    end = end if end is not None else os.path.getsize(path)
    with open(path, "rb") as f:
        f.seek(start)
        if start > 0:
            while True:
                b = f.read(1)
                if not b or b == b"\x02":
                    break
        pos = f.tell()
        buf = b""
        while pos < end:
            chunk = f.read(1 << 22)
            if not chunk and not buf:
                return
            buf += chunk
            while True:
                i = buf.find(b"\x02")
                if i < 0:
                    break
                rec, buf = buf[:i], buf[i + 1:]
                if pos >= end:
                    return
                pos += i + 1
                doc_id, _, rest = rec.partition(b"\x01")
                lang, _, body = rest.partition(b"\x01")
                yield int(doc_id), lang.decode(), body.decode("utf-8")
            if not chunk:
                return


def emit(path, rec):
    """Append one JSON line to a results file and print it."""
    rec = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), **rec}
    line = json.dumps(rec, ensure_ascii=False)
    print(line, flush=True)
    with open(path, "a") as f:
        f.write(line + "\n")
