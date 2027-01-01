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
    
3. Run the pipeline with POS data included:
```bash
python3 -m glfm.run_full_pipeline --with-pos
```

Without POS data, `pos_stats` is an empty `{}` for each language.

---

[Back to the table of contents](README.md)
