# Consumer and research datasets

Each dataset is one packed JSON file with the data of its languages: also the alphabets,
formats, own names, plural rules and [fallback chains](language-tags.md#fallback). See
[Data structure](data-structure.md#merged-fields) for the fields. Only the research dataset has
the [nearest languages](nearest-languages.md) of lang2vec.

## Download the datasets

Downloading a prebuilt dataset does not require the optional `data` extra.

```bash
python3 -m glfm.download                    # consumer (1,104.3 kB in version 1.2.0)
python3 -m glfm.download --tier research    # research (2,528.4 kB in version 1.2.0)
```

> `download` is **not** part of the default pipeline.
> - `download`: use `python3 -m glfm.download --tier consumer|research` separately.

- **Broken downloads:** an interrupted download, an error page or a file without
  languages is not saved. The mirror is tried next, and the old file is kept if it
  fails too.
- **Download hashes:** the settings have the SHA-256 sums of the published files, and a
  file with another sum is not saved. If you change the `url` under
  `[download.consumer]` or `[download.research]`, change `sha256` too, or set it to `""`
  to leave the sum unchecked. If an old configuration file causes a mismatch, remove
  its `url`, `sha256` and mirrors.

The `glfm download` and `glfm-download` commands do the same as
`python3 -m glfm.download`.

- An existing file is downloaded again only if the address in the settings has
  changed, for example because a new version of GLFM has newer data.
- A dataset that the pipeline has built is not replaced. Neither is a file from a
  version of GLFM that did not save the address. Use `--force` to replace them.
- The mirrors under `[download.<tier>.mirrors]` are tried when the first
  address fails.
- The files are saved to the [directory of the datasets](configuration.md#directories),
  by default `~/.local/share/glfm/`, compressed as they are. The
  [validation reports](validation.md#reports-in-the-datasets) in them are written next to them.

To download from Python:

```python
from glfm.download import download_data
from glfm.errors import OperationalError

try:
    directory = download_data(tier="consumer")
except OperationalError as error:
    print(error, error.retryable)
```

`download_data` returns the directory of the file. `retryable` tells whether it
makes sense to try again later.

## Consumer dataset

The consumer dataset contains only living and constructed written languages, and only such
languages are their relatives. These languages are left out:
- languages whose `language_type` is not in the setting `consumer.language_types`, by default
  `L` (living) and `C` (constructed), so extinct, ancient and historical languages
- languages without a known script (`written` is `false`)
- languages that are not written according to
  [`writing_status.json`](language-tags.md#written-and-unwritten-languages). If the status
  is empty, the language is kept, because it is not known. If the file is missing,
  a warning tells that these languages are not left out.
- sign languages, which are the languages of the Glottolog group in the setting
  `consumer.left_out_groups`

It has all fields of the research dataset except the ones of lang2vec: `nearest_languages`,
`distance_type`, `distance_source`, `distance_bases` and `distance_decimals`. Use
`related_languages` instead. The number in the name `languages_top20.json` is from the time
when the dataset had the nearest languages.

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

> The published data of version 1.2.0 does not have the [merged fields](data-structure.md#merged-fields), such as
> `related_languages` and `region_language`. Data that you build yourself has them.

## Research dataset (up to 100 neighbors)

The research dataset contains all languages of ISO 639-3, also extinct,
historical, constructed, unwritten and sign languages.

To look at one language, use [`glfm show`](cli.md#show-a-language).

```python
import gzip
import json
from pathlib import Path

# Both `glfm download --tier research` and `glfm pipeline`
# write the file here
cache = Path.home() / ".local/share/glfm"

with gzip.open(cache / "unified_languages.json.gz", "rt") as f:
    languages = json.load(f)

fin = languages["fin"]
print(f"neighbors: {len(fin['nearest_languages'])}")  # 100

for nb in fin["nearest_languages"]:
    print(f"{nb['lang']}: {nb['distance']:.4f}")
```

---

[Back to the table of contents](README.md)
