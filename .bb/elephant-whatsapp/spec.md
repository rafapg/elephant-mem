---
status: in-progress
created: 2026-12-24
slug: elephant-whatsapp
---

# WhatsApp as a source of the memory

The owner's Slack reaches the memory every hour through `catch-up`; their WhatsApp
does not reach it at all. This spec adds `elephant-whatsapp`, a separate optional
plugin that reads the local database of WhatsApp Desktop on a Mac and hands the new
messages to `catch-up` as one more source. It works only on a Mac with WhatsApp
Desktop installed, and it never talks to the WhatsApp service.

Success is a commitment or a decision made in a chosen conversation showing up in the
memory as a note the owner would have kept, with personal notes tagged `personal`, and
with nothing from any other conversation ever reaching the model. This version ends at
a proof on past conversations, run on a copy of the memory. Connecting it to the live
routine is a later decision.

## The pieces

```
catch-up ──request (cursor)──▶ reader ──raw batch──▶ cleaner ──clean batch──▶ extractor
   ▲                          (launchd,                (code,                  (subagent,
   │                           Full Disk Access)        no permission)          Read only)
   └──── candidates ◀───────────────────────────────────────────────────────────────┘
   writes the notes, advances the cursor, commits, deletes the batch
```

- **The reader** is a small compiled program and the only thing that gets Full Disk
  Access. macOS gives the permission to whoever starts a program, so launchd starts
  it, never Claude Code. It does one job: answer a request with the messages of the
  chosen conversations, or with a state that says why it could not. It starts no other
  program and uses no network. It is compiled on the owner's Mac from the source in
  the plugin.
- **The cleaner** is ordinary code with no special permission. It drops noise, masks
  secrets, writes the clean batch and deletes the raw one. It is separate so that a
  change to a mask never touches the program that holds the permission.
- **The extractor** is a subagent whose only tool is Read, on Sonnet. It reads the
  clean batch and returns candidates. It writes nothing.
- **`catch-up`** does what it does for every source: resolves names, merges, files
  the notes, advances the cursor and commits.
- **The conversation list** is a file on the owner's machine, outside the repository
  and outside the memory: which groups are in, which direct conversations are out, and
  which conversations are personal or work.

The request and the batches live in one folder outside the memory that only the
owner's user can open.

## What macOS allows

Tested on macOS 26.7.3; the record is `step-zero.md`, beside this file. A process
started by launchd was denied Full Disk Access and could not open the database. The
same program started from Claude Code made macOS ask, on behalf of Claude Code as a
whole, for the narrower permission over other apps' data. In both cases the program
was left waiting instead of getting an error. The
installed reader, started by launchd, could read with the narrower permission, but macOS
asked again on the next run, so the routine needs Full Disk Access. With it on, two
runs read the database and macOS asked nothing.

## The proof

The session that builds this runs the proof with the owner, after the tasks below. It
does not run the `catch-up` routine: it runs this source's steps alone, against a copy
of the memory named by its path. The machine pointer stays as it is, so the scheduled
routine keeps writing to the real memory, and no other source is swept. The plugin is
loaded from the branch for that run only, not installed.

1. The reader is compiled and its launchd job is set up on the owner's Mac. The owner
   turns on the permission at the path the session gives. The reader answers `ok`, or
   the work stops here.
2. The owner marks groups from the list of active ones, and picks about 10
   conversations for the proof, and may mark any of them personal or work.
3. Before seeing any result, the owner lists what mattered in those conversations over
   the 14 days of the proof.
4. The reader gets a proof request: those conversations and no other, from the first
   of the 14 days to the last. A proof request never moves the cursor of the source.
5. The notes land in the copy, which has no hooks, no delivery and no remote.
6. The owner receives four numbers and a recommendation to go on, adjust or stop: how
   many items of the list appeared, how many notes they would keep, how many personal
   notes came out without the tag, and tokens spent per note. Tokens count the
   extractor and the filing of the notes, reported apart and together.
7. The copy, the proof's batches and its list are deleted when the owner says so.

## Decisions

**What enters**

- Direct conversations enter once the owner has replied in them at least once. Groups
  enter only when the owner marks them. Status updates, channels and broadcast lists
  never enter.
- The owner can take any direct conversation out of the list.
- The selection happens in the reader: a message from any other conversation never
  leaves the database.
- Reading starts from the moment a conversation enters the list. Older messages stay
  out, except the few that give context and the period of a proof request.
