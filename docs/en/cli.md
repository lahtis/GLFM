# Command line

The `glfm` command does the same as `python3 -m glfm.run_full_pipeline`. The
other commands are in [Datasets](datasets.md) and [Tools](tools.md).

## Full pipeline
```bash
python3 -m glfm.run_full_pipeline
```
## Choose how many nearest languages to store
```bash
python3 -m glfm.run_full_pipeline --max-neighbors 50
```
The default is 100 for the research dataset. Set `max_neighbors = 50` under
`[nearest]` in `config.toml` to make this the default for future runs. For a
direct compute run, use:
```bash
python3 -m glfm.tools.compute_nearest_languages --max-neighbors 50
```
## Include POS statistics (downloads ~3 GB of raw Wiktextract data if it is missing)
```bash
python3 -m glfm.run_full_pipeline --with-pos
```
## List steps (add --with-pos to include pos_stats)
```bash
python3 -m glfm.run_full_pipeline --list
python3 -m glfm.run_full_pipeline --list --with-pos
```
## Skip nearest-language computation
```bash
python3 -m glfm.run_full_pipeline --skip compute
```
The build step writes the datasets anew with empty `nearest_languages` lists.
Without the compute step they stay empty.
## Run only selected steps
```bash
python3 -m glfm.run_full_pipeline --only build bcp47
```
The keys of the steps are in the [pipeline overview](pipeline.md). The
`pos_stats` step is available only together with `--with-pos`. If you give both
`--only` and `--skip`, `--skip` has no effect.

## Limit the memory use and save more often
```bash
python3 -m glfm.run_full_pipeline --matrix-chunk-size 16 --checkpoint-interval 100
```
See [Memory use and checkpoints](nearest-languages.md#memory-use-and-checkpoints).

## Show help
```bash
python3 -m glfm.run_full_pipeline --help
```

---

[Back to the table of contents](README.md)
