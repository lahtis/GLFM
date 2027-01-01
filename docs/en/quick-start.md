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
python3 -m glfm.download                    # consumer (654.4 kB)
python3 -m glfm.download --tier research    # research (1.9 MB)
```
Option B: Generate data from sources (slow, requires network)
```bash
pip install "glfm[data]"
python3 -m glfm.run_full_pipeline --only generate glottolog
```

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

cache = Path.home() / ".cache" / "glfm" / "data"
with gzip.open(cache / "languages_top20.json.gz", "rt") as f:
    languages = json.load(f)

fin = languages["fin"]
print(fin["bcp47"])                  # fi-Latn-FI
print(fin["family"])                 # Uralic
print(fin["glottocode"])             # finn1318
print(fin["nearest_languages"][:5])  # Top 5 nearest languages
```

## Next steps

- [Consumer and research datasets](datasets.md)
- [Data structure](data-structure.md)
- [POS statistics](pos-statistics.md)

---

[Back to the table of contents](README.md)
