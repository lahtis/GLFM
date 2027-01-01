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
- **ISO files as JSON:** `glfm.tools.generate_iso_files` writes the ISO 639 codes as `.py`
  files, and `load_iso_639.py` and `load_pos_stats.py` run them as code, although they
  have only data. Write and read JSON instead. The data of the languages does not change.
  The old `.py` files are not read after that, so the `generate` step must be run once.
  `glfm.tools.build_iso_data`, `glfm.models.iso_639_2` and `glfm.models.iso_639_3` already
  write `iso_639_1.json`, `iso_639_2.json` or `iso_639_3.json` with another structure, so
  the new files need other names, or the tools must write the same structure.
- **MCP server (later):** let AI assistants that cannot run commands look up
  language data. Assistants that can run commands use `glfm show --json`.

### More data from CLDR

The `formats` step already downloads a package that has all the files below. New data
goes to files of its own, next to `language_formats.json`. An unknown fact is left
empty. The items are in the order in which to add them.

- **Plural rules:** which form of a word goes with a number, from `plurals.json`. The
  programs that use the rules also need a function that chooses the form.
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

None at the moment.

## Cleanup

None at the moment.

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
