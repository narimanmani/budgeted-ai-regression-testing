# Haystack and Rasa comparison suites

This owner collects three of the six new comparison cases. It imports complete,
unchanged upstream production packages at their actual fixing commits and
direct parents. These are source-informed framework/subsystem fixtures, not
independent deployed end-user applications or a semantic generation study.

| Case | Tasks | Affected variants | Unaffected tasks | Primary native observations |
|---|---:|---:|---:|---:|
| Haystack implicitly joined defaults | 9 | 2 | 7 | 54 |
| Haystack omitted optional Agent prompt inputs | 6 | 2 | 4 | 36 |
| Rasa SQL tracker ordering | 8 | 3 | 5 | 48 |

Each primary observation is one task/source-state/pass, with both exact source
states and passes 0, 1 and 2. Thus the planned bank has 138 observations. Native
confirmation is a separately metered frame. Do not interpret these observations
or authored recurrence episodes as additional independent faults.

## Inputs and public paths

`CATALOG.json` contains immutable native inputs and evaluator-only reference
roles. The chooser receives opaque T01... identifiers, paid old-state timing and
function footprints, and strictly earlier own operational verdicts. It does not
receive the private roles, current new-state results or future references.

The task order is a single precommitted SHA-256 permutation with seed 20261201
per case. The key includes the case and original candidate identity, not a role
or outcome. The algorithm and old-to-new mapping are retained in
`provenance/TASK_ORDER_MAPPING.json`; no target call preceded the permutation.

The joined-default suite exercises two- and three-silent-branch graphs through
public Pipeline.run into actual AnswerBuilder. Near-neighbor controls include a
single silent branch, complete and partial document flow, and the actual public
AnswerBuilder, PromptBuilder and DocumentJoiner components. The optional-prompt
suite exercises omission with one or two variables through real Agent and
ChatPromptBuilder, plus explicit values, explicit None, a supplied required
variable and direct public prompt-builder controls. A declared branch component
and upstream MockChatGenerator supply only external data/replies. They do not
replace the changed production method or establish model answer quality.

The Rasa suite executes actual SQLTrackerStore save/retrieve with real SQLite,
native Domain/events/DialogueStateTracker and a fresh database per task. Three
indexed tied-timestamp variants reveal the historical defect. Default-layout,
strict-order, session-boundary, absent-sender and real InMemoryTrackerStore
controls preserve meaningful unaffected behavior. The optional index is held
identical across source states; no INDEXED BY or substituted query is used.
The default-layout null remains visible. This is an indexed-condition defect,
not a claim that every default SQL configuration fails.

`contracts.py` derives expected prompts, document content, event dictionaries
and latest-session state from frozen inputs. It does not use fixed-source
outputs as reference values. Empty/invalid-state conditions have explicit
contracts and are not automatically product failures.

## Source and runtime provenance

The three Haystack snapshots are commits 75a92eca4c71601c29a28a508ab16bdd622dc0d3,
fe10b7558c819c98ea90703a3b6eb3d06a6057b3 and
d5c96fb843fdb5234b4e159f6a3ed6648fb6ee94. The Agent fix is the middle commit;
the joined-default fix is the last. Their affected production paths differ,
and each suite avoids the other fault's triggering condition.

Rasa uses a0a95719fefaa2a4adb37978b84c41d1499723ac and
0df5212ad0a925216357f1226142484ca5883735. Exact production file bytes were
copied read-only from the protected qualified snapshots and checked against
their original upstream file commitments. `PRODUCTION_COPY_IDENTITY_CHECK.json`
records all 1,549 production/metadata checks. Original upstream notices are
preserved. Full historical repository archive commitments remain in the prior
qualification provenance; this phase retains the complete production packages,
not all upstream test and documentation fixtures.

Haystack uses a new pinned Windows CPython 3.12.10 environment, `env_clean/`.
It was created by read-only copying the earlier pinned package closure while
excluding bytecode caches. The active sys.prefix, module origins and an actual
Jinja2 code object's co_filename were verified inside the new directory.
The initial `env/` copy remains an unused preparation artifact. An attempted
deletion of copied bytecode was rejected by automatic approval review with
only the reason “blocked by policy”; no deletion command executed. The safer
new-directory creation required no deletion or new package downloads and is
recorded in `setup/ACTIVE_ENVIRONMENT_PREPARATION.json`.

