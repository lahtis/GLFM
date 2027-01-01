# Consumer and research datasets

Each dataset is one packed JSON file with the data of its languages: also the alphabets,
formats, own names, plural rules and [fallback chains](language-tags.md#fallback). See
[Data structure](data-structure.md#merged-fields) for the fields. Only the research dataset has
the [nearest languages](nearest-languages.md) of lang2vec.

## Download the datasets

Downloading a prebuilt dataset does not require the optional `data` extra.

```bash
python3 -m glfm.download --install                    # consumer (1,893.5 kB in version 3.0.2)
python3 -m glfm.download --install --tier research    # research (4,126.9 kB in version 3.0.2)
```

> `download` is **not** part of the default pipeline.
> - `download`: use `python3 -m glfm.download --install --tier consumer|research` separately.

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

- `glfm download` saves the file to the current directory. If it is there already and is
  the newest one, it is not downloaded again. Another file with the same name gets `.old` at
  the end of its name.
- `glfm download --install` saves the file to the
  [directory of the datasets](configuration.md#directories), by default `~/.local/share/glfm/`,
  where `glfm show` reads it. The [validation reports](validation.md#reports-in-the-datasets) in
  the file are written next to it.
- `--install` downloads newer data when the address in the settings has changed. It does not
  replace a different dataset that the pipeline has built, unless you add `--force`.
- The mirrors under `[download.<tier>.mirrors]` are tried when the first
  address fails.

To download from Python:

```python
from glfm.download import download_data
from glfm.errors import OperationalError

try:
    directory = download_data(tier="consumer")
except OperationalError as error:
    print(error, error.retryable)
```

`download_data` saves the file like `--install` and returns its directory. `download_here`
saves it to the current directory and returns its path. `retryable` tells whether it
makes sense to try again later.

## Where the files are

`glfm download --install` and the pipeline save the finished datasets to
`~/.local/share/glfm/`:

| File | Dataset |
| :---- | :---- |
| `languages_top20.json.gz` | Consumer dataset |
| `unified_languages.json.gz` | Research dataset |

`.local` is a hidden directory. Many file managers show it with Ctrl+H. To open the
directory on a Linux desktop:
```bash
xdg-open ~/.local/share/glfm
```
`glfm --about` shows the directory in use, which the [settings](configuration.md#directories)
can change. Plain `glfm download` saves the file to the current directory instead. The published
files are in the [releases on Codeberg](https://codeberg.org/lahtis/GLFM/releases).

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

## Research dataset (up to 100 neighbors)

The research dataset contains all languages of ISO 639-3, also extinct,
historical, constructed, unwritten and sign languages.

To look at one language, use [`glfm show`](cli.md#show-a-language).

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

---

[Back to the table of contents](README.md)
