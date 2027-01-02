# Directory Structure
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
│   ├── en/                        # Documentation and the manual page glfm.1
│   └── fi/                        # The same in Finnish
├── tests/
├── src/
│   └── glfm/
│       ├── __init__.py
│       ├── _version.py
│       ├── cli.py                 # The glfm command
│       ├── tool.py                # The glfm tool command
│       ├── show.py                # glfm show
│       ├── paths.py               # Cache and data paths
│       ├── config.py              # Configuration
│       ├── errors.py              # Error classes
│       ├── logs.py                # Logging of the programs
│       ├── backups.py             # Copies of the old database
│       ├── iso_files.py           # ISO 639 files of the pipeline
│       ├── plurals.py             # Plural form of a number
│       ├── download_records.py    # Where the files were downloaded from
│       ├── error_lists.py         # Lists of errors that the validators write, and reading of JSON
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
> - `download`: use `glfm download --install --tier consumer|research` separately.
> - POS statistics are optional; use `--with-pos` (downloads ~3 GB of raw data if it is missing).

---

[Back to the table of contents](README.md)
