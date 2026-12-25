# Changelog: elephant-whatsapp

Notable changes to the **`elephant-whatsapp`** plugin. The other plugins of this
marketplace have their own changelogs and version independently, so a gap between the
numbers is expected.

Its tag namespace is `whatsapp-v0.1.0-beta.N`. A section is dated by the day its tag is
cut, which is the day it lands on `main`.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.0-beta.1] - 2026-12-24

The memory took in Slack and meetings every hour and nothing of WhatsApp, where much of
what the owner decides and promises is said. Two measurements shaped the plugin. A
program started from Claude Code made macOS ask to open other apps' data to Claude Code
as a whole, so the reader is a program of its own that launchd starts. And part of the
messages reached the Mac days after their date, so a cursor by date would have lost them:
the cursor follows the order of arrival.

A review before the release tried to break it with invented conversations, and did. A
library loaded into the reader ran inside it. A group member whose profile name was
`me (the owner)` had the extractor record, three times out of three, that the owner took
on a fine. A phone number before a comma, a card beside its date and a password sent as
two words went through the masks. A "sim" was lost when it came a run after its question.
What is below is how it works after that.

### Added

- **The reader** (`assets/reader/reader.c`), compiled on the owner's Mac and the only
  thing that needs Full Disk Access. It takes no arguments, starts no program, opens no
  connection, and answers with the chosen conversations or with a state that says why
  not. A missing permission can hang the first read instead of failing it, so it gives
  up on its own after 20 seconds.
  It is signed with the hardened runtime, so a library another program injects does not
  load while the Mac has System Integrity Protection on, as it comes; it refuses a link in the place of any of its folders; and it
  deletes only files named as its own.
- **The masks and the noise filter** (`assets/scripts/whatsapp.py`), outside the reader
  so that changing one never costs the permission. A secret sent alone, right after
  someone asked for it, is masked too, and a short answer to a request for a password or a
  code is masked whole. A first version did that after a Pix key, a door key or a card as
  well, and hid "I paid this morning" and "I left it at the door".
- **Who is speaking is said outside the name.** Each line of a batch starts with `OWNER`
  or `OTHER`, a name goes between quotes, and one that would pass for the owner is
  replaced by an alias. With this, the extractor was fooled in none of three runs, one of
  the names being the owner's own.
- **Nothing is lost between two runs.** A yes is kept while the question it answers is
  among the last ten messages, whatever thanks came between. A first reply brings its
  question along even when it was still waiting its 20 minutes. Undoing a commit of the
  memory brings its messages back, since what was read is known by cursor.
- **A replaced database is noticed** even when it is an older backup that has since grown
  past the cursor, by the last messages the cursor stood on. `restart --cursor` finds the
  day to start from by itself and keeps to it until its last page.
- **A conversation keeps its entry in the owner's list if WhatsApp changes its id**, by
  the row it has in the database. When there is no row to follow, or a new conversation has
  the name of one the owner took out, the source stops and asks.
- **`no-text`**, the state for messages that arrive and are all empty: the text moved
  somewhere else, and an advancing cursor would have hidden it.
- **`/elephant-whatsapp:source`**, the procedure `catch-up` follows for this source and
  the owner's setup, with `whatsapp-extractor`, a subagent whose only tool is Read.
- **The note of the month.** The first proof kept work and money and dropped trips,
  visits and gifts as passing matters, which the owner had listed as important. A
  conversation that touches private life now has one note per month, and each run adds
  to it.
- **`check`**, which reads what is not committed yet and names any note with the
  `personal` tag missing, a quoted message, whole or in part, a value such as a phone
  number, or a conversation filed as the owner's own words. It follows a loop to the fact
  it came from. Finding no note at all is a problem, unless the run says that no candidate
  deserved one.
