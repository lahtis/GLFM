# Global Language Family Mapper (GLFM)

A JSON language database and validation pipeline covering 5,816 languages
in the consumer dataset and 7,928 in the research dataset (version 3.0.2 of
the data), with extra
coverage of Uralic languages. The core has no dependencies; an optional
extra enables nearest-language computation. Built for RSS feeds,
localization, and NLP workflows.

- **Author:** Tuomas Lähteenmäki  
- **License:** MIT  

> See [CHANGELOG.md](CHANGELOG.md) for details.

---

[![PyPI](https://img.shields.io/pypi/v/glfm)](https://pypi.org/project/glfm/)
![Python](https://img.shields.io/badge/Python-3.11%2B-blue)
![License](https://img.shields.io/badge/License-MIT-green) 
![Status](https://img.shields.io/badge/Status-Active-success)
[![Downloads](https://static.pepy.tech/badge/glfm)](https://pepy.tech/project/glfm)

---

## Primary Links

- [Canonical Repository (Codeberg)](https://codeberg.org/lahtis/GLFM)
- [GitHub Mirror](https://github.com/lahtis/GLFM)

---

## Documentation

| Document | Contents |
| :---- | :---- |
| [Documentation index](docs/en/README.md) | Table of contents of the documentation |
| [Dokumentaatio suomeksi](docs/fi/README.md) | The same documentation in Finnish |
| [Features](docs/en/features.md) | What GLFM offers |
| [Requirements and installation](docs/en/installation.md) | Python versions, extras, installing for users and developers |
| [Quick start](docs/en/quick-start.md) | Install, get the data and read it in Python |
| [Consumer and research datasets](docs/en/datasets.md) | Download and read the prebuilt datasets |
| [Data structure](docs/en/data-structure.md) | Fields of `unified_languages.json` |
| [Language tags, scripts and fallbacks](docs/en/language-tags.md) | How scripts, regions, tags and fallbacks are chosen |
| [ISO 639-5 assignment](docs/en/iso-639-5.md) | How family and group codes are assigned |
| [Nearest languages](docs/en/nearest-languages.md) | Distance types, fields, memory use and coverage |
| [POS statistics](docs/en/pos-statistics.md) | Optional statistics from Wiktextract |
| [Data sources](docs/en/data-sources.md) | Sources and acknowledgments |
| [Pipeline overview](docs/en/pipeline.md) | Steps and modules |
| [Command line](docs/en/cli.md) | The `glfm` command and the options of the pipeline |
| [Use with AI assistants](docs/en/ai.md) | Let an AI assistant look up language data |
| [Tools](docs/en/tools.md) | Query tool and helper programs |
| [Validation and reports](docs/en/validation.md) | Checks and reports |
| [Configuration](docs/en/configuration.md) | `config.toml` and environment variables |
| [Directory structure](docs/en/directory-structure.md) | Where the files are |
| [SLSA provenance](docs/en/provenance.md) | Opt-in proof of where the package was built |
| [Debian package and PPA](docs/en/debian.md) | Build the package for Debian and Ubuntu |
| [Roadmap](docs/en/roadmap.md) | Plans and known bugs |

---

## Features

- **5,816–7,928 Languages (version 3.0.2 of the data):** Consumer and research datasets are consolidated from ISO 639-1/2/3, Glottolog, CLDR, and other language metadata.
- **All Data in One File:** Each dataset is one packed JSON file, which also has the alphabets, formats, own names, plural rules, punctuation and relatives of the languages (see [merged fields](docs/en/data-structure.md#merged-fields)).
- **ISO 639-5 Family and Group Codes:** The full pipeline loads the LOC ISO 639-5 code list and maps languages through their Glottolog classification lineage.
- **Audit Reports:** Each dataset has a validation report of its own inside the packed file. The Markdown and HTML reports include code-list membership, ISO 639-5 coverage, Glottolog source selection, metadata checks, and lineage coverage.
- **Nearest Language Neighbors (research dataset):** Languages covered by URIEL include typologically nearest languages based on lang2vec features (syntax, phonology, inventory, family).
- **Accurate BCP-47 Tags:** Language, script, and region combined automatically.  
- **Fallback Chains:** The nearest relatives of each language, the nearest first, from the family tree and the map.  
- **Uralic (including Finno-Ugric) Support:** Detailed mapping for Finnish, Karelian, Estonian, and related languages.
- **Validation Pipeline:** Full automated checks for ISO consistency, BCP-47 compliance, fallback correctness, POS stats, Glottolog data, and the files of the languages, for both datasets.  
- **Checkpoint/Resume Support:** Long-running nearest-language computations can be resumed automatically from a checkpoint.  
- **Config Versioning:** `config.toml` carries a `config_version` key, separate from the package version.  
- **Optional POS Statistics:** Compute POS statistics from Wiktextract (~3 GB) with `--with-pos`.

---

## Directory Structure
```text
GLFM/
├── pyproject.toml
├── setup.cfg                      # License, for old versions of setuptools
├── debian/                        # Debian package
├── scripts/                       # Build the Debian package and the PPA packages
├── config.toml                    # Default configuration
├── README.md
├── LICENSE
├── CHANGELOG.md                   # Version history
├── VENDORED.md 
├── docs/
│   ├── en/                        # Documentation
│   └── fi/                        # Documentation in Finnish
├── tests/
├── src/
│   └── glfm/
│       ├── __init__.py
│       ├── _version.py
│       ├── cli.py                 # The glfm command
│       ├── show.py                # glfm show
│       ├── paths.py               # Cache and data paths
│       ├── config.py              # Configuration
│       ├── errors.py              # Error classes
│       ├── logs.py                # Logging of the programs
│       ├── backups.py             # Copies of the old database
│       ├── iso_files.py           # ISO 639 files of the pipeline
│       ├── plurals.py             # Plural form of a number
│       ├── download_records.py    # Where the files were downloaded from
│       ├── error_lists.py         # Lists of errors that the validators write
│       ├── packages.py            # Validation reports inside the packed datasets
│       ├── responses.py           # Checks of downloaded files
│       ├── download.py            # Data downloading
│       ├── download.conf          # Addresses and sums of the published datasets
│       ├── build_unified.py       # Unified database builder
│       ├── run_full_pipeline.py   # Full pipeline
│       ├── data/                  # Internal data (packaged)
│       │   ├── iso639_5_glottolog_map.json
│       │   ├── override_scripts.json
│       │   └── uralic_languages.json
│       ├── utils/                 # Vendored safe HTTP layer
│       ├── loaders/               # Data source loaders
│       ├── logic/                 # Logic (script, region, fallback, BCP-47)
│       ├── models/                # Data models (Language)
│       └── tools/                 # Validators, reports, helper scripts
│           ├── build_language_formats.py # Files of formats, names, plurals, marks, letters and scripts
│           ├── build_writing_status.py # Written and unwritten languages
│           ├── build_related_languages.py # Nearest relatives
│           ├── merge_language_data.py # Merges the files of the languages into the dataset
│           ├── build_consumer_dataset.py # Consumer dataset
│           ├── generate_report.py # Validation report of each dataset
│           ├── copy_datasets.py   # Copies the validated datasets to ~/.local/share/glfm/
│           ├── build_pos_stats.py        # POS statistics (optional)
│           ├── download_wiktextract.py   # Wiktextract download (~3 GB)
│           └── research.py               # Query tool for the datasets
```

The downloaded data and everything that the pipeline produces are in the data
directory, not in the repo:
```text
~/.cache/glfm/data/
├── unified_languages.json(.gz)    # Research dataset
├── languages_top20.json(.gz)      # Consumer dataset
├── iso_639_*.tab, .tsv            # ISO 639 sources
├── iso_639_*_generated.json       # ISO 639 codes that the build step reads
├── glottolog.json                 # Glottolog metadata
├── glottolog_source.json          # Where the Glottolog metadata came from
├── language_formats.json          # Text directions and date formats
├── region_formats.json            # Date and time formats of the regions
├── language_names.json             # Names of the languages in the languages themselves
├── plural_rules.json              # Plural rules of the languages
├── punctuation.json               # Quotation and punctuation marks
├── alphabets.json                 # Letters of the languages
├── writing_status.json            # Written and unwritten languages
├── related_languages.json         # Nearest relatives of the languages
├── scripts.json                   # Properties of the scripts
├── cldr/likelySubtags.json.gz     # CLDR: default scripts and regions
├── cldr/languageData.json.gz      # CLDR: all scripts of the languages
├── cldr/aliases.json.gz           # CLDR: codes of the macrolanguages
├── cldr/*.source.json             # Versions and addresses of the CLDR files
├── cldr/package_parts.*           # Needed parts of the CLDR package, and its address
├── raw-wiktextract-data.jsonl.gz  # Wiktextract dump (optional)
├── pos_stats.json                 # POS statistics (optional)
├── pipeline_state.json            # Steps that are left of an interrupted run
├── backups/                       # Copies of the old database
├── validation/                    # Validation reports and errors
└── logs/                          # One log for each run of the pipeline
```

The finished datasets are in a directory of their own, because the cache can be emptied:
```text
~/.local/share/glfm/
├── unified_languages.json.gz                  # Research dataset
├── languages_top20.json.gz                    # Consumer dataset
└── *_validation_report.md/html                # Validation reports, also inside the datasets
```

> Note: Bundled data (`iso639_5_glottolog_map.json`, `override_scripts.json`, `uralic_languages.json`) is shipped with the package (`src/glfm/data/`).

> `download` is **not** part of the default pipeline.
> - `download`: use `python3 -m glfm.download --install --tier consumer|research` separately.
> - POS statistics are optional; use `--with-pos` (downloads ~3 GB of raw data if it is missing).

---

## Data Structure (`unified_languages.json`)

Each language is represented as a JSON object keyed by its ISO 639-3 code:
```json
"fin": {
  "bcp47": "fi-Latn-FI",
  "default_region": "FI",
  "default_script": "Latn",
  "distance_bases": ["WALS", "SSWL", "Ethnologue"],
  "distance_decimals": [4, 6],
  "distance_source": "lang2vec / URIEL",
  "distance_type": "syntax_knn",
  "fallback": "fin",
  "family": "Uralic",
  "glottocode": "finn1318",
  "glottolog": {  },
  "id": "fin",
  "iso639_1": "fi",
  "iso639_2B": "fin",
  "iso639_2T": "fin",
  "iso639_3": "fin",
  "iso639_5": "urj",
  "language_type": "L",
  "name": "Finnish",
  "nearest_languages": [
    {"lang": "izh", "distance": 0.0097, "distance_6": 0.009709},
    {"lang": "vep", "distance": 0.0097, "distance_6": 0.009709},
    ...
  ],
  "official_name": "Finnish",
  "pos_stats": {},
  "uralicNLP": true,
  "written": true,
  "written_scripts": ["Latn"]
}
```
> The example above is abbreviated for readability, and it is from the research dataset. The
> full JSON contains up to 100 neighbors per language. The consumer dataset has no
> `nearest_languages` and no fields that begin with `distance_`.
> See `languages_top20.json.gz` and `unified_languages.json.gz` for the complete data.


- `bcp47` is automatically generated: `lang[-Script][-Region]`.
- `fallback` is the default fallback language. It is the language itself when
  the sources give no parent language.
- `uralicNLP` is true if the language belongs to the Uralic/Finno-Ugric family.
- `written` is true if the sources give the language a script.
- `written_scripts` contains all scripts of the language that the sources give. The
  default script is the first, and the less common and historical ones are the last.
  It is empty if the language has no default script.
- `language_type` is SIL Language Type (L = Living, E = Extinct, H = Historical, A = Ancient, C = Constructed, S = Special).
  Note: `L` follows ISO 639-3 classification; some languages classified as `L` may have no native speakers (e.g. Yokuts).
- `family` is the Glottolog top-level family name (e.g. "Uralic"), not an ISO 639-5 code.
- `glottocode` is Glottolog language code (e.g. "finn1318").
- `iso639_5` is an ISO 639-5 family/group code when the Glottolog lineage
  maps to one (e.g. `urj` for Uralic); it is empty when the data has no
  unambiguous match.
- `official_name` is the name in `wiktionary_languages.json`, or else `name`.
- `glottolog` contains the Glottolog metadata: `glottocode`, `iso639_3`,
  `family`, `macroarea`, `latitude`, `longitude`, `lineage`, `lineage_names`
  and `status`. `lineage` goes from the nearest group up to the family.
- `pos_stats` contains the number of Wiktionary entries for each part of speech.
  See [POS statistics](docs/en/pos-statistics.md).

An unknown fact is an empty string, an empty list, an empty object or `null`.

### Merged fields

The `merge` step of the pipeline adds the text directions, formats, own names, alphabets,
relatives and other data to every language. A field is missing if the step that makes its
file has not been run.

| Fields | File of the pipeline |
| :---- | :---- |
| `writing_status`, `sil_unwritten`, `scripts_in_use`, `main_script` | [`writing_status.json`](docs/en/language-tags.md#written-and-unwritten-languages) |
| `text_direction`, `date_locale`, `date_formats`, `date_numbers` | [`language_formats.json`](docs/en/language-tags.md#text-direction-and-date-formats) |
| `native_name`, `name_locale` | [`language_names.json`](docs/en/language-tags.md#own-names-of-the-languages) |
| `plural_locale`, `plural_rules` | [`plural_rules.json`](docs/en/language-tags.md#plural-rules) |
| `punctuation_locale`, `punctuation` | [`punctuation.json`](docs/en/language-tags.md#quotation-and-punctuation-marks) |
| `alphabet_locale`, `alphabets` | [`alphabets.json`](docs/en/language-tags.md#alphabets) |
| `lineage_of`, `related_languages`, `region_language` | [`related_languages.json`](docs/en/nearest-languages.md#related-languages) |
| `region_formats` | [`region_formats.json`](docs/en/language-tags.md#formats-of-the-regions). The keys are locales |
| `script_properties` | [`scripts.json`](docs/en/language-tags.md#table-of-scripts). The keys are the scripts in `written_scripts` |

### ISO 639-5 family and group assignment

The pipeline downloads the 115-code ISO 639-5 list from the Library of
Congress and Glottolog's compact Newick classification tree plus its
languoid catalogue. For each language, GLFM checks its Glottocode and then
walks up the Glottolog lineage, choosing the nearest matching ISO 639-5
group. The full Glottolog repository archive is not downloaded. If either
Glottolog data file cannot be fetched, the step fails and the old
`glottolog.json` is kept. Use `--skip glottolog` to go on with the old file.

The assignment is necessarily partial: ISO 639-5 contains collection codes,
not a code for every Glottolog family or language. Unmapped languages keep
an empty `iso639_5` value. In a full-pipeline run on 2026-11-21, GLFM
assigned a code to 5,311 of 7,928 languages.

See [ISO 639-5 assignment](docs/en/iso-639-5.md) for the order in which the matches are looked for.

**Distance fields:**

- `distance_type` is the distance method used (`syntax_knn` by default).
  See the table below for available methods and their use cases.
  Languages that are not written get no neighbors: their `distance_type`,
  `distance_source` and `distance_bases` are empty, and they have no `distance_decimals`.
- `distance_source` is the upstream source of the distance computation (`lang2vec / URIEL`).
- `distance_bases` lists the data sources used for the distance calculation.
  The value depends on `distance_type` (see the table below).
- `distance_decimals` lists the decimal precisions stored in `nearest_languages`.
  Currently `[4, 6]`: `distance` (4 decimals) and `distance_6` (6 decimals).
- `nearest_languages` ranks typologically nearest written languages by distance
  (up to `max_neighbors`, by default 100).
  Each entry contains `lang`, `distance` (4 decimals), and `distance_6` (6 decimals).
- Choose the research neighbor count with `--max-neighbors N` when running
  the full pipeline or the compute command. The default is 100. You can also set
  `max_neighbors` under `[nearest]` in `config.toml`.
- The computation still compares every eligible language pair to find the
  nearest neighbors. `max_neighbors` controls how many results are stored;
  `--matrix-chunk-size` controls how much of the distance matrix is in memory.
- `distance_6` is a 6-decimal version of `distance`. Use it for precise sorting,
  since 4-decimal values may tie.

---

## Pipeline Overview

The pipeline is fully automated:

generate ISO → build glottolog → build writing status → build unified → build formats → build related → compute nearest → merge language data → build consumer → validate → report → copy datasets → visualize

| Step | Module | Description |
| :---- | :---- | :---- |
| generate | `glfm.tools.generate_iso_files` | Download ISO 639 sources and write their codes to `iso_639_*_generated.json` |
| glottolog | `glfm.tools.build_glottolog_json` | Load Glottolog tree and catalogue |
| writing | `glfm.tools.build_writing_status` | Tell which languages are written and in which scripts, from the data of SIL and Google (optional) |
| pos_stats | `glfm.tools.build_pos_stats` | Compute POS statistics (only with `--with-pos`) |
| build | `glfm.build_unified` | Build unified database (downloads CLDR if it is missing or its settings have changed) |
| formats | `glfm.tools.build_language_formats` | Build text directions, date and time formats, own names, plural rules, quotation and punctuation marks, alphabets and the table of scripts (optional) |
| related | `glfm.tools.build_related_languages` | Find the nearest relatives of each language from the tree and the coordinates of Glottolog (optional) |
| compute | `glfm.tools.compute_nearest_languages` | Compute neighbors (lang2vec) |
| merge | `glfm.tools.merge_language_data` | Merge the formats, names, alphabets, relatives and other files of the languages into the research dataset |
| consumer | `glfm.tools.build_consumer_dataset` | Build consumer dataset (living and constructed written languages without sign languages, and without the data of lang2vec) |
| bcp47 | `glfm.tools.validate_bcp47` | Validate BCP-47 |
| fallbacks | `glfm.tools.validate_fallbacks` | Validate fallbacks |
| iso | `glfm.tools.validate_iso_consistency` | Validate ISO codes |
| pos | `glfm.tools.validate_pos_stats` | Validate POS statistics |
| glotto | `glfm.tools.validate_glottolog` | Validate Glottolog |
| datasets | `glfm.tools.validate_datasets` | Validate the datasets and their nearest languages |
| files | `glfm.tools.validate_language_files` | Validate the writing status, formats, names, plural rules, marks, alphabets, scripts and relatives |
| report | `glfm.tools.generate_report` | Generate reports |
| output | `glfm.tools.copy_datasets` | Copy the validated datasets and their reports to `~/.local/share/glfm/`, from which `glfm show` reads them |
| viz | `glfm.tools.visualize_fallbacks` | Visualize fallbacks (optional) |

The output step does not copy datasets that have errors. See
[Pipeline overview](docs/en/pipeline.md) for what happens when a step fails and for the backups,
and [Validation and reports](docs/en/validation.md) for the checks.

---

## CLI

| Command | Description |
| :---- | :---- |
| `glfm show LANGUAGE` | Show the data of a language |
| `glfm download` | Download a prebuilt dataset |
| `glfm pipeline` | Build the datasets from the sources |
| `glfm --research LANGUAGE` | Show all data of a language in the research dataset |
| `glfm --help` | Show the commands |
| `glfm --about` | Show the author, license, links, and the paths of the settings and data |
| `glfm --version` | Show the version |

```bash
glfm download --install
glfm show fi
```

### Show a language
```bash
glfm show fi                    # ISO 639-1, 639-2 or 639-3 code
glfm show fi-Latn-FI            # language tag; fi-FI and fi_FI work too
glfm show finn1318              # Glottocode
glfm show Northern Sami         # the whole English name
glfm show Greek                 # part of a name: lists the languages
glfm show fin --neighbors 10
glfm show fin --json            # all data, for programs and AI
```
The research dataset is used if it exists, and otherwise the consumer dataset. Choose one
with `--tier`. See [Command line](docs/en/cli.md) for the JSON output and the exit codes, and
[Use with AI assistants](docs/en/ai.md) for instructions to copy to other projects.

### Download a dataset
```bash
glfm download                        # consumer, to the current directory
glfm download --tier research        # research, to the current directory
glfm download --install              # consumer, for glfm show
glfm download --install --tier research
```

### Build the datasets

`glfm pipeline` does the same as `python3 -m glfm.run_full_pipeline`, which the
examples below use, and takes the same options.

### Full pipeline
```bash
python3 -m glfm.run_full_pipeline
```
### Choose how many nearest languages to store
```bash
python3 -m glfm.run_full_pipeline --max-neighbors 50
```
The default is 100 for the research dataset. Set `max_neighbors = 50` under
`[nearest]` in `config.toml` to make this the default for future runs. For a
direct compute run, use:
```bash
python3 -m glfm.tools.compute_nearest_languages --max-neighbors 50
```
### Include POS statistics (downloads ~3 GB of raw Wiktextract data if it is missing)
```bash
python3 -m glfm.run_full_pipeline --with-pos
```
### List steps (add --with-pos to include pos_stats)
```bash
python3 -m glfm.run_full_pipeline --list
python3 -m glfm.run_full_pipeline --list --with-pos
```
### Skip nearest-language computation
```bash
python3 -m glfm.run_full_pipeline --skip compute
```
The build step writes the research dataset anew with empty `nearest_languages` lists.
Without the compute step they stay empty.
### Continue an interrupted run
```bash
glfm pipeline --continue
```
The pipeline goes on from the step that was not finished.
### Run only selected steps
```bash
python3 -m glfm.run_full_pipeline --only build bcp47
```
### Show help
```bash
python3 -m glfm.run_full_pipeline --help
```

---

## Configuration

Defaults are built into the package. Users can add overrides in
`~/.config/glfm/config.toml` (or the XDG config directory) and through
environment variables:

- `~/.config/glfm/config.toml`  
- `GLFM_CONFIG`: the path of another configuration file
- Environment variables: `GLFM_CACHE_DIR`, `GLFM_DATA_DIR`, `GLFM_ISO_639_3_URL`, etc.

Example:
```toml
config_version = 23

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

output_dir = ""      # empty  =  ~/.local/share/glfm
```

The `config.toml` in the repository shows the defaults. GLFM does not read it
by itself: copy it to the path above, or set `GLFM_CONFIG` to its path.

- **Published datasets:** their addresses, SHA-256 sums and sizes are in
  [`src/glfm/download.conf`](src/glfm/download.conf), and `glfm download`
  fetches the newest one from the `main` branch on Codeberg, or from GitHub if Codeberg
  does not answer. A change there has an effect at once in installed programs. If neither
  has a usable file, the one that was installed with GLFM is used, and data that has
  been downloaded already is kept.
- **Download hashes:** the settings have the SHA-256 sums of the published files, and a
  file with another sum is not saved. If you change the `url` under
  `[download.consumer]` or `[download.research]`, change `sha256` too, or set it to `""`
  to leave the sum unchecked. If an old configuration file causes a mismatch, remove
  its `url`, `sha256` and mirrors.

See [Configuration](docs/en/configuration.md) for the order of the settings, all environment
variables and the directories.

---

## Quick Start

### 1. Install
```bash
pip install glfm
```

### 2. Get data

Choose one of these options. Downloading a prebuilt dataset does not
require the optional `data` extra.

Option A: Download pre-built data (recommended)
```bash
python3 -m glfm.download --install                    # consumer (1,893.5 kB in version 3.0.2)
python3 -m glfm.download --install --tier research    # research (4,126.9 kB in version 3.0.2)
```
Option B: Generate data from sources (slow, requires network)
```bash
pip install "glfm[data]"
python3 -m glfm.run_full_pipeline
```
To download only the ISO 639 and Glottolog sources, without building the
datasets, use `--only generate glottolog`.

`glfm download --install` and the pipeline save the finished datasets to
`~/.local/share/glfm/`. `.local` is a hidden directory. To open the directory on a Linux
desktop:
```bash
xdg-open ~/.local/share/glfm
```
`glfm --about` shows the directory in use. Without `--install`, the file is saved to the
current directory. See [Consumer and research datasets](docs/en/datasets.md) for the details.

### 3. (Optional) Generate or rebuild the datasets

Nearest-language computation requires the `data` extra. It calculates
pairwise distances in row chunks instead of keeping the full distance
matrix in memory. Reduce the chunk size on memory-limited machines; progress
is checkpointed so an interrupted run can resume:

```bash
python3 -m glfm.run_full_pipeline --matrix-chunk-size 16 --checkpoint-interval 100
```
`--matrix-chunk-size` defaults to 128 rows. Smaller values reduce peak
distance-matrix memory. `--checkpoint-interval` defaults to 1000 languages;
smaller values save progress more often. Both options are also available
when running `glfm.tools.compute_nearest_languages` directly.
### 4. Access data in Python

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

### 5. Consumer dataset

The consumer dataset contains only living and constructed written languages, without sign
languages. It has all fields of the research dataset except the ones of lang2vec.

```python
import gzip
import json
from pathlib import Path

cache = Path.home() / ".local/share/glfm"
with gzip.open(cache / "languages_top20.json.gz", "rt") as f:
    languages = json.load(f)

fin = languages["fin"]
print(f"bcp47: {fin['bcp47']}")           # fi-Latn-FI
print(f"family: {fin['family']}")         # Uralic
print(f"glottocode: {fin['glottocode']}") # finn1318
print(f"language_type: {fin['language_type']}")  # L

# The fallback chain: the relatives, and then the main language of the region
for relative in fin["related_languages"]:
    print(relative["lang"], relative["distance_km"])
print(fin["region_language"])
```

### 6. Research dataset (up to 100 neighbors)

The research dataset contains all languages of ISO 639-3, also extinct, historical,
constructed, unwritten and sign languages.

```python
import gzip
import json
from pathlib import Path

# Both `glfm download --install --tier research` and `glfm pipeline`
# write the file here
cache = Path.home() / ".local/share/glfm"

with gzip.open(cache / "unified_languages.json.gz", "rt") as f:
    languages = json.load(f)

fin = languages["fin"]
print(f"neighbors: {len(fin['nearest_languages'])}")  # 100

for nb in fin["nearest_languages"]:
    print(f"{nb['lang']}: {nb['distance']:.4f}")
```

### 7. Optional: POS statistics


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

Without POS data, `pos_stats` is an empty `{}` for each language.

---



## Requirements

- **Python 3.11+** (tested through Python 3.14.7)
- **Core dependencies:** none (pure stdlib)  
- **Data extra:** `numpy`, `msgpack`, `lang2vec`, `setuptools<80.9`
- **Development extra:** `pytest`, `pytest-cov`, `ruff`, `mypy`, `build`, `twine`

## Installation

### 1. For users (PyPI)
If you only need the package and pre-built data:
```bash
pip install glfm
```
Then download the data (see [Quick Start](#quick-start)).

To generate datasets or compute nearest-language data from sources, install
the optional data dependencies:
```bash
pip install "glfm[data]"
```

---

### 2. For developers (from source)

```bash
git clone https://codeberg.org/lahtis/GLFM.git
cd GLFM
python3 -m venv venv
source venv/bin/activate    # Linux/macOS
# venv\Scripts\activate     # Windows

# Install package in editable mode
pip install -e .

# Install development dependencies (optional)
pip install -e ".[dev]"

# Optional: dependencies for data generation and nearest-language computation
pip install -e ".[data]"
```
> Note: pip install glfm installs the published PyPI version.
> pip install -e . installs the local repository in editable mode.
> Do not mix them in the same environment unless you know what you are doing 

---

## Distance types and their use cases

GLFM provides nearest-language data using different distance types.
The `distance_type` field in each language entry tells which one was used.

| `distance_type` | Measures | Best for | Limitations |
|---|---|---|---|
| `fam` | Language family (Glottolog) | Family relationships, historical linguistics | Identical values for all languages in the same family; poor for isolates |
| `syntax_knn` | Syntactic similarity (WALS, SSWL, Ethnologue) | NLP transfer learning, typological comparison | Does not reflect cultural or geographic proximity |
| `phonology_knn` | Phonological similarity (WALS, PHOIBLE) | Speech technology, pronunciation modeling | Limited to languages in PHOIBLE |
| `inventory_knn` | Sound inventory (PHOIBLE) | Phoneme-level NLP | Limited coverage |
| `geo` | Geographic distance (Glottolog) | Localization, regional grouping | Not a linguistic measure |
| `learned` | Learned embeddings (Malaviya et al.) | General-purpose similarity | Requires more computation |

**Recommendation by use case:**

- **Localization:** Use `fam` or `geo` for cultural/regional proximity. `syntax_knn` may mislead (e.g. Estonian ranks 8th for Finnish).
- **Fallbacks, also for RSS:** Use `related_languages`, the [fallback chain](docs/en/language-tags.md#fallback). `nearest_languages` can have unrelated languages.
- **NLP:** Use `syntax_knn` or `learned` for transfer learning and multilingual models.

---

## `distance_bases`

Lists the data sources used for the distance calculation.
The value depends on `distance_type`:

| `distance_type` | `distance_bases` |
|---|---|
| `fam` | `["Glottolog"]` |
| `geo` | `["Glottolog"]` |
| `syntax_knn` | `["WALS", "SSWL", "Ethnologue"]` |
| `phonology_knn` | `["WALS", "PHOIBLE", "Ethnologue"]` |
| `inventory_knn` | `["PHOIBLE", "Ethnologue"]` |
| `learned` | `["WALS", "SSWL", "PHOIBLE", "Ethnologue", "Glottolog"]` |
| `syntax_average` | `["WALS", "SSWL", "Ethnologue"]` (has missing values; prefer `syntax_knn`) |

---

## Coverage limitations

URIEL (the underlying database) covers 3,764 of the 7,282 written languages in GLFM.
Languages not in URIEL receive an empty `nearest_languages` list.

In the data of version 3.0.2:
- 7,282 written languages total
- 3,764 have URIEL feature vectors
- 3,518 written languages are missing from URIEL
- 3,050 of them are living languages

This is a known limitation, and it applies to every `distance_type`, also to `fam`.
If you need related languages for a language that is not in URIEL, use
[`related_languages`](docs/en/nearest-languages.md#related-languages).

---

## `distance_6`

A 6-decimal version of `distance`. Use it for precise sorting
(4-decimal values may tie) and for comparing distances across languages.

`distance` (4 decimals) is kept for backward compatibility.

---

## Related languages

`related_languages` has the nearest relatives of the language: first the ones that share the
most groups in the family tree of Glottolog, and then the nearest on the map. It is in both datasets, and
it is also the [fallback chain](docs/en/language-tags.md#fallback) of the language.
`region_language` is the main language of the region of the language. See
[Related languages](docs/en/nearest-languages.md#related-languages) for the fields.

---

## Data Sources & Acknowledgments

- **Glottolog:** Hammarström, Harald & Forkel, Robert & Haspelmath, Martin & Bank, Sebastian. [Glottolog 5.4](https://glottolog.org/download) – classification tree and languoid catalogue; Wikidata is used only with `--wikidata`.
- **ISO 639-5:** [Library of Congress code list](https://id.loc.gov/vocabulary/iso639-5.html) and [official language coding agency](https://www.loc.gov/standards/iso639-5/).
- **URIEL / lang2vec:** Typological vector representations.  
- **ISO 639:** Language code standards (ISO 639-1, 639-2, 639-3, 639-5).  
- **CLDR / Wiktionary:** Locale display names, own names of the languages, scripts, text directions, date and time formats, plural rules, punctuation, alphabets.
- **SIL langtags:** [Language tags](https://github.com/silnrsi/langtags) – languages that are not written. MIT License.
- **LinguaMeta:** Ritchie, Sandy & van Esch, Daan & Okonkwo, Uche & Vashishth, Shikhar & Drummond, Emily. [LinguaMeta](https://github.com/google-research/url-nlp/tree/main/linguameta) – scripts in use. Google's own data is CC BY 4.0, and the other sources have their own licenses.
- **Wiktextract:** Raw Wiktionary extracts for POS statistics (optional).

---

## Contributing & Issues

[https://codeberg.org/lahtis/GLFM](https://codeberg.org/lahtis/GLFM)

---

## License

Copyright © 2026 Tuomas Lähteenmäki  
MIT License. See [LICENSE](LICENSE) for details.
