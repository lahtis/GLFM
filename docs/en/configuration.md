# Configuration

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
  [`src/glfm/download.conf`](../../src/glfm/download.conf), and `glfm download`
  fetches the newest one from the `main` branch on Codeberg, or from GitHub if Codeberg
  does not answer. A change there has an effect at once in installed programs. If neither
  has a usable file, the one that was installed with GLFM is used, and data that has
  been downloaded already is kept.
  - To publish new data, first publish the files. Then change `release`, the sums and
    the sizes on Codeberg. GitHub has only a copy, and changes made there are lost.
  - A file without a right kind of SHA-256 sum or `https` addresses is not used.
  - The sums find broken downloads, but they do not help if somebody else can change the
    repository. To use only the file of the installed version, set `url` under
    `[download_conf]` to `""`. Your own `[download.consumer]` and
    `[download.research]` always replace the fetched values.
- **Download hashes:** the settings have the SHA-256 sums of the published files, and a
  file with another sum is not saved. If you change the `url` under
  `[download.consumer]` or `[download.research]`, change `sha256` too, or set it to `""`
  to leave the sum unchecked. If an old configuration file causes a mismatch, remove
  its `url`, `sha256` and mirrors.

## Order of the settings

1. The defaults in `src/glfm/config.py` and `src/glfm/download.conf`.
2. The configuration file: `GLFM_CONFIG`, or else
   `$XDG_CONFIG_HOME/glfm/config.toml`, or else `~/.config/glfm/config.toml`.
   It needs only the settings that you want to change.
3. The environment variables. An empty variable has no effect.

A configuration file that cannot be read causes a warning, and the defaults are
used. A missing, wrong or older `config_version` also causes a warning.

A value of a wrong type, such as `show = 5` or a negative number, causes a warning that
names the setting. The value is not used, and the other settings are. Every program
gives the same warning only once.

## Environment variables

`GLFM_CONFIG` is the path of the configuration file. The others replace one
setting each:

| Variable | Setting |
| :---- | :---- |
| `GLFM_ISO_639_3_URL` | `sources.iso_639_3.url` |
| `GLFM_ISO_639_3_FALLBACK_URL` | `sources.iso_639_3.fallback_url` |
| `GLFM_ISO_639_2_URL` | `sources.iso_639_2.url` |
| `GLFM_ISO_639_1_URL` | `sources.iso_639_1.url` |
| `GLFM_ISO_639_3_NAMES_URL` | `sources.iso_639_3_names.url` |
| `GLFM_ISO_639_3_MACRO_URL` | `sources.iso_639_3_macrolanguages.url` |
| `GLFM_ISO_639_5_URL` | `sources.iso_639_5.url` |
| `GLFM_CLDR_VERSION` | `sources.cldr.version` |
| `GLFM_CLDR_URL` | `sources.cldr.url` |
| `GLFM_CLDR_LANGUAGE_DATA_URL` | `sources.cldr.language_data_url` |
| `GLFM_CLDR_ALIASES_URL` | `sources.cldr.aliases_url` |
| `GLFM_CLDR_PACKAGE_URL` | `sources.cldr_package.url` |
| `GLFM_CLDR_PACKAGE_SHA256` | `sources.cldr_package.sha256` |
| `GLFM_LANGTAGS_URL` | `sources.langtags.url` |
| `GLFM_LINGUAMETA_URL` | `sources.linguameta.url` |
| `GLFM_WIKIDATA_ENDPOINT` | `sources.wikidata.endpoint` |
| `GLFM_GLOTTOLOG_TREE_URL` | `sources.glottolog.tree_url` |
| `GLFM_GLOTTOLOG_CSV_URL` | `sources.glottolog.csv_url` |
| `GLFM_WIKTEXTTRACT_URL` | `sources.wiktextract.url` |
| `GLFM_WIKTEXTTRACT_FILENAME` | `sources.wiktextract.filename` |
| `GLFM_WIKTEXTTRACT_TIMEOUT` | `sources.wiktextract.timeout` |
| `GLFM_DOWNLOAD_CONF_URL` | `download_conf.url` |
| `GLFM_CONSUMER_URL` | `download.consumer.url` |
| `GLFM_CONSUMER_SHA256` | `download.consumer.sha256` |
| `GLFM_CONSUMER_TIMEOUT` | `download.consumer.timeout` |
| `GLFM_RESEARCH_URL` | `download.research.url` |
| `GLFM_RESEARCH_SHA256` | `download.research.sha256` |
| `GLFM_RESEARCH_TIMEOUT` | `download.research.timeout` |
| `GLFM_NEAREST_DISTANCE_TYPE` | `nearest.distance_type` |
| `GLFM_NEAREST_MAX_NEIGHBORS` | `nearest.max_neighbors` |
| `GLFM_NEAREST_DECIMALS` | `nearest.decimals` |
| `GLFM_NEAREST_CHECKPOINT_INTERVAL` | `nearest.checkpoint_interval` |
| `GLFM_NEAREST_MATRIX_CHUNK_SIZE` | `nearest.matrix_chunk_size` |
| `GLFM_CONSUMER_LEFT_OUT_GROUPS` | `consumer.left_out_groups` |
| `GLFM_CONSUMER_LANGUAGE_TYPES` | `consumer.language_types` |
| `GLFM_RELATED_MAX_LANGUAGES` | `related.max_languages` |
| `GLFM_RELATED_TWO_LETTER_LANGUAGES` | `related.two_letter_languages` |
| `GLFM_RELATED_IGNORED_GROUPS` | `related.ignored_groups` |
| `GLFM_POS_STATS_WORKERS` | `pos_stats.workers` |
| `GLFM_BACKUPS_KEEP` | `backups.keep` |
| `GLFM_SHOW_NEIGHBORS` | `show.neighbors` |
| `GLFM_SHOW_MATCHES` | `show.matches` |
| `GLFM_USER_AGENT` | `http.user_agent` |
| `GLFM_HTTP_TIMEOUT` | `http.timeout` |
| `GLFM_CACHE_DIR` | `paths.cache_dir` |
| `GLFM_DATA_DIR` | `paths.data_dir` |
| `GLFM_OUTPUT_DIR` | `paths.output_dir` |
| `GLFM_LOG_LEVEL` | `logging.level` |

