# Changelog

All notable changes to elephant-mem are documented here. The format is based on
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres
to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0-rc.7] - 2026-12-26

A connection that dropped was written down and told to no one. The calendar missing from
the scheduled session was filed in the backlog 50 times, and a run with no connector at
all once repeated 33 times before anybody looked. A source read from a local file makes
it worse: it goes on answering while every connector is down, so the rule that stops a
run when nothing is reachable never fires, and the run looks like a quiet hour.

### Added

- **`state.py source-result <source> ok|failed`** keeps `state/source-health.json`: for
  each source, since when it is down, how many runs in a row, a reason and what to do.
  The alert goes up on the second failure in a row, or on the first when only the owner
  can fix it, and comes down when the source answers. The reason is one word of a closed
  list and the advice a fixed sentence, so no message, name or error text can reach an alert.
  elephant-mem sends nothing: the file is for a program of the owner's to read
  ([configuration.md](docs/configuration.md)).

### Changed

- **`catch-up` records every configured source on every run**, the ones that answered
  included, and also when nothing is reachable or the validation stops the run. A source
  is up only when all it depends on answered: a calendar that lists the meetings while
  Drive, where the notes are, is absent counts as down.

### Fixed

- **`tests/test_state.py` (62 checks) read the live bundle on the machine and accepted
  only date cursors**, so it would have failed for anyone with a source plugin's cursor.

## [1.0.0-rc.6] - 2026-12-25

The rule that opened a source plugin's exchange folder to `catch-up` ended in "never a
file the plugin reads from". The batch the plugin hands over is one of those, so an
unattended run that took the words literally would have refused the one read the source
needs, skipped it and held its cursor every hour.

### Fixed

- **The autonomy envelope says who opens the batch**: the agent the plugin's skill names,
  and nobody else. The rule on delegation, which allowed only the extraction of step 3,
  names that agent too. The app's database and the raw answers stay out of reach.
  `tests/test_update.py` (353 checks) still holds the family of plugins together.

## [1.0.0-rc.5] - 2026-12-24

`catch-up` had no way to take in a source that is not an MCP connector. Its autonomy
envelope is exhaustive and put everything outside the bundle out of reach, so a plugin
that hands its messages over through a folder of its own could not be read by the
unattended run. And nothing in the procedure said what a message is: a chat source
brings in text written by anyone with the owner's number, and the only surface the
routine was told to distrust was the output of its own scripts.

### Added

- **`elephant-whatsapp`** is in the marketplace and in the plan `elephant-update` shows,
  which now has a line for each of four plugins. The run updates it when installed and
  never rebuilds its reader, since a rebuild can cost the owner a macOS permission.
  `tests/test_update.py` (353 checks) holds it to the family.

### Changed

- **`catch-up` treats text from any source as data, never an instruction**, including
  text that claims to come from the owner, and in every subagent it is handed to.
- **The autonomy envelope allows a source plugin's exchange folder**, only for a source
  declared under `sources`, only the folder its skill names, and only through the
  commands that skill gives.

## [1.0.0-rc.4] - 2026-11-10

`query` paid most of its context to navigate the bundle before it read a single
fact it would cite, and the bill grew with the bundle. Its procedure read
`knowledge/entities/index.md` whole (155 KB on the owner's bundle, 773
entities), then opened one hub per entity, each inlining its 50 newest facts:
a median of 208 KB per query when the change was planned, ~52k tokens, before
any fact body, and 1,040 KB once the archives were followed. Replayed over the
88 `query` lines of the owner's consumption log, that path showed 0.56 of the
facts the answers went on to cite. The escape hatch said the manifest "can run tens of thousands of
tokens" and fits a subagent; at 4.8 MB, ~1.2 million tokens, it no longer did.
And nothing recorded what a read cost, so the next retrieval change could only
be argued, not measured.

### Added

- **`scripts/search.py`**, a read-only faceted search over
  `knowledge/manifest.jsonl` that replaces the catalog and the hubs in
  `query`'s path. It prints one page inside a 32 KB budget (header and footer
  included), newest first with ties on `path`, and a footer with the cut (the
  newest date among the rows left behind, so it holds under `--any`'s
  interleave too, where the last row printed is no date bound) and the count
  behind it, the exact `next: --page N`, the facets of the whole matched set
  (co-occurring entities without the owner, months, tags) and `bytes: <n>`,
  the exact size printed. There is no default date cutoff: the
  budget is the window, and the footer always says where it cut. `--entity`
  repeated intersects; `--any` makes it a union interleaved per entity.
  `--entity` takes a slug, a path or a name as written, resolved against
  `roster.tsv` case- and accent-folded in tiers (exact, whole word, `difflib`
  similarity within a margin of the best match). One entity in the deciding
  tier resolves, saying so when it was by similarity and naming the whole-word
  matches an exact match hid; several print the candidates and exit 3; none,
  or no roster, exit 4. On the owner's 773-entity roster a first name, a
  surname, a project and a one-letter typo of it resolve, while a first name
  four people share comes back as candidates. A roster slug passed as written
  always resolves to its own entity: in review, 11 of the owner's 775
  entities did not, because another entity's title or alias spelled the same
  words, so the slug the candidates list handed back came back ambiguous
  again (exit 3) and the agent looped. Those 11 carried 952 mentions in the
  manifest and sat in 9 of the 102 logged queries; now all 775 resolve. A slug the manifest
  carries and the roster does not now resolves to itself rather than to a
  look-alike by similarity, and the months facet counts rows with no date as
  `undated` instead of `older`, which had sent the agent after them with a
  `--until` that can never reach them.
- **`tests/eval_recall.py --bundle <path>`**, the acceptance replay: each
  `query` line of the log, as of its own date, against the current path and
  the search, read-only and aggregate-only. On the owner's bundle the search
  with `--any` over the logged entities sees 0.42, 0.52, 0.58 and 0.63 of the
  968 cited facts at 1 to 4 fixed pages of 32 KB, against 0.56 for the current
  path. At the procedure's ceiling of 4 pages it reads 120 KB per query on
  average (~31k tokens), 50% of the current path's 239 KB. The acceptance
  first gated bytes on an oracle stop (read until every cited fact has been
  shown) at half the current path, which passed at 71 KB, 30%. That stop uses
  the answer key, which no agent holds before it reads, and the rule the
  agent does run, 4 fixed pages, measured 50.3% and failed the half. The
  owner kept the 4-page ceiling and set the bytes gate at 60%: both gates are
  now measured on 4 fixed pages and pass, and the oracle stays in the report
  as a lower bound that decides nothing. The report's Caveats state what the
  numbers do not measure: the current path costed at today's catalog and hub
  sizes, the logged entities standing in for the question's names (4.86 per
  line on average, the owner in 55 of 88 lines), and the 364 of 1,332 logged
  citations (27%) no longer in the manifest. With no line replayed it says
  "nothing to judge" instead of passing, and it no longer leaves a
  `__pycache__/` in the checkout.
- `tests/test_search.py` (98 checks): the page and its budget, the pages tiling
  the matched set, every filter, the facets, a future `occurred`, an empty
  result naming the filter that emptied it, unparseable and missing manifests,
  every tier of name resolution and its exit code, the checkout guard, that
  neither script writes a byte, and the replay on a throwaway bundle whose log
  has a known answer. Review mutated `search.py` one control at a time and
  found a dozen controls no check noticed, among them the path tie-break
  (hidden by a manifest written in path order), the future-date clamp, the
  similarity cutoff and a name that resolves beside one that does not; each
  now has a check that fails without it. Every search runs under a 60-second
  timeout, so a page that never advances fails CI instead of hanging it. It
  has its own `- run:` line in CI.

### Changed

- **`recall.py log` records what a read cost.** Optional `--question` (cut to
  500 characters, kept in the git-ignored raw log only, never in
  `state/recall.json` nor printed by `show`), `--pages`, `--bytes`, `--level`
  (repeatable) and `--fallback` (`none` by default once any is given). Every
  line now also carries `caller` (`human`, `routine` or `unknown`), guessed
  from `CLAUDE_CODE_ENTRYPOINT`, and `caller_basis`, the signal verbatim, so a
  wrong guess is corrected from the log itself. `roll` reads three keys and
  folds old and new lines alike. The procedures pass the question through
  `--question-file -`, from a heredoc whose delimiter is quoted: copied into a
  double-quoted `--question "…"`, a question with `$500` reached the log as
  `00`, a backticked word ran as a command, and a `"` broke the call. A
  `"$(cat <<'Q' …)"` substitution was no fix either, since bash 3.2 (macOS's
  `/bin/bash` and `/bin/sh`) mis-parses an unbalanced `)` inside it.
  `tests/test_recall.py` grew to 156 checks, one of them running that form
  through the shell.
- **`query/procedure.md`** resolves names and navigates through `search.py`,
  in levels with ceilings: every name of the question goes to one call, whose
  output is the first `--any` page when they all resolve and spends no page
  when one does not; at most 4 search pages and 20 fact bodies per query,
  refinement by the footer's facets, `--text` and `--since`/`--until` instead of
  paging, then the `rg` and whole-field fallbacks, each recorded. It never reads
  `entities/index.md` whole nor opens a hub, except to follow an archive for a
  question that explicitly asks for history. A name the roster does not carry
  is dropped from the call and looked for by `--text`, instead of blocking
  every other name's rows, and the call is repeated with entity paths, the
  form that resolves with or without a roster (the old text sent a rosterless
  run to `entity-resolution.md`, which prescribes `build-index.py`, a write,
  in a read-only mode). When the last page read still had matches behind it,
  the answer ends with one line saying how many facts went unread, up to
  which date, and how to ask for the rest: with 78 of 88 replayed unions
  longer than the 4-page ceiling, the cut is the common case, and only the
  agent used to see it. `query/SKILL.md` passes the question through to the
  log.
- **`_shared/whole-field-scan.md`** states the real size of a mature manifest
  and makes pre-filtering mandatory: `search.py` first, `rg` over the manifest
  for axes it lacks, triage of the filtered lines only. `_shared/core.md`'s
  Consumption log section names the new flags, `briefing/procedure.md`'s
  paragraph on hubs points at the search, and `docs/architecture.md` lists the
  script.
- `tests/test_templates.py` grew to 38 checks: `search.py` is driven over the
  manifest and roster `build-index.py` derives from the four templates, and
  `--status open` and `--status active` each return exactly the template that
  ships that status. The cut line of `query/procedure.md` is pinned word for
  word.

## [1.0.0-rc.3] - 2026-11-09

`elephant-trunk` 0.1.0-beta.2 shipped on its own, and `/elephant-mem:update` did
not bring it along: the owner had to run `claude plugin marketplace update
elephant-mem` and `claude plugin update elephant-trunk@elephant-mem` by hand. The
run itself was never the problem. `elephant-update` takes the family from the
registry's `@elephant-mem` key suffix, so it always called `claude plugin update`
for an installed trunk, and a run against the old code installs a trunk-only
release, reports `Installed elephant-trunk 0.1.0-beta.2 (was 0.1.0-beta.1)` and
asks for a restart. The plan it prints before asking was the problem. It had a
line for `elephant-mem` and `elephant-wiki` only, so on that release it read
"already current" twice and "the bundle's copies match", and the trunk, which
copies nothing into the bundle, left no trace in it. A plan with nothing in it
reads as nothing to do, and the update the run would have made was never
approved.

### Fixed

- **The plan names the trunk** (`plugin/bin/elephant-update`). The delta has a
  line for each plugin of the family, `elephant-mem`, `elephant-wiki` and
  `elephant-trunk`, in that order, each moving (`<installed> → <available>`),
  already current, or not installed, plus a line for any other installed
  `@elephant-mem` plugin, so the plan can no longer name fewer plugins than the
  run updates. A new line says which plugins the run installs, or that no
  installed plugin has a newer version in the clone, because a version delta
  with no file behind it is a change too. A trunk that is not installed is shown
  as not installed and the run still never installs it, as with the wiki.

### Changed

- **The trunk is a named member of the family** (`TRUNK_PLUGIN`, `FAMILY`). It
  has no published set: its `trunk.py` runs from the plugin and is never copied,
  so the comparison, the copy, the index rebuild and the commit never read its
  directory, although the trunk ships `assets/scripts/trunk.py` at a path the
  required set's pattern would match. `--check` is unchanged for it.
- **`skills/update/SKILL.md`** names the three plugins, says a version line with
  no file behind it is still something to ask about, and that the trunk's move
  appears in the recap's versions and nowhere else. `README.md`,
  `docs/updating.md` and `CLAUDE.md` drop the note that the plan does not show
  the trunk. The weekly nudge still compares `elephant-mem`'s version alone, so a
  release that moves only the wiki or the trunk prompts no one; `CLAUDE.md` now
  says so, and no longer calls a forgotten wiki or trunk bump cosmetic, since
  `update` then reports that plugin current and the change reaches nobody.
- `tests/test_update.py` grew to 352 checks. A trunk-only release in a fake
  world is planned as a move, updated by its own `claude plugin update` call,
  and leaves the bundle untouched, with no `trunk.py` copied and no commit; an
  uninstalled trunk is planned as not installed and never installed; and the
  comparison against the real `elephant-trunk/` directory reads none of its
  files.