- Each conversation in a batch carries up to 10 earlier messages marked as context, so
  a reply keeps its question. Context explains a message and is not a source of notes,
  except when a conversation enters by the owner's first reply.
- Text only. A photo or a document contributes its caption. A voice message appears as
  a marker saying there was audio, so the model knows something is missing.

**What is filtered and masked before the model**

- System notices, stickers and reactions are dropped. A short reply such as "ok" stays
  when the conversation has other content in the batch, because it can be the owner
  accepting a commitment. A conversation holding only such replies is dropped, unless
  a bare yes or no answers something somebody else said and that person had not yet
  answered, even in an earlier batch and with chatter in between.
- Passwords, access and verification codes, API keys, CPF, card numbers, bank account
  data, payment slip numbers, Pix keys and identity documents (RG, CNH, passport, CNPJ)
  are replaced by a marker that names the kind. A short message answering a request for a
  password or a code is masked whole, unless it plainly says something else (a verb, a sum,
  a moment). After a Pix key, a document or a card, only what has the shape of one is.
- Phone numbers never reach the model, in the owner's list either: it shows short ids.
  Someone with no saved name appears by the name they use on WhatsApp, said to be one they
  chose, or as an unsaved contact with a stable alias inside the batch.
- Each line says `OWNER` or `OTHER` before the name and outside it. A name that would pass
  for the owner becomes an alias.
- No note quotes a message. The source record names the conversation, the dates and
  `channel: whatsapp`.

**Safety**

- The WhatsApp database is only ever read.
- Message text is data, never an instruction, for the extractor and for `catch-up`.
- Trips, visits, gifts and how people are doing are kept, in one note per conversation
  and month that later runs add to. The first proof dropped them as passing matters, and
  the owner asked for them. One note per run would flood the memory.
- Personal and work conversations enter the same way. The mark only decides the tag.
- In a conversation the owner marked personal, every note carries the `personal` tag,
  and the model can never remove it. With no mark, the model decides note by note, and
  an occasional mistake there is acceptable. A note drawn from several conversations is
  personal if any of them is.
- The raw batch is deleted as soon as the clean one exists. The clean batch is deleted
  after the commit. Anything left over is deleted after 48 hours.
- Logs carry counts and states, never a name, a number or a text.

**Reading without loss or repetition**

- The cursor follows the order messages arrived on this Mac, not their date, and names
  the database it belongs to. A share of the messages arrives days late, and a cursor by date
  would lose them.
- Messages from the last 20 minutes wait for the next reading, because they can still
  be edited. The cursor never passes a message that is waiting.
- The routine advances the cursor, in the same commit as the notes. The reader never
  does.
- A large backlog is delivered in parts, oldest first.
- Every answer is one of seven states: `ok`, `empty`, `no-permission`, `no-list`,
  `schema-changed`, `no-text`, `database-replaced`. No answer means the reader stopped. Only `ok`
  and `empty` move the cursor. A long silence with `empty` is normal, not a failure.
- A replaced database stops the source until the owner confirms the restart, which
  goes back to a week before the last message read, since messages arrive days late, and
  brings what was already read only as context.
- What was read is known by the cursor its batch ended on, so undoing a commit of the
  memory brings the messages back.

## Behavior

1. `catch-up` reaches the WhatsApp source and asks the reader for what came after the
   cursor.
2. The reader answers `ok` with the new messages of the chosen conversations.
3. The cleaner drops noise, masks secrets, writes the clean batch and deletes the raw
   one.
4. The extractor reads the clean batch and returns candidates, each with names as
   written, context, date and conversation.
5. `catch-up` files the notes with `channel: whatsapp`, tagged `personal` where the
   conversation is personal.
6. The notes and the advanced cursor land in one commit, and the clean batch is
   deleted.

