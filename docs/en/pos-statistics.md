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

`--with-pos` does steps 1 and 2 as a part of the pipeline, but only after the
datasets are built. Run the pipeline again after it to get the new statistics
into the datasets.

The dump is not downloaded again if it exists. Use `--force` with
`download_wiktextract` to replace it.

Entries are counted by `lang_code` and `pos` of Wiktextract. Two-letter codes
are changed to ISO 639-3 codes when the datasets are built.

Without POS data, `pos_stats` is an empty `{}` for each language.

---

[Back to the table of contents](README.md)
