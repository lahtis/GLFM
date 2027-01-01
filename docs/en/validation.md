# Validation and reports

- **Validation Pipeline:** Full automated checks for ISO consistency, BCP-47 compliance, fallback correctness, POS stats, Glottolog data, the datasets and the files of the languages.  

- **Audit Reports:** Markdown and HTML reports include code-list membership, ISO 639-5 coverage, Glottolog source selection, metadata checks, and lineage coverage.

These steps of the [pipeline](pipeline.md) check the data and report on it:

| Step | Module | Description |
| :---- | :---- | :---- |
| bcp47 | `glfm.tools.validate_bcp47` | Validate BCP-47 |
| fallbacks | `glfm.tools.validate_fallbacks` | Validate fallbacks |
| iso | `glfm.tools.validate_iso_consistency` | Validate ISO codes |
| pos | `glfm.tools.validate_pos_stats` | Validate POS statistics |
| glotto | `glfm.tools.validate_glottolog` | Validate Glottolog |
| datasets | `glfm.tools.validate_datasets` | Validate the datasets and their nearest languages |
| files | `glfm.tools.validate_language_files` | Validate the writing status, formats, names, plural rules, marks, alphabets, scripts and relatives |
| report | `glfm.tools.generate_report` | Generate reports |
| output | `glfm.tools.copy_datasets` | Copy the validated datasets and their reports to `~/.local/share/glfm/` |
| viz | `glfm.tools.visualize_fallbacks` | Visualize fallbacks (optional) |

The files are written to `validation/` in the data directory, by default
`~/.cache/glfm/data/validation/`:

| File | Contents |
| :---- | :---- |
| `unified_languages_validation_report.md`, `.html` | The report of the research dataset |
| `languages_top20_validation_report.md`, `.html` | The report of the consumer dataset |
| `validation_errors.json` | The errors and coverage figures of both reports, in `research` and `consumer` |
| `iso_errors.json`, `fallback_errors.json`, `glottolog_errors.json`, `pos_stats_errors.json`, `dataset_errors.json`, `language_file_errors.json` | The errors of one validator. The validator removes its old file if there are no errors |
| `consumer_iso_errors.json`, `consumer_fallback_errors.json`, `consumer_glottolog_errors.json`, `consumer_pos_stats_errors.json` | The same for the consumer dataset |
| `fallback_graph.dot` | The fallback graph, written only if a language has another language as its fallback |

Each dataset has a report of its own, with its own number of languages and its own coverage.
The report step runs the BCP-47, fallback, ISO, POS statistics and Glottolog validators for
both datasets. The validators of the datasets and of the language files are run once, because
they compare the datasets and files with each other. Their results are in both reports, with
the words "both" and "shared".

The report of the consumer dataset also tells what it does not have of the research dataset:
how many languages were left out and why, which fields were left out, and how many languages
have fewer related languages. The numbers are counted from the two datasets.

When a validator is a step of its own, it checks the research dataset.

The reports have only the names of the files, and not their directories, because the
directories can tell the name of the user.

## Reports in the datasets

Each packed dataset has its own report inside it, as Markdown and HTML, so that the report is
always with the data. The reports are in the extra field of the gzip header, as the
subfields `GM` and `GH`. Programs that read the JSON skip it, so nothing changes for them. A
file that is unpacked and packed again loses the reports.

`glfm download --install` and the output step also write them next to the dataset, for example
`languages_top20_validation_report.md`. To read them from Python:

```python
from pathlib import Path

from glfm.packages import read_reports

dataset = Path.home() / ".local/share/glfm/languages_top20.json.gz"
reports = read_reports(dataset.read_bytes())
if ".md" in reports:
    print(reports[".md"].decode("utf-8"))
```

## Example of a report

The report of the research dataset, generated on 2027-01-01:
```text
# GLFM Research Dataset – Validation Report
**Generated:** 2027-01-01 17:31:22 UTC

**Dataset:** unified_languages.json

## Summary
- Total languages: **7928**
- BCP‑47 validation: OK
- Fallback validation: OK
- ISO validation: OK
- ISO 639-5 registry check: OK
- POS statistics validation: OK
- Glottolog validation: OK
- Datasets (both) validation: OK
- Language files (shared) validation: OK
- Glottolog source: **glottolog_official**
- Glottolog source records: **7703**; source lineages: **7654**
- ISO 639-5 assignment: **5311/7928** (67.0%)
- ISO 639-5 registry codes: **115**
- Glottocode records: **7597/7928**; lineages: **7550/7928**

---

## BCP‑47 Validation Output
INFO Reading: unified_languages.json
BCP-47 validation OK

## Fallback Validation Output
INFO Reading: unified_languages.json
All fallback chains are valid.

## ISO Validation Output
INFO Reading: unified_languages.json
INFO Loaded 115 ISO 639-5 family/group codes
All ISO codes are valid.

## POS statistics Validation Output
INFO Reading: unified_languages.json
POS stats validation OK

## Glottolog Validation Output
INFO Reading: unified_languages.json
Glottolog validation OK

## Datasets (both) Validation Output
INFO Reading: unified_languages.json
INFO Reading: languages_top20.json
Datasets validation OK

## Language files (shared) Validation Output
INFO Reading: writing_status.json
INFO Reading: language_formats.json
INFO Reading: region_formats.json
INFO Reading: language_names.json
INFO Reading: plural_rules.json
INFO Reading: punctuation.json
INFO Reading: alphabets.json
INFO Reading: related_languages.json
INFO Reading: scripts.json
Language files validation OK

---
```

## What is checked

- **BCP-47:** the form of the tag, and that it has no `UNKNOWN` or `001`.
- **Fallbacks:** every language has a fallback that exists, and the chains have
  no loops.
- **ISO:** the form of the codes, and that `iso639_5` is in the ISO 639-5 list.
- **POS statistics:** the counts are whole numbers and not negative.
- **Glottolog:** the macroarea, coordinates, Glottocodes and lineage.
- **Datasets:** the codes, the tags and the scripts agree, and the nearest languages exist,
  are in order and are not repeated. The consumer dataset has exactly the right languages,
  with the same data as the research dataset but without the data of lang2vec. The packed
  files have the same data as the others.
- **Language files:** `writing_status.json`, `language_formats.json`, `region_formats.json`,
  `language_names.json`, `plural_rules.json`, `punctuation.json`, `alphabets.json` and
  `related_languages.json` have every language, and the locales that they name have data. The
  relatives exist, are in order and are not repeated. The research
  dataset has the same data as these files and `scripts.json`.
- **Scripts:** the codes and values in `scripts.json` are of the right kind, and every language
  has the direction of its default script.

A file of the languages or scripts that does not exist is not an error, because its step is
optional, but the report tells that it was not checked.

The validators test that the data is whole and does not contradict itself. They cannot tell
whether a fact that a source gives is true.

A validator can also be run alone. It ends with exit code 1 if it finds errors:
```bash
python3 -m glfm.tools.validate_bcp47 --input unified_languages.json
```

To draw the fallback graph, install [Graphviz](https://graphviz.org/):
```bash
dot -Tsvg ~/.cache/glfm/data/validation/fallback_graph.dot -o fallback_graph.svg
```

---

[Back to the table of contents](README.md)