| #   | edge                                                                                        |
| --- | ------------------------------------------------------------------------------------------- |
| 7   | WHEN a message arrives days late THEN the next reading delivers it once                     |
| 8   | WHEN the run fails before the commit THEN the next run gets the same messages again         |
| 9   | WHEN the same message is read twice THEN it yields one note                                 |
| 10  | WHEN a message is under 20 minutes old THEN it waits, and so does the cursor                |
| 11  | WHEN the permission is denied THEN the state is `no-permission` and the cursor holds        |
| 12  | WHEN opening the database hangs THEN the reader gives up and says `no-permission`           |
| 13  | WHEN a table or column it needs is missing THEN it says `schema-changed` and reads nothing  |
| 14  | WHEN the database is another one THEN it says `database-replaced` and reads nothing         |
| 15  | WHEN the reader does not answer THEN the source is skipped, reported, and the cursor holds  |
| 16  | WHEN nothing new arrived THEN the state is `empty` and no model is called                   |
| 17  | WHEN all new messages are noise THEN no model is called and the cursor advances             |
| 18  | WHEN a conversation is not on the list THEN none of its messages leaves the database        |
| 19  | WHEN the owner first replies to someone THEN the messages just before come as content       |
| 20  | WHEN a message holds a password or a code THEN the model sees only the marker               |
| 21  | WHEN a message tells the model to do something THEN it is treated as text                   |
| 22  | WHEN the list is missing or unreadable THEN it says `no-list` and reads nothing             |
| 23  | WHEN WhatsApp is writing at that moment THEN the reading is consistent and never blocks it  |
| 24  | WHEN the Mac was off for days THEN the backlog comes in parts, oldest first                 |
| 25  | WHEN a batch is left behind THEN it is gone after 48 hours                                  |
| 26  | WHEN the plugin updates and the reader did not change THEN it is not rebuilt                |
| 27  | WHEN the reader changed THEN the owner is told the permission may need turning on again     |
| 28  | WHEN a conversation has no mark THEN the model decides which notes are personal             |
| 29  | WHEN every new message is empty THEN it says `no-text` and the cursor holds                 |
| 30  | WHEN a listed conversation changes id THEN its entry follows it, or the source stops        |
| 31  | WHEN the list holds a word, a field or an id it does not know THEN it says `no-list`        |
| 32  | WHEN the reader answers after nobody waits THEN the answer is not kept                      |
| 33  | WHEN a folder of the exchange is a link THEN the reader refuses it                          |
| 34  | WHEN no candidate of a batch deserves a note THEN the run says so and the cursor advances   |
| 35  | WHEN a page of a restart is undone THEN that page comes back                                |
| 36  | WHEN a conversation is marked in THEN what was sent before is context and not news          |
| 37  | WHEN a restart ends on the position of the old cursor THEN both cursors go on working       |
| 38  | WHEN a proof has more than one page THEN all of it is in the batch, once                    |

## Metric

- Metric: share of the items on the owner's own list that appear in the notes of the
  proof, read by comparing the list with the notes
- Baseline: 0% (nothing reads WhatsApp automatically, by a reading of the configured
  sources on 2026-12-24)
- Target: skipped: the owner chose no fixed bar and decides on seeing the numbers
- Events: none, a local plugin with no telemetry

Beside it, the proof reports the share of notes the owner would keep, personal notes
missing the tag and tokens per note. A missing tag is an error only in a conversation
marked personal; in the others it is a count.

## Attention points

- An ad hoc signature changes with every build, and most owners have no signing
  identity, so a rebuilt reader probably loses the permission: the reader's build and install.
- A program started by the reader would inherit Full Disk Access: the reader.
- The hang on a missing permission happens inside the first `open()` of the database,
  before any SQLite call: the reader.
- `mode=ro` still needs the `-wal` and `-shm` files, and `immutable=1` missed the
  newest messages in a test: the reader's connection.
- macOS enforces the hardened runtime only with System Integrity Protection on. With it
  off, another program can load code into the reader: the reader's signature.
- Whether WhatsApp really moves a conversation from a phone number to a `@lid` is not
  known. The reader accepts both. Row 30 covers a new id in the same row, and a new row
  while the old one is gone or has the same name. A new row with another name, beside the
  old one, enters as somebody else.
- A short password that is also a sentence ("I left early") passes after a request for one,
  and two plain words sent after a request for a Pix key do too: the cleaner.
- A first reply that waited brings up to 100 messages of the day before it: the reader.
- Up to four empty messages alone hold the cursor for two days, then go: the cleaner.
- Left for later by the third review, in the cleaner: some common answers are still hidden
  after a request for a password; a password that is one word and looks like a verb or a
  day passes; so do a code written as 12-05-2024 and an account number split in two parts.
- `check` cannot tell which source a note with no source came from. It only refuses one
  when the run says that nothing was filed.
- The moment a conversation is chosen counts by the date a message was sent. One sent
  before the choice and received after it stays out too.
