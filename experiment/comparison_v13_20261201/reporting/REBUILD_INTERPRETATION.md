# Rebuild the interpretation tables after extraction

The original `results/interpretation/interpret_results.py` is retained unchanged
as provenance. Its original workspace-root calculation is not suitable when that
file is copied into the distributed results directory. Use this wrapper instead:

```text
python -I -B reporting/rebuild_interpretation.py --output NEW_INTERPRETATION_CHECK
```

Run from the extracted phase root, or provide an absolute new output path. The
wrapper binds the original function's phase root to the current artifact and
requires a fresh output directory. It regenerates all twelve descriptive CSV
tables from the included complete metric, interaction and bank files. It does
not import an application, read the large trajectory gzip, alter the native
evidence or rerun the experiment. The original script's SHA-256 is checked before
and after; `PORTABLE_REBUILD_RECEIPT.json` records the result.

`FINDINGS.md` is an authored interpretation, not generated computational data;
the wrapper does not rewrite it. The optional `--script` argument exists only
for author-workspace/relocation checks. Normal distributed verification uses the
included original script at the default path.
