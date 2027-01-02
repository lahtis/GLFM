# GLFM documentation

A JSON language database and validation pipeline covering 5,816 languages
in the consumer dataset and 7,928 in the research dataset (version 3.0.3 of
the data), with extra
coverage of Uralic languages. It needs no other
packages, not even for building the data. Built for RSS feeds,
localization, and NLP workflows.

> See [CHANGELOG.md](../../CHANGELOG.md) for details.

The same pages are also [in Finnish](../fi/README.md).

## Getting started

| Document | Contents |
| :---- | :---- |
| [Features](features.md) | What GLFM offers |
| [Requirements and installation](installation.md) | Python versions, extras, installing from the PPA, the Debian package, PyPI or the source |
| [Quick start](quick-start.md) | Install, get the data and read it in Python |

## Data

| Document | Contents |
| :---- | :---- |
| [Consumer and research datasets](datasets.md) | Download and read the prebuilt datasets |
| [Data structure](data-structure.md) | Fields of `unified_languages.json` |
| [Language tags, scripts and fallbacks](language-tags.md) | How scripts, regions, tags and fallbacks are chosen |
| [ISO 639-5 assignment](iso-639-5.md) | How family and group codes are assigned |
| [Related languages](related-languages.md) | Order, fields and settings of the relatives |
| [POS statistics](pos-statistics.md) | Optional statistics from Wiktextract |
| [Data sources](data-sources.md) | Sources and acknowledgments |

## Pipeline

| Document | Contents |
| :---- | :---- |
| [Pipeline overview](pipeline.md) | Steps and modules |
| [Command line](cli.md) | The `glfm` command and the options of the pipeline |
| [Use with AI assistants](ai.md) | Let an AI assistant look up language data |
| [Tools](tools.md) | Query tool and helper programs |
| [Validation and reports](validation.md) | Checks and reports |
| [Configuration](configuration.md) | `config.toml` and environment variables |
| [Directory structure](directory-structure.md) | Where the files are |

## Development

| Document | Contents |
| :---- | :---- |
| [SLSA provenance](provenance.md) | Opt-in proof of where the package was built |
| [Debian package and PPA](debian.md) | Build the package for Debian and Ubuntu |
| [Roadmap](roadmap.md) | Plans and known bugs |

## Primary Links

- [Canonical Repository (Codeberg)](https://codeberg.org/lahtis/GLFM)
- [GitHub Mirror](https://github.com/lahtis/GLFM)
- [GLFM-lang2vec](https://codeberg.org/lahtis/GLFM-lang2vec): the typologically nearest languages, in a
  project of its own ([why](related-languages.md#nearest-languages-glfm-lang2vec))

## Contributing & Issues

[https://codeberg.org/lahtis/GLFM](https://codeberg.org/lahtis/GLFM)

## License

Copyright © 2026 Tuomas Lähteenmäki  
MIT License. See [LICENSE](../../LICENSE) for details.
