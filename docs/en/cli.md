# Command line

| Command | Description |
| :---- | :---- |
| `glfm show LANGUAGE` | Show the data of a language |
| `glfm download` | Download a prebuilt dataset |
| `glfm pipeline` | Build the datasets from the sources |
| `glfm tool NAME` | Run [one step of the pipeline or a helper program](tools.md) |
| `glfm --research LANGUAGE` | Show all data of a language in the research dataset |
| `glfm --help` | Show the commands |
| `glfm --about` | Show the author, license, links, and the paths of the settings and data |
| `glfm --version` | Show the version |

`glfm` alone shows the help, and `glfm COMMAND --help` the options of a command.
`glfm help`, `glfm help COMMAND` and `glfm --help COMMAND` do the same.

The manual page is installed with the program, in English and in Finnish. `man` chooses the
language of the system, and `-L` another one:
```bash
man glfm
man -L en glfm
man -L fi glfm
```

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
- The dataset is read from the [directory of the datasets](configuration.md#directories), by
  default `~/.local/share/glfm/`.
- Codes are looked up before names. If several languages have the same name, they
  are listed, and you can choose one by its code.
- If nothing matches, the languages whose name contains the text are listed with
  their codes. The data is not shown even if there is only one, so that a program
  that gives a wrong code does not get another language. `show.matches` in the
  [settings](configuration.md) is the length of the list.
- Unknown facts are left out of the summary.
- `show.neighbors` in the [settings](configuration.md) is the number of related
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
command needs the research dataset: `glfm download --install --tier research`.

## Output for programs and AI
```bash
glfm show fi --json
glfm --research Greek --json
```
With `--json`, the answer is always one JSON object in the standard output:
- **One language was found:** the exit code is 0, and the object has the
  [fields of the language](data-structure.md), with the [merged
  fields](data-structure.md#merged-fields). If the dataset does not have a merged field, it is
  taken from its file in the data directory, if the file exists. The
  [marks](language-tags.md#quotation-and-punctuation-marks),
  [letters](language-tags.md#alphabets) and [formats](language-tags.md#formats-of-the-regions)
  are only those of the default locale. Each language in `related_languages` also has its code of two
  letters, `iso639_1`, which is empty if it has none. The datasets do not have it there.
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
glfm download                        # consumer, to the current directory
glfm download --tier research        # research, to the current directory
glfm download --install              # consumer, for glfm show
glfm download --install --tier research
```
See [Datasets](datasets.md). The `glfm-download` command does the same.

## Build the datasets

`glfm pipeline` runs all steps, or the ones that you choose.

## Full pipeline
```bash
glfm pipeline
```
## Include POS statistics (downloads ~3 GB of raw Wiktextract data if it is missing)
```bash
glfm pipeline --with-pos
```
## List steps (add --with-pos to include pos_stats)
```bash
glfm pipeline --list
glfm pipeline --list --with-pos
```
## Continue an interrupted run
```bash
glfm pipeline --continue
```
The pipeline goes on from the step that was not finished.
## Run only selected steps
```bash
glfm pipeline --only build bcp47
```
The keys of the steps are in the [pipeline overview](pipeline.md). The
`pos_stats` step is available only together with `--with-pos`. If you give both
`--only` and `--skip`, `--skip` has no effect. An unknown key, or `--only` or `--skip`
without keys, is an error, and no step is run.

## Show help
```bash
glfm pipeline --help
```

---

[Back to the table of contents](README.md)
