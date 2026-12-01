# Fresh native confirmation: interpretation

All 18 prospectively chosen case/method cells completed, using 1,056 fresh native
task invocations. Together with 264 bank observations, the phase used 1,320 of the
1,500 allowed native attempts. Each case remained below its 300-attempt cap.
Every fresh observation, including paid profiles, matched its bank functional
contract. All 18 sealed trajectories reconstruct without new native calls.

| Method | Fresh calls | Profile / selected endpoint calls | Distinct cases found | Authored introductions found | Revealing pairs recognized | Missed revealing pairs | Discordant alarms |
|---|---:|---:|---:|---:|---:|---:|---:|
| CG1 | 352 | 264 / 88 | 6/6 | 12/12 | 17/26 | 9 | 0 |
| Budgeted retest-all | 352 | 0 / 352 | 6/6 | 12/12 | 26/26 | 0 | 0 |
| Profile-free history | 352 | 0 / 352 | 6/6 | 12/12 | 26/26 | 0 | 0 |

At this fixed 8N request operating point, all three methods find every known fault
and every authored introduction. CG1 loses revealing-pair coverage in all six
cases, rather than missing six underlying faults. Three quarters of its physical
calls acquire profiles, leaving one quarter for selected endpoint executions.
The simpler methods have no profiling charge and execute the complete paired
suite at each of four episodes. Case and introduction detection therefore tie,
while pair coverage favors the simpler methods. There is no call-count saving
for CG1 in this short confirmation.

| Codebase | Known cases | CG1 pair recognition | Retest-all / profile-free history pair recognition |
|---|---:|---:|---:|
| Haystack | 2 | 6/8 | 8/8 |
| Rasa | 1 | 3/6 | 6/6 |
| Vanna | 3 | 8/12 | 12/12 |

The allocated warm component sums are 65.942 s for CG1, 67.291 s for retest-all and
67.522 s for profile-free history. Cold component sums are 1,083.242 s, 1,101.082 s
and 1,098.764 s, respectively. These are sums of separately instrumented fresh
operations and charged processing, rather than end-to-end service latencies.
They have one execution order and one short trajectory per case/method; small
differences do not establish a reliable runtime advantage. Parent dispatch wall
time overlaps child components and must not be added to these sums.

The fresh cells confirm actual dispatch accounting and selected functional
behavior at the precommitted exact-checker, intact-impact, retained-profile,
no-raw-cache setting. They do not independently validate the full recorded
duration/noise/reuse grid, semantic answer quality or guidance on unseen changes.
The same six source-informed fault/repair pairs and authored recurrences define
both bank and confirmation. The evidence supports acquisition/reuse operating
limits and simpler-baseline competitiveness; it supplies no general superiority
claim for CG1.

Audit evidence is in `FINAL_FRESH_AUDIT.json`,
`FINAL_FRESH_INDEPENDENT_CELL_ARITHMETIC.csv`,
`FINAL_FRESH_METHOD_TOTALS.csv` and `FINAL_REPORT_ARITHMETIC_AUDIT.json`.
