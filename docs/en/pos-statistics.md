# POS statistics

POS statistics require ~3 GB of raw Wiktextract data. They are **not**
part of the default pipeline.

1. Download the Wiktextract dump:

```bash
glfm tool wiktextract
```

2. Compute POS statistics:
```bash
glfm tool pos_stats
```
    
3. Run the pipeline. The build step adds `pos_stats.json` to the datasets:
```bash
glfm pipeline
```

`--with-pos` does all three steps with one command:
```bash
glfm pipeline --with-pos
```

## Update the statistics

The pipeline does not download the file of Wiktextract again if it is already there. To update
the statistics, download the newest file and count them again:
```bash
glfm tool wiktextract --force
glfm pipeline --with-pos
```

- The old file is replaced only after the whole new file has been downloaded, so the download needs
  free space for a second file.
- The statistics change only if the source has a newer file than yours.
- Without `--with-pos`, the pipeline uses the old `pos_stats.json`.

## Number of processes

The lines are counted in many processes at the same time. One more process unpacks the
file. The result does not depend on the number of processes.

- `pos_stats.workers` in the [settings](configuration.md) is the largest number of
  processes that count, `8` by default. There are never more of them than the computer has
  cores. `0` uses all cores, and `1` only one.
- `--workers` gives the number for one run:
  ```bash
  glfm tool pos_stats --workers 4
  ```
- A large number does not help, because a gzip file can be unpacked only in one process.
- Each process needs memory for a few blocks of the file. If the memory runs out, use
  fewer processes, or make `pos_stats.block_size_mb` smaller.

## What is counted

Entries are counted by `lang_code` and `pos` of Wiktextract. Two-letter codes
are changed to ISO 639-3 codes when the datasets are built.

The numbers tell how many entries the English Wiktionary has, and not what the language itself is
like. Small languages can have only a few entries, so do not conclude much from their statistics.

Without POS data, `pos_stats` is an empty `{}` for each language.

---

[Back to the table of contents](README.md)
