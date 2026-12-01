# Verify the six-fault saved evidence

The supported public command verifies the complete six-fault release and
reconstructs decisions from saved observations. It does not execute Vanna,
Haystack or Rasa, start containers, import application or model packages, or
make provider requests. No new experimental observations are collected.

The repository contains a browsable subset of the experiment. The complete
archive is the evidence root; the subset cannot satisfy its full manifest.
The command always extracts and verifies the complete pinned release, even
when the relevant code is already visible in the checkout.

## Run the default verification

Use Python 3.13 with the standard library only; the public command was checked
with Python 3.13.13. There is no package-installation step. From the repository:

```text
python -I -B scripts/reproduce_six_fault.py --output reproduced/six-fault
```

Choose a new output directory. The command refuses existing results and
destinations inside repository source, evidence or Git directories. The first
run downloads the pinned existing release asset to `downloads/archives/`.
Subsequent runs verify and reuse that exact ZIP. A retained partial download
is never overwritten automatically.

For a fully offline run, supply the complete ZIP explicitly:

```text
python -I -B scripts/reproduce_six_fault.py --archive /path/to/TOSEM_Six_Fault_Comparison_2026-12-01.zip --output reproduced/six-fault-offline
```

On Windows, quote paths containing spaces and use a reasonably short checkout
and output path. The ZIP is 675,162,400 bytes. Its 11,128 manifest-listed files
contain 888,949,291 bytes before filesystem overhead; allow additional space
for the archive, extraction and generated reports.

