#!/usr/bin/env python3
"""Standalone suite for elephant-whatsapp's compiled reader
(`assets/reader/reader.c`), against an invented database.

The reader is built here with -DELEPHANT_WHATSAPP_TEST, the only build that can
be pointed at another folder and another database. It is macOS code (launchd
starts it, macOS guards what it reads), so on any other system the suite says
so and passes. Everything in the fixture is made up.
"""
import contextlib
import importlib.util
import io
import json
import os
import re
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
SCRIPT = REPO / "elephant-whatsapp" / "assets" / "scripts" / "whatsapp.py"
sys.dont_write_bytecode = True
_spec = importlib.util.spec_from_file_location("whatsapp", SCRIPT)
wa = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(wa)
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

    def ask(self, env=None, waiting=True, **req):
        self.n += 1
        rid = f"{self.n:08x}"
        (self.root / "exchange" / "lock").write_text(rid if waiting else "ffffffff")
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


INJECTED = """#include <unistd.h>
__attribute__((constructor)) static void go(void) { write(1, "INJECTED", 8); _exit(9); }
"""


def holds(base, reader):
    """What another program of the same user could try on the reader."""
    lib, src = base / "inj.dylib", base / "inj.c"
    src.write_text(INJECTED)
    subprocess.run(["clang", "-dynamiclib", "-o", str(lib), str(src)], check=True, capture_output=True)
    bare = base / "bare"
    subprocess.run(["clang", "-std=c11", "-DELEPHANT_WHATSAPP_TEST", "-o", str(bare), str(SOURCE), "-lsqlite3"], check=True)
    env = {"DYLD_INSERT_LIBRARIES": str(lib), "EW_ROOT": str(base), "EW_DB": "/nowhere"}
    outs = [subprocess.run([str(x)], capture_output=True, env=env).stdout for x in (bare, reader)]
    # macOS enforces the signature's protection only with System Integrity
    # Protection on, and a CI machine can have it off: there, only the flag is read.
    sip = subprocess.run(["csrutil", "status"], capture_output=True, text=True).stdout.strip()
    if "status: disabled" in sip:
        shown = subprocess.run(["codesign", "--display", "--verbose", str(reader)], capture_output=True, text=True).stderr
        record(f"the reader is signed with the hardened runtime (loading was NOT tried: {sip})",
               bool(re.search(r"flags=\S*\bruntime\b", shown)), shown)
    else:
        record("code of another program does not load into the reader (it does without the signature)",
               outs[0] == b"INJECTED" and outs[1] == b"", (outs, sip))

    sign, wa.SIGN = wa.SIGN, [x for x in wa.SIGN if x not in ("--options", "runtime")]
    os.environ["ELEPHANT_WHATSAPP_HOME"] = str(base / "unsigned")
    wa.folder("bin")
    wa.reader_path().write_text("the old reader")
    try:
        wa.compile_reader()
        refused = False
    except SystemExit:
        refused = True
    finally:
        wa.SIGN = sign
    record("a reader without the protected signature is refused, and the old one stays",
           refused and [f.name for f in (base / "unsigned" / "bin").iterdir()] == [wa.reader_path().name]
           and wa.reader_path().read_text() == "the old reader")

    old = (time.time() - 49 * 3600,) * 2
    b = Box(base, reader, "links")
    theirs = base / "theirs"
    theirs.mkdir()
    victims = [theirs / n for n in ("report.txt", "abc123.md", "raw-aabbccdd.jsonl")]
    for v in victims:
        v.write_text("x")
        os.utime(v, old)
    for name in ("batches", "exchange"):
        shutil.rmtree(b.root / name)
        (b.root / name).symlink_to(theirs)
    b.run()
    record("a link in the place of a folder is refused, nothing of its target goes", all(v.exists() for v in victims))
    (theirs / "request.json").write_text(json.dumps({"id": "aabbccddee", "kind": "messages"}))
    (theirs / "lock").write_text("aabbccddee")
    b.run()
    record("and nothing is read from it or written in it",
           (theirs / "request.json").exists() and not (theirs / "raw-aabbccddee.jsonl").exists())
    whole = base / "linked-root"
    whole.symlink_to(b.root)
    (b.root / "batches").unlink()
    (b.root / "batches").mkdir()
    mine = b.root / "batches" / "abc123.md"
    mine.write_text("x")
    os.utime(mine, old)
    code = b.run({"EW_ROOT": str(whole)}).returncode
    record("nor through a link higher up", code == 3 and mine.exists(), code)

    b = Box(base, reader, "sweep")
    keep = [b.root / "batches" / n for n in ("notes.md", "abc123.txt", "abc123.md.bak", "photo.jpg")]
    drop = [b.root / "batches" / n for n in ("abc123.md", "abc123.json", "abc123.md.tmp")]
    for f in keep + drop:
        f.write_text("x")
        os.utime(f, old)
    raw = b.root / "exchange" / "raw-aabbccddeeff0011.jsonl"
    raw.write_text("x")
    os.utime(raw, (time.time() - 2 * 3600,) * 2)
    b.run()
    record("only files with the names of a batch are swept, and raw answers after an hour",
           all(f.exists() for f in keep) and not any(f.exists() for f in [*drop, raw]))

    say(b.db, 4, "do time")
    head, _ = b.ask(since=1, waiting=False)
    record("an answer nobody waits for any more is not left on the disk",
           head is None and not list((b.root / "exchange").glob("raw-*")))


