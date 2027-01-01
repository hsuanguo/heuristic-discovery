# Check the files a reader will receive

Before a reproducible handoff, run the fastest meaningful check in an empty
directory containing only the intended files. Use the published subset
when possible. Mention the exact command, environment, failures, missing
inputs and whether execution was actually attempted. An author replay
leaves the external replication question open.

## Prepare a release manifest

Keep the **pre-evaluation lock** unchanged. Use a separate release manifest
for code, transitive local imports, templates, seeds, data or external data
identifiers, original locks, ledgers, successful outputs, failed trial
records and the report. Review what may be shared. Remove private paths and
credentials from shareable copies of logs and disclose redactions.
Keep superseded evidence identifiable. If an invalid source must be archived
under another name, preserve its bytes and verify the mapping against its
original record explicitly.

The optional scripts use Python 3.10+ and the standard library. Example from
the skill directory, with a new, empty working directory for the copy.

```sh
python scripts/freeze.py freeze --root . --manifest release.json examples/switching.md examples/switching.py examples/claims.jsonl.example
python scripts/check_portability.py --root . --manifest release.json --ledger examples/claims.jsonl.example --run python -B examples/switching.py
```

Use a disposable copy for the example. For a real submission replace
`--root .` and the list with the task directory and its allowed files.
`freeze.py` takes a manifest path relative to the current directory.
`check_portability.py` takes its manifest and ledger paths relative to
`--root`. Use forward slashes. The manifest must be inside that root but
must not list itself. The helper verifies all entries, stages only the
listed files plus the release manifest and rechecks identities. It rejects
ambiguous filenames and case collisions. With `--ledger`, list the ledger
itself and use root-relative evidence paths. Missing, external and empty
evidence files fail the check.

## Check what Git preserves

After a local commit, add `--git-head` to verify the same manifest against
raw committed files, including the release manifest itself. This catches
ignored files, uncommitted fixes and text conversion. For new text files
prefer UTF-8 and LF. For example place `*.py text eol=lf` in the relevant
`.gitattributes` **before freezing**. For existing byte-locked CRLF files,
preserve the original bytes with a scoped `-text` rule. Never recompute
historical hashes to disguise a mismatch. Check the actual distribution
too if it applies checkout filters or excludes files.

## Replay bounds

By default the tool reads files and checks identities only. It never runs
commands found in a ledger or manifest. Supply a reviewed executable and
arguments explicitly after `--run`, last. Pick a command that checks
expected outputs and tolerances and exits nonzero on disagreement. Set
`--timeout` before `--run` for a different time limit. The copied inputs
are rechecked after a successful command. Write new outputs elsewhere in
the copy. The temporary directory is discarded.

This is a dependency check on the current host. The command retains the
user's permissions, available executables, installed packages and network
access. It can access files outside the copy. Use an authorized isolated
environment when needed. Check external datasets by digest and document
how to obtain them. A fallback can verify a smaller synthetic or analytic
case if the full environment is unavailable. Name what remains untested.
