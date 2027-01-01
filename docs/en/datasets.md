# Consumer and research datasets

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
- The files are saved to the [data directory](configuration.md#directories),
  compressed as they are.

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

## Consumer dataset (top-20 neighbors)

The consumer dataset contains only living written languages, and only such
languages are their neighbors. These are left out:
- languages that are not living (`language_type` is not `L`)
- languages without a known script (`written` is `false`)
- languages that are not written according to
  [`writing_status.json`](language-tags.md#written-and-unwritten-languages). If the status
  is empty, the language is kept, because it is not known. If the file is missing,
  a warning tells that these languages are not left out.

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

The research dataset contains all languages of ISO 639-3, also extinct,
historical, constructed and unwritten ones.

To look at one language, use [`glfm show`](cli.md#show-a-language).

```python
import gzip
import json
from pathlib import Path

# Both `glfm.download --tier research` and `glfm.run_full_pipeline`
# write the file here
cache = Path.home() / ".cache" / "glfm" / "data"

with gzip.open(cache / "unified_languages.json.gz", "rt") as f:
    languages = json.load(f)

fin = languages["fin"]
print(f"neighbors: {len(fin['nearest_languages'])}")  # 100

for nb in fin["nearest_languages"]:
    print(f"{nb['lang']}: {nb['distance']:.4f}")
```

## Other data of the languages

The alphabets, formats, [fallback chains](language-tags.md#fallback) and some other data are
not in the datasets but in files of their own. The `package` step of the pipeline puts the
data of all of them to one packed JSON file, `language_data.json.gz` in the data directory.
Each of them is a part of it:

| Part | Contents |
| :---- | :---- |
| `writing_status` | [Written and unwritten languages](language-tags.md#written-and-unwritten-languages) |
| `language_formats` | [Text directions and date formats](language-tags.md#text-direction-and-date-formats) |
| `region_formats` | [Formats of the regions](language-tags.md#formats-of-the-regions) |
| `language_names` | [Own names of the languages](language-tags.md#own-names-of-the-languages) |
| `plural_rules` | [Plural rules](language-tags.md#plural-rules) |
| `punctuation` | [Quotation and punctuation marks](language-tags.md#quotation-and-punctuation-marks) |
| `alphabets` | [Alphabets](language-tags.md#alphabets) |
| `scripts` | Properties of the scripts |
| `related_languages` | [Related languages](nearest-languages.md#related-languages) |

```python
import gzip
import json
from pathlib import Path

cache = Path.home() / ".cache" / "glfm" / "data"
with gzip.open(cache / "language_data.json.gz", "rt", encoding="utf-8") as f:
    data = json.load(f)

print(data["language_names"]["fin"]["native_name"])
```

The keys inside the parts are ISO 639-3 codes, and in `scripts` they are ISO 15924 codes. The
file is made only if the data of every part exists, and otherwise the old file is kept. If you
build one of the parts again, build this file too:
```bash
glfm pipeline --only package files report
```
The step prints the size and the SHA-256 sum of the file. The sum changes only if the data
or the program that packs it changes. `glfm download` does not fetch the file.

---

[Back to the table of contents](README.md)