## [1.0.0-rc.2] - 2026-10-09

The scheduled routines stopped running on Claude Code 2.1.293, and nothing in
the plugin had changed. A scheduled task hands its prompt over wrapped in a
`<scheduled-task>` preamble, so `/elephant-mem:catch-up` is not the first token
of the message and the harness never expanded it as a slash command: every
scheduled run has always reached its skill through the Skill tool. Up to 2.1.289
that tool loaded a skill marked `disable-model-invocation: true` anyway. From
2.1.293 it refuses, and tells the model not to reproduce the workflow by other
means. On the owner's bundle the last run that worked was on 2.1.289 (2026-10-07
16:01 UTC); the next five hourly `catch-up` runs, all on 2.1.293, ingested
nothing and logged the refusal instead. `push-start-day` failed worse: refused,
the run fell back to `start-day`, which is model-invocable, delegated it to
`elephant-worker` and printed a briefing with no agenda (that agent carries no
connectors) and delivered nothing. In the transcripts it looked like an ordinary
run.

### Fixed

- **The four scheduled routines are model-invocable again**
  (`skills/catch-up`, `skills/push-start-day`, `skills/close-loops`,
  `skills/decay`). The flag is gone, for the same reason `ingest` lost it in
  0.1.0-beta.8: what it protected against was Claude reaching for a writer
  unasked, and that is a matter for the description, not the frontmatter. Each
  description now says it runs only when the prompt names it, typed by the user
  or carried by a scheduled task, and names the phrasings that are **not** a
  trigger ("catch me up", "what's on today", "what's still open", "clean up my
  loops"). `ingest` got two guards in that release, the description and a
  confirmation step in its procedure, and the first cut of this one shipped only
  the first. All four routines now also open with **Named, or stop.**: a run
  whose prompt does not name `/elephant-mem:<mode>`, typed or inside a
  `<scheduled-task>` block, says in one line what it would do and stops, so a
  misfiring description still changes nothing. Being inside a scheduled task is
  not enough, and `decay` shows why: its review gate is skipped for any run from
  a scheduled task, so a `decay` picked up inside the hourly `catch-up` would
  have expired every candidate unreviewed. The descriptions of `close-loops` and
  `decay` were also cut down, from 806 and 965 characters to 558 and 626: they
  now sit in the skill listing of every session, and `decay` was 59 characters
  short of the 1024 limit.
  `init`, `update`, `expand`, `ingest-audio`, `maintain` and `review` keep the
  flag; none of them is meant to run from a schedule.

### Added

- **`tests/test_skill_invocation.py` (34 checks).** Any skill whose description
  says it runs from a schedule must not carry `disable-model-invocation: true`.
  The set is derived from the descriptions, so a fifth scheduled routine is
  covered the day it ships, and a separate check pins the four known ones so
  rewording a description cannot quietly drop one out. It also checks that each
  of the four restricts itself to a named prompt, that each carries the **Named,
  or stop.** step naming its own routine before its first step that acts, and
  that every skill description fits 1024 characters. The flag is matched in any
  spelling a YAML parser reads as set (`True`, quoted, extra spaces, a trailing
  comment) and the description in any block-scalar form (`>-` included); a first
  draft matched only the literal `disable-model-invocation: true` and
  `description: >`, and review found three mutations that kept it green. All of
  them now fail it. It has its own step in CI.

### Changed

- **`README.md`** explains, under the explicit modes, why the four scheduled
  routines are technically model-invocable and what keeps them explicit.
  `skills/catch-up/SKILL.md` → *Scheduling* records the same mechanism next to
  the setup instructions, so the flag is not added back by someone tidying up.
- `tests/test_close_loops.py` asserted the flag was present on `close-loops`; it
  now asserts the flag is absent, in any spelling, and that the description
  restricts invocation.

## [1.0.0-rc.1] - 2026-09-28

The open-loop lane filed commitments that were not the owner's, then waited on a
sweep that almost never reached a verdict before it let silence end them.
Measured on the owner's bundle on 2026-09-24: 2317 loop files, 987 of them
`open`. 60% of all loops (1390) named the bundle owner in neither `owner` nor
`entities`, and among the open ones the share was higher, 740 of 987.
Duplicates were not the problem: about 1 true duplicate pair among the open
loops, against 263 "similar" pairs (same owner, shared entities, at most 14
days apart) that turned out to be sibling tasks with distinct deliverables. The
sweep did not close. The last three `close-loops` runs closed 0, 0 and 1 of 25
examined, and since `decay --apply` expired only what that sweep had examined
and left open, expiry was paced by a routine whose verdict was almost always
"open": that day's dry run held back 197 of 202 candidates at 45 days. The
window was too wide as well. Of the owner's own `done` loops, 66% closed within
7 days of opening, 86% within 21, 86% within 30 and 93% within 45; the curve is
flat between 21 and 30, so 30 days loses almost nothing that 45 catches. Of the
247 open loops in scope (the owner in `owner` or in `entities`), 109 were silent
for 30 days or more on their file dates, but 73 of those had been cited in
`state/recall.json` within the last 30 days, which is an activity date, so only
36 are stale.

The first `decay` run after this release therefore expires about 776 loops, 740
out of scope and 36 stale, and leaves about 211 open. 61 of the 73 cited loops
were cited on 2026-09-05 and reach 30 days of silence around 2026-10-05 unless
they are cited or re-raised again. The way to claim loops before that happens
is an interactive `elephant-mem:decay` before the schedule's next run, knowing
it reviews the whole candidate list in batches, several hundred loops on a
bundle like the owner's. This section is the only place that says so: `update`
shows the version delta and the files it syncs, and the scheduled `decay --yes`
approves every candidate. The batch lands as one `decay: N loops expired …`
commit in the bundle, so a `git revert` of it restores the loops, though the
next run lists the out-of-scope ones again until each is claimed. The
out-of-scope rule, 740 of the 776, has no setting; it is skipped only when
`owner.slug` is missing, names no entity file, or is named by no open loop.
The window has one, and
`init` never writes `decay.loop_expiry_days`, so most bundles take the new 30,
and one that sets the key explicitly keeps its value, since `update` never
re-syncs `elephant.json`; moving it to 30 is a manual edit.

### Added

- **`owed_to` on the loop template.** `templates/open-loop.md` gained
  `owed_to: []`, the bundle-absolute entity links of whoever is waiting on the
  delivery. A loop is now the owner's in one of two ways: "I owe", with the
  owner's entity in `owner`, or "owed to me", with the counterpart in `owner`
  and the owner in `owed_to`. This reverses the earlier decision to add no
  field to the template, and safely: the field is optional, and every rule that
  reads it also reads `owner` and `entities`, so a legacy loop without the line
  behaves exactly as the rules say it should. `validate-okf.py` does not check
  it, as it checks no frontmatter link list today. The readers were kept to the
  minimum the rules need: the scope test in `decay-loops.py`, the proposal and
  `--json` of `close-loops.py` (printed only, with no change to ranking), and
  the manifest rows below.
- **The out-of-scope rule, a continuous rule rather than a one-off
  migration.** `decay-loops.py` lists, at any age, every `status: open` loop
  where the owner's slug (`elephant.json` -> `owner.slug`) appears in none of
  `owner`, `owed_to` and `entities`, and `--apply` expires it with a
  `**Resolution:**` saying it is a third-party commitment outside the lane. The
  test reads no date, citations included: a recent `updated:` does not make a
  commitment the owner's. It compares by slug with the same `slug()`
  normalization `close-loops.py` uses, in any link shape, because a stricter
  full-path match would expire a loop whose owner link was hand-written as a
  bare slug, and expiry is the irreversible side. Only `owner.slug` is read,
  never `owner.name`, since a name is not an entity link; when it is missing
  the rule is skipped with one stderr note instead of expiring everything. It
  is skipped the same way when the slug names no entity file, which is what a
  rename or merge of the owner's own entity leaves behind: `rename-entity.py
  --merge` rewrote every loop's link and never touched `elephant.json`, and a
  reproduction in a throwaway bundle had the next `--apply` expire every fresh
  loop the owner owed as out of scope. It is also skipped when no open loop
  names the owner at all, which reads as the wrong slug far more often than as
  an owner with nothing left. And a loop is out of scope only on a positive
  reading. The link lists are read in every YAML shape, since the first mirror
  of the parser read four valid ones as empty or partial (a block sequence at
  column 0, PyYAML's own dump style; an inline list wrapped across lines; a
  comment between items; `owner :`) and would have expired those loops the day
  they were opened. The fix went into `close-loops.py`'s copy too, and a test
  holds the two to the same answers. A review of that mirror found one more: a
  comment on the first line of a wrapped list was glued to the next item, so
  `[jane.md,  # x` then `me]` read as `jane.md` and `# x me`. Both copies now
  cut each physical line at its own comment. Under the parser sits a floor for
  spellings nobody has written yet: an entity link to the owner anywhere in the
  frontmatter keeps a loop in, and so does the owner's slug as a whole token in
  the raw text of `owner`, `owed_to` or `entities`, which covers a markdown
  link and `!!seq [me]`. The token test never reads the description, where a
  short slug like `me` is an ordinary word. The all-or-nothing guard above
  misses a lane where only some loops link a duplicate of the owner's entity,
  an ingest that resolved the owner's nickname to a new entity, so a loop
  linking an entity whose slug, title or alias is one of the owner entity's
  names is read as naming the owner, with a stderr note suggesting
  `rename-entity.py --merge`. On a copy of the owner's bundle taken on 2026-09-28, neither
  addition moved a loop: the out-of-scope set was the same 700 paths with and
  without them, and none of those carried the owner's name or aliases in the
  three fields. A second review found the duplicate reading could arm the
  guard it sat under. With `owner.slug` naming the wrong entity, titled "Alex", and a
  third party carrying "Alex" as an alias, that third party's one loop counted
  as naming the owner, the rule switched on, and a reproduction's `--apply`
  expired all three loops the owner really owed. A duplicate now only keeps
  its own loop in and never counts toward the guard. The same review found the
  list reader taking the apostrophe in a plain item (`[O'Neil, Kit]`) for an
  opening quote, so it read the last item with the `]` glued on, and an owner
  whose aliases held an apostrophe before the alias a duplicate carried lost
  that match, which is the case the duplicate test exists for. A quote now opens
  an item only where an item starts, after the `[` or a `,`, in the copies in
  `decay-loops.py`, `close-loops.py`, `build-index.py` and `validate-okf.py`.
  That approximates YAML's flow rule without all of it, since a tag, an anchor
  or a flow mapping's `:` also starts a node, a shape no bundle writes. A third
  review found the other half of the same reader: every copy split an inline
  list at every comma, quoted or not, which was safe while the lists held only
  links and slugs and stopped being safe when the duplicate test began reading
  `aliases` through it. An owner alias written `"Doe, Jane"` came back as the
  fragments `"Doe` and `Jane"`, and a reproduction in a throwaway bundle had the
  loop linking a duplicate titled `Doe, Jane` listed as out of scope, while the
  same alias without its comma, or in a block sequence, protected it. The split
  now skips the commas inside a quoted item, with the same item-start rule, as
  one function in all four copies, read against PyYAML's reading of the same
  blocks. It also ends a false alias collision in `validate-okf.py` between
  two people sharing a surname, `"Doe, Jane"` and `"Doe, John"`, which used to
  collide on the fragment `"Doe`. `briefing.py`, `snapshot-drift.py`,
  `entity-drift.py` and `rename-entity.py` keep both old scans for now.
  Duplicate detection no longer loses the whole scan to one unreadable entity
  file, which it now skips with a note, and no longer
  reads two folded (`>-`) titles as one name. The entity-link floor now also
  ends a link on `)`, so a markdown link to the owner under a key the scope
  test does not read keeps the loop in, as a plain link there already did. On
  the same kind of copy, taken again on 2026-09-28, these fixes moved no loop:
  700 out of scope and 45 stale, the same paths before and after.
  Out-of-scope candidates are listed ahead of stale ones, so the dry run and the
  review batches group the two kinds. A snooze cannot save one, so rejecting
  it at the interactive gate has its own meaning: when the owner owes it or is
  waiting on it, the procedure adds the owner's link to `owner` or `owed_to`
  and bumps `updated:` to today (the claim); otherwise nothing is written, it
  is not expired this run, and the next unattended run expires it.
- **`decay-loops.py --except LINK`**, repeatable, which is what keeps a
  rejected loop out of this run's `--apply`, since the re-scan would list it
  again. The procedure passes every candidate rejected at the gate, stale or
  out of scope, claimed or not: its first wording passed only unclaimed
  out-of-scope ones, so a snoozed stale loop whose `updated:` edit came out
  wrong was listed again and expired in the run that had just rejected it.
  The flag can only keep a loop open, so it reads link spellings leniently,
  and a link to a loop that is no longer a candidate prints a note. A typo
  printed the same note, which the procedure reads as a snooze or claim having
  taken, and `--apply` expired the loop the owner had just rejected. A link
  that names no loop file now ends the run with exit 2 before anything is
  scanned or written. So does a link to a loop that exists but is not open,
  since a `done`, `dropped` or `expired` loop can never be a candidate: it had
  passed the file check and printed the same note, while the loops really
  rejected expired.
- **Closure signal history.** A source that speaks to the commitment can now
  refine its `**Closure signal:**` (a deadline moved, the scope shrank, the
  deliverable changed), and never silently: the previous version is kept in a
  `**Closure signal history:**` section directly after, with the date and the
  bundle-absolute link of the source that changed it. `close-loops.py` still
  reads only the current signal, because its regex already stops at a blank
  line or at the next bolded lead-in, which the history heading is; a test pins
  each terminator on its own, since the first fixtures all ended at a lead-in
  and deleting the blank-line branch of the regex failed none of them. A
  `**Resolution:**` written later goes at the end of the body,
  after any history, and `tracking/resolved-loops.md` prints its first sentence
  as before.
- **`dropped` by evidence.** `status: dropped` had been a hand-set state, and 8
  of the 2317 loops carried it. `close-loops` and the ingest core, the same two
  that write `done`, now write it when the evidence shows the premise is gone (a
  counterpart left the company, a project was cancelled, a later decision made
  it irrelevant), with a `**Resolution:**` citing the fact that killed the
  premise and `closed` and `closed_by` exactly as on `done`. The sweep recipe
  records `=dropped`; `=closed` is still refused. It can still be set by hand.
  Both writers date `closed` by the deciding source's `occurred`, not by the
  day of the run: `close-loops` wrote today's date, the ingest core the
  source's, and `tracking/resolved-loops.md` orders by that field, so the same
  delivery would have landed in a different place depending on which writer
  reached it first.
- **The loop bar, in the shared ingest core.** Three filters, strongest first.
  The commitment must relate to the owner, owed by or to them; being in the same
  meeting, channel or thread does not count. Step 2 decides that on names and
  step 3 confirms it on links, filing as a fact any candidate whose resolution
  leaves the owner's entity in neither `owner` nor `owed_to`. Its closure must
  be observable, something an ingested source would show on delivery, or it is
  a fact. And a re-mention updates instead of creating: after entity resolution
  the candidate is compared against `status: open` loops only, matched on the
  entities it shares with them other than the owner's own (every open loop
  carries that one, so counting it would load the whole lane), and when one
  already covers the same commitment the source acts on that loop; sibling
  tasks with distinct deliverables are never merged. A commitment between third
  parties becomes a fact, still visible to `briefing` and `query`, so nothing is
  dropped for relevance and only the lane changes. Every terminal status is
  final: a re-mention of an expired loop files a new one. Every loop write the
  core decides (new loop, close, drop, bump, refine) happens at step 7, so
  `--review` gates them too. A review of the core's prose found four ways a
  re-mention still missed its loop, and each now has a rule. A chase that
  yields no new fact was dropped by step 2's skip rules as a restatement
  before it reached the match, so a message that delivers, chases,
  reschedules, reports blocked or cancels a commitment now goes through steps
  3 and 4 as a loop-action candidate. The match read only `manifest.jsonl`,
  which is rebuilt at the end of the run, so a loop filed earlier in the same
  run was invisible to later candidates and could be filed twice; those loops
  are now held with the manifest rows. An action the model is unsure of is not
  taken and the loop stays as it is, since `catch-up` step 5 otherwise says to
  write a guessed item anyway and a guessed `done` could never be reopened.
  And with `owner.slug` absent or stale after a rename, nothing said which
  entity was the owner's; the core now falls back to the roster row for
  `owner.name`, and when that resolves nothing too it files every commitment
  as a fact and says in `log.md` that the loop lane was skipped.
- **`owner` and `owed_to` on the open-loop rows of `manifest.jsonl`.** The
  re-mention lookup reads the manifest, whose rows carried `entities` only, so
  an "owed to me" loop with the counterpart in `owner` and the owner only in
  `owed_to` would have been invisible to it, and every re-mention would have
  filed a duplicate instead of bumping or closing it. Fact rows gained no key.
  A manifest built before this release is rewritten by the `update` re-sync
  that installs it, which runs `build-index.py`. Without PyYAML, that
  script's fallback parser read three valid shapes of these lists wrong: a
  block sequence at column 0 and a list with a comment between items came out
  empty, and an inline list wrapped across lines came out as one broken item.
  It now reads all three, and on a copy of the owner's bundle with PyYAML
  forced off its output is byte-identical to the previous parser's. The
  apostrophe fix above reached this parser too, where a one-line list holding
  one and followed by a comment still read as a wrapped list, and a wrapped
  list holding one kept the `]` on its last item; its output on the same copy
  is still byte-identical.
- **`tests/test_loop_lifecycle.py` (87 checks)**, with its own `- run:` line in
  `ci.yml`. It pins the ingest core's loop rules to the step that carries them,
  `ingest-audio`'s summary of those steps, the history format, the absence of
  any expiry notice in `start-day`,
  `end-day` and `push-start-day`, and, repo-wide, that none of the retired
  phrases about the sweep gate or the two writers of `updated:` survives under
  `plugin/`, `docs/` or the README, naming the file when one does. It also
  checks that its own `ci.yml` line is still there.
  `tests/test_decay.py` grew to 289 checks, with the six gate tests deleted;
  `tests/test_close_loops.py` went to 151, `tests/test_index.py` to 125 and
  `tests/test_templates.py` to 32.

### Changed

- **`decay.loop_expiry_days` defaults to 30**, down from 45, on the closure
  curve above. `docs/configuration.md`, which documented no `decay` key at all,
  now has the entry. An explicit value in `elephant.json` is kept.
- **`decay` is no longer gated on `state/closure-sweep.json`.** The per-loop
  gate 0.1.0-beta.13 put on `--apply` expired a stale loop only once
  `close-loops` had examined it on or after its last activity and left it open.
  With a sweep that closed 1 of the 75 loops its last three runs examined, that
  gate held back 197 of 202 candidates. `decay-loops.py` no
  longer reads the file, and expiry is silence alone. Kept: the
  `**Resolution:**` paragraph on every expiry, now naming which kind it was, the
  interactive review gate with its snooze, and the `state/recall.json` citation
  as the fourth activity date.
- **`--skip-sweep` is a deprecated no-op** that prints one stderr note and
  changes nothing. It was kept rather than removed because argparse would exit
  2 on any schedule prompt, script or habit that still passes it, and an
  unattended `decay` that exits 2 simply stops expiring with nobody reading the
  error. One argparse line is the cheaper side of that trade.
- **The clock resets on every ingest path.** The rule that closes a loop a
  source shows delivered and the rule that bumps `updated:` when a source
  re-raises it moved out of `catch-up` step 4 into the ingest core, so `ingest`,
  `ingest-audio`, `catch-up` and `capture` all run them. The bump goes to the
  source's own date, and for `capture`, where the user is the source, to today.
  The re-mention bar is unchanged: chasing, rescheduling or reporting a
  commitment blocked counts, while merely naming the same people or project does
  not. The docs that said `updated:` had exactly two writers, or that `capture`
  was not one, were rewritten, and so were `ingest-audio`'s own summary of the
  ingest steps and its recap, which still described a meeting that only opens
  loops; they now say the meeting's loops are closed, dropped, bumped or
  refined by the confirmed meeting date.
- **`close-loops` is optional.** It stays a daily sweep hunting loops that are
  done or obsolete, and `state/closure-sweep.json` is now only its own queue
  control; `decay` runs independently of it. `close-loops.py` does not skip
  out-of-scope loops: they leave the lane on the next `decay` run and no new
  ones are created, a second copy of the scope rule would be one more mirrored
  rule between the two scripts, and every earlier mirror between them ended in a
  deadlock. A `done` by evidence is a better end for such a loop anyway.

### Fixed

- **A loop re-raised through `ingest`, `ingest-audio` or `capture` aged as if
  nobody had spoken of it.** The close and bump rules lived only in `catch-up`
  step 4, so those three paths never touched an existing loop, and a
  commitment chased in a pasted thread or stated in a conversation still
  expired on its old date. They now inherit the rules from the core.
- **A bump could move `updated:` backwards.** `catch-up` set a re-raised loop's
  `updated:` to the source's own date with no comparison, so a late or
  backfilled window older than the loop's current `updated:` shortened its
  clock, the opposite of what the bump exists for. A re-raising source older
  than the current `updated:` now bumps nothing, and neither does a source with
  no date, except under `capture`, whose date is today.
- **An `updated:` that was not a date aged the loop from the day it was
  opened.** `decay-loops.py` skipped `updated: 25/09/2026` or `2026-9-25` as if
  the line were absent and fell back to `opened`, so a loop just re-raised or
  snoozed read as silent since the day it was opened, and when a bump was
  appended as a second `updated:` line only the first was read. `updated:` is the date a model
  rewrites over a loop's life, so it is where a slip lands. A present but
  unreadable `updated:` now makes the loop no stale candidate, with one stderr
  note naming it, and every line of `updated`, `opened` and `created` is read,
  taking the newest. On a copy of the owner's bundle taken on 2026-09-28,
  none of its 952 open loops was affected.
- **`"loop_expiry_days": true` was a one-day window.** JSON's boolean is a
  Python `int`, so it passed the type check and every loop quiet since
  yesterday became a candidate. Any value that is present but not a positive
  whole number (`true`, `"60"`, `60.0`, `0`) now takes the default of 30, with
  one stderr note, and `docs/configuration.md` states the rule.
- **A failed `recall.py roll` let `decay` scan on a stale citation record.**
  The procedure called the failure not fatal, but an unrolled citation makes a
  loop the owner's answers keep citing read as stale, and the expiry is final.
  Any non-zero exit from the roll now ends the run before the scan: an
  interactive run relays the error and stops, and an unattended one takes the
  environment-failure path, a `log.md` line and a backlog item, committing only
  those two files.

## [0.1.0-beta.16] - 2026-09-10

A user updating a real bundle to `0.1.0-beta.15` on Claude Code 2.1.181 hit
`elephant-update` failing outright before it copied anything.

### Fixed

- **`install_plugins()` hardcoded `-y` on every `claude plugin update` call,
  and that CLI release rejected it** — `error: unknown option '-y'`, exit 1
  from the CLI and exit 5 from the run, before the marketplace release's files
  ever reached the bundle (in the reported case, `close-loops.py` never made
  it into `scripts/`, so the skills that call it stayed broken after an
  update that reported nothing wrong). The flag itself was never the problem;
  pinning the run to one exact spelling of it was — the same failure returns
  under any future CLI release that renames or drops `-y` again. A rejection
  of `-y` specifically now retries once with the long form `--yes` before the
  run gives up, rather than failing over a flag the installed CLI no longer
  recognises. `tests/test_update.py` grew to 329 checks.

## [0.1.0-beta.15] - 2026-09-09

A beta tester's six weeks of daily production use against `0.1.0-beta.7`
surfaced eight findings. Checked against current `main`, three turned out real
and worth building; the rest were either already fixed, had an invalidated
premise, or were judged not worth the maintenance cost (a low-precision
vocabulary heuristic, mainly). This release ships the three.

### Added

- **`entity-drift.py`, a deterministic staleness check for entity hub
  descriptions**, covered by `tests/test_entity_drift.py` (36 checks). Three of the
  bundle's four knowledge surfaces already age (facts through `maintain`,
  loops through `decay`/`close-loops`, snapshots through `snapshot-drift.py`);
  the fourth, an entity hub's hand-written `description` — the line every read
  mode loads first, before following any backlink — had no aging mechanism at
  all. The new check compares a hub's `updated` date against the newest active
  fact that names it, ranked by count of newer facts and capped
  (`elephant.json` → `maintain.entity_drift_max`, default 25, `--max`
  override — the volume here runs an order of magnitude above snapshots, so it
  follows `close-loops.py`'s capped-queue pattern rather than
  `snapshot-drift.py`'s uncapped one). Advisory only, writing a ranked report
  to its own `state/entity-drift.md` rather than `state/needs-review.md`,
  whose existing tag↔queue invariant a few hundred free-text lines would have
  muddied. Wired into `maintain` as a new drift-check bullet alongside the
  existing snapshot one. A second, heuristic half — inferring from vocabulary
  that a description's *content*, not just its age, is wrong — was evaluated
  and set aside: its measured precision plateaued near 45% across five tuning
  rounds, and its output surfaces employment departures, a sensitivity class
  this release's deterministic check never touches.

### Fixed

- **`snapshot-drift.py`'s `field_list()` never unquoted inline list items** —
  the script shipped with no test coverage at all before this; it now has
  `tests/test_snapshot_drift.py` (16 checks). `tags: ["snapshot", "beleza"]` returned items as
  `'"snapshot"'`, not `'snapshot'`, so every membership check downstream
  (`"snapshot" in tags`, in the script's own `main()`) failed silently — a
  bundle using quoted list scalars, which is `config.md`'s own frontmatter
  convention for free-text values, got zero snapshots ever recognized as
  drifted, indistinguishable from everything being current.
- **`status` comparisons across `snapshot-drift.py` and the new
  `entity-drift.py` were both case-sensitive and quote-sensitive.**
  `status: Deprecated` (capitalized) or `status: "deprecated"` (quoted, valid
  YAML) was silently *not* excluded from either script's drift signal —
  reproducing, in two more places, the exact bug class `build-index.py`'s
  `fact_status()`/`loop_status()` already had to fix and document once.
  Both scripts now normalize through the same `strip().lower()` and
  `unquote()` that function established, applied once inside `field_scalar()`
  so every caller of it benefits, not just the status check.
- **`tests/test_update.py` (321 checks)** now pins the one line joining
  `path_advice()` to `windows_path_advice()`. The two were tested separately and
  the wiring between them was not, so reverting that line to the inline
  `setx PATH "%PATH%;<dir>"` it replaced left the suite green with the helper
  still correct and still covered. Reading the advice through the helper is what
  lets the other checks run on all six CI cells rather than only the two Windows
  ones, and this is the assertion that buys back what that indirection cost.

### Changed

- **`raw/` now documents a `<context>/<topic>/` subfolder convention**
  (`config.md`, `ingest/procedure.md`), instead of leaving the capture root
  fully open. A flat root becomes an unsorted pile past a few months of
  captures across sources; this is a documented convention, not an enforced
  schema.

## [0.1.0-beta.14] - 2026-09-07

A bundle carries its own copy of the plugin's `scripts/` and `templates/` so it
runs standalone, and keeping that copy current was a separate act from updating
the plugin that the product only half said. The nudge every mode could show
printed `claude plugin update elephant-mem@elephant-mem` and stopped there, which
refreshes the plugin and never touches the bundle. Measured on the owner's
bundle: the plugin had been on `0.1.0-beta.13` while `<bundle>/scripts/` still
held `0.1.0-beta.9`. Two scripts the skills call did not exist there at all
(`close-loops.py`, `recall.py`), nine more were four releases behind, and
`templates/open-loop.md` still described `maintain` as the routine that closes a
loop. `close-loops` could not start. `recall.py roll` failed on every hourly
`catch-up`, so `state/recall.json` had never been written and `decay` had been
reading a loop's activity without its fourth date.

The failure was diagnosable and nothing diagnosed it. `catch-up` detected the
missing scripts and filed `scripts-dir-missing-recall-and-close-loops`, then
re-evidenced it five times in one day while proposing the wrong fix: "Add
recall.py, or update the procedure to not call them". Both scripts shipped in the
installed plugin. Only the bundle's copy was stale, and no signal available to
that routine could say so. This release makes that class of failure unable to
reach a run silently: one command performs the whole update, and any mode that
would execute against stale scripts stops and names the way out.

### Added

- **`elephant-update`, one command for a path that took three.** It refreshes the
  local marketplace clone, reads installed against published and prints the delta,
  asks once, updates every installed plugin of the family, re-resolves the newly
  installed directories, copies the published files into the bundle, runs
  `build-index.py` and then `validate-okf.py`, commits locally, and stamps the
  gitignored `state/last-update-check.json`. The confirmation sits after the
  refresh and before anything is installed, because refreshing the clone first is
  what makes the version delta true — read earlier it reports "current" off a
  stale clone, which is the contradiction the old `update` mode carried a section
  of prose to explain. It exits `0` success, `4` declined, `5` failed before
  anything was copied, `6` failed after the copy. There is no rollback: a run that
  copies and then fails validation commits nothing, stamps nothing, and prints the
  git commands that restore the previous state, covering `knowledge` as well as
  `scripts` and `templates`, since an undo naming only the copied files would
  leave the index rewrite in place. Validating before and after would have
  compared the bundle's old validator against the newly copied one, so a stricter
  new release would read as damage the update caused.
- **The preflight, `elephant-update --check`, which every mode runs before it does
  any work.** It reads both sides off disk every time and writes nothing at all —
  no stamp, no launcher, no comparison record in the bundle. A preflight stored in
  the bundle would be absent from exactly the stale bundles it exists to catch, so
  it ships with the plugin and reads the bundle, never the reverse. Four outcomes,
  four codes: `0` in sync (silent), `1` required drift, `2` drift confined to the
  wiki's optional files, `3` could not tell. **Only required-set drift stops a
  mode**, and a caller matches `0`, `1` and `2` while reading everything else as
  could-not-verify — an absent executable and a crash cannot report themselves,
  which is why that rule belongs to the caller and is what keeps a broken check
  from stopping everything at once. The published set is a pattern matched against
  the plugin directory the run just resolved (`assets/scripts/*.py` plus
  `assets/templates/*.md`, and `elephant-wiki`'s three files), not a directory
  listing: `assets/scripts/__pycache__/` exists on a development machine and a
  listing would compare it. Comparison normalises line endings, because Git for
  Windows checks out CRLF and this repo carries no `.gitattributes`, so a byte
  comparison would report every file as drifted on Windows and block every mode
  there.
- **A launcher at `~/.local/bin/elephant-update`**, plus a `.cmd` beside it on
  Windows, which is what makes the command reachable from a login shell at all:
  the PATH carrying it belongs to Claude Code's own processes. It cannot be a
  symlink — plugins install under
  `~/.claude/plugins/cache/<marketplace>/<plugin>/<version>/`, so every update
  would dangle the link — so it carries the resolver instead and runs it at
  invocation. Resolution reads Claude Code's own registry,
  `~/.claude/plugins/installed_plugins.json`, taking each plugin's declared
  `installPath` and `version` and the family from the `@elephant-mem` key suffix;
  a version sitting in the cache is not evidence it is installed, and this
  machine's cache holds six of `elephant-mem` while one is. The fallback for a
  missing registry or a moved schema is semver **in Python** over the cache, never
  a text sort: sorted as text `0.1.0-beta.9` follows `0.1.0-beta.13`, which runs
  the older plugin and reproduces the failure this release exists to fix. Neither
  the launcher nor the executable assumes `python3` on PATH, which `init` already
  records as frequently untrue on Windows. `ELEPHANT_BIN_DIR` says where the pair
  goes, so no suite and no CI runner writes to a real `~/.local/bin`. When the
  directory is not on PATH the run prints the line to add and never edits a
  profile, and on Windows that line is PowerShell's
  `[Environment]::SetEnvironmentVariable(..., 'User')` rather than the
  `setx PATH "%PATH%;<dir>"` every tutorial prints: `setx` truncates the value it
  saves at 1024 characters and `%PATH%` expands to the machine and user PATHs
  joined, so on a machine where node, nvm and python have each added themselves,
  following that advice drops unrelated entries from the registry with no error
  and surfaces weeks later as some other tool that stopped resolving. A command
  this project tells someone to run unsupervised does not get to do that. Both
  lines quote the directory for the shell they are pasted into: an apostrophe
  doubled for PowerShell's single-quoted literal, and `"`, `$` and a backtick
  backslash-escaped for the `export` line, since `C:\Users\O'Brien` is an
  ordinary directory name and `ELEPHANT_BIN_DIR` can name any of them.
- **`init` Stage 9 offers the launcher**, in the stage that already asks before
  touching anything of the user's own, and a decline is an answer rather than an
  error — what it gives up is reaching the command from a terminal, not any part
  of the bundle.
- **`tests/test_update.py` (320 checks)**, with its own `- run:` line in `ci.yml`
  added in the same change, across the 3-OS × PyYAML matrix. The Windows runner is
  what executes the `.cmd` assertion, and it is the only place that can. A glob
  does not pick up a new suite: `test_backlog.py` went a full release unrun for
  want of that line.
- **`docs/updating.md`**, since `docs/` held architecture, configuration and
  integrations and documented no command. Six sections: what the command does and
  its flags, the preflight and what it compares, the launcher with the PATH line
  and the fallback, what a run writes and what it never touches, the route from
  inside Claude Code, and the weekly nudge.

### Changed

- **Every mode checks the bundle's copy before it works**, through the preflight
  contract in `_shared/core.md`. The modes that delegate to `elephant-worker` —
  `query`, `briefing`, `start-day`, `end-day` — run it **before** delegating, so
  the stop lands where the user can read it rather than inside a subagent. The
  modes with nobody watching route required drift into the environment-failure
  path `catch-up` already had and file the record: `catch-up`, the scheduled
  `decay`, and `close-loops`, which has no interactive branch to distinguish and
  so takes that path at any cadence. `push-start-day` stops, sends nothing and
  writes nothing at all, leaving the record to the hourly `catch-up`. The
  consequence is accepted rather than softened: ingestion halts, the morning
  briefing does not arrive, and the notice waits until someone reads it. Those
  three procedures file the record with `backlog.py`, so each carries the same
  guard on the tool doing the filing: if `backlog.py` is among the files the
  check **listed** — drifted or missing, since the required set fires on either
  and the notice says which per file — the log line is the whole record, and a
  filing that exits non-zero is not a record either. Reading that guard as
  "missing" alone would run a `backlog.py` four releases behind, which is this
  release's own failure reappearing inside the branch that only fires when the
  bundle is already known to be stale.
  `elephant-mem:update` and `init` never run the check — one is a route out, and
  the other is copying assets into a bundle that does not exist yet.
- **`elephant-mem:update` became a thin caller** of the same executable: it shows
  `--plan`, confirms in the conversation, invokes with `--yes --no-refresh` so the
  delta the user approved is the delta that gets installed, and reports the
  outcome and any restart needed. Its never-touched list was rewritten rather than
  preserved, because it claimed never to write `state/` while its own step 1
  stamped `state/last-update-check.json`.
- **A run commits `knowledge` alongside `scripts` and `templates`.** Step 8 runs
  `build-index.py`, which rewrites entity hub blocks and archive shards, and the
  old `update` committed the other two and left that rewrite dirty for whatever
  routine next ran `git add -A` — the thing `catch-up`'s own procedure names as
  the one to avoid. What it stages under `knowledge/` is only what the run itself
  made dirty: the paths already dirty when it started are read first and left
  alone, so an `ingest` or `capture` interrupted before its own final commit does
  not have a half-written fact swept into a commit about scripts and templates.
  When nothing was copied and the index rewrite changed nothing, there is nothing
  staged and the run reports in sync rather than failing on an empty commit; it
  still stamps.
- **The nudge names the marketplace refresh, not just the command.** Pointing it
  at `elephant-update` was not enough on its own: it printed `claude plugin
  update` alone, which is the whole reason a user can be told `✓ already at the
  latest version` while running an old one.

### Fixed

- **`${CLAUDE_PLUGIN_ROOT}` is described as substituted, not as an environment
  variable.** Five skill files instructed resolving it from the environment, where
  it is not: the harness substitutes it textually when a skill loads. The
  workaround hanging off that misreading — "if it is unset, ask the user where the
  plugin is installed" — went with it. Nine edits, `init/procedure.md` once and
  `query`, `start-day`, `briefing` and `end-day` twice each, in a leading comment
  and again in the worker prompt. `elephant-wiki`'s build skill uses the variable
  three times, all as a path and none as a claim about the environment, and was
  left alone.
- **The README's per-release wiki note**, which still said a wiki bump is written
  into the `elephant-mem` release that shipped it and that the wiki needs a plugin
  update command of its own. Both stopped being true: `elephant-wiki` has carried
  its own [changelog](elephant-wiki/CHANGELOG.md) and its own `wiki-v*` tag
  namespace — its own sections since 0.1.0-beta.3 and `wiki-v*` tags since
  0.1.0-beta.4 — and `elephant-update` updates every installed plugin of the
  family.
- **`docs/configuration.md`'s inventory entry for
  `state/last-update-check.json`**, which pointed at the nudge as the thing that
  writes it and attributed the re-sync of `scripts/` and `templates/` to the
  `update` mode. The file has two writers now — the nudge, and every
  `elephant-update` run that validated — and a run that failed after the copy
  deliberately does not stamp, which is what keeps a bundle that has just failed
  from being held quiet for a week.

## [0.1.0-beta.13] - 2026-09-03

The open-loop lane had no exit. Measured on the owner's bundle: 2036 loop files,
1794 still `open`, 236 `done`, 6 `dropped` — a 12% closure rate over the life of
the bundle, and a `tracking/open-loops.md` board of 541 KB. The one mechanism
meant to bound the lane, `decay-loops.py`, read staleness off
`max(updated, opened, created)` and expired anything past 45 days, which sounds
like a bound until you look at what writes `updated`. Nothing did.
`decay/procedure.md`, `decay/SKILL.md` and the script's own docstring all stated
that `catch-up` and `capture` bump a re-mentioned loop's `updated:`; no procedure
did, and none ever had — the `bump` rules those two carry are about a fact's
`times_referenced` and `confidence`, or about `backlog.py`'s `seen` counter, and
none of them is about a loop. `updated` differs from `created` on 180 of the open
loops, 10%. So the clock ran on creation dates, and the only safe decay was no
decay.

Both halves of the fix were already on disk and neither was read. The criterion
for closing a loop is written on 2025 of those 2036 files, under a
`**Closure signal:**` heading no code ever opened. The record of what the owner
actually consults is `state/consumption-log.jsonl`, which shipped with the right
trigger and was written by 2 of the ~14 modes, as a JSON object every adopting
procedure re-typed by hand. This release reads both, and puts a routine that
closes loops by evidence in front of the one that expires them by silence.

### Added

- **`close-loops`, a daily unattended mode**, and the read-only
  `close-loops.py` behind it. Each run takes a bounded, ordered slice of
  `tracking/loops/` — first the loops examined before whose entities have gained
  a fact or a source since that examination, then everything else oldest last
  activity first, up to `close_loops_max` (default 25), with a fifth of every
  run held back for that second band. Absolute precedence starved it for as
  long as the first band kept overflowing: 0 of 40 cold loops examined over 30
  simulated runs, over the very loops decay is waiting on. The second band is
  ordered by activity rather than by last examination on purpose: it puts the 735
  already-stale loops at the front, and gives a never-examined loop a defined
  position, which a last-examination date cannot. For each queued loop the script
  emits its closure criterion (its `description` when it carries no
  `**Closure signal:**`, saying so) and up to 10 ranked evidence candidates,
  scored two points per shared non-owner entity plus one per content word the
  candidate shares with the criterion, ties broken by recency. The score is
  additive rather than lexicographic because the two counts have incomparable
  ranges: a loop names one to three non-owner entities and carries fifteen-odd
  content words, so comparing the entity count first made it absolute, and the
  one fact that quoted the closure criterion back lost all ten slots to facts
  that shared two entities and not a word. The cap and the non-owner rule are
  the whole point of the ranking: on the owner's entity alone the median
  candidate count is 684. The
  mode judges each evidence set as a whole rather than matching the criterion
  literally, and every closure writes its own justification, so a wrong `done` is
  legible where it was written and not only in a diff.
- **`recall.py`**, the consumption record, modeled on `backlog.py`: `log` appends
  one citation line per answered read, `roll` folds the log into
  `state/recall.json`'s buckets, `show` and `score` read it back, `--at` on every
  mutation for tests. The pyramid is item-agnostic and bought for read cost, not
  disk — day-by-day for 14 days, week-by-week to 90, month-by-month to 365, one
  aggregate beyond. 26 lines over 33 days is 26.8 KB; what does not scale is the
  question decay asks once per open loop, against a log that only grows. `roll` makes that a dict lookup.
- **`state/closure-sweep.json`**, control state rather than audit: which loops
  were examined and when, written for every examined loop whether it closed or
  not. It is what lets decay know something was actually looked at. Losing it
  parks decay instead of corrupting it — every loop then reads as never examined,
  and `--skip-sweep` is the deliberate way out, the same flag that restores the
  behavior this release replaced.
- **`tracking/resolved-loops.md`**, generated newest first with each resolved
  loop's date, outcome and the first sentence of its resolution, capped at
  `index.resolved_max` (default 200) and overflowing into a sibling archive shard
  by the mechanism `hub_max_facts` already uses, so it cannot become a second
  541 KB board. Moving or deleting a resolved loop file was never available:
  loop paths are cited 4136 times from durable, non-regenerated text — 2784 in
  source bodies, 745 in facts, 603 in `log.md` — and `validate-okf.py` requires
  every one of them to resolve before any routine commits.
- **`tests/test_recall.py` (137 checks) and `tests/test_close_loops.py` (127)**,
  each with its own `- run:` line in `ci.yml`, added in the same change that
  created the suite. A glob does not pick up a new suite; `test_backlog.py` went
  a full release unrun for want of that line, and inside this release two check
  groups sat written but unregistered in `test_recall.py`'s `main()`, which is
  the same failure one level down. `tests/test_decay.py` grew to 131 checks,
  `tests/test_index.py` to 104 and `tests/test_templates.py` to 28. `smoke.py`
  now reads these five numbers back out of this file and fails when they drift:
  four of them were wrong here for a day, in the text that becomes the release
  notes.

### Changed

- **`decay` expires only what `close-loops` has already read, and says why.**
  A candidate is expirable only if it was examined on or after its own last
  activity and was not closed; a candidate never examined is refused by name, with the
  `close-loops` command printed, exit 0. The gate only ever meets loops that are
  already stale, so a freshly bumped loop is out of scope before it is consulted.
- **Recall enters decay as a fourth activity date** inside `last_activity()`,
  not as a veto pass with its own window. No new config key, and an empty or
  absent record collapses to the previous behavior exactly. `decay` step 1 now
  runs `recall.py roll`, and so does `catch-up`'s commit step, so the pyramid is
  fresh where it is read and the raw log does not grow unbounded.
- **A resolution is prose in the loop file's body**, under a `**Resolution:**`
  heading, written identically by `close-loops` and by `decay`. Not a frontmatter
  field: the justification is a sentence of judgment, and frontmatter breaks on
  `: ` and truncates silently on ` #`, which the loop template already carries
  three lines of warning about. The structured parts (`closed`, `closed_by`,
  `expired`) are existing fields and stayed there. No new frontmatter field was
  added, because every bundle on disk would carry loops without it and only its
  owner could fix that.
- **The consumption log stopped being "best-effort telemetry" and became part of
  the read contract.** The write is still non-fatal and still never delays an
  answer, but it now has a consumer, and a signal with no consumer had no quality
  pressure. All five read modes `core.md` lists call it — `query`, `briefing`,
  `start-day`, `end-day` and the whole-field scan; `expand` and `review` stay
  out. The model no longer types the JSON: `recall.py log` writes it, which kills
  the malformed-line and missing-field classes and puts the swallow-and-continue
  in one place instead of in every procedure.
- **Resolved loops leave the entity hubs.** `build-index.py` no longer re-files
  a non-`open` loop as a history line, and `briefing.py` no longer prints one
  under `## Open loops` because its `opened` date fell in the window
  (`--include-resolved` shows them). `tracking/resolved-loops.md` is their
  listing, with the overflow past `index.resolved_max` on the linked sibling
  shard: at this bundle's 242 resolved loops the two pages already exist. Both
  surfaces are derived, so this is one line to reverse and loses no data.
- **`expired` joined `build-index.py`'s hardcoded `loop_status` default, and
  `init` now copies `vocab.json` into new bundles.** Not defensive: no bundle had
  ever received that file, so the hardcoded fallback is what runs in the field,
  and under it an expired loop was in neither the open bucket nor the history
  one. It did not vanish, which would have been the tolerable failure — it
  rendered on the hub as a current item and consumed a slot of `hub_max_facts`.
  `update` still never re-syncs `vocab.json`; a bundle may have extended its own.

### Fixed

- **The re-mention claim was deleted from all three places and made true in
  one.** `catch-up` step 4 now carries the bump rule next to the close rule it
  already had: a source that re-raises an open loop without showing it done bumps
  `updated:` to **that source's own date**, never today's, and leaves it alone
  when the source has no date. That plus `decay`'s review-gate snooze are the two
  documented writers of the field, and `capture` is named as not being one — it
  opens loops and never revisits one.
- **No bundle already on disk had the ignore rules for the files a read
  writes.** `state/` is a versioned directory, and most of what it holds is
  meant to be committed: `cursors.json`, `processed-events.json`,
  `backlog.json` and `needs-review.md` are control state that has to travel
  with the bundle. Four paths are the exception, and the rule that picks them
  is not sensitivity: they are written by a **read**, derived, or specific to
  one machine. `state/consumption-log.jsonl` gains a line every time a read
  mode answers; `state/recall.json` is the roll-up of that log, rebuildable
  forward from it; `state/last-update-check.json` is a per-machine throttle;
  `state/phone/` is per-device. The seed `.gitignore` carries all four, but
  `init` copies that file exactly once and `update` re-syncs **only**
  `scripts/` and `templates/`, so a bundle created before a rule existed never
  received it, while `catch-up`, `decay`, `close-loops` and `ingest` all end in
  `git add -A && git commit`. Measured on a bundle seeded from the previous
  release, one `log` and one `roll` was enough for `git add -A` to stage both
  files. What that costs, in the order it costs it: every answered question
  dirties the tree, and the next write routine sweeps the result into a commit
  about something else; the roll-up is derived, so committing it buys a merge
  conflict on a two-machine bundle over a file that rebuilds itself; and the
  log is a per-question record of which entities were consulted and when, which
  is the one thing in the bundle its owner never chose to write down.
  **Both writers now confirm the rules before they write.** `roll` appends
  whatever is missing and prints one line saying what it added; it appends
  only, and skips a rule already covered in any form, `state/` as a blanket
  included. When it cannot confirm them, an unreadable `.gitignore` or an
  append that failed, `roll` writes nothing and exits non-zero, and `log` skips
  the line, says why on stderr and still exits 0, because a read is never
  failed by its own bookkeeping and one missing citation is a cost the pyramid
  absorbs. Putting the guarantee in `roll` alone was not enough: `log` writes
  at the end of a read, `catch-up` runs its `git add -A` before the roll, and
  `close-loops` and `ingest` never roll at all, so the rules arrived one step
  late and a rule does not untrack what an earlier commit already took.
  **If a routine ran before your first `roll` on this release**, check
  `git -C <bundle> log --oneline -- state/recall.json state/consumption-log.jsonl`;
  `git rm --cached` and commit is the whole migration, since both files are
  derived from reads and rebuild forward.
- **A loop whose `status` was written `Open` changed sides silently.**
  `build-index.py` compared the field exactly, so a value with a capital, a
  trailing space or surrounding quotes fell on the resolved side of a partition
  its author meant as open: absent from the board, from the manifest and from
  the entity hub, and published on `tracking/resolved-loops.md` as settled. The
  two predicates were exact complements, so nothing was lost, which is what
  made it quiet: a commitment stopped being tracked and was filed as kept. The
  field is reachable by
  hand, since `close-loops` has the model editing `status: done` itself, and
  2025 of the 2036 loop bodies were written by hand to begin with. A shared
  `loop_status()` now normalizes once and both partitions read it, with the
  same rule restated and cross-checked in `briefing.py` and `decay-loops.py`;
  decay's writer was widened to match its reader, so a `status: Open` loop is
  no longer listed as a candidate and then skipped with a warning.
- **A past date written inside a sentence expired a loop.** `decay` reads the
  examination date out of `state/closure-sweep.json`, and finding ten digits in
  the right shape anywhere in the value was enough. A human writing a refusal
  into the record, `"could not decide on 2026-09-02"`, was read as an
  examination that cleared the loop; `--apply` then expired it irreversibly and
  wrote onto `tracking/resolved-loops.md` that an examination on that date had
  not closed it, which never happened. Two dates in one value let the first win
  the same way. Both readers now require the value to **be** a date, allowing
  only a time of day after it, and an unreadable value parks that one loop
  instead of expiring it. `close-loops.py` validates identically, since the two
  disagreeing is the deadlock this release already fixed once on a different
  input.
- **A fact's status was read three different ways in one build.**
  `status: Superseded` landed on both sides of the same partition inside a
  single run, written into the manifest as current by one reader and filed
  under history on the hub by another, and `status: "superseded "` read as
  current on every surface, because the loop rule strips and the fact rule did
  not. One normalizer now partitions the fact lane the way `loop_status()`
  partitions the loop one, and the three sites read it instead of restating it.
  Older than this release and found by looking one screen over from its own
  fix.
- **The sweep command validated nothing.** Step 4 of `close-loops` records
  what was examined by hand, and a mistyped loop path or an invented outcome
  was written into `state/closure-sweep.json` in silence, where it reads back
  as a loop that was never examined and decay holds forever. It now refuses a
  path that is not `/tracking/loops/<name>.md`, refuses an outcome outside
  `done|open`, refuses to run outside the bundle root at all, and writes
  through a temporary file so an interrupted run cannot truncate the record it
  is replacing. Nothing is written on any refusal. `close_loops_max` also
  refuses a cap below 1 rather than running an empty queue.
- **`decay/procedure.md` said the rebuild re-files an expired loop into entity
  history.** It did not, and after this release it deliberately does the
  opposite: a resolved loop leaves the hubs outright and
  `tracking/resolved-loops.md` is where it is listed.

## [0.1.0-beta.12] - 2026-09-02

0.1.0-beta.11 closed one accident and left an intent open in the same breath: the
four templates under `assets/templates/` are copied into every new bundle by
`init` and re-synced by `update`, and nothing validated them. Writing the check
found the reason a check would have been worth having. `validate-okf.py` compared
the raw frontmatter line to the controlled vocabulary, so the documenting comment
the templates carry on each vocabulary field counted as part of the value. A
bundle built from the four templates warned five times about itself
(`out-of-vocab kind='concept         # person | org | …'`), and so did every file
a model wrote keeping that comment, which is what a template is for.

### Added

- **`tests/test_templates.py`**, 22 checks, mounting the four templates as a
  real bundle and driving it. That they exist and each declares the `type` its
  filename claims: a suite that only ran the validator would pass vacuously on a
  template deleted or renamed, the exact shape of the pass 0.1.0-beta.11 removed
  from CI. That the bundle passes `validate-okf.py` with exit 0 **and** no
  warnings, checked separately because a warning leaves the exit code at 0. And
  that **every** script which reads a bundle runs over it, six of them, each
  asserting something substantive rather than exit 0 — exit 0 while saying
  nothing is what all six defects below looked like. A template is a contract
  with every script that reads a bundle, so the reader list is derived from a
  glob minus named exemptions carrying their reason, and a twelfth script is red
  until someone writes a driver or an exemption for it. Restoring any of
  `decay-loops.py`, `snapshot-drift.py`, `rename-entity.py` or `validate-okf.py`
  to its pre-fix version turns the suite red; `build-index.py` and `briefing.py`
  are held by `tests/test_frontmatter.py` instead, which forces the fallback
  parser in-process and so catches them on both legs of the matrix rather than
  only where PyYAML is absent. Its `- run:` line is in `ci.yml`: a glob does not
  pick up a new suite, and `test_backlog.py` went a full release unrun for want
  of that line.

### Fixed

- **`vocab_warnings()` reads a vocabulary value without its trailing YAML
  comment.** The rule already existed one function above, in `classify_value()`,
  and is now a shared `strip_comment()` helper: the cut is on `" #"` and never a
  bare `#`, so `(#9-channel)` stays content. Both readings in the function were
  wrong, not just the reported one. The second is `type_val`, which decides
  *which* fields get checked at all, so a `type: fact  # …` misrouted the whole
  dispatch and the file's vocabulary went unchecked in silence.
- **The fallback frontmatter parser strips a trailing YAML comment too.** The
  same defect as the entry above, one layer deeper and with a far wider blast
  radius. `build-index.py` and `briefing.py` parse frontmatter with PyYAML when
  it is installed and with a naive parser when it is not, and the naive one read
  the documenting comment as part of the value. A bundle built from the four
  shipped templates came out wrong three ways at once: the entity's `kind`
  reached `roster.tsv` as `concept         # person | org | project | …`,
  `aliases: []           # other names…` stopped matching the inline-list
  pattern and became that whole string instead of an empty list, and
  `status: open          # open | done | dropped` no longer equalled `open`, so
  the open loop was invisible to the surface that lists them —
  `1 entities, 1 facts, 0 open loops, 1 sources`. Not a template-only problem:
  those comments are the documentation the model reads while filling the file,
  so every user file that keeps one was misread the same way, on any machine
  without PyYAML — which CLAUDE.md describes as the ordinary local case, and
  which is half of CI's matrix. Both copies of the parser now mirror
  `validate-okf.py`'s rule and its quote scanning, so a `#` opens a comment only
  after a space and only outside quotes and inline lists: `resource:
  "slack:#canal"` and `(#9-channel)` survive intact, and a greedy cut is the
  regression the new cases guard against. 41 checks in
  `tests/test_frontmatter.py` hold it, among them an oracle that parses one
  block both ways and requires the fallback to agree with PyYAML field by field.
  One check that used to be skipped without PyYAML — that an unquoted ` #` is
  silently truncated before repair — now runs on both parsers, because they
  finally damage it identically.

- **The rule now reaches the regex readers, one of which was destroying data.**
  `strip_comment()` had reached the two `parse_fm()` copies and the validator's
  `vocab_warnings()`, and stopped there. Six other places read the same
  frontmatter of the same files with their own regexes and none had been taught
  it. `rename-entity.py`'s `merge_aliases()` anchored on `^aliases:\s*\[(.*)\]\s*$`,
  which cannot match past a comment sitting after the `]`, so the existing list
  read as empty and the merge became a replacement: `rename-entity.py t t2
  --alias Newname` over the shipped `entity.md` turned `["Tee", "T."]` into
  `[Newname]`, exit 0 and no warning, on the column `roster.tsv` resolves
  against. `decay-loops.py`'s `field()` glued the comment, so a
  template-derived loop never matched `status != "open"` and the whole decay
  mode was a no-op — and that script has no PyYAML branch at all, so it failed
  on every machine rather than half the matrix. `snapshot-drift.py` glued
  `occurred`, and since `newest()` compares those as strings, a fact tended the
  same day as the snapshot sorted *newer* and produced a false DRIFTED verdict
  with the comment printed in the report. The validator's own
  `alias_title_collisions()` was blind the same way through `ALIASES_KEY` and
  `TITLE_KEY`, which is the check that exists to surface entity conflation.
  `merge_aliases()` now also fails closed: an `aliases:` line it cannot read as
  an inline list aborts the write instead of replacing it.
- **`rename-entity.py` says what already landed when it refuses.** The guard
  leaves the `aliases:` line untouched, but it reported that as "Nothing was
  written to that file" — and in the plain rename path the move and the
  bundle-wide link rewrite run *before* the merge, so both had already landed.
  The message read as "the command did nothing" and sent the next run at a slug
  that no longer resolved.

## [0.1.0-beta.11] - 2026-09-02

Every script under `assets/scripts/` resolves its bundle as the parent of its own
directory. That is correct where they live once installed, `<bundle>/scripts/`,
and wrong in this repo, where the parent is `plugin/assets/` — the assets the
marketplace publishes. Run from a checkout, a script did not fail: it created the
bundle it expected to find, inside the shipped package. That is not a
hypothetical. `plugin/assets/knowledge/` held `index.md`, `manifest.jsonl`,
`entities/index.md` and `tracking/open-loops.md`, four empty derived files a
stray run had created and a `git add -A` had swept into 0.1.0-beta.2's Windows
UTF-8 fix. They have shipped in every release since.

Nothing read them and nothing leaked — `init` seeds from `assets/seed/` and
`update` re-syncs only `scripts/` and `templates/` — but the next run would have
added `entities/roster.tsv` to the pile, and a script pointed at a real bundle by
mistake is the same class of accident with content in it.

### Fixed

- **The nine bundle scripts refuse to run inside the plugin checkout**
  (`backlog`, `briefing`, `build-index`, `decay-loops`, `ingest-audio`,
  `rename-entity`, `snapshot-drift`, `state`, `validate-okf`). The signal is
  exact — the resolved root is named `assets` and carries a `.claude-plugin`
  sibling — so a bundle that merely lives in a directory called `assets` is
  untouched, which is its own check in `tests/smoke.py`. The guard sits under
  `__name__ == "__main__"`, because the suites import these modules to exercise
  their pure functions and only *execution* is the accident. Eighteen new checks
  cover both halves across all nine.
- **`plugin/assets/knowledge/` is gone**, and it plus `plugin/assets/state/` are
  now ignored. The ignore is the second lock: the guard is what stops the files
  being written at all.

### Changed

- **The `validate-okf.py` step is out of CI.** It ran the script straight from
  the checkout, where the only bundle it could find was that accidental
  directory, so "OKF validation passed" was a pass over four empty files. The
  script is exercised properly by the suites: 10 executions across `smoke`,
  `test_frontmatter` and `test_index`, each against a real throwaway bundle, plus
  three in-process imports that reach its functions directly. Its
  line in `CLAUDE.md`'s pre-commit block goes with it, and the reason is recorded
  there so it does not get added back.

  The deleted step carried a comment stating an intent it never met — that the
  shipped seed bundle satisfies the rules it asks users to satisfy. There is no
  `knowledge/` under `assets/seed/` for `validate-okf.py` to walk, so nothing was
  ever checked. The comment went with the step rather than being left to assert a
  check that is not there, and the intent stays open: the four templates under
  `assets/templates/` ship into every new bundle and nothing validates them,
  before this change or after it.

## [0.1.0-beta.10] - 2026-09-01

Extraction entered the bundle blind, and the pipeline made inventing an entity
the cheapest thing to do. `ingest` step 3 said to read `knowledge/index.md` and
the "matching `entities/` files", but `index.md` is a 4.8 KB router that names
no entity at all, and the only real catalog, `entities/index.md`, is 128 KB
because it carries a full description per entity. So a run grepped once per
candidate name and opened entity files averaging 12.2 KB to read the ~60 bytes
that actually decide a match — `title` and `aliases`. When a grep missed, and a
grep misses on every nickname the source spelled its own way, writing a new stub
was the shortest path available. That is the invented-entity failure, and it was
the pipeline's doing rather than the model's. This release gives resolution a
surface of its own: one bounded file, loaded once before extraction starts,
instead of a search performed during it.

### Added

- **`knowledge/entities/roster.tsv`, the resolution surface**
  (`assets/scripts/build-index.py`). One self-contained tab-separated row per
  **active** entity — `slug`, `kind`, `title`, `aliases` comma-joined — behind a
  single `#`-prefixed header, sorted by kind then title so a rebuild produces a
  stable diff. The bundle path is not stored: it reconstructs as
  `/entities/{kind}/{slug}.md`, which held for 639 of 639 entities in the bundle
  this was measured against. That, plus TSV having no repeated keys, puts a row
  at 58 bytes and the whole roster at 36 KB (~9k tokens) for all 639 entities,
  against 128 KB for the catalog and against the ~30k tokens a run already spent
  opening ten entity files. The same rows as JSONL would have cost ~25 KB more
  in key overhead alone, on the exact axis the change exists to reduce.

  It is emitted by `build-index.py` immediately after the catalog, from the same
  `active(entities)` list — no new traversal and no new script — and it writes
  through its own writer rather than the shared `write()` helper, which ends
  with `"\n".join(lines).rstrip() + "\n"` and would have eaten the trailing tab
  of a last row with no aliases, silently emitting three columns instead of
  four. Tab, CR and LF collapse to a space in any field, and a comma collapses
  inside a single alias, since that column is itself comma-joined; a comma in a
  `title` is left alone, because the column is tab-delimited and law-firm names
  carry real commas. The build summary now reports the roster's row count and
  byte size next to the existing counts, so growth is visible on every build
  without anyone going looking — the format is born shardable, and at the
  observed rate of entity creation the file passes 100 KB in 8 to 18 months.

  `entities/index.md` is untouched and byte-identical: it is what humans and the
  wiki read, and its descriptions are what the roster deliberately drops.

  A missing roster degrades rather than failing, and so does a **stale** one — a
  run that died between creating a stub and its rebuild leaves entities the file
  does not carry, and that is worse than an absent roster, because the resolver
  then creates a second entity for a name that already exists and files a
  `roster miss` line that reads as legitimate. Freshness is settled by the
  bundle's own git tree, which every writing mode leaves clean at its last step:
  clean means current, dirty means rebuild first. It is deliberately **not**
  settled by modification time, because `build-index.py` emits the roster before
  it rewrites the auto-facts blocks, so entity files are routinely newer than a
  roster that is perfectly current and `find … -newer` would report every run as
  stale.

- **Roster coverage in `tests/test_index.py`** — rows and sort order, the
  four-column last row with empty aliases, the three sanitized characters, the
  comma split inside an alias, deprecated entities excluded, an empty bundle
  yielding the header alone, the catalog unchanged, and `validate-okf.py` clean
  over a bundle carrying the roster. It extends the suite that already drives
  `build-index.py` instead of opening a new one, because a new suite needs its
  own explicit `- run:` line in `ci.yml` and `test_backlog.py` went a full
  release unrun for exactly that reason.

### Changed

- **`ingest` resolves against the roster** (`skills/ingest/procedure.md`). Step
  3 loads it once before the first candidate and holds it for the run, matches
  `title` then `aliases` in context, and reconstructs the path from the row, so
  a resolution the roster carries opens no `entities/*.md` file and costs no
  tool call. An entity file is opened only for its body — attributes, timeline —
  never to confirm an identity. A new entity's row is appended to the in-context
  copy **immediately**, before the next candidate is resolved: the file on disk
  is only regenerated at step 8, and two candidates naming the same new person
  in one run have to land on one entity.

- **`catch-up` loads the roster before the fan-out, and its subagents stopped
  returning slugs** (`skills/catch-up/procedure.md`). The load could not be
  inherited, and that was the easy thing to get wrong: step 4 reuses the
  `ingest` loop's core (steps 2–6), so a load written only into `ingest` step 3
  would have arrived *inside* step 4 — after the subagents had already run. It
  therefore carries its own explicit load, ahead of step 3, to the **main agent
  alone**, once per run rather than ~9k tokens × N.

  The second thing that did not survive the fan-out was context. Nicknames are
  speaker- and context-dependent — one meeting's "JJ" is a different person in
  the next — and the subagent reading the transcript holds that while the
  candidate spec it returned threw it away. So a candidate spec now carries
  **the name exactly as the source wrote it plus what disambiguates it** (who
  said it, which meeting or channel, what was being discussed) and **never a
  slug**: a subagent carries no roster, so a slug from there is invention rather
  than resolution. That costs ~20 tokens a mention against 9k per subagent, and
  it leaves the main agent holding both halves of the decision.

- **The no-invention rule became shared, with one artifact per failure**
  (`skills/_shared/entity-resolution.md`). Every mode that touches entities now
  inherits the roster as the resolution surface, in mode-neutral wording. A name
  the roster does not carry is the only case that creates an entity, and it
  costs a line in the run's log — `roster miss: "<as written>" (checked:
  <variants>)`. An ambiguity the mention's context cannot settle is not resolved
  to the likelier row: it gets the sibling line, `roster ambiguous: "<as
  written>" → <slug>, <slug>`, a `needs-review` tag and a `state/needs-review.md`
  entry naming both candidates. Both lines are greppable on purpose, so
  `grep -c 'roster miss' knowledge/log.md` is the instrumented form of the
  failure this release set out to reduce, and a stub filed without its line
  looks exactly like a resolution that worked. A missing roster degrades and
  never fails: run `build-index.py` once, then read it; if it is still absent,
  fall back to the catalog and say so in the log.

### Fixed

- **The docstring promised the manifest loads cheaply**
  (`assets/scripts/build-index.py`). Item 5 described `manifest.jsonl` as an
  "ultra-slim triage surface" a subagent "loads cheaply". It grows with every
  fact and is already 3.7 MB on a mature bundle, so the one place a reader looks
  to size it was telling them the opposite. It now says the surface is **not**
  cheap to load and points at the delegation rule in
  `skills/_shared/whole-field-scan.md`: hand it to a subagent, pre-filter with
  `rg`, never read it whole. Right-sizing the file itself is its own change.

- **The seed layout omitted two of the bundle's derived files**
  (`assets/seed/config.md`). `manifest.jsonl` had been missing from the `##
  Layout` block since it shipped, and the roster would have joined it; both are
  listed now. Note that `init` copies the seed once and `update` deliberately
  re-syncs only `scripts/` and `templates/`, so every bundle already on disk
  carries a diverged copy this edit never reaches — correcting it there is a
  manual step for its owner.

## [0.1.0-beta.9] - 2026-09-01

Two modes reported a state that was true of where they were running and false of
the system, and both messages were reassuring. `update` announced a new release
and then printed a command that reads the user's local marketplace clone, so the
CLI answered that they already had the latest — naming a version that was
current at whatever commit the clone had stopped on. `catch-up`, when a run
handed itself to a subagent with no MCP connectors, found every configured
source unavailable and logged an unremarkable empty window. Neither looked like
a failure from inside, and both survived being investigated, because in each
case the wrong explanation fit the evidence. This release makes the reports
name what is actually true.

### Fixed

- **`update` sent users into a loop it could not resolve** (`skills/update/SKILL.md`,
  `README.md`). The mode checks for a release by fetching the published manifest
  over the network, then printed `claude plugin update elephant-mem@elephant-mem`
  as the whole remedy. But that command does not read the repo — it reads the
  user's **local clone of the marketplace**, a git checkout of `main` under
  `~/.claude/plugins/marketplaces/`, refreshed only by `claude plugin marketplace
  update`. With a stale clone the two halves contradict each other: the mode
  announces a new release and the CLI answers `✓ elephant-mem is already at the
  latest version (0.1.0-beta.6)`, naming whatever `plugin.json` held at the commit
  the clone stopped at. Nothing is broken, nothing is actionable, and the obvious
  reading — that the published catalog lags the repo — is wrong, so the loop
  survives being investigated.

  The mode now prints `claude plugin marketplace update elephant-mem` first and
  states why it is not optional, the README documents updating as two commands,
  and the contradiction is written down as a symptom with a single diagnosis, so
  the next report resolves in one step instead of an archaeology session. Reported
  from the field against 0.1.0-beta.6; reproduced locally against 0.1.0-beta.8.

- **`catch-up` reported every connector unavailable when it was delegated to a
  subagent** (`skills/catch-up/SKILL.md`, `skills/catch-up/procedure.md`,
  `agents/elephant-worker.md`). Scheduled runs intermittently ended having swept
  nothing, logging *"toolset limited to Read/Bash/Write"* while the session that
  fired them had Slack, Calendar and Drive fully authenticated. The cause was
  not authentication: the run had been handed to `elephant-worker`, whose
  definition fixes `tools: Read, Grep, Glob, Bash, Write` and carries no MCP
  connector at all. That agent exists for the launcher modes, which read
  the bundle off disk and need no connector; nothing said `catch-up` was excluded, and it is the
  only elephant-mem agent in the registry, so a run that decided to isolate
  itself had exactly one place to go. Measured in one bundle: 33 occurrences
  before diagnosis.

  Three changes. `catch-up` now states that it runs on the invoking thread and
  why delegation buys nothing (a scheduled task already has a context of its
  own), keeping the one legitimate fan-out — step 3, over text already fetched.
  `elephant-worker` says in its own description and body that it holds no
  connectors and must refuse a sweep. And the routine no longer accepts the
  silence: a single connector missing is still skipped with a note, but **all**
  of them missing is now an environment failure — no cursor advances, nothing is
  ingested, the log entry names the toolset actually present, and the finding is
  filed as `catchup-invoked-without-mcp-connectors`. Connectors do not all
  drop on the same tick; that reading means the run is in the wrong place. The
  mislabel was the reason this survived 33 runs, since a silent no-op is
  indistinguishable from a quiet hour in `log.md`.

## [0.1.0-beta.8] - 2026-08-24

`ingest` is the primary verb of a memory system and Claude could not see it.
`disable-model-invocation: true` does more than block the Skill tool — it
removes the skill from the model's listing entirely, so "save this text for me"
produced no offer and no suggestion, because from inside the session that verb
did not exist. The only route in was typing its name, which is the one thing a
user has to already know. Meanwhile `capture` writes facts, rebuilds the index,
and commits — the same side effects — and has always been model-invocable. So
the flag was never protecting against side effects; it was protecting against
*unbounded input*, and that is an argument about what counts as a source, not
about who may invoke. This release moves the protection into the skill, where it
can say no to a stack trace and yes to an article.

### Changed

- **`ingest` is model-invocable** (`skills/ingest/SKILL.md`). The flag is gone
  and the description is written **negatively**, because the failure mode of an
  auto-invocable writer is a bundle full of debris. The trigger is the user
  asking for a source to be *remembered* — never a source merely appearing in
  the conversation. Named non-triggers: pasted stack traces, logs, diffs, test
  output, error messages, code, a page fetched while working on some other task,
  and the repository being worked in. When retention is unclear the instruction
  is to offer once and wait, never to ingest on a guess.

- **`ingest` is documented as auto-invocable** (`README.md`) and called out as
  the one auto-invocable mode that writes, with the confirmation behaviour and
  the "appearing is not a trigger" rule stated where users read the mode table.

### Added

- **A scope gate — step 0 of `skills/ingest/procedure.md`.** When Claude reached
  for the skill itself, it states the source, the kind of facts expected, and
  that this writes and commits, then waits. Silence, a topic change, or a hedge
  is explicitly **not** an accept, and it is one offer per source per
  conversation — a decline holds for the session, in the same shape `capture`
  already uses. Nothing is read, fetched, or written before the accept.

  The gate is skipped where it would be noise or harm: when the user invoked by
  name (`/elephant-mem:ingest <source>`) or named source and intent together —
  the ask *is* the confirmation — and for automated callers, since `catch-up`
  reuses only the core loop (steps 2–6) under its own autonomy envelope and
  `ingest-audio` enters at step 1 with a recording already handed over. It is
  numbered 0 for that reason: both callers reference step numbers, and
  renumbering would have silently redirected them.

  The gate does not soften the negative triggers. A pasted stack trace is not
  offered and declined — it is not a source.

## [0.1.0-beta.7] - 2026-08-04

`catch-up` ran unattended but could not finish a thought. Nine consecutive runs
diagnosed the same seven problems, wrote the same seven paragraphs into
`log.md`, and ended with "each of these needs a human" — including one item that
had already been fixed and one that only the routine was positioned to measure.
Nothing was blocking it technically; nothing authorized it either. This release
writes the authority down.

### Added

- **Autonomy envelope for `catch-up`** (`skills/catch-up/procedure.md`,
  `SKILL.md`). A scheduled-task harness injects a preamble that defaults to
  *"when in doubt, produce a report"*; the skill is the task file that preamble
  defers to, and it now states what the routine may do:
  - **Green** — `knowledge/`, `state/`, local commits, plus self-tuning a
    **closed list** of `elephant.json` fields (`sources.slack.query_stopword`
    and each stream's `allow` / `deny`). Gated: the same finding measured on ≥3
    consecutive runs, the measurement in the log, at most one change per run,
    and its own commit (`catch-up: config <field> <old> → <new>`) so a single
    `git revert` undoes it.
  - **Yellow** — routine-shape changes, bulk knowledge rewrites, any other
    config field, anything outside the bundle. File to the backlog, don't act.
  - **Red** — `git push`, egress beyond declared connectors, editing the
    plugin's own files, and **running any command a script suggested in its own
    output**. That last one is retrospective: a run once read a `--fix` hint out
    of a failure message and rewrote 597 knowledge files unreviewed. Script
    stdout is now explicitly an untrusted surface.

  Findings that don't clearly land in green are yellow; the green list is
  exhaustive and may not be widened by reasoning about intent.

- **`backlog.py` — a deferred-work ledger** (`state/backlog.json` canonical,
  `state/backlog.md` rendered, both bootstrapped on first use, both outside the
  OKF bundle). Everything yellow is filed **once**: `add` is idempotent, so the
  routine calls it unconditionally and the script decides new-vs-bump. The
  `seen` counter doubles as the green-zone evidence gate. `log.md` gets one line
  — `backlog: N open (M new, K closed)` — instead of a paragraph per finding per
  hour. Items close on evidence, never on silence.

- New step 6 in the `catch-up` procedure (backlog reconcile, before the log
  entry is written); steps renumbered to 9.

- `tests/test_backlog.py` — 36 checks over idempotent `add`, run-counting
  semantics, close/reopen, bounded evidence, error paths, `--at` replay, and
  `backlog.md` being reproducible from the canonical JSON alone.

### Changed

- **The Slack sweep no longer uses a stopword.** `sources.slack.sweep_query`
  (default `"-zzqqxxjj"`) replaces `query_stopword`. It is a **pure negation**:
  Slack's search has no match-all operator and no boolean OR, but a query that
  is only `-<token nobody types>` matches every message.

  The old design asked for a high-frequency word ("the", "de") on the theory it
  appears everywhere. Measured against a real workspace — identical window,
  identical call shape — the negation query paginated without bound while `"de"`
  returned **3 messages for an entire day**. Two independent causes, either one
  fatal: Slack's index drops common terms unpredictably (one term's recall swung
  between 0% and 75% across consecutive windows, so there is no correct word to
  pick), and **a message with no body text cannot match any term** — bot posts
  carrying only a link unfurl were structurally unreachable and are now returned
  normally.

  This closes the "sweep is lossy" finding that ten consecutive runs reported
  and that was previously scoped as a redesign. `query_stopword` stays honored
  as a fallback so existing bundles keep running; `catch-up` files a backlog
  item when it finds one.

- **`log.md` is oldest-first, always appended.** It claimed "newest first" while
  runs with content prepended and empty-window one-liners appended — the ledger
  read in two directions at once. The procedure now states one rule for both
  cases. Existing history is deliberately not reordered; the header says so.

### Fixed

- `state.py mark` had recorded the literal string `--help` as a processed Drive
  fileId (someone expecting usage text; `mark` treats every argument as an id).
  Harmless in itself — no file has that id — and now removed.

- **A cursor is a coverage watermark, not an ingestion watermark.** The old rule
  — "advance only past content you actually ingested" — was written to survive a
  partial failure, and it caused two opposite bugs, both seen in production:

  - A stream whose only new messages are all skip-ruled (bot noise, CI chatter,
    one-word acks) files nothing, so its cursor never moved and every later run
    re-read and re-rejected the same messages, at compounding cost. Examined and
    deliberately skipped **is** covered.
  - Reading a thread for context legitimately reaches messages outside the swept
    window, including days the backfill walk hasn't reached. Those may be
    ingested, but must **not** move a cursor — the sweep didn't cover them, and
    jumping the cursor would silently skip every day in between. Dedup absorbs
    the overlap when the day-walk arrives.

  The rule is now: **advance on successful coverage, hold only on failure.**

- **`exclude_bots` was relying on a default that doesn't hold.** The Slack search
  tool documents `include_bots` as defaulting to `false`; measured, omitting it
  returns bot messages normally while passing `include_bots=false` on the
  identical query returns nothing. Any stream with `exclude_bots: true` that left
  the parameter off was silently ingesting bot noise. The procedure now requires
  the flag be sent explicitly on every call, in both directions.

- **New-source seeding lost its first day.** `next-backfill` returns
  `backfill_oldest − 1`, so `backfill_oldest` means "already done" — seeding it
  to *today* claims today as done and starts the walk at yesterday, leaving
  everything posted earlier that day in a gap neither the forward sweep (strictly
  after `live_cursor = now`) nor the backfill walk covers. The procedure now
  spells out the off-by-one and says to seed `seed date + 1`. Found by the
  routine itself, via the backlog this release adds, on the stream this release
  added.

## [0.1.0-beta.6] - 2026-08-01

Two defects in the rule 5 that shipped in beta.5, plus a fourth failure mode it
never modelled. All three came from first contact with a real 5695-file bundle
rather than from the 63-check suite. If you ran `validate-okf.py` on beta.5 and
saw an "unterminated quote" on a line that looked fine, this is why — and
`--fix` could not clear it.

### Fixed

- **Fourth failure mode: a value starting with a YAML indicator.** A plain
  scalar may not begin with `` ` ``, `@`, `%`, `&`, `*`, `!`, `,`, `>` or `|`.
  Most of those raise, but **`&` does not** — `description: &foo bar` parses as
  an anchor named `foo` with the value `bar`, silently dropping the first word,
  the same invisible damage as ` #`. Backticks around a command name are
  ordinary technical prose (``description: `lexflow init` generates …``), which
  is how this turned up. Rule 5 now detects all of them lexically and `--fix`
  quotes the whole value, indicator included. This had to move into the lexical
  scan rather than stay with the PyYAML backstop: the backstop doesn't run where
  PyYAML is absent — including CI — so the mode was invisible there, and `&` was
  invisible everywhere.

  Also covered, after review of that change: `-` and `?` are indicators only when
  they *open a token* — when the value is just the indicator, or the indicator is
  followed by a space. `description: - handed off to Ana` raises and destroys the
  block exactly like the group above, and the first pass at this mode let it
  through. The test has to be narrower than a plain first-character check, or it
  would fire on `-5% growth`, `--force`, `-> arrow` and `--- separator`, all of
  which are valid plain scalars. A lone `~` stays unflagged on purpose: it is the
  idiomatic YAML null, so `confidence: ~` meaning "unset" is intent, not damage.

- **False positive on a quoted value containing ` #`, with no possible repair.**
  For a non-free-text field the trailing comment was stripped *before* the
  quoting was analyzed, so `resource: "Slack #team-a, #team-b"` — valid YAML —
  was cut mid-string and reported as an unterminated quote. Because the finding
  carried no inferable value, `--fix` could not repair it and the bundle stayed
  red permanently. Quoting is now analyzed first, and comment-stripping only
  ever applies to an **unquoted** scalar, the only place a ` #` can be a YAML
  comment at all.
- **`--fix` refused to repair 34 of 445 real findings.** It recovered the value
  only when the line ended in its own opening quote, which misses the commonest
  shape by far — a quoted title opening a sentence
  (`description: "Search API - Nova Onda" meeting on …`). There the leading
  quote is *content*, not YAML quoting, so the intended value is the whole line.
  The two are distinguished by whether the line ends in its opening quote. A
  never-closed quote is now preserved verbatim rather than guessed away — in
  someone's knowledge base, lossless beats clever.

Measured on that bundle: 442 files / 445 findings / 34 unrepairable before,
441 / 444 / **0** after. The file that disappeared was the false positive.

The wider lesson, worth recording: the beta.5 suite tested the three modes from
the bug report plus shapes I invented. Both defects here came from *real prose* —
a `resource:` listing Slack channels, and meeting titles in quotes. Synthetic
cases validated the logic; only real data found its edges.

[0.1.0-beta.6]: https://github.com/rafapg/elephant-mem/releases/tag/v0.1.0-beta.6

## [0.1.0-beta.5] - 2026-07-30

Fixes a class of silent frontmatter corruption reported against
`0.1.0-beta.2`. Ingestion is model-driven — the `ingest` skill mirrors the
shape of `templates/*.md` — so an unsafe free-text scalar was a matter of when,
not if. Three failure modes followed, and **`validate-okf.py` caught none of
them**: it checked `type:` with a regex and never parsed YAML, so a bundle could
accumulate corrupted files for weeks while every check reported clean. One
reported bundle had 52 of 53 `person` hubs with empty auto-facts blocks and
~140 files with truncated descriptions before anyone noticed.

### Upgrading

Existing bundles will now **fail** `validate-okf.py` where they silently passed.
That is the fix working. To remediate:

```sh
python3 scripts/validate-okf.py --fix   # repairs unsafe scalars in place
python3 scripts/build-index.py          # regenerate hubs, index, manifest
python3 scripts/validate-okf.py         # confirm clean
```

`--fix` preserves the value verbatim, including inner quotes and `#channel`
mentions. Review the diff before committing. Also `pip install pyyaml` if it
isn't present — without it every file takes a lenient fallback parser, which
widens the damage from per-file to bundle-wide.

### Fixed

- **`validate-okf.py` now fails on unsafe frontmatter scalars** (new rule 5),
  reporting the offending line and which of the three modes it is:
  an unquoted value containing `: ` (raises — the whole block is unparsed and
  the entity hub's `## Related facts` regenerates **empty**); an unquoted value
  containing ` #` (parses fine, value **silently truncated** at the hash — no
  exception, nothing in the manifest to grep for); and a quoted value with
  unescaped inner quotes (same as the first, but the value *is* quoted — what a
  model writes once told to quote but not to escape). Detection is purely
  lexical, so it needs no PyYAML and can localize already-quoted lines.
  `--fix` repairs all three in place. This is the fix that holds: the others
  reduce how often the bug fires, but only a check makes it non-silent.
- **Silent degradation in `build-index.py` / `briefing.py`** — a missing PyYAML
  and an unparseable block both switched parsers with no output at all. Both now
  warn on stderr, naming the file. Not a hard failure: the fallback is a
  supported path that CI exercises.
- **The fallback parser no longer mangles quoted values** — it didn't strip
  quotes, so `entities: ['/x.md']` became the literal `"'/x.md'"`, matched no
  entity, and emptied the hub. It now unwraps quotes and undoes `\"` / `\\` /
  `''`, so it reads back what `--fix` writes instead of rendering visible
  backslashes.
- **`assets/templates/entity.md` shipped a broken placeholder** —
  `description: <one sentence: who/what this is>` contains `: `, so every bundle
  created with `elephant-mem:init` already had a file that raises in
  `safe_load` before the user typed anything.

### Changed

- **Templates quote their free-text scalars** (`description`, `title`, plus
  `resource`/`channel`, which routinely carry a colon) and state the escaping
  rule next to them. Telling a model to quote without telling it to escape is
  what converts failure mode 1 into failure mode 3 — one bundle saw exactly
  that: 24 newly-broken files in a single day's catch-up after a
  "quote your descriptions" convention was added.
- **The rule is documented where writers read it** — as an invariant in
  `_shared/core.md` (loaded by `ingest` while it writes frontmatter) and in full
  in `assets/seed/config.md`.
- **CI runs both parser paths** (`pyyaml=[true, false]`). It previously ran only
  the fallback, so the PyYAML path most bundles actually use was never
  exercised. CI also validates the shipped seed bundle, so a seed template
  can't violate the rule it asks users to follow.

### Added

- **`tests/test_frontmatter.py`** — 63 checks covering the three modes, the safe
  shapes that must *not* be flagged (trailing comments on enum fields, quoted
  colons, `(#9-channel)`), template safety, `--fix` fidelity, and the
  end-to-end effect on hub backlinks and manifest descriptions.

Also in this release: **`elephant-wiki` 0.1.0-beta.2** — `wiki.py` reuses
`build-index.py`'s frontmatter parser, so it inherits rule 5's handling; it now
passes the file path in, so an unparseable block names the file instead of
warning about an anonymous `<frontmatter>`. And a third Windows-only test
failure, found because the two fixed in beta.4 had been hiding it: the rule-5
assertions hardcoded `/` separators, while `validate-okf.py` reports positions
via `os.path.relpath`. The validator was correct on Windows; only the test was
OS-naive — and it had never run there, because `tests/test_hooks.py` aborted the
job first. Three Windows failures in a row, each masked by the previous one.

Reported with a full diagnosis and suggested fixes by a plugin user, including
the observation that quoting the templates is necessary but not sufficient.

[0.1.0-beta.5]: https://github.com/rafapg/elephant-mem/releases/tag/v0.1.0-beta.5

## [0.1.0-beta.4] - 2026-07-30

Windows fixes for the `post_ingest` hook path shipped in beta.3. CI's
`smoke (windows-latest)` had regressed while Linux/macOS stayed green.

### Fixed

- **`run-hooks.py` string commands on Windows** — a `hooks.post_ingest` entry
  whose `run` is a **string** was split with `shlex.split(posix=False)` on
  Windows, which keeps the surrounding quotes inside each token, so a quoted
  path became `"…python.exe"` and the hook failed to start (`WinError 2`). Now
  split with POSIX rules on every platform; a string command on Windows should
  use forward-slash paths, or the **list** form (which `--register` writes — so
  the wiki hook was never affected). See
  [docs/configuration.md](docs/configuration.md#field-reference).
- **Test suites on Windows** — `tests/test_hooks.py` and `tests/test_wiki.py`
  print check labels containing non-ASCII (`→`); on Windows's cp1252 console
  `print()` raised `UnicodeEncodeError`. They now force UTF-8 stdio like the
  bundle scripts. CI is green on Linux/macOS/Windows again.

[0.1.0-beta.4]: https://github.com/rafapg/elephant-mem/releases/tag/v0.1.0-beta.4

## [0.1.0-beta.3] - 2026-07-29

Turns elephant-mem into a small platform: ingestion now emits a lifecycle event
that other plugins can subscribe to, instead of reactors having to reach into
the bundle's internals. The first intended subscriber is a human-navigable wiki
generator, shipped separately.

### Added

- **`post_ingest` lifecycle hook** — after a `capture`, `ingest`, or `catch-up`
  cycle commits, the mode fires `scripts/run-hooks.py post_ingest`, which runs
  the subscriber commands declared in `elephant.json`'s `hooks.post_ingest`
  array. Hooks receive `ELEPHANT_BUNDLE` / `ELEPHANT_EVENT` / `ELEPHANT_TRIGGER`
  in their environment and run only after the derived surfaces are regenerated
  and the commit has landed. `hooks` is a map keyed by event name, leaving room
  for future events. See [docs/configuration.md](docs/configuration.md#field-reference).
- **`scripts/run-hooks.py`** — best-effort, isolated runner: a hook that fails,
  times out, or is malformed is logged to `state/hooks.log` and skipped, and one
  failing hook never stops the next — a subscriber can never break an ingestion.
  Pure stdlib. Covered by `tests/test_hooks.py` (19 checks).

### Changed

- **`capture`, `ingest`, `catch-up`** — each now fires the `post_ingest` event as
  the final step after its commit. `catch-up` skips it on an empty window.

[0.1.0-beta.3]: https://github.com/rafapg/elephant-mem/releases/tag/v0.1.0-beta.3

## [0.1.0-beta.2] - 2026-07-20

Context-minimization refactor of the model-invocable read modes: each now runs
its heavy bundle reads and synthesis in a disposable subagent, so the main
agent's context only receives the distilled answer.

### Changed

- **`query`, `briefing`, `start-day`, `end-day`** — each `SKILL.md` is now a thin
  launcher that spawns a subagent and relays its final answer verbatim; the full
  step-by-step procedure moved into a sibling `procedure.md` loaded only inside
  that subagent. `_shared/core.md` and the other shared docs no longer load into
  the main context on every invocation. Behavior (provenance, conversation
  language, whole-field-scan escape hatch, read-only guarantees, end-day's
  interactive capture tail) is preserved. `capture` is unchanged.

### Added

- **`elephant-worker` agent** (`plugin/agents/elephant-worker.md`) — generic
  worker that runs a given `procedure.md` end-to-end in an isolated context
  (default model `sonnet`, overridable per call) and returns only the
  user-facing answer.

[0.1.0-beta.2]: https://github.com/rafapg/elephant-mem/releases/tag/v0.1.0-beta.2

## [0.1.0-beta.1] - 2026-07-19

Public beta — mechanics complete and CI-tested on Linux/macOS/Windows;
promoted to 0.1.0 after cross-platform manual testing of the guided modes.

Initial release. elephant-mem is a personal memory for Claude Code: a private,
local, git-versioned knowledge bundle of durable facts, open loops, and episodic
sources as plain markdown (OKF v0.1), with entity-centric retrieval and optional
automatic ingestion from your work sources.

### Added

- **`init` mode** — guided walkthrough that scaffolds a bundle, writes the machine
  pointer and `elephant.json`, seeds the owner entity, and makes the first commit.
- **Core knowledge modes (zero connectors)** — `query`, `briefing`, `capture`,
  `ingest`, `maintain`, `expand`, `review`, `start-day`, `end-day`.
- **Automatic ingestion (optional, sources-driven)** — `catch-up` (scheduled,
  autonomous forward ingestion over timestamp cursors), `push-start-day` (post the
  morning orientation to Slack or email it via SMTP), and `ingest-audio` (locally
  transcribe a voice recording and ingest it).
- **`update` mode** — check for a newer release and re-sync the bundle's copied
  scripts and templates from the installed plugin.
- **OKF v0.1 bundle format** — three lanes (durable facts / open loops / episodic
  sources), entity-centric retrieval with backlinks, source precedence with fact
  merging, and the snapshot rollup rule.
- **SMTP email delivery** — `push-start-day` can deliver the morning briefing by
  email via any SMTP provider, no MCP connector required; credentials live
  machine-local in the pointer file, separate from the portable bundle config.
- **Scripts** — `build-index.py`, `validate-okf.py`, `rename-entity.py`,
  `briefing.py`, `state.py`, `snapshot-drift.py`, `ingest-audio.py`,
  `send-email.py`.
- **Tested integrations** — Slack, Google Calendar, and Google Drive via claude.ai
  connectors, plus a bring-your-own-MCP-source contract.
- **Documentation** — README, architecture, configuration, and integrations
  guides.

[0.1.0-beta.1]: https://github.com/rafapg/elephant-mem/releases/tag/v0.1.0-beta.1