Rasa uses the cached official dependency image
`rasa/rasa@sha256:a48a3523e70997282c4ab8fd86bd4702f29178a840bcfd6b673b21704f731652`,
with the exact 3.6.18 production source mounted read-only and task-owned copies
of the four pinned supplemental dependencies. The image's installed Rasa
distribution metadata is 3.2.10. That common dependency-image mismatch is
explicit, not a complete archived 3.6 release installation. Containers have no
network, no published ports, two CPUs, 4 GiB and isolated temporary state; their
names are confined to `tosem-v13-rasa-*`. Existing services are not restarted.

## Freeze, metering and commands

`EXECUTION_FREEZE.json` binds the complete active environment, copied source,
input/contract and native controller/worker bytes before target calls. The
original freeze is SHA-256
`bd9857121594503683075613b5a9b01927734a9fcbdb12325761542e4e31ed4c`.
It binds root protocol, activation and meter code. Root READY_FREEZE additionally
binds the effective protocol and final comparison engine before any reservation.
No native dispatch is permitted without a matching root reservation.

The root meter reserves every target call before execution. The local ledger
mirrors that same invocation and does not double the logical request count.
Both successful and failed starts remain charged. Each case is capped at 300
bank-plus-confirmation target attempts, and each worker at 180 seconds. No
implicit retry, counter reset or overwrite is permitted.

After root readiness, a bank can be collected with:

```text
python -I -B collect_bank.py --case-id HAYSTACK_JOINED_DEFAULT
```

The collector itself uses the root meter and writes one completed
`BANK_ROWS_<CASE_ID>.json` file. The parent coordinator merges the three outputs
into the root canonical bank. `dispatch.dispatch_task(...)` supports one fresh
task for confirmation; its caller reserves and settles the root meter, while
the owner records the linked local receipt. Labels are unique and outputs are
stored under new hashed-label directories. Rasa launches a fresh disposable
container and database for each task; Haystack launches a fresh interpreter.

## Measurements and dependency evidence

`elapsed_seconds` measures the public entry, separately from exclusive native
constructors/input/cache/DB setup. Rasa SQL cleanup is measured separately.
`startup_seconds` records standard-library bootstrap and production imports;
the outer controller also records full process/container wall time. These are
instrumented test-fixture measurements, not production online deadline data.

The profiler spans native construction and entry, so the changed
Agent._register_prompt_variables constructor method is visible. Canonical
`code:<file>/<function>` footprint tokens are generated from actual production
calls. Changed tokens come from the upstream source diff. Direct component and
memory-store controls are naturally outside relevant paths; no admission is
constructed from known affected labels. Nonselective or incomplete evidence
must be reported, not altered to favor a policy.

Feature-token formation and contract checking have separate measured costs.
Full artifact/source hashing, private raw serialization, evidence SQL queries
and environment copying are research overhead. Actual trace instrumentation is
present in measured entry/setup time. Every raw record retains native API and
external fixture operations separately; one Rasa task and one pipeline task
are not interchangeable physical backend operations. No paid provider, old
model service, learned model or LLM is called.

## Saved verification and distribution

After completed bank collection, `verify_saved.py` reconstructs functional
contracts from the frozen inputs and raw outputs, checks root/local reservation
and settlement hashes, source footprints, executed file bindings, SQLite
artifacts and complete variable-size bank coverage. It imports no application
and adds no native observations. `build_owner_bank.py` is a post-collection
normalizer; the root merger supplies the canonical six-case bank.

Default saved checks omit installed `env_clean/` bytes explicitly. Use
`--require-environment` on the original host to check that closure. Both
`env_clean/` and unused `env/` should be excluded from a lightweight archive,
while preserving their preparation/lock/file commitments. Retain `rasa_deps/`
including frozen bytecode, production source and all raw/ledger/SQLite files.
Host Python binaries and the cached Docker image are external runtime assets.

Current native outcomes are established by completed bank files and the root
analysis, not by the planned counts in this guide. The original four-case
comparison and prior qualification outputs remain separate and unchanged.
