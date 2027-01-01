# Pipeline Overview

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

## Step types

| Type | Steps | If the step fails |
| :---- | :---- | :---- |
| required | generate, glottolog, build, compute, merge, consumer, output | The pipeline stops |
| validator | bcp47, fallbacks, iso, pos, glotto, datasets, files, report | The pipeline goes on to the report, and the output step then stops it |
| optional | pos_stats, formats, related, writing, viz | The pipeline goes on |

The output step does not copy datasets that have errors, so a failed validator never changes the
[finished datasets](#finished-datasets).

Each step runs as a process of its own. All steps except compute and pos_stats
have a time limit. The log of each run is in `logs/` in the data directory.
It has the same text as the terminal, with the output and the errors of every step.

## Missing packages

The compute step needs the packages of the `data` extra (see
[installation](installation.md)). The pipeline checks them before the first step. If one
is missing, it tells the package and the Python in use, and runs nothing. Install the
packages for that Python, or leave the step out with `--skip compute`.

## Continue an interrupted run

If a required step fails, or the run is interrupted, go on from the same step:
```bash
glfm pipeline --continue
```
The finished steps are not run again. The steps and the options are those of the
interrupted run. Only `--checkpoint-interval` and `--matrix-chunk-size` can be given
together with `--continue`, for example to use less memory.

- The compute step also goes on from its
  [checkpoint](nearest-languages.md#memory-use-and-checkpoints). Other steps start from
  their beginning.
- Validators and optional steps that failed are not run again, because they do not stop
  the pipeline. Run them with `--only`. The result of the run still tells about them.
- A new run without `--continue` starts from the beginning, and the interrupted run can
  no longer be continued. This also applies to `--only` and `--skip`.
- The steps that are left are in `pipeline_state.json` in the data directory. The file is
  removed when the run is ready. Without it, `--continue` is an error.

## Broken sources

The generate step replaces the old ISO 639 files only when all new ones have been
downloaded and have records. If one of them is an error page or is interrupted, the
step stops and the old files do not change. The build step does not accept an empty
list of languages.

The glottolog step keeps the old `glottolog.json` if Glottolog does not answer, and the
pipeline stops. To go on with the old file, run the pipeline with `--skip glottolog`.

Wikidata is never queried automatically, because too many queries get the user banned.
It is used only if you ask for it, and its data has no lineages:
```bash
python3 -m glfm.tools.build_glottolog_json --wikidata
```

The formats step downloads the CLDR package (82.5 MB in version 48.0.0) only once, and
again when its address changes. If it fails, the old `language_formats.json`,
`region_formats.json`, `language_names.json`, `plural_rules.json`,
`punctuation.json`, `alphabets.json` and `scripts.json` are kept and the pipeline goes on.

The writing step downloads both of its sources every time. If one of them fails, the old
`writing_status.json` is kept and the pipeline goes on. The build step reads the file to
[fill in missing scripts](language-tags.md#default-script), so the writing step is before it.

## Merged data

The steps writing, formats and related write files of their own, so that a failure does not
lose the work of the others. The merge step adds their data to the
[datasets](data-structure.md#merged-fields). If one of the files is missing or broken, a
warning tells that it was not merged. If you run one of these steps alone, merge the data too:
```bash
glfm pipeline --only related merge consumer report output
```

## Finished datasets

The output step copies the two packed datasets to the
[directory of the datasets](configuration.md#directories), by default `~/.local/share/glfm/`.
`glfm show` reads only that directory, and `glfm download --install` saves there. The files of the data directory are
for the pipeline. Only validated datasets are copied: the report must have been made of the
same files, and no validator may have found errors. Otherwise the step stops and the old
datasets stay there.

The step puts the [validation report of each dataset inside it](validation.md#reports-in-the-datasets).

## Backups

The build step replaces the database, and its nearest languages are empty until the
compute step is ready. The build step therefore first copies the old
`unified_languages.json` and `unified_languages.json.gz` to `backups/` in the data
directory, and adds the time to the names. If a copy fails, the step stops and the
database does not change.

The newest 10 backups are kept, and the older ones are removed when a new one is made.
The two files of the same time are one backup. Change the number with the setting
`backups.keep`; `0` keeps all. Each run of the build step makes a backup, also when the
compute step has not been run after the previous one. Copy a backup to another directory
if you want to keep it.

To restore a backup, copy both of its files back without the time in the names:
```bash
cd ~/.cache/glfm/data
cp backups/unified_languages.TIME.json unified_languages.json
cp backups/unified_languages.TIME.json.gz unified_languages.json.gz
```
Then build the consumer dataset again:
```bash
glfm pipeline --only consumer report output
```

> `download` is **not** part of the default pipeline.
> - `download`: use `python3 -m glfm.download --install --tier consumer|research` separately.
> - POS statistics are optional; use `--with-pos` (downloads ~3 GB of raw data if it is missing).

See [Command line](cli.md) for the options and
[Validation and reports](validation.md) for the checks.

---

[Back to the table of contents](README.md)
