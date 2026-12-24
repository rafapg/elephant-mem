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

## Not established

- That Full Disk Access is enough, or that the narrower permission over other apps'
  data would do under launchd: neither was granted to the probe.
- Why the launchd `open()` stayed blocked after the denial. A second request may
  have been waiting behind the prompt the first run had left open.
- Whether a rebuilt program needs the grant again. Expected, since an ad
  hoc signature changes with the build.
- Whether allowing the Claude Code prompt lasts beyond the running process.
