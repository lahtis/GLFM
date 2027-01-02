# Global Language Family Mapper (GLFM)

A JSON language database and validation pipeline covering 5,816 languages
in the consumer dataset and 7,928 in the research dataset (version 4.1.0 of
the data), with extra
coverage of Uralic languages. It needs no other
packages, not even for building the data. Built for RSS feeds,
localization, and NLP workflows. Everything is done on the command line with `glfm`.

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
- [GLFM-lang2vec](https://codeberg.org/lahtis/GLFM-lang2vec): the typologically nearest languages, in a
  project of its own ([why](docs/en/related-languages.md#nearest-languages-glfm-lang2vec))

---

## Installation

GLFM needs Python 3.11 or newer.

| Way | For |
| :---- | :---- |
| [PPA](#ubuntu-ppa) | Use on Ubuntu |
| [Debian package](#debian-package) | Use on Debian, Linux Mint and other systems based on Debian |
| [PyPI](#pypi) | Other systems, and development |

### Ubuntu (PPA)
```bash
sudo add-apt-repository ppa:lahtis/glfm
sudo apt update
sudo apt install glfm
```

### Debian package

The package is also for Linux Mint. Download the file `glfm_VERSION_all.deb` from the
[releases on Codeberg](https://codeberg.org/lahtis/GLFM/releases) and install it:
```bash
sudo apt install ./glfm_*_all.deb
```

### PyPI

Use PyPI on other systems, or if you develop programs with GLFM. The commands are the same. No
other packages are needed.
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install glfm
```
See
[Requirements and installation](docs/en/installation.md) for installing from the source.

---

## Quick Start

The data is not in the packages. Download it once, and look up a language:
```bash
glfm download --install                    # consumer dataset
glfm download --install --tier research    # research dataset
glfm show fi
```

| Command | Description |
| :---- | :---- |
| `glfm show LANGUAGE` | Show the data of a language |
| `glfm download` | Download a prebuilt dataset |
| `glfm pipeline` | Build the datasets from the sources |
| `glfm tool NAME` | Run one step of the pipeline or a [helper program](docs/en/tools.md) |
| `glfm --help` | Show the commands |

The datasets are in `~/.local/share/glfm/`. To read them in Python:
```python
import gzip, json
from pathlib import Path

cache = Path.home() / ".local/share/glfm"
with gzip.open(cache / "languages_top20.json.gz", "rt") as f:
    languages = json.load(f)

fin = languages["fin"]
print(fin["bcp47"])                  # fi-Latn-FI
print(fin["family"])                 # Uralic
print(fin["related_languages"][:5])  # 5 nearest relatives
```

See [Quick start](docs/en/quick-start.md), [Command line](docs/en/cli.md) and
[Data structure](docs/en/data-structure.md) for more.

---

## Features

- **Two datasets:** 5,816 languages in the consumer dataset and 7,928 in the research dataset (version 4.1.0 of the data), each in one packed JSON file.
- **Codes and tags:** ISO 639-1/2/3, ISO 639-5 family codes, Glottocodes and BCP-47 tags with the script and region.
- **Language data:** alphabets, date and time formats, own names, plural rules and punctuation.
- **Related languages:** fallback chains from the family tree and the map.
- **Validation:** automated checks, and a report inside each dataset.

See [Features](docs/en/features.md) for the whole list.

---

## Validation report

The pipeline checks both datasets and puts a report inside each of them. This is the summary of
the reports of version 4.1.0 of the data, generated on 2027-01-02 at 08:59 UTC:

| Check | Consumer | Research |
| :---- | :---- | :---- |
| Languages | 5,816 | 7,928 |
| BCP-47 tags | OK | OK |
| Fallbacks | OK | OK |
| ISO codes | OK | OK |
| ISO 639-5 registry | OK | OK |
| POS statistics | OK | OK |
| Glottolog | OK | OK |
| Datasets and language files | OK | OK |
| ISO 639-5 code assigned | 4,129 (71.0%) | 5,311 (67.0%) |
| Glottocode | 5,688 | 7,597 |
| Lineage | 5,651 | 7,550 |

See [Validation and reports](docs/en/validation.md#example-of-a-report) for a whole report and
what is checked.

---

## Documentation

| Document | Contents |
| :---- | :---- |
| [Documentation index](docs/en/README.md) | Table of contents of the documentation |
| [Dokumentaatio suomeksi](docs/fi/README.md) | The same documentation in Finnish |
| [Features](docs/en/features.md) | What GLFM offers |
| [Requirements and installation](docs/en/installation.md) | Python versions, extras, installing from the PPA, the Debian package, PyPI or the source |
| [Quick start](docs/en/quick-start.md) | Install, get the data and read it in Python |
| [Consumer and research datasets](docs/en/datasets.md) | Download and read the prebuilt datasets |
| [Data structure](docs/en/data-structure.md) | Fields of `unified_languages.json` |
| [Language tags, scripts and fallbacks](docs/en/language-tags.md) | How scripts, regions, tags and fallbacks are chosen |
| [ISO 639-5 assignment](docs/en/iso-639-5.md) | How family and group codes are assigned |
| [Related languages](docs/en/related-languages.md) | Order, fields and settings of the relatives |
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

## Data Sources & Acknowledgments

- **Glottolog:** Hammarström, Harald & Forkel, Robert & Haspelmath, Martin & Bank, Sebastian. [Glottolog 5.4](https://glottolog.org/download) – classification tree and languoid catalogue; Wikidata is used only with `--wikidata`.
- **ISO 639-5:** [Library of Congress code list](https://id.loc.gov/vocabulary/iso639-5.html) and [official language coding agency](https://www.loc.gov/standards/iso639-5/).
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
