# Roadmap

Plans and known bugs of GLFM. An item is removed when it is done, because the
[changelog](../../CHANGELOG.md) tells what was done.

## Plans

- **Parallel POS statistics:** `glfm.tools.build_pos_stats` reads the
  Wiktextract dump in a single thread. Divide the work between processes, for
  example with `multiprocessing.Pool`.
- **Fallback chains (large, later):** the fallback of a language is its `parent`
  in `wiktionary_languages.json`, but no step produces that file. In the data of
  version 1.2.0, every language is therefore its own fallback, and the fallback
  graph is not generated. This needs a source for the parent languages, and it
  changes the values of `fallback`, which other programs read. No step produces
  `written_languages.json` either.
- **MCP server (later):** let AI assistants that cannot run commands look up
  language data. Assistants that can run commands use `glfm show --json`.

### More data from CLDR

The `formats` step already downloads a package that has all the files below. New data
goes to files of its own, next to `language_formats.json`. An unknown fact is left
empty. The items are in the order in which to add them.

- **Table of scripts:** a direction belongs to a script and not to a language: Azerbaijani
  is written from left to right in Latin and from right to left in Arabic.
  `language_formats.json` has only the direction of the default script. Add a file
  whose keys are scripts, from `scriptMetadata.json`:
  - the direction (`rtl`)
  - whether the script has capital letters (`hasCase`)
  - whether it needs an input method (`ime`)
  - whether lines can break between letters (`lbLetters`). This is not the same as
    having no spaces between words: it is `NO` for Tibetan.
- **All scripts of a language:** `written_scripts` has only the default script, so Serbian
  has no Latin and Uzbek has no Cyrillic or Arabic. `languageData.json` has the others,
  and tells which are secondary. Filling `written_scripts` changes its meaning, which
  other programs read, so it is a breaking change. The alternative is a new file.
- **Names of the languages in the languages themselves:** the names are only in English.
  The source is `languages.json` of each locale.
- **Plural rules:** which form of a word goes with a number, from `plurals.json`. The
  programs that use the rules also need a function that chooses the form.
- **Time formats, and dates of other regions:** `language_formats.json` has the date
  formats of the default region only, so English has those of the United States and not
  those of Britain. It has no time formats. Both are in `ca-gregorian.json`.
- **Quotation marks and punctuation:** from `delimiters.json` and `characters.json`.
- **Alphabets:** the letters that a language uses, from `characters.json`. They help to
  check keyboards and translations.

Not planned:

- **Flags:** a flag belongs to a country and not to a language.
- **Keyboard layouts and dictionaries of input methods:** they belong to the input method,
  and the dictionaries have licenses of their own.
- **Vocabularies and hints for translation:** they belong to
  [SHL](https://codeberg.org/lahtis/Self_Healing_Localization).

## Known bugs

- **No SHA-256 sums:** the settings have no sums for the datasets, so a download is
  checked only for its length and format. Add the sums of each release.
- **Old error lists remain:** the validators do not remove their file in
  `validation/` when the errors are gone.
- **`distance_type` of languages without distances:** the build step writes `fam`, and
  the compute step changes it only for written languages.

## Cleanup

- **Old backups:** nothing removes them from `backups/`. Each run of the build step adds
  a copy of the whole database.
- **`glfm.tools.build_iso_data`:** the pipeline does not use its files, and the address
  of its fallback source is in the code and not in the settings. Remove the tool or
  move the address.
- **Type hints:** `mypy src/glfm` reports errors, which seem to be about the hints and
  not about the behavior.
- **`ruff`:** the code has not been checked with the rules in `pyproject.toml`.

## Accepted limitations

These are not going to be changed.

- **`lang2vec` needs an old `setuptools`:** it imports `pkg_resources`, which
  newer versions of `setuptools` have deprecated and removed. The `data` extra
  therefore limits the version of `setuptools`. The limit is permanent, because
  `lang2vec` is not being developed further. Do not remove it.
- **DNS rebinding:** `glfm.utils.safe_http` resolves the host name once for
  the check and again for the connection. This is accepted, because the
  addresses come from `config.toml`, which is trusted. See
  [VENDORED.md](../../VENDORED.md#known-limitation--dns-rebinding).

---

[Back to the table of contents](README.md)
