<div align="center">

# elephant-mem

*an elephant never forgets*

![license](https://img.shields.io/badge/license-MIT-black?style=flat-square)
![elephant-mem](https://img.shields.io/badge/elephant--mem-v1.0.0--rc.5-black?style=flat-square)
![elephant-wiki](https://img.shields.io/badge/elephant--wiki-v0.1.0--beta.4-black?style=flat-square)
![elephant-trunk](https://img.shields.io/badge/elephant--trunk-v0.1.0--beta.3-black?style=flat-square)
![elephant-whatsapp](https://img.shields.io/badge/elephant--whatsapp-v0.1.0--beta.1-black?style=flat-square)
![claude code](https://img.shields.io/badge/claude--code-plugin-black?style=flat-square)
![ci](https://img.shields.io/github/actions/workflow/status/rafapg/elephant-mem/ci.yml?branch=main&style=flat-square&label=ci)

</div>

## what it is

elephant-mem is a personal memory for Claude Code. It accumulates the **facts**,
**people**, **decisions**, and **open loops** from your work sources into a
private knowledge base you can query from any Claude Code session — "what do we
know about Jane Doe", "what did we decide about the billing rewrite", "what's
still open on my plate".

Your knowledge lives as plain **markdown + git** in a bundle directory on your
own machine. It is `cat`-readable, `git diff`-able, and never leaves disk. No
database, no cloud, no embeddings — just files you can read, grep, and version.

## how it works

Three lanes, routed by lifetime, reached through entities:

- **durable facts** — atomic, one claim per file, that stay true over time.
- **open loops**: commitments the owner owes or is owed, which eventually close.
- **episodic sources** — the raw provenance every fact was extracted from.

Entities (people, projects, tools, concepts) are the **navigation spine**: facts
hang off them via backlinks, and retrieval walks the entity, not a flat list.

```
my-memory/                     # your bundle (private, git-versioned, off in $HOME)
  knowledge/
    facts/<slug>.md            # atomic durable facts
    entities/<kind>/<slug>.md  # people | org | project | tool | concept | ...
    tracking/loops/<slug>.md   # open loops
    sources/<YYYY-MM>/...       # provenance, one file per source
    index.md  log.md           # derived / episodic ledger
  elephant.json                # owner, languages, timezone, sources
  state/  scripts/  templates/
```

## install

**Prerequisites** — have these on the machine first:

- **Claude Code** (the CLI) — [install guide](https://docs.claude.com/en/docs/claude-code).
- **git** — used to version your bundle.
- **Python 3.10+** — the bundle scripts are stdlib-only, nothing to `pip install`.

**1. Add the marketplace** (this repo hosts it):

```
claude plugin marketplace add rafapg/elephant-mem
```

**2. Install the plugin** (user scope, so it's available in every project):

```
claude plugin install elephant-mem@elephant-mem --scope user
```

The name is `<plugin>@<marketplace>` — here both are `elephant-mem`.

**3. Verify** — run `/plugin` and confirm `elephant-mem` and its `elephant-mem:*`
modes are listed.

**4. Create your bundle** — in any Claude Code session:

```
/elephant-mem:init
```

`init` walks you through creating the bundle (default `~/elephant`), registers a
machine-level pointer to it, seeds your owner entity, and makes the first commit.
Under two minutes to a working bundle.

> **Windows** (no WSL needed): the commands are identical — they run in the Git
> Bash shell Claude Code already uses. See [platforms](#platforms) for the Python
> note.

## the modes

Every mode is namespaced `elephant-mem:<mode>`.

**Auto-invocable** — Claude reaches for these on its own when the conversation
calls for it (you can also invoke them explicitly):

| mode | what it does | invocation |
|---|---|---|
| `query` | recall what's known about a person / project / topic (entity-first) | `/elephant-mem:query <topic>` |
| `briefing` | time-first digest — "what's relevant in the last N days" | `/elephant-mem:briefing` |
| `capture` | save a durable decision reached in the current conversation | `/elephant-mem:capture` |
| `start-day` | morning orientation: agenda + overnight digest + your open loops | `/elephant-mem:start-day` |
| `end-day` | evening wrap: what happened, what's pending | `/elephant-mem:end-day` |
| `ingest` | extract facts from a URL / file / pasted text you want remembered | `/elephant-mem:ingest <source>` |

`ingest` is the one auto-invocable mode that **writes**. Ask for a source to be
remembered and Claude reaches for it; when it reaches for it on its own it first
states what it is about to file and waits for you to accept. Invoking it by name
skips that confirmation. A source merely appearing in the conversation — a
pasted stack trace, a page opened while debugging — is never a trigger.

**Explicit** — deliberate operations you invoke by name or from a scheduled
task (they have side effects or run unattended):

| mode | what it does | invocation |
|---|---|---|
| `init` | create and register a new bundle (the front door) | `/elephant-mem:init` |
| `catch-up` | scheduled autonomous ingestion of everything new since last run | `/elephant-mem:catch-up` |
| `push-start-day` | post the morning orientation to your Slack self-DM | `/elephant-mem:push-start-day` |
| `ingest-audio` | transcribe a voice recording and ingest it | `/elephant-mem:ingest-audio` |
| `maintain` | resolve conflicts, consolidate, decay, drift-check | `/elephant-mem:maintain` |
| `close-loops` | optional daily sweep: close or drop open loops the evidence shows delivered or obsolete | `/elephant-mem:close-loops` |
| `decay` | expire open loops silent for 30 days, and loops that are not the owner's | `/elephant-mem:decay` |
| `review` | clear the low-confidence needs-review queue | `/elephant-mem:review` |
| `expand` | propose derived facts, relations, and promotions | `/elephant-mem:expand` |
| `update` | check for a newer release and re-sync bundle scripts/templates | `/elephant-mem:update` |

The four routines meant for a schedule (`catch-up`, `push-start-day`,
`close-loops`, `decay`) are technically model-invocable. A scheduled task hands
its prompt to Claude wrapped in a preamble, so it reaches the mode through the
Skill tool, and that tool refuses a skill that blocks model invocation. Two
things keep them explicit instead: their descriptions tell Claude to run them
only when the prompt names them, and never for "catch me up" or "what's still
open"; and each one stops before doing anything when the prompt that started
the turn does not name it.

## integrations

The **core modes need zero connectors** — they operate on the local markdown
bundle alone. Automatic ingestion (`catch-up`, `push-start-day`) is optional and
driven by a `sources` block in `elephant.json`.

Tested integrations, via claude.ai connectors (e.g. Claude Desktop): **Slack**,
**Google Calendar**, **Google Drive**. Any MCP-backed source can be added with
the same shape — see [`docs/integrations.md`](docs/integrations.md) for setup and
the bring-your-own-source contract.

## platforms

Tested on **macOS** and **Linux**. **Native Windows is supported — no WSL
required**: Claude Code on Windows already requires Git for Windows, and its
bundled Git Bash is the shell every command here runs in. You need Python
3.10+ (from python.org or the Microsoft Store); all bundle scripts read and
write files with explicit UTF-8 encoding, so non-ASCII content in your
knowledge is handled the same way on every platform. Core scripts
(`build-index.py`, `validate-okf.py`, `briefing.py`, `state.py`, etc.) are
**Python 3 stdlib only**, no dependencies to install. Windows support is
**community-tested — reports welcome** (the maintainer develops on macOS).
The exception is the optional `ingest-audio` mode: WhisperX is not supported
(and not recommended) on Windows — see its own prerequisites in
[`plugin/skills/ingest-audio/procedure.md`](plugin/skills/ingest-audio/procedure.md).

## privacy

- The bundle is **local and private**. It is created outside this repo, lives on
  your machine, and is git-versioned with **local commits only — never pushed**.
- This repo ships **mechanics only** — the plugin, scripts, and docs. It contains
  no knowledge.
- Never point the plugin at data you can't keep on disk. The bundle can hold
  sensitive material (financials, personnel, private-channel content); treat it
  accordingly and never publish it.

## updating

```
elephant-update
```

One command for a path that used to be three: it refreshes your local clone of
the marketplace, updates the installed plugins of the family, re-syncs the
bundle's copied `scripts/` and `templates/`, rebuilds the index, validates, and
commits the result inside the bundle (locally, never pushed). From inside Claude
Code, `/elephant-mem:update` is the other route.

Read modes nudge you at most once a week when a release is available, and every
mode checks the bundle's copy against the installed plugin before it does any
work — a bundle running scripts four releases old is the failure this exists to
catch. Neither ever updates anything on its own.

The command ships inside the plugin, on the PATH Claude Code hands its own
processes. To reach it from a terminal, a full run writes a launcher at
`~/.local/bin/elephant-update` every time it runs — set `ELEPHANT_BIN_DIR` to
put it somewhere else. If that directory is not on your PATH, the run prints the
line to add.

Underneath, updating the plugin itself is still **two** commands, in this order,
and `elephant-update` runs both for you:

```
claude plugin marketplace update elephant-mem
claude plugin update elephant-mem@elephant-mem
```

The first one is easy to miss and it matters. `claude plugin update` does not
read this repo — it reads your **local clone of the marketplace**, a git
checkout of `main` under `~/.claude/plugins/marketplaces/`. Until you refresh
that clone, the CLI will cheerfully report `✓ elephant-mem is already at the
latest version` and name a version older than the badge above. Nothing is
broken and nothing is lagging on the publishing side — your clone is just
behind.

### four plugins, four version cycles

This marketplace ships **four** plugins: `elephant-mem` (the memory),
`elephant-wiki` (an optional [static wiki](elephant-wiki/) over your bundle),
`elephant-trunk` (an optional [skill](elephant-trunk/) that takes a loose topic to
dispatched work, reading every *how* from your own tagged facts) and
`elephant-whatsapp` (an optional [source](#elephant-whatsapp) that reads WhatsApp
Desktop on a Mac). They are
installed separately and **versioned independently**: the wiki changes far less
often than the memory, and the trunk started its own count at 0.1.0-beta.1, so
the numbers in the badges above drift apart on purpose.
A lower version of any of the other three does not mean it is out of
date.

Each plugin carries its own changelog and its own git-tag namespace:
[`elephant-mem`](CHANGELOG.md) under `v0.1.0-beta.N`,
[`elephant-wiki`](elephant-wiki/CHANGELOG.md) under `wiki-v0.1.0-beta.N`,
[`elephant-trunk`](elephant-trunk/CHANGELOG.md) under `trunk-v0.1.0-beta.N`, and
[`elephant-whatsapp`](elephant-whatsapp/CHANGELOG.md) under `whatsapp-v0.1.0-beta.N`. Up to
wiki 0.1.0-beta.2 a wiki bump was written into the `elephant-mem` release that
shipped it instead; that history stayed where it is, and the wiki's own file
links back to it.

### elephant-whatsapp

Reads WhatsApp as one more source of `catch-up`. It works only on a Mac with
WhatsApp Desktop, reads its local database, and never talks to the WhatsApp service.

- **What enters**: direct conversations you have answered, and the groups you choose.
  A message from any other conversation never leaves the database.
- **What the model does not see**: passwords, codes, API keys, CPF, card, bank and Pix
  data and phone numbers are masked in code first. The masks are patterns, so a secret
  written in an unexpected way can pass.
- **What stays behind**: the batch is deleted once its notes are committed. What the
  model read remains in Claude Code's own session transcripts under `~/.claude`.
- **The permission**: macOS guards other apps' data. A small program, compiled on your
  Mac from [one C file](elephant-whatsapp/assets/reader/reader.c), is the only thing you
  give Full Disk Access to. Claude Code never needs it.

`/elephant-whatsapp:source` sets it up with you: the reader, the permission, the
groups, and which conversations are personal.

### elephant-trunk

`/elephant-trunk:trunk <topic>` studies a topic with your memory, converges on an
approach with you in a short conversation, and dispatches the work to Claude Code
sessions (on orq, or in the same session) that carry it to a pull request, and
then follows the work to the merge, the deploy and a health check (below). The
skill is a skeleton: how you like a topic studied, how you dispatch and which
recipes fit are read from your facts, tagged with your how-I-work tag plus one of
`trunk-study`, `trunk-dispatch` or `trunk-recipe`. With no such facts it offers to
read your past sessions (after a cost estimate) or to interview you.

The how-I-work tag is set per bundle in `elephant.json` as `trunk.tag` and
defaults to `how-i-work` (see [configuration](docs/configuration.md#trunk)). Its
mechanics run from the plugin (`trunk.py`, stdlib only), find the bundle the way
`elephant-wiki` does (`--bundle`, then `ELEPHANT_BUNDLE`, then the pointer file),
and keep each run's raw record under `<bundle>/state/trunk/`, git-ignored.
`trunk.py sessions` needs no bundle.

**Who merges and who deploys.** There is no `manual` or `automatic` setting.
Past the pull request the trunk decides each merge the way you would, from your
own facts in the area `trunk-follow` (tagged with your how-I-work tag): whether
the approvals that arrived are enough for this change, given who it asked to
review and how critical the change is; whether this is the hour for it; and
whether you said anything for this run. Only a fact you captured yourself counts
toward a merge; one a feed brought in never does. A floor stays under that
judgment: the run's own reviewer approved exactly the commit that merges and it
is still the head, GitHub gates the base (required checks, auto-merge allowed:
the trunk runs `gh pr merge --auto --merge --match-head-commit` and never reads
CI itself), and the run has no hold. "Don't merge before I approve" said for a
run is a hold, and only you lift it. A repository with no remote merges locally
instead, once its tests pass on that commit and your checkout of the base is
clean. A critical change in a repository where the merge deploys waits for
business hours (below). After the merge the trunk follows the deploy as the
repository defines it: a web service's own deploy, an `elephant-mem` tag and
release (under the prefix of the plugin whose version the change bumped; none
when it bumped none), or `lexflow deploy` with its dry run first (it stops and
hands over to you if the deploy would ask for a secret, and never supplies or
records one). Where it cannot tell what the deploy is, it stops at the merge.
Health checks only read. Two limits are known: a fact counts as yours when its
source says `claude-code`, which content pasted into a session can carry too,
and whether GitHub re-checks the approved commit against a push made after the
auto-merge was scheduled is unconfirmed.

**The follow.** A dispatched run waits on what comes next (its team, the
approval, the hour, the merge, the deploy, the health check), and
`/elephant-trunk:follow` is the routine that watches it: each tick polls the
waiting runs, wakes an orq session for each change that needs a decision, and
sends you a Slack note for each one that does not. Schedule it **once**, as a
Claude Desktop scheduled task whose prompt is `/elephant-trunk:follow`, hourly,
**Local**, pointed at your bundle folder, with worktree off and a permissive
permission mode. Before creating it, look in `~/.claude/scheduled-tasks/` for a
task that already carries that prompt: a second copy makes every tick run
twice (the queue's locks still deliver each event once, but you pay for both).
Then use the task's "Run once" to approve the `gh`, `orq` and Slack prompts,
so the unattended ticks do not stall; to see first what a tick would do,
`/elephant-trunk:follow --dry-run` in any session reads everything and changes
nothing. It needs `gh` logged in, `orq` on your
`PATH`, and the Slack connector in the app; the notes go to the channel a
`trunk-follow` fact names, else to your self-DM (`delivery.start_day.channel_id`
when it goes `via: "slack"`). Like `catch-up`, it runs only while the app is
open: a missed tick is not replayed, and the next one reads the state as it is
then (an hour a held run waited for, passed meanwhile, opens it at once).

**Business hours** hold a critical change's merge, in a repository where the
merge deploys, until they open. They are set in `elephant.json` as
`trunk.business_hours`, read in the bundle's top-level `timezone`:

```json
{ "timezone": "America/Sao_Paulo",
  "trunk": { "business_hours": { "days": ["mon", "tue", "wed", "thu", "fri"],
                                 "start": "09:00", "end": "18:00" } } }
```

With none set, they are Monday to Friday, 09:00 to 18:00. Prefer an IANA zone
name: a fixed offset such as `-03:00` follows no daylight saving.
`trunk.py hours` prints whether they are open now, when they close and when they
open next.

`elephant-update` updates **every installed plugin of the family**, the wiki,
the trunk and the WhatsApp source included, so none of them needs a command of its
own. The plan it shows before asking has a line for each of the four, and a release that
moves only the trunk shows as `elephant-trunk: <installed> → <new>` even though
nothing is copied into your bundle for it. A plugin you never installed is shown
as not installed and is never installed for you. What is `elephant-mem`-only is
the weekly nudge, which compares that one version, so a release that moves only
the wiki or the trunk never prompts you; and the preflight's stop: a stale wiki
file is named and the mode carries on, because the wiki renders your memory
rather than running it.

## docs

- [architecture](docs/architecture.md) — the OKF model, the three lanes, entity
  retrieval, and why markdown + git (and no DB).
- [configuration](docs/configuration.md) — the pointer file, `elephant.json`, and
  operational state.
- [integrations](docs/integrations.md) — Slack / Calendar / Drive setup,
  scheduling the routine, and bring-your-own MCP sources.
- [updating](docs/updating.md) — the `elephant-update` command, the preflight
  every mode runs before it works, and the launcher that makes the command
  reachable from a terminal.
- [elephant-trunk](elephant-trunk/CHANGELOG.md) — the trunk plugin's own
  changelog; its `trunk.tag` key is in [configuration](docs/configuration.md#trunk).
- [elephant-whatsapp](elephant-whatsapp/CHANGELOG.md) — the WhatsApp source's own
  changelog.
- [changelog](CHANGELOG.md).

## license

MIT — see [LICENSE](LICENSE).
