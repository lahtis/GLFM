# Quick Start

## 1. Install
```bash
pip install glfm
```

## 2. Get data

Choose one of these options. Downloading a prebuilt dataset does not
require the optional `data` extra.

Option A: Download pre-built data (recommended)
```bash
python3 -m glfm.download                    # consumer (1,104.3 kB in version 1.2.0)
python3 -m glfm.download --tier research    # research (2,528.4 kB in version 1.2.0)
```
Option B: Generate data from sources (slow, requires network)
```bash
pip install "glfm[data]"
python3 -m glfm.run_full_pipeline
```
To download only the ISO 639 and Glottolog sources, without building the
datasets, use `--only generate glottolog`.

## 3. (Optional) Generate or rebuild the datasets

Nearest-language computation requires the `data` extra.

```bash
python3 -m glfm.run_full_pipeline --matrix-chunk-size 16 --checkpoint-interval 100
```

See [Memory use and checkpoints](nearest-languages.md#memory-use-and-checkpoints)
for the options.

## 4. Access data in Python

```python
import gzip, json
from pathlib import Path

cache = Path.home() / ".local/share/glfm"
with gzip.open(cache / "languages_top20.json.gz", "rt") as f:
    languages = json.load(f)

fin = languages["fin"]
print(fin["bcp47"])                  # fi-Latn-FI
print(fin["family"])                 # Uralic
print(fin["glottocode"])             # finn1318
print(fin["related_languages"][:5])  # 5 nearest relatives
```

> The published data of version 1.2.0 does not have the [merged fields](data-structure.md#merged-fields), such as
> `related_languages` and `region_language`. Data that you build yourself has them.

## Next steps

- [Consumer and research datasets](datasets.md)
- [Data structure](data-structure.md)
- [POS statistics](pos-statistics.md)

---

[Back to the table of contents](README.md)