def broken(base, reader):
    """A page of the database damaged in the middle of the messages."""
    b = Box(base, reader, "broken")
    for i in range(6):
        say(b.db, 4, f"parte {i}")
    say(b.db, 4, "Z" * 40000)
    head, rows = b.ask(since=1)
    record("whole, it reads", head and len(rows) == 7)
    b.answer.unlink()
    # Out of WAL: some builds of SQLite delete that file on closing, and a
    # read-only reader cannot make it again.
    b.db.execute("PRAGMA journal_mode=DELETE")
    b.db.close()
    data = bytearray(b.dbpath.read_bytes())
    size = int.from_bytes(data[16:18], "big")
    # Each page the long text fills now says it is followed by one that does not exist.
    for i in range(size, len(data), size):
        if data[i + 4:i + size] == b"Z" * (size - 4):
            data[i:i + 4] = b"\x7f\xff\xff\xff"
    b.dbpath.write_bytes(data)
    head, rows = b.ask(since=1)
    record("a reading that breaks in the middle is no answer, and leaves no part of one",
           b.proc.returncode == 4 and head is None and not list((b.root / "exchange").glob("raw-*")), (b.proc.returncode, head, len(rows), [x.name for x in (b.root / "exchange").iterdir()]))


def moved(base, reader):
    """A conversation whose id changes from a phone number to a @lid."""
    b = Box(base, reader, "moved")
    say(b.db, 1, "respondi", 4000, mine=1)
    head, _ = b.ask()
    cur = {"db": head["db"], "pk": head["pk"]}
    _, rows = b.ask(kind="list")
    row = next(r for r in rows if r["id"] == ANA)
    say(b.db, 1, "assunto da Ana")
    b.db.execute("UPDATE ZWACHATSESSION SET ZCONTACTJID='555000@lid' WHERE Z_PK=1")
    b.db.commit()
    where = {"id": ANA, "pk": row["pk"], "db": row["db"]}
    b.listing({"chats": [{**where, "in": False}]})
    head, rows = b.ask(after=cur)
    record("a conversation taken out stays out when its id changes", head["state"] == "empty" and rows == [], (head, rows))
    b.listing({"chats": [{**where, "mark": "personal"}]})
    head, rows = b.ask(after=cur)
    record("a personal one keeps its mark", texts(rows) == ["assunto da Ana"] and {r["chat"] for r in rows} == {ANA}, rows)
    for entry in ({"in": False}, {"mark": "personal"}):
        b.listing({"chats": [{"id": ANA, **entry}]})
        head, rows = b.ask(after=cur)
        record(f"with no row to follow, the source stops for the owner to say: {entry}",
               head == {"state": "no-list", "detail": "unmatched"} and rows == [], head)
    b.listing({"chats": [{"id": ANA, "in": False}, {"id": "555000@lid", "in": True}]})
    head, rows = b.ask(after=cur)
    record("and goes on once the new conversation has its own entry", texts(rows) == ["assunto da Ana"], head)