- `logging.level` is `DEBUG`, `INFO`, `WARNING`, `ERROR` or `CRITICAL`. It does not
  affect the results and summaries that the programs print.
- `GLFM_NEAREST_DECIMALS` is a list, for example `4,6`.
- The names of the Wiktextract variables are spelled `WIKTEXTTRACT`.
- `consumer.language_types` has the types of the languages in the consumer dataset, such as
  `L` (living) and `C` (constructed). The types are in the field `language_type`.
- `consumer.left_out_groups` has the Glottocodes of the groups whose languages are not in the
  [consumer dataset](datasets.md#consumer-dataset), separated by spaces.
- `related.ignored_groups` has the Glottocodes of the groups that do not make languages
  [relatives](nearest-languages.md#related-languages), separated by spaces.
- `pos_stats.workers` is the number of processes that count the
  [POS statistics](pos-statistics.md#number-of-processes).
- `backups.keep` is the number of [backups](pipeline.md#backups) that are kept. `0` keeps
  all of them.
- `http.user_agent` is sent with every download. The default is `GLFM/`, the version and
  the address of the project.
- To change the version of CLDR, change `sources.cldr.version`, `url`,
  `language_data_url` and `aliases_url`, because the version is not added to the addresses. The next
  build step downloads a file again when the version or its address has changed. If the download
  fails, the step stops and the old file is kept.
- `sources.cldr_package` is used only for `language_formats.json`,
  `region_formats.json`, `language_names.json`, `plural_rules.json`, `punctuation.json`, `alphabets.json` and `scripts.json`. When you change its
  `url`, change `sha256` too. An empty `sha256` is not checked. `max_size_mb` limits
  the size of the download and of the files that are read from it.
- `sources.iso_639_1`, `sources.iso_639_2` and `sources.iso_639_3.fallback_url` are used only by
  `glfm.tools.build_iso_data`. The pipeline takes these codes from
  `sources.iso_639_3`.

## Directories

The cache directory is `paths.cache_dir`, or else `$XDG_CACHE_HOME/glfm`, or else
`~/.cache/glfm`. The data directory is `paths.data_dir`, or else `data/` in the
cache directory.

The finished datasets are in `paths.output_dir`, or else `$XDG_DATA_HOME/glfm`, or else
`~/.local/share/glfm`. They are not in the cache, because it can be emptied. The
[pipeline](pipeline.md#finished-datasets) and `glfm download --install` write them there, and
`glfm show` reads them.

GLFM never writes to the directory of the program, and does not look for datasets there. It
can therefore be read-only, as in a Debian package.

---

[Back to the table of contents](README.md)
