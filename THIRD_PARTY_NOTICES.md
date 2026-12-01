# Third-party source and license notices

This research artifact contains study code, recorded observations, and selected
upstream source files. These materials have different provenance and license
terms. This repository does **not** place the complete collection under one
umbrella license or replace any upstream terms.

Retained license and notice texts keep their original bytes. The paths below
are relative to the repository root and to the original v8/v9 evidence roots
where applicable. The additional six-fault distribution and its separate notice
addendum are described below.

| Component | Retained terms and notices | Location |
|---|---|---|
| Vanna | MIT License; copyright (c) 2024 Vanna.AI | `experiment/transfer_v9/upstream/vanna-67f1bceda676ef8b5c6acea7c547ce1e5c67b96a/LICENSE` |
| Rasa | Apache License 2.0, together with its `NOTICE` | `experiment/transfer_v9/upstream/rasa-f3b733a0c1f1ba9a9b20cac806648dbff2c5d467/LICENSE.txt` and `NOTICE` |
| pyTelegramBotAPI 4.7.0 | GNU General Public License version 2 text and source-distribution notices; consult its source headers for the applicable grant | `experiment/transfer_v9/amendments/rasa_env/downloads/pyTelegramBotAPI-4.7.0.tar.gz`, containing `pyTelegramBotAPI-4.7.0/LICENSE` |
| Open WebUI | Open WebUI License, including copyright, disclaimer, and branding conditions; the license also refers to historical terms | `experiment/validation_v7/openwebui/source/LICENSE` |
| Dify | Modified Apache License 2.0 with additional multi-tenant-service and frontend-logo/copyright conditions | `experiment/validation_v7/dify/source/LICENSE` |

Rasa's retained `NOTICE` identifies Rasa Technologies GmbH, copyright 2016-2022,
and notes included spaCy software under the MIT License. Open WebUI's retained
license identifies Open WebUI Inc. and Timothy Jaeryang Baek. Dify's retained
license identifies LangGenius, Inc. These notices are preserved as upstream
attribution, without implying endorsement of this study.

The exact source pins and content hashes are recorded in the evidence manifests.
The source archives and dependency source distribution are included as original
public-source inputs; their inclusion does not change their licenses. Modified
historical methods, patches and overlays are identified by the study's case and
freeze records. Refer to those records when distinguishing upstream source from
the controlled study interventions.

## Additional six-fault source distribution (v1.2.0)

The new snapshots are under `experiment/comparison_v13_20261201/`. Their
original license files remain beside each production revision:

| Component | Retained texts | Locations below the six-fault directory |
|---|---|---|
| Vanna | MIT License; copyright (c) 2024 Vanna.AI | `vanna/sources/{memory,history,redraw}/{buggy,fixed}/LICENSE` |
| Haystack | Apache License 2.0 | `haystack_rasa/source/haystack/` (each revision's `LICENSE`) |
| Rasa | Apache License 2.0 and original `NOTICE` | `haystack_rasa/source/rasa/` (each revision's `LICENSE.txt` and `NOTICE`) |

The two Rasa `NOTICE` files were absent from the frozen production copy. The
browsable distribution adds their exact upstream bytes from the preserved
qualification source. Both match the `NOTICE` SHA-256 already recorded in the
frozen `RASA_SOURCE_MANIFEST.json`:
`ec7941a0c1c963d08bd8695849f4d0f8f66c5662e65646263223e54e386e0aa0`.
These are documented distribution additions; the scientific archive, source
implementations and results remain unchanged.

When redistributing the complete scientific ZIP, also retain
[`TOSEM_Six_Fault_Third_Party_Notices_2026-12-01.zip`](https://github.com/narimanmani/budgeted-ai-regression-testing/releases/download/v1.2.0/TOSEM_Six_Fault_Third_Party_Notices_2026-12-01.zip).
This companion asset contains those Rasa notices, the exact source license
texts and provenance, and the original license/notice texts and `METADATA` for
the four supplemental dependency closures supplied in the scientific archive:
pluggy 1.3.0, portalocker 2.7.0, structlog 23.1.0 and structlog-sentry 2.0.2.
All four frozen closures already retain their license texts; structlog also
retains its `NOTICE`. The addendum's `NOTICE_PROVENANCE.json` binds every copy
to its source path and SHA-256. No generated summary replaces those legal texts.

Companion asset: 314,639 bytes; SHA-256
`267e11cf1f3015f18e100ae4ae529609e45e6e71e117741f1249ceb36216c271`.
The [public copy manifest](experiment/comparison_v13_20261201/PUBLIC_VIEW_MANIFEST.json)
distinguishes exact scientific copies, omissions and notice additions. The
complete scientific ZIP retains its original SHA-256
`ce44a82560752e93a2ede5fdcdc4ddf78f924378291b500123969a1f94f510f1`.

## Distribution scope

The original study authors' code, data and documentation retain any explicit
file-level terms already present. This notice does not grant a new license for
materials that lack one. Third-party permissions must not be inferred from the
GitHub repository being publicly viewable.

Model weights, runtime executables, Docker images and complete installed
environments are not supplied. The original v8/v9 archives omit private working
databases. The six-fault archive includes declared fixture database evidence
and four supplemental dependency closures; its public Git view omits those
database and dependency closure bytes. Obtaining or running other dependencies
can involve additional upstream terms. The
environment documentation and manifests record their versions and hashes; a
recorded hash is not a redistribution of the asset itself.

This file is an inventory and navigation aid. The original license and notice
texts govern their corresponding materials.
