# Command line

| Command | Description |
| :---- | :---- |
| `glfm show LANGUAGE` | Show the data of a language |
| `glfm download` | Download a prebuilt dataset |
| `glfm pipeline` | Build the datasets from the sources |
| `glfm --research LANGUAGE` | Show all data of a language in the research dataset |
| `glfm --help` | Show the commands |
| `glfm --about` | Show the author, license, links, and the paths of the settings and data |
| `glfm --version` | Show the version |

`glfm` alone shows the help, and `glfm COMMAND --help` the options of a command.
`glfm help`, `glfm help COMMAND` and `glfm --help COMMAND` do the same.
`python3 -m glfm` does the same as `glfm`.

## Show a language
```bash
glfm show fi                    # ISO 639-1, 639-2 or 639-3 code
glfm show fi-Latn-FI            # language tag; fi-FI and fi_FI work too
glfm show finn1318              # Glottocode
glfm show Northern Sami         # the whole English name
glfm show Greek                 # part of a name: lists the languages
glfm show fin --neighbors 10
glfm show fin --json            # all data, for programs and AI
```
- The dataset must be [downloaded](datasets.md) or built first. The research
  dataset is used if it exists, and otherwise the consumer dataset. Choose one
  with `--tier`.
- The script and the region of a tag do not affect the result: `fi-SE` is Finnish
  too.
- Codes are looked up before names. If several languages have the same name, they
  are listed, and you can choose one by its code.
- If nothing matches, the languages whose name contains the text are listed with
  their codes. The data is not shown even if there is only one, so that a program
  that gives a wrong code does not get another language. `show.matches` in the
  [settings](configuration.md) is the length of the list.
- Unknown facts are left out of the summary.
- `show.neighbors` in the [settings](configuration.md) is the number of nearest and related
  languages in the summary. With `--json`, all of them are printed unless you use
  `--neighbors`.
- The exit code is 1 if no language is found.

## Show all data of a language in the research dataset
```bash
glfm --research fin
glfm --research fin --neighbors 10
```
The language can be given in the same ways as to `glfm show`, and the data is always
JSON. Add `--json` to get the errors and the lists of languages as JSON too. The
command needs the research dataset: `glfm download --tier research`.

## Output for programs and AI
```bash
glfm show fi --json
glfm --research Greek --json
```
With `--json`, the answer is always one JSON object in the standard output:
- **One language was found:** the exit code is 0, and the object has the
  [fields of the language](data-structure.md). If `language_formats.json` and
  `language_names.json` exist, the
  [time formats](language-tags.md#formats-of-the-regions),
  [plural rules](language-tags.md#plural-rules) (from `plural_rules.json`),
  [marks](language-tags.md#quotation-and-punctuation-marks) (from `punctuation.json`),
  [letters](language-tags.md#alphabets) (from `alphabets.json`),
  [writing status](language-tags.md#written-and-unwritten-languages) (from `writing_status.json`),
  [related languages](nearest-languages.md#related-languages) (from `related_languages.json`),
  [text direction, date formats](language-tags.md#text-direction-and-date-formats) and
  [own name](language-tags.md#own-names-of-the-languages) are added.
- **Otherwise:** the exit code is 1, and the object has the field `error`, which
  the data of a language never has.

```json
{
  "error": "not_found",
  "message": "Language not found: Modern Greek",
  "query": "Modern Greek",
  "matches": [
    {
      "code": "ell",
      "name": "Modern Greek (1453-)"
    }
  ],
  "total_matches": 1
}
```

| `error` | Meaning |
| :---- | :---- |
| `not_found` | Nothing matches. `matches` has the languages whose name contains the text |
| `ambiguous` | Several languages have the name. `matches` has them |
| `dataset` | The dataset is missing or broken. There is only `message`, which tells what to do |

See [Use with AI assistants](ai.md) for instructions to copy to other projects.

Choose a language from `matches` and give its `code`. `total_matches` is larger than
the length of `matches` if `show.matches` limits the list. Warnings go to the
standard error. Wrong options give the exit code 2 and a text, not JSON.

## Download a dataset
```bash
glfm download                   # consumer
glfm download --tier research
```
See [Datasets](datasets.md). The `glfm-download` command does the same.

## Build the datasets

`glfm pipeline` does the same as `python3 -m glfm.run_full_pipeline`, which the
examples below use, and takes the same options.

## Full pipeline
```bash
python3 -m glfm.run_full_pipeline
```
## Choose how many nearest languages to store
```bash
python3 -m glfm.run_full_pipeline --max-neighbors 50
```
The default is 100 for the research dataset. Set `max_neighbors = 50` under
`[nearest]` in `config.toml` to make this the default for future runs. For a
direct compute run, use:
```bash
python3 -m glfm.tools.compute_nearest_languages --max-neighbors 50
```
## Include POS statistics (downloads ~3 GB of raw Wiktextract data if it is missing)
```bash
python3 -m glfm.run_full_pipeline --with-pos
```
## List steps (add --with-pos to include pos_stats)
```bash
python3 -m glfm.run_full_pipeline --list
python3 -m glfm.run_full_pipeline --list --with-pos
```
## Skip nearest-language computation
```bash
python3 -m glfm.run_full_pipeline --skip compute
```
The build step writes the datasets anew with empty `nearest_languages` lists.
Without the compute step they stay empty.
## Continue an interrupted run
```bash
glfm pipeline --continue
```
The pipeline goes on from the step that was not finished.
## Run only selected steps
```bash
python3 -m glfm.run_full_pipeline --only build bcp47
```
The keys of the steps are in the [pipeline overview](pipeline.md). The
`pos_stats` step is available only together with `--with-pos`. If you give both
`--only` and `--skip`, `--skip` has no effect. An unknown key, or `--only` or `--skip`
without keys, is an error, and no step is run.

## Limit the memory use and save more often
```bash
python3 -m glfm.run_full_pipeline --matrix-chunk-size 16 --checkpoint-interval 100
```
See [Memory use and checkpoints](nearest-languages.md#memory-use-and-checkpoints).

## Show help
```bash
python3 -m glfm.run_full_pipeline --help
```

---

[Back to the table of contents](README.md)