def born(base, reader):
    """A conversation that is born again under a @lid while the old one stays."""
    b = Box(base, reader, "born")
    say(b.db, 1, "respondi", 4000, mine=1)
    head, _ = b.ask()
    cur = {"db": head["db"], "pk": head["pk"]}
    b.db.execute("INSERT INTO ZWACHATSESSION VALUES(20,'555000@lid','Ana Teste')")
    b.db.execute("INSERT INTO ZWACHATSESSION VALUES(21,'666000@lid','Outra Pessoa')")
    say(b.db, 21, "oi, tudo certo por lá", mine=1)
    for entry in ({"in": False}, {"mark": "personal"}):
        b.listing({"chats": [{"id": ANA, **entry}]})
        record(f"a new @lid with another name enters: {entry}", b.ask(after=cur)[0]["state"] == "ok")
    say(b.db, 20, "assunto da Ana", mine=1)
    for entry in ({"in": False}, {"mark": "personal"}):
        b.listing({"chats": [{"id": ANA, **entry}]})
        head, rows = b.ask(after=cur)
        record(f"one with the same name stops the source: {entry}", head == {"state": "no-list", "detail": "unmatched"} and not rows, head)
    b.listing({"chats": [{"id": ANA, "in": False}, {"id": "555000@lid", "in": False}]})
    head, rows = b.ask(after=cur)
    record("and once it is marked too, the rest goes on without it", texts(rows) == ["oi, tudo certo por lá"], rows)


def clock(base, reader):
    """A message that turns 20 minutes old while the reader works."""
    b = Box(base, reader, "clock")
    say(b.db, 1, "respondi", 900, mine=1)
    head, _ = b.ask()
    cur = {"db": head["db"], "pk": head["pk"]}
    pk = say(b.db, 1, "quase vinte minutos", 19.5)
    found = []
    for tick in (8, 11, 14, 17):   # the clock jumps this much each time it is looked at
        head, rows = b.ask(env={"EW_TICK": str(tick)}, after=cur)
        found.append((head["pk"] >= pk, "quase vinte minutos" in texts(rows)))
    record("the header and the messages of one reading go by the same moment", all(x == y for x, y in found), found)


