#!/usr/bin/env python3
"""Standalone suite for elephant-whatsapp's compiled reader
(`assets/reader/reader.c`), against an invented database.

The reader is built here with -DELEPHANT_WHATSAPP_TEST, the only build that can
be pointed at another folder and another database. It is macOS code (launchd
starts it, macOS guards what it reads), so on any other system the suite says
so and passes. Everything in the fixture is made up.
"""
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

REPO = Path(__file__).resolve().parent.parent
SOURCE = REPO / "elephant-whatsapp" / "assets" / "reader" / "reader.c"
APPLE = 978307200
ANA = "5500000000001@s.whatsapp.net"
BOB = "5500000000002@s.whatsapp.net"      # never answered
CAT = "900000000000003@lid"
TEAM = "120000000000000001@g.us"          # marked in
NOISE = "120000000000000002@g.us"         # not marked
UUID = "AAAAAAAA-0000-4000-8000-000000000001"
checks = []


def record(label, passed, detail=""):
    checks.append(passed)
    print(f"[{len(checks):2d}] {'PASS' if passed else 'FAIL'} — {label}")
    if detail != "" and not passed:
        print(f"       {detail}")


def make_db(path, uuid=UUID):
    db = sqlite3.connect(path)
    db.executescript(f"""
      PRAGMA journal_mode=WAL;
      CREATE TABLE ZWAMESSAGE(Z_PK INTEGER PRIMARY KEY, ZCHATSESSION INTEGER, ZGROUPMEMBER INTEGER,
        ZISFROMME INTEGER, ZMESSAGETYPE INTEGER, ZMESSAGEDATE REAL, ZTEXT TEXT, ZSTANZAID TEXT);
      CREATE TABLE ZWACHATSESSION(Z_PK INTEGER PRIMARY KEY, ZCONTACTJID TEXT, ZPARTNERNAME TEXT);
      CREATE TABLE ZWAGROUPMEMBER(Z_PK INTEGER PRIMARY KEY, ZMEMBERJID TEXT);
      CREATE TABLE ZWAMEDIAITEM(Z_PK INTEGER PRIMARY KEY, ZMESSAGE INTEGER, ZTITLE TEXT);
      CREATE TABLE ZWAPROFILEPUSHNAME(Z_PK INTEGER PRIMARY KEY, ZJID TEXT, ZPUSHNAME TEXT);
      CREATE TABLE Z_METADATA(Z_VERSION INTEGER, Z_UUID TEXT);
      CREATE TABLE Z_PRIMARYKEY(Z_ENT INTEGER, Z_NAME TEXT, Z_MAX INTEGER);
      INSERT INTO Z_METADATA VALUES(1,'{uuid}');
      INSERT INTO Z_PRIMARYKEY VALUES(9,'WAMessage',0);
      INSERT INTO ZWACHATSESSION VALUES(1,'{ANA}','Ana Teste'),(2,'{BOB}','Bob Teste'),
        (3,'{CAT}','Cat Teste'),(4,'{TEAM}','Time Fictício'),(5,'{NOISE}','Grupo Barulho'),
        (6,'status@broadcast','Status'),(7,'99@newsletter','Canal');
      INSERT INTO ZWAGROUPMEMBER VALUES(1,'{ANA}'),(2,'777@lid');
      INSERT INTO ZWAPROFILEPUSHNAME VALUES(1,'777@lid','Dani');
    """)
    db.commit()
    return db


def say(db, chat, text, age_min=600, mine=0, kind=0, member=None, stanza=None):
    cur = db.execute(
        "INSERT INTO ZWAMESSAGE(ZCHATSESSION,ZGROUPMEMBER,ZISFROMME,ZMESSAGETYPE,ZMESSAGEDATE,ZTEXT)"
        " VALUES(?,?,?,?,?,?)", (chat, member, mine, kind, time.time() - APPLE - age_min * 60, text))
    pk = cur.lastrowid
    db.execute("UPDATE ZWAMESSAGE SET ZSTANZAID=? WHERE Z_PK=?", (stanza or f"S{pk}", pk))
    db.execute("UPDATE Z_PRIMARYKEY SET Z_MAX=?", (pk,))
    db.commit()
    return pk


class Box:
    def __init__(self, base, reader, name):
        self.root = Path(base) / name
        (self.root / "exchange").mkdir(parents=True)
        (self.root / "batches").mkdir()
        self.reader, self.dbpath, self.n = reader, self.root / "db.sqlite", 0
        self.db = make_db(self.dbpath)
        self.listing({"chats": [{"id": TEAM, "in": True, "mark": "work"}]})

    def listing(self, value):
        f = self.root / "conversations.json"
        f.unlink(missing_ok=True)
        if value is not None:
            f.write_text(value if isinstance(value, str) else json.dumps(value), encoding="utf-8")

    def run(self, env=None):
        return subprocess.run([str(self.reader)], capture_output=True, timeout=20, env={
            "EW_ROOT": str(self.root), "EW_DB": str(self.dbpath), **(env or {})})

    def ask(self, env=None, **req):
        self.n += 1
        rid = f"{self.n:08x}"
        (self.root / "exchange" / "request.json").write_text(
            json.dumps({"id": rid, "kind": "messages", **req}), encoding="utf-8")
        self.proc = self.run(env)
        self.answer = self.root / "exchange" / f"raw-{rid}.jsonl"
        if not self.answer.exists():
            return None, []
        lines = [json.loads(x) for x in self.answer.read_text(encoding="utf-8").splitlines()]
        return lines[0], lines[1:]


