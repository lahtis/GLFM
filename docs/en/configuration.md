# Configuration

Defaults are built into the package. Users can add overrides in
`~/.config/glfm/config.toml` (or the XDG config directory) and through
environment variables:

- `~/.config/glfm/config.toml`  
- Environment variables: `GLFM_CACHE_DIR`, `GLFM_DATA_DIR`, `GLFM_ISO_639_3_URL`, etc.

Example:
```toml
config_version = 7

[sources.iso_639_3]

url = "https://iso639-3.sil.org/sites/iso639-3/files/downloads/iso-639-3.tab"

[sources.cldr]

version  = "48.0.0"

[sources.wikidata]

endpoint = "https://query.wikidata.org/sparql"

[sources.glottolog]
tree_url = "https://zenodo.org/records/24104033/files/tree_glottolog_newick.txt?download=1"
csv_url = "https://zenodo.org/records/24104033/files/glottolog_languoid.csv.zip?download=1"

[sources.wiktextract]
url = "https://kaikki.org/dictionary/raw-wiktextract-data.jsonl.gz"
filename = "raw-wiktextract-data.jsonl.gz"
timeout = 3600

[paths]

data_dir = ""        # empty  =  ~/.cache/glfm/data

cache_dir = ""       # empty  =  ~/.cache/glfm
```

- **Download hashes:** SHA-256 verification is off by default. If an old
  config causes a hash mismatch, clear `sha256` under `[download.consumer]`
  or `[download.research]`. See the [changelog](../../CHANGELOG.md#notes).

---

[Back to the table of contents](README.md)