def rounds(base, reader):
    """Reader, cleaning and `done` together, one round after another."""
    def box(name):
        b = Box(base, reader, name)
        os.environ["ELEPHANT_WHATSAPP_HOME"] = str(b.root)
        wa.start_reader = lambda: (b.run(), True)[1]
        return b

    def run(*args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            wa.main([str(a) for a in args])
        return json.loads(out.getvalue())

    def turn(cursor, *more, done=True, cmd="next"):
        """(cursor, news, context) of one run; `done` is the commit that landed."""
        out = run(cmd, *(["--cursor", cursor] if cursor else []), *more)
        lines = Path(out["file"]).read_text(encoding="utf-8").splitlines() if out.get("file") else []
        if done and out.get("batch"):
            run("done", out["batch"])
        said = [re.sub(r"^.*?\] [^:]*: ", "", x) for x in lines if x.startswith("- ")]
        old = [x.startswith("- (context)") for x in lines if x.startswith("- ")]
        return out.get("cursor"), [x for x, o in zip(said, old) if not o], [x for x, o in zip(said, old) if o], out["state"]

    def older(b, pk, minutes=30):
        b.db.execute("UPDATE ZWAMESSAGE SET ZMESSAGEDATE=ZMESSAGEDATE-? WHERE Z_PK=?", (minutes * 60, pk))
        b.db.commit()

    ask = "consegue me mandar o contrato até sexta?"
    b = box("r1")
    c, *_ = turn(None)
    say(b.db, 1, "oi, respondi", 900, mine=1)
    say(b.db, 1, ask, 90)
    say(b.db, 1, "a senha do portal é gato123", 89)
    c, news, _, _ = turn(c)
    first = news
    say(b.db, 1, "o prazo mudou para segunda", 60)
    c, news, old, _ = turn(c)
    record("two rounds: each message is news once, masked, and then context",
           first == ["oi, respondi", ask, "a senha do portal é [secret]"] and news == ["o prazo mudou para segunda"] and old == first,
           (first, news, old))
    record("nothing of either round is left on the disk",
           not [*(b.root / "batches").iterdir(), *(b.root / "exchange").iterdir()])
    record("a third with nothing new is empty", turn(c)[3] == "empty")

    b = box("r2")
    c, *_ = turn(None)
    say(b.db, 2, ask, 40)
    pk = say(b.db, 2, "sim", 5, mine=1)
    c, news, _, _ = turn(c)
    waited = news == []
    older(b, pk)
    c, news, old, _ = turn(c)
    record("a first reply still waiting its 20 minutes brings question and yes together",
           waited and news == [ask, "sim"], (waited, news, old))

    b = box("r3")
    say(b.db, 1, "oi, respondi", 900, mine=1)
    c, *_ = turn(None)
    say(b.db, 1, ask, 90)
    say(b.db, 1, "obrigada!", 89)
    c, *_ = turn(c)
    say(b.db, 1, "sim", 30, mine=1)
    c, news, old, _ = turn(c)
    record("a yes a round later is kept, with thanks in between", news == ["sim"] and ask in old, (news, old))

    b = box("r4")
    c, *_ = turn(None)
    say(b.db, 2, ask, 90)
    say(b.db, 2, "sim", 80, mine=1)
    c, news, *_ = turn(c, "--limit", 1)
    c, more, old, _ = turn(c, "--limit", 1)
    record("nor does the end of a page between them lose it", news == [ask] and more == ["sim"] and old == [ask], (news, more, old))

    b = box("r5")
    say(b.db, 1, "respondi", 900, mine=1)
    start, *_ = turn(None)
    say(b.db, 1, "decidimos comprar a casa", 60)
    say(b.db, 2, ask, 50)
    say(b.db, 2, "sim", 40, mine=1)
    after, news, *_ = turn(start)
    _, again, *_ = turn(start)
    record("undoing the commit of a round brings all of it back, a new conversation included",
           len(news) == 3 and again == news, (news, again))
    say(b.db, 1, "a escritura sai em março", 30)
    record("and the next cursor goes on from there", turn(after)[1] == ["a escritura sai em março"])

    b = box("r6")
    for i in range(20):
        say(b.db, 1, f"mensagem {i} antiga", 900, mine=1)
    c, *_ = turn(None)
    b.db.execute("DELETE FROM ZWAMESSAGE WHERE Z_PK>10")
    b.db.commit()
    for i in range(14):
        say(b.db, 1, f"nova mensagem {i}", 60, stanza=f"N{i}")
    record("a backup put back under the same name is noticed past the cursor", turn(c)[3] == "database-replaced")
    part = [turn(c, "--limit", 5, cmd="restart")[1] for _ in range(2)]
    record("a restart undone in it starts again with the same messages", len(part[0]) == 5 and part[0] == part[1], part)
    got = turn(c, cmd="restart")
    record("and the restart delivers every message of it", [f"nova mensagem {i}" for i in range(14)] == [x for x in got[1] if "nova" in x], got)

    b = box("r7")
    say(b.db, 1, "respondi", 900, mine=1)
    c, *_ = turn(None)
    say(b.db, 1, "a obra termina em maio", 60)
    c, *_ = turn(c)
    b.db.execute("UPDATE Z_METADATA SET Z_UUID='BBBBBBBB-0000-4000-8000-000000000002'")
    b.db.commit()
    say(b.db, 1, "o pintor chegou atrasado", 60 * 24 * 3)
    stopped = turn(c)[3]
    new, news, old, _ = turn(c, cmd="restart")
    record("after another database, the restart gives a message dated days before the last one read, and repeats none",
           stopped == "database-replaced" and "o pintor chegou atrasado" in news and "a obra termina em maio" not in news, (stopped, news, old))
    record("and its cursor is good for the next round", turn(new)[3] == "empty")

    b = box("r9")
    say(b.db, 1, "respondi", 900, mine=1)
    c, *_ = turn(None)
    b.db.execute("UPDATE Z_METADATA SET Z_UUID='BBBBBBBB-0000-4000-8000-000000000002'")
    for i in range(3):
        say(b.db, 1, f"recente antes {i}", 300)
        say(b.db, 1, f"história de dois anos {i}", 60 * 24 * 730)
    say(b.db, 1, "recente por último", 200)
    p1, first, *_ = turn(c, "--limit", 2, cmd="restart")
    p2, second, *_ = turn(p1, "--limit", 2)
    record("after a page of the restart the date still holds", len(first) == len(second) == 2 and not any("história" in x for x in first + second),
           (first, second))
    _, again, *_ = turn(p1, "--limit", 2)
    record("undoing one page of the restart brings that page back", again == second, (again, second))
    p3, third, *_ = turn(p2)
    record("and the rest comes once", sorted(first + second + third) == sorted(
        ["respondi", *(f"recente antes {i}" for i in range(3)), "recente por último"]), (first, second, third))
    say(b.db, 1, "chegou atrasada mesmo", 60 * 24 * 20)
    record("over, the restart no longer holds back what arrives late", turn(p3)[1] == ["chegou atrasada mesmo"])
    _, news, *_ = turn(c, cmd="restart")
    record("undoing the whole restart and doing it again loses nothing", {"respondi", "recente por último"} <= set(news), news)

    b = box("r10")
    c, *_ = turn(None)
    for i in range(15):
        say(b.db, 2, f"parte {i} do pedido longo", 40)
    pk = say(b.db, 2, "sim", 5, mine=1)
    c, news, *_ = turn(c)
    older(b, pk)
    record("all of a long question comes with the first reply that waited", len(turn(c)[1]) == 16 and news == [])

    b = box("r11")
    say(b.db, 1, "respondi", 900, mine=1)
    c, *_ = turn(None)
    ids = {x["name"]: x["id"] for x in run("chats")["chats"]}
    run("mark", ids["Ana Teste"], "--out", "--mark", "personal")
    b.db.execute("UPDATE ZWACHATSESSION SET ZCONTACTJID='555000@lid' WHERE Z_PK=1")
    b.db.commit()
    out = run("chats")
    ana = next(x for x in out["chats"] if x["name"] == "Ana Teste")
    record("chats shows a conversation whose id changed as the owner left it",
           (ana["in"], ana["mark"], out["listed_but_not_found"]) == (False, "personal", []), out)
    run("mark", ana["id"], "--mark", "work")
    listed = json.loads((b.root / "conversations.json").read_text())["chats"]
    record("and marking it moves its entry to the new id, still out",
           [(x["id"], x["in"], x["mark"]) for x in listed if x["id"] != TEAM] == [("555000@lid", False, "work")], listed)

    b = box("r12")
    say(b.db, 1, "respondi", 900, mine=1)
    c, *_ = turn(None)
    group = {x["name"]: x["id"] for x in run("chats")["chats"]}["Grupo Barulho"]
    for i in range(20):
        say(b.db, 5, f"antiga {i}", 130)
    say(b.db, 5, "conversa de antes da escolha", 120)
    run("mark", group, "--in")
    path = b.root / "conversations.json"
    listed = json.loads(path.read_text())
    entry = next(x for x in listed["chats"] if x["id"] == NOISE)
    record("choosing a group keeps the moment of the choice", abs(entry.get("from", 0) - time.time()) < 60, entry)
    entry["from"] = int(time.time()) - 70 * 60   # as if it had been chosen then
    path.write_text(json.dumps(listed))
    say(b.db, 5, "primeira depois da escolha", 60)
    say(b.db, 5, "chegou depois, enviada antes", 100)
    c2, news, old, _ = turn(c)
    record("a group chosen now brings what was sent after the choice, and the rest only as context",
           news == ["primeira depois da escolha"] and "conversa de antes da escolha" in old and len(old) <= 11, (news, old))
    head, rows = b.ask(after=dict(zip(("db", "pk"), wa.split_cursor(c)[::2])))
    for left in (b.answer, b.root / "exchange" / "lock"):
        left.unlink()
    record("and the reader lets out no more of the old ones than that context", head["state"] == "ok" and len(rows) == 11, len(rows))
    closed = b.root / "closed.json"
    closed.write_text(json.dumps({"chats": [{"id": NOISE}]}))
    out = run("proof", "--chats", closed, "--since", "2020-01-01", "--until", "2099-01-01")
    record("a proof still reads the period it was asked for", out["messages"] == 23, out)
    run("mark", group, "--in", "--mark", "work")
    kept = next(x for x in json.loads(path.read_text())["chats"] if x["id"] == NOISE)
    record("marking a group that is already in does not move it", kept.get("from") == entry["from"], kept)
    run("mark", group, "--out")
    say(b.db, 5, "enquanto estava fora", 25)
    run("mark", group, "--in")
    record("leaving and coming back starts again from the choice", turn(c2)[1] == [])

    b = box("r16")
    ana = {x["name"]: x["id"] for x in run("chats")["chats"]}["Ana Teste"]
    c, *_ = turn(None)
    run("mark", ana, "--out")
    say(b.db, 1, "pergunta feita antes", 50)
    say(b.db, 1, "resposta de antes", 45, mine=1)
    run("mark", ana, "--in")
    record("a direct conversation let back in does not bring what it held either", turn(c)[1] == [])
    path = b.root / "conversations.json"
    listed = json.loads(path.read_text())
    next(x for x in listed["chats"] if x["id"] == ANA)["from"] = int(time.time()) - 40 * 60
    path.write_text(json.dumps(listed))
    say(b.db, 1, "assunto novo de agora", 30)
    _, news, old, _ = turn(c)
    record("not even as the question of a first reply", news == ["assunto novo de agora"] and "pergunta feita antes" in old, (news, old))

    b = box("r13")
    say(b.db, 1, "respondi", 900, mine=1)
    say(b.db, 1, "segunda", 800)
    c0, *_ = turn(None)
    b.db.execute("UPDATE ZWAMESSAGE SET ZSTANZAID='X'||Z_PK, ZTEXT='outra '||Z_PK")
    b.db.commit()
    record("a database put back under the same name is noticed", turn(c0)[3] == "database-replaced")
    c1, news, *_ = turn(c0, "--limit", 1, cmd="restart")
    c2, more, *_ = turn(c1, "--limit", 1)
    record("the restart reads it", news + more == ["outra 1", "outra 2"], (news, more))
    record("its cursor is not the old one, though it ends on the same message", c2 != c0, (c0, c2))
    record("and after undoing it the old cursor still says the database was replaced", turn(c0)[3] == "database-replaced")
    record("so that doing it again gives the messages again", turn(c0, cmd="restart")[1] == ["outra 1", "outra 2"])
    record("while the new cursor goes on", turn(c2)[3] == "empty")

    b = box("r14")
    for i in range(8):
        say(b.db, 1, f"mensagem {i}", 900 - i, mine=1)
    closed = b.root / "closed.json"
    closed.write_text(json.dumps({"chats": [{"id": ANA}]}))
    real_ask = wa.ask
    wa.ask = lambda **k: real_ask(**{**k, "limit": min(k.get("limit", 3), 3)})
    try:
        out = run("proof", "--chats", closed, "--since", "2020-01-01", "--until", "2099-01-01")
    finally:
        wa.ask = real_ask
    body = Path(out["file"]).read_text(encoding="utf-8")
    record("a proof longer than one page is read whole, each message once",
           (out["messages"], out["more"]) == (8, False) and all(body.count(f"mensagem {i}") == 1 for i in range(8)), out)

    def swapped(**k):   # a backup is put back between two pages
        if "after" in k:
            b.db.execute("UPDATE ZWAMESSAGE SET ZSTANZAID='X'||Z_PK")
            b.db.commit()
        return real_ask(**{**k, "limit": 3})
    wa.ask = swapped
    try:
        out = run("proof", "--chats", closed, "--since", "2020-01-01", "--until", "2099-01-01")
    finally:
        wa.ask = real_ask
    record("a proof does not mix two databases", out["state"] == "database-replaced" and "file" not in out, out)

    b = box("r15")
    say(b.db, 1, "respondi", 900, mine=1)
    c, *_ = turn(None)
    ids = {x["name"]: x["id"] for x in run("chats")["chats"]}
    run("mark", ids["Ana Teste"], "--out")
    b.db.execute("INSERT INTO ZWACHATSESSION VALUES(20,'555000@lid','Ana Teste')")
    say(b.db, 20, "oi", 60, mine=1)
    (b.root / "chats.json").unlink()
    out = run("next", "--cursor", c)
    record("the stop over two conversations of one name gives the short ids of both, and no name",
           out.get("look_at") == [{"new": wa.alias("555000@lid"), "like": wa.alias(ANA)}] and "Ana" not in json.dumps(out), out)
    run("mark", wa.alias("555000@lid"), "--out")
    record("and they work in `mark`", turn(c)[3] == "empty")

    b = box("r8")
    say(b.db, 1, "respondi", 900, mine=1)
    c, *_ = turn(None)
    for i in range(30):
        say(b.db, 1, None, 60)
    c2, _, _, state = turn(c)
    record("a database whose texts are all empty is said, and the cursor holds", state == "no-text" and c2 is None, (state, c2))


def main():
    if sys.platform != "darwin":
        print("the reader is macOS code: nothing to build on this system")
        return 0
    # Resolved, because the reader refuses a path that goes through a link.
    base = Path(tempfile.mkdtemp(prefix="ew-reader-")).resolve()
    try:
        reader = base / "reader"
        try:   # with the very steps that build the one installed
            wa.build_reader(reader, "-Wextra", "-Werror", "-DELEPHANT_WHATSAPP_TEST")
            record("the reader builds with no warning, signed", True)
        except SystemExit as e:
            record("the reader builds with no warning, signed", False, e)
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
        fresh = say(b.db, 1, "ainda editável", 15)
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

        for kind, what in ((59, "a call"), (15, "a sticker"), (10, "a notice")):
            b.db.execute("DELETE FROM ZWAMESSAGE WHERE ZCHATSESSION=3")
            b.db.commit()
            say(b.db, 3, "oi de alguém")
            say(b.db, 3, None, mine=1, kind=kind)
            record(f"{what} by the owner is not a reply", b.ask(after=cur)[1] == [])
        b.db.execute("DELETE FROM ZWAMESSAGE WHERE ZCHATSESSION=3")
        b.db.commit()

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

        old = b.root / "batches" / "0000aa.md"
        new = b.root / "batches" / "0000bb.md"
        for f in (old, new):
            f.write_text("x")
        os.utime(old, (time.time() - 49 * 3600,) * 2)
        b.run()
        record("a leftover goes after 48 hours, on a start with no request", not old.exists() and new.exists())
        (b.root / "exchange" / "request.json").write_text('{"id":"../../evil","kind":"messages"}')
        record("an id that is not one writes nothing",
               b.run().returncode == 3 and not list(b.root.parent.glob("**/*evil*")))

        holds(base, reader)
        broken(base, reader)
        moved(base, reader)
        born(base, reader)
        clock(base, reader)
        rounds(base, reader)

        shipped = base / "shipped"
        wa.build_reader(shipped)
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