def texts(rows, context=0):
    return [r["text"] for r in rows if r["context"] == context]


def main():
    if sys.platform != "darwin":
        print("the reader is macOS code: nothing to build on this system")
        return 0
    base = tempfile.mkdtemp(prefix="ew-reader-")
    try:
        reader = Path(base) / "reader"
        built = subprocess.run(["clang", "-std=c11", "-Wall", "-Wextra", "-Werror",
                                "-DELEPHANT_WHATSAPP_TEST", "-o", str(reader), str(SOURCE), "-lsqlite3"],
                               capture_output=True, text=True)
        record("the reader builds with no warning", built.returncode == 0, built.stderr)
        if built.returncode:
            return 1

        b = Box(base, reader, "main")
        for i in range(12):
            say(b.db, 1, f"antiga {i}", 5000)
        say(b.db, 1, "respondi", 4900, mine=1)
        head, rows = b.ask()
        record("a first request returns a position and no message",
               head["state"] == "empty" and rows == [] and head["pk"] == 13 and head["db"] == UUID, head)
        cur = {"db": head["db"], "pk": head["pk"]}

        say(b.db, 1, "mensagem da Ana")
        say(b.db, 2, "mensagem do Bob")
        say(b.db, 4, "mensagem do time", member=2)
        say(b.db, 5, "mensagem do barulho")
        say(b.db, 6, "um status")
        say(b.db, 7, "um canal")
        head, rows = b.ask(after=cur)
        record("only chosen conversations leave the database",
               texts(rows) == ["mensagem da Ana", "mensagem do time"], texts(rows))
        raw = b.answer.read_text(encoding="utf-8")
        record("the rest is nowhere in the answer",
               not any(w in raw for w in ("Bob", "barulho", "status", "canal")))
        record("up to 10 earlier messages come as context",
               texts(rows, 1) == [f"antiga {i}" for i in range(3, 12)] + ["respondi"], texts(rows, 1))
        record("the cursor passes what was not chosen", head["pk"] == 19 and not head["more"], head)
        record("a group sender carries the name used on WhatsApp",
               [r["sender_push"] for r in rows if r["chat"] == TEAM] == ["Dani"])
        record("the answer is private", (b.answer.stat().st_mode & 0o777) == 0o600)
        record("the request is consumed", not (b.root / "exchange" / "request.json").exists())
        again, rows2 = b.ask(after=cur)
        record("the same cursor gives the same messages again", again == head and rows2 == rows)
        cur["pk"] = head["pk"]

        say(b.db, 1, "chegou atrasada", 60 * 24 * 5)
        head, rows = b.ask(after=cur)
        record("a message dated days ago is delivered when it arrives", texts(rows) == ["chegou atrasada"])
        cur["pk"] = head["pk"]
        head, rows = b.ask(after=cur)
        record("and only once", head["state"] == "empty" and rows == [] and head["pk"] == cur["pk"], head)

        ready = say(b.db, 1, "pronta", 30)
        fresh = say(b.db, 1, "ainda editável", 5)
        say(b.db, 1, "atrasada depois da nova", 9000)
        head, rows = b.ask(after=cur)
        record("a message under 20 minutes old waits, and so does the cursor",
               texts(rows) == ["pronta"] and head["pk"] == ready, (texts(rows), head))
        cur["pk"] = head["pk"]
        b.db.execute("UPDATE ZWAMESSAGE SET ZMESSAGEDATE=ZMESSAGEDATE-1200 WHERE Z_PK=?", (fresh,))
        b.db.commit()
        head, rows = b.ask(after=cur)
        record("then it is read, with what arrived after it",
               texts(rows) == ["ainda editável", "atrasada depois da nova"], texts(rows))
        cur["pk"] = head["pk"]

        say(b.db, 2, "sim", mine=1)
        head, rows = b.ask(after=cur)
        record("a first reply brings the messages before it as content",
               texts(rows) == ["mensagem do Bob", "sim"], rows)
        cur["pk"] = head["pk"]

        for i in range(5):
            say(b.db, 1, f"lote {i}")
        got, pos, more = [], dict(cur), True
        while more:
            head, rows = b.ask(after=pos, limit=2)
            got += texts(rows)
            pos["pk"], more = head["pk"], head["more"]
        record("a backlog comes in parts, oldest first, nothing lost or repeated",
               got == [f"lote {i}" for i in range(5)], got)

        b.listing({"chats": [{"id": ANA, "in": False}]})
        head, rows = b.ask(after=cur)
        record("a direct conversation the owner took out does not enter", rows == [], rows)
        for bad in (None, "{not json", {"chats": "x"}):
            b.listing(bad)
            head, rows = b.ask(after=cur)
            record(f"an unusable list reads nothing ({bad!r:.12})", head["state"] == "no-list" and not rows, head)
        b.listing({"chats": []})

        day = time.time() - 700 * 60
        head, rows = b.ask(chats=[ANA], since=int(day), until=int(time.time()), limit=4000)
        record("a proof request reads that closed list from that date",
               {r["chat"] for r in rows} == {ANA} and "mensagem da Ana" in texts(rows)
               and not any(t.startswith("antiga") or t == "chegou atrasada" for t in texts(rows)), texts(rows))

        head, rows = b.ask(kind="list")
        raw = b.answer.read_text(encoding="utf-8")
        record("the list for the owner has names and counts, no text",
               {r["id"] for r in rows} == {ANA, BOB, CAT, TEAM, NOISE} and "mensagem" not in raw)
        record("it says who was answered", {r["id"] for r in rows if r["replied"]} == {ANA, BOB})

        head, _ = b.ask(after={"db": "another", "pk": 1})
        record("another database is said, not read", head["state"] == "database-replaced", head)
        head, _ = b.ask(after={"db": UUID, "pk": 10**6})
        record("the same database gone back in time too", head["state"] == "database-replaced", head)
        top = b.db.execute("SELECT max(Z_PK) FROM ZWAMESSAGE").fetchone()[0]
        b.db.execute("DELETE FROM ZWAMESSAGE WHERE Z_PK=?", (top,))
        b.db.commit()
        head, _ = b.ask(after={"db": UUID, "pk": top})
        record("deleting the newest message is not a replaced database",
               head["state"] == "empty" and head["pk"] == top, head)

        b.db.execute("BEGIN IMMEDIATE")
        b.db.execute("INSERT INTO ZWAMESSAGE(ZCHATSESSION,ZISFROMME,ZMESSAGETYPE,ZMESSAGEDATE,ZTEXT)"
                     " VALUES(1,0,0,?,'não confirmada')", (time.time() - APPLE - 9999,))
        head, rows = b.ask(after=cur)
        record("WhatsApp writing at that moment neither blocks nor leaks a half write",
               head["state"] == "ok" and "não confirmada" not in texts(rows), head)
        b.db.rollback()
        before = b.dbpath.read_bytes()
        b.ask(after=cur)
        record("the database file is untouched", b.dbpath.read_bytes() == before)

        b.db.execute("ALTER TABLE ZWAMESSAGE RENAME COLUMN ZSTANZAID TO ZOTHER")
        b.db.commit()
        head, rows = b.ask(after=cur)
        record("a missing column is said, and nothing is read",
               head == {"state": "schema-changed", "detail": "columns"} and not rows, head)
        junk = b.root / "junk"
        junk.write_text("not a database, only text " * 60)
        head, _ = b.ask(env={"EW_DB": str(junk)})
        record("a file that is no database is a changed schema", head["state"] == "schema-changed", head)

        locked = b.root / "locked"
        shutil.copy(b.dbpath, locked)
        locked.chmod(0)
        head, _ = b.ask(env={"EW_DB": str(locked)})
        record("a refused permission is said", head == {"state": "no-permission", "detail": "denied"}, head)
        fifo = b.root / "fifo"
        os.mkfifo(fifo)
        head, _ = b.ask(env={"EW_DB": str(fifo)})
        record("an open that hangs ends as no permission",
               head == {"state": "no-permission", "detail": "timeout"}, head)

        old = b.root / "batches" / "old.md"
        new = b.root / "batches" / "new.md"
        for f in (old, new):
            f.write_text("x")
        os.utime(old, (time.time() - 49 * 3600,) * 2)
        b.run()
        record("a leftover goes after 48 hours, on a start with no request", not old.exists() and new.exists())
        (b.root / "exchange" / "request.json").write_text('{"id":"../../evil","kind":"messages"}')
        record("an id that is not one writes nothing",
               b.run().returncode == 3 and not list(b.root.parent.glob("**/*evil*")))

        shipped = Path(base) / "shipped"
        subprocess.run(["clang", "-o", str(shipped), str(SOURCE), "-lsqlite3"], check=True)
        blob = shipped.read_bytes()
        record("the shipped build cannot be pointed elsewhere", b"EW_DB" not in blob and b"EW_ROOT" not in blob)
        symbols = subprocess.run(["nm", "-u", str(shipped)], capture_output=True, text=True).stdout.split()
        record("it starts no program and opens no connection", not set(symbols) & {
            "_system", "_popen", "_fork", "_execve", "_execv", "_execvp", "_posix_spawn", "_socket", "_connect"})
    finally:
        shutil.rmtree(base, ignore_errors=True)
    print(f"\n{sum(checks)}/{len(checks)} passed")
    return 0 if all(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