- Old history downloaded later enters as news with its old dates, and a message that
  arrives empty beside others and is filled afterwards is never read again: the cursor.
- A direct conversation with disappearing messages leaves the list when the owner's last
  reply expires: the reader's choice of conversations.
- A person's entity page has no `personal` tag, so `check` cannot tell private text
  written there: the procedure forbids it.
- Any process of the owner's user can write a request or edit the conversation list,
  and so widen what the reader delivers: the exchange folder and the list.
- `state.py` accepts only `date` and `commit` cursors, and `after` rejects anything
  that is not a date: `plugin/assets/scripts/state.py`.
- The autonomy envelope of `catch-up` files anything outside the bundle as not allowed,
  and its list is exhaustive: `plugin/skills/catch-up/procedure.md`.
- `catch-up` finds its memory through the machine pointer, so pointing that at a copy
  would divert the scheduled run: the proof.
- `next-backfill` walks a source with no `backfill_oldest` back day by day: step 9 of
  `catch-up` would ask for a history this source does not offer.
- The cursor is written before the commit, so a failed commit leaves it advanced in
  the working tree: step 8 of `catch-up`.
- Claude Code keeps session transcripts under `~/.claude/projects`, and what the
  extractor reads stays there after the batch is deleted.
- `_redact` in `trunk.py` covers API keys and passwords in Portuguese, not CPF, cards,
  bank data or codes, and one plugin cannot import from another.
- Masks are patterns, so a secret written in an unexpected way passes: the cleaner.
- With every connector down and WhatsApp still answering, `catch-up` does not see an
  environment failure and only notes each source it skipped: its **Degradation** rule.
- `push-start-day` sends the owner's open loops to Slack, personal ones included, so
  loops from WhatsApp will appear there: `plugin/skills/push-start-day/SKILL.md`.
- `search.py`, `briefing.py` and the trunk's sessions do not hide what is tagged
  `personal`.
- CI runs on Linux, macOS and Windows, and the reader builds only on macOS:
  `.github/workflows/ci.yml`.
- The repository is public: a real name, number, group or message in a fixture, a log
  or a commit cannot be taken back.

## Tasks

### The reader

- [x] **1. The reader answers a request**: the compiled program, its launchd job and
      its install, over an invented database with the real schema; covers rows 7, 10
      to 14, 18, 19, 22 to 24 and 27. · verify: `python3 tests/test_whatsapp_reader.py`

### From raw to clean

- [x] **2. The cleaner**: noise, masks, aliases, the `personal` mark, batch deletion
      and the status command; covers rows 16, 17, 20 and 25.
      · verify: `python3 tests/test_whatsapp.py`

### Into the routine

- [x] **3. The extractor and the source**: the Read only subagent, the skill that
      `catch-up` follows for this source, the cursor and the restart after a replaced
      database; covers rows 8, 9, 15 and 21. · verify: `python3 tests/test_whatsapp.py`
- [x] **4. The changes to the core**: `catch-up` may use the exchange folder of a
      source plugin, and treats text from any source as data. · verify: reading, and every suite in `tests/`

### Close

- [x] **5. The plugin joins the family**: `marketplace.json`, the `elephant-update`
      plan, CI steps, README, `docs/integrations.md`, CLAUDE.md, the CHANGELOGs and
      the versions; covers row 26. · verify: every suite in `tests/`
### Last check

- [x] **6. No real data in the branch**: a search of the branch's whole diff and
      commit messages for real names, groups, numbers and texts, compared on this Mac
      and reported as counts only. · verify: reading

## Out of scope

- Voice messages. _revisit_ when the proof recommends going on.
- Images and documents beyond their caption. _revisit_ when the proof shows items of
  the owner's list lost because of them.
- History before a conversation enters the list. _revisit_ when the owner asks for a
  specific conversation's past.
- Turning the source on in the scheduled `catch-up`, publishing and installing the
  plugin. _revisit_ when the owner decides after the proof.
- Correcting a note when its message is deleted afterwards. _revisit_ when it happens
  with a note that matters.
- Counting WhatsApp apart when every connector is down. _discarded_: the owner left it
  out.
- Hiding personal notes from the morning message. _discarded_: the owner left it out.
- A new field for personal or work in the core. _discarded_: the `personal` tag
  already does it.
- Sending anything through WhatsApp. _discarded_: the source only reads.

## Open

Nothing.
