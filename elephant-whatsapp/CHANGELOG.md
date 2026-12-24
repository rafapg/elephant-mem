# Changelog: elephant-whatsapp

Notable changes to the **`elephant-whatsapp`** plugin. The other plugins of this
marketplace have their own changelogs and version independently, so a gap between the
numbers is expected.

Its tag namespace is `whatsapp-v0.1.0-beta.N`. A section is dated by the day its tag is
cut, which is the day it lands on `main`.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.0-beta.1] - Unreleased

The memory took in Slack and meetings every hour and nothing of WhatsApp, where much of
what the owner decides and promises is said. Two measurements shaped the plugin. A
program started from Claude Code made macOS ask to open other apps' data to Claude Code
as a whole, so the reader is a program of its own that launchd starts. And part of the
messages reached the Mac days after their date, so a cursor by date would have lost them:
the cursor follows the order of arrival.

### Added

- **The reader** (`assets/reader/reader.c`), compiled on the owner's Mac and the only
  thing that needs Full Disk Access. It takes no arguments, starts no program, opens no
  connection, and answers with the chosen conversations or with a state that says why
  not. A missing permission can hang the first read instead of failing it, so it gives
  up on its own after 20 seconds.
- **The masks and the noise filter** (`assets/scripts/whatsapp.py`), outside the reader
  so that changing one never costs the permission. A secret sent alone, right after
  someone asked for it, is masked too.
- **`/elephant-whatsapp:source`**, the procedure `catch-up` follows for this source and
  the owner's setup, with `whatsapp-extractor`, a subagent whose only tool is Read.
- **The note of the month.** The first proof kept work and money and dropped trips,
  visits and gifts as passing matters, which the owner had listed as important. A
  conversation that touches private life now has one note per month, and each run adds
  to it.
- **`check`**, which reads the notes of a batch before the commit and names any with the
  `personal` tag missing, a quoted message or a value the masks catch.
