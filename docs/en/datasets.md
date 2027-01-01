# Consumer and research datasets

## Download the datasets

Downloading a prebuilt dataset does not require the optional `data` extra.

```bash
python3 -m glfm.download                    # consumer (654.4 kB)
python3 -m glfm.download --tier research    # research (1.9 MB)
```

> `download` is **not** part of the default pipeline.
> - `download`: use `python3 -m glfm.download --tier consumer|research` separately.

- **Download hashes:** SHA-256 verification is off by default. If an old
  config causes a hash mismatch, clear `sha256` under `[download.consumer]`
  or `[download.research]`. See the [changelog](../../CHANGELOG.md#notes).

## Consumer dataset (top-20 neighbors)

```python
import gzip
import json
from pathlib import Path

cache = Path.home() / ".cache" / "glfm" / "data"
with gzip.open(cache / "languages_top20.json.gz", "rt") as f:
    languages = json.load(f)

fin = languages["fin"]
print(f"bcp47: {fin['bcp47']}")           # fi-Latn-FI
print(f"family: {fin['family']}")         # Uralic
print(f"glottocode: {fin['glottocode']}") # finn1318
print(f"language_type: {fin['language_type']}")  # L
print(f"neighbors: {len(fin['nearest_languages'])}")  # 20

for nb in fin["nearest_languages"]:
    print(f"{nb['lang']}: {nb['distance']:.4f}")
```

## Research dataset (up to 100 neighbors)

```python
import gzip
import json
from pathlib import Path

# Option A: read from cache (after `glfm.download --tier research`)
cache = Path.home() / ".cache" / "glfm" / "data"
# Option B: read from pipeline output (after `glfm.run_full_pipeline`)
# output = Path("output/unified")

with gzip.open(cache / "unified_languages.json.gz", "rt") as f:
    languages = json.load(f)

fin = languages["fin"]
print(f"neighbors: {len(fin['nearest_languages'])}")  # 100

for nb in fin["nearest_languages"]:
    print(f"{nb['lang']}: {nb['distance']:.4f}")
```

---

[Back to the table of contents](README.md)
