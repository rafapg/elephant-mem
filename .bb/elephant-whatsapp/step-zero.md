# Step zero: can a launchd process read the WhatsApp database?

Measured on 2026-12-24, macOS 26.7.3. The probe was a small C program, signed ad
hoc, that opens `ChatStorage.sqlite` with `mode=ro` and prints error codes and
row counts only. It never got past `open()`, so no message was read.

| launched by | who macOS held responsible | what happened |
|---|---|---|
| the Claude Code shell | Claude Code, not the probe | a prompt for `kTCCServiceSystemPolicyAppData` (data from other apps) was opened; `open()` blocked until the probe was stopped |
| a new launchd job | the probe itself, by its path | `kTCCServiceSystemPolicyAllFiles` (Full Disk Access) was denied, `authValue=0`; the log shows no prompt for this request; `open()` was still blocked when the job was removed, 12 seconds or more later |

## What follows

- **Whoever launches the reader is who receives the permission.** Started by the
  routine, the grant goes to Claude Code as a whole. Only a launchd job keeps it
  on a single program.
- **A missing permission can look like a hang, not an error.** The reader needs
  its own time limit, started before the first `open()`, and has to report
  `no-permission` when it expires.
- An earlier study read the database from a Claude terminal with no prompt. This
  test did not reproduce that.

## The installed reader, same day

Started by launchd twice, 17 seconds apart, it read the database both times. Full Disk
Access was not in force. macOS opened a prompt for `kTCCServiceSystemPolicyAppData` on
each run, and each was allowed by hand in about 2.5 seconds (`authValue=2`,
`authReason=2`).

- **The narrower permission opens the database, but it did not outlast the run.** The
  second run asked again. An unattended routine cannot depend on it, so the reader needs
  Full Disk Access.
- **`ok` from the reader does not prove Full Disk Access.** The proof is a run with no
  `AUTHREQ_PROMPTING` line for the reader in the `tccd` log.
- The real schema matched the one the reader expects for listing conversations.
  Reading messages has not been tried.

**With Full Disk Access on, it is enough.** The owner turned it on for the reader at
16:03, and macOS stored it against the program's `cdhash`. Two more runs under launchd
read the database, and the `tccd` log has no prompt for the reader in either. The hash is
that of this one build, so a rebuilt reader is expected to need the grant again.

## Not established

- Why the launchd `open()` stayed blocked after the denial. A second request may
  have been waiting behind the prompt the first run had left open.
- Whether a rebuilt program needs the grant again. Expected, since an ad
  hoc signature changes with the build.
- Whether allowing the Claude Code prompt lasts beyond the running process.