Download and retain the [third-party notice addendum](https://github.com/narimanmani/budgeted-ai-regression-testing/releases/download/v1.2.0/TOSEM_Six_Fault_Third_Party_Notices_2026-12-01.zip)
with the release. It accompanies upstream source redistribution; it is not an
additional scientific input. Its exact identity is:

```text
Asset: TOSEM_Six_Fault_Third_Party_Notices_2026-12-01.zip
Bytes: 314639
SHA256: 267e11cf1f3015f18e100ae4ae529609e45e6e71e117741f1249ceb36216c271
```

The scientific ZIP and its commitments remain unchanged. The release checksum
list identifies both assets. The core verifier does not fetch this addendum
or alter frozen scientific files to incorporate it.

## What the default command checks

The wrapper validates the archive before executing its saved-data checker:

1. Require the exact release byte count and SHA-256 commitment.
2. Reject unsafe paths, case-insensitive duplicate paths, symbolic links,
   reserved filenames, encrypted entries, and oversized members or extraction.
3. Require the exact inventory of 11,129 ZIP members, including the committed
   `ARTIFACT_MANIFEST.json`, and its 11,128 listed files.
4. Stream every file into a new extraction, checking ZIP CRC, file size and
   SHA-256. All subsequent scientific input reads come from that extraction.
5. Run the frozen `verify_artifact.py` through `runpy`. This verifies retained
   production-source/contract commitments, owner observations and receipts,
   the physical reservation/settlement ledger and frozen protocol bindings.
6. Reconstruct all 18 fresh saved policy trajectories and bind every one of
   their 1,056 observations to a separately metered confirmation dispatch.
   Confirm the total of 264 bank plus 1,056 fresh observations.
7. Check the recorded metric inventory: 46,656 distinct trajectory rows and
   559,872 decisions, including request-budget bounds. Full reconstruction of
   each recorded choice is optional, as described below.

The wrapper installs an audit guard after the permitted archive download.
During saved verification it rejects network access, child-process dispatch,
application/model imports, reads outside extracted evidence and the Python
runtime, and writes outside the new result directory or into the extraction.
The successful report requires zero prohibited-access attempts. This guard
constrains this pinned Python workflow; it is not a general operating-system
sandbox for arbitrary programs.

The complete ZIP includes a 606,668,728-byte compressed trajectory file. That
file is legitimate; older-study helper size limits do not apply to this
separate command. The six-fault command leaves the earlier release artifacts
and reproduction paths unchanged.

## Reconstruct every recorded scheduler choice

Use a separate new output directory for the more extensive check:

```text
python -I -B scripts/reproduce_six_fault.py --archive /path/to/TOSEM_Six_Fault_Comparison_2026-12-01.zip --output reproduced/six-fault-full --full-reconstruction
```

This adds reconstruction of all 46,656 recorded trajectories and 559,872
decisions using the frozen bank, original scheduler and sealed processing-time
charges. It checks selections, budgets, history, receipts and outcomes against
the saved records. It does not collect fresh processing timings or assert
timing identity across hosts. These trajectories reuse the same six faults;
they are neither additional physical calls nor independent application cases.

## Read the generated reports

| Output | Meaning |
| --- | --- |
| `ARCHIVE_VERIFICATION.json` | Exact release identity, manifest counts and byte/hash checks |
| `SAVED_VERIFICATION.json` | Frozen verifier's owner, meter, fresh-cell and optional full-reconstruction checks |
| `REPRODUCTION_REPORT.json` | Wrapper scope, counts, wrapper hash and zero prohibited-access attempts |
| `verification_stdout.txt` | Captured frozen-verifier summary |
| `artifact/` | Complete verified evidence extraction; it is not modified by the checker |

A successful wrapper report has status
`PASS_SIX_FAULT_SAVED_REPRODUCTION`. The frozen checker reports
`PASS_DISTRIBUTED_SAVED_EVIDENCE`. With `--full-reconstruction`, its nested
full-reconstruction result also reports
`PASS_SEALED_COMPARISON_RECONSTRUCTION`, with 46,656 reconstructed trajectories
and 559,872 reconstructed decisions. Without the flag, that field is `null`;
hashing the complete trajectory file is not a claim that all its choices were
reconstructed.

The pinned archive identity is:

```text
Asset: TOSEM_Six_Fault_Comparison_2026-12-01.zip
Bytes: 675162400
SHA256: ce44a82560752e93a2ede5fdcdc4ddf78f924378291b500123969a1f94f510f1
Manifest SHA256: d43d0dc4197e29f6cbf42a62f30058105481c9fce0b53270dbcb8629b2c800b4
```

The asset is attached to [release v1.2.0](https://github.com/narimanmani/budgeted-ai-regression-testing/releases/tag/v1.2.0).
The wrapper contains its exact download URL and expected commitments.

## Interpret the verified study

The experiment adds six known upstream faults across three codebases, with
44 source-informed tasks and authored fault/repair recurrences. The reference
is an executable functional contract. The recorded comparison crosses nine
mechanisms and the registered budget, impact, judgment and reuse conditions.
Its large grid is a sensitivity analysis of these six cases.

The separate fresh confirmation compares three prospectively chosen methods
under the same 352-call allowance per method. CG1 spends 264 calls on profiling
and 88 on selected testing, recognizing 17 of 26 revealing test pairs. Budgeted
retest-all and profile-free history each spend 352 calls on selected testing,
recognizing all 26 pairs. Each method finds all six cases and all 12 authored
fault introductions, with zero reference-discordant alarms under the exact
checker. Pair recognition and finding a fault introduction measure different
outcomes; finding an introduction does not imply complete pair coverage.

These observations support the reported acquisition/reuse tradeoffs and the
competitiveness of simpler testing under the declared conditions. They do not
show a CG1 detection advantage or validate selection guidance on untouched
applications. The prior four faults retain their separate protocol and
results; this release does not pool them into a ten-fault effectiveness
estimate. See [the six-fault results](../experiment/comparison_v13_20261201/RESULTS.md)
for all methods, cases, costs, wins, ties, losses and limitations.

## Native replication is a separate task

The archive retains production snapshots, dependency commitments, declared
fixtures, source states and original collector code. Installed environment
trees and system/container runtime bytes are omitted as documented. Some
original manifests refer to those original installation paths; saved
verification explicitly distinguishes omitted runtime bytes from the
distributed scientific evidence.

A new native replication requires rebuilding the appropriate environments,
adapting machine-specific paths and checking the declared contracts and
resource authority in a separately planned phase. The public saved-data
command does none of these actions. A successful saved-data report verifies
the preserved evidence and reconstructed choices; it does not establish new
native behavior, human answer quality, external validity or general guidance.
