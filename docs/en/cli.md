# Command line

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
## Include POS statistics (requires ~3 GB raw Wiktextract data)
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
## Run only selected steps
```bash
python3 -m glfm.run_full_pipeline --only build bcp47
```
## Show help
```bash
python3 -m glfm.run_full_pipeline --help
```

---

[Back to the table of contents](README.md)
