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
| output | `glfm.tools.copy_datasets` | Copy the validated datasets to `validation/output/` |
| viz | `glfm.tools.visualize_fallbacks` | Visualize fallbacks (optional) |

The files are written to `validation/` in the data directory, by default
`~/.cache/glfm/data/validation/`:

| File | Contents |
| :---- | :---- |
| `validation_report.md`, `validation_report.html` | The report |
| `validation_errors.json` | The errors and coverage figures of the report |
| `iso_errors.json`, `fallback_errors.json`, `glottolog_errors.json`, `pos_stats_errors.json`, `dataset_errors.json`, `language_file_errors.json` | The errors of one validator. The validator removes its old file if there are no errors |
| `output/` | The [finished datasets](pipeline.md#finished-datasets), copied if there are no errors |
| `fallback_graph.dot` | The fallback graph, written only if a language has another language as its fallback |

The reports have only the names of the files, and not their directories, because the
directories can tell the name of the user.

## What is checked

- **BCP-47:** the form of the tag, and that it has no `UNKNOWN` or `001`.
- **Fallbacks:** every language has a fallback that exists, and the chains have
  no loops.
- **ISO:** the form of the codes, and that `iso639_5` is in the ISO 639-5 list.
- **POS statistics:** the counts are whole numbers and not negative.
- **Glottolog:** the macroarea, coordinates, Glottocodes and lineage.
- **Datasets:** the codes, the tags and the scripts agree, and the nearest languages exist,
  are in order and are not repeated. The consumer dataset has exactly the right languages,
  with the same data as the research dataset but without the data of lang2vec. The packed files have the same data as the
  others.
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
