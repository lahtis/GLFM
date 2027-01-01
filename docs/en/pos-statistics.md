# POS statistics

POS statistics require ~3 GB of raw Wiktextract data. They are **not**
part of the default pipeline.

1. Download the Wiktextract dump:

```bash
python3 -m glfm.tools.download_wiktextract
```

2. Compute POS statistics:
```bash
python3 -m glfm.tools.build_pos_stats
```
    
3. Run the pipeline. The build step adds `pos_stats.json` to the datasets:
```bash
python3 -m glfm.run_full_pipeline
```

`--with-pos` does all three steps with one command:
```bash
python3 -m glfm.run_full_pipeline --with-pos
```

The dump is not downloaded again if it exists. Use `--force` with
`download_wiktextract` to replace it.

## Number of processes

The lines are counted in many processes at the same time. One more process unpacks the
file. The result does not depend on the number of processes.

- `pos_stats.workers` in the [settings](configuration.md) is the largest number of
  processes that count, `8` by default. There are never more of them than the computer has
  cores. `0` uses all cores, and `1` only one.
- `--workers` gives the number for one run:
  ```bash
  python3 -m glfm.tools.build_pos_stats --workers 4
  ```
- A large number does not help, because a gzip file can be unpacked only in one process.
- Each process needs memory for a few blocks of the file. If the memory runs out, use
  fewer processes, or make `pos_stats.block_size_mb` smaller.

## What is counted

Entries are counted by `lang_code` and `pos` of Wiktextract. Two-letter codes
are changed to ISO 639-3 codes when the datasets are built.

Without POS data, `pos_stats` is an empty `{}` for each language.

---

[Back to the table of contents](README.md)
