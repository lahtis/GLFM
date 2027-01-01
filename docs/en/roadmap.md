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

## Known bugs

- **`logging.level` has no effect:** no program reads it.
- **Name of the Wiktextract dump:** the pipeline and `build_pos_stats` do not read
  `sources.wiktextract.filename`, so they do not find a file with another name.
- **Wrong default paths:** `all_language_tests`, `convert_to_msgpack` and
  `compress_stdlib` look for the datasets in `unified/` in the data directory.
- **Wrong hints:** the warning about an old `config_version` mentions
  `config.toml.example`, which does not exist. `research.py` tells to run
  `glfm download`, but the command is `glfm-download`.
- **Old download sizes:** the help of `glfm.download` and the settings `size_kt`
  and `size_mb` have the sizes of an older release.
- **Unused packages:** the `data` extra installs `requests` and `graphviz`, which
  the code does not import.
- **SLSA workflow:** it reads `output/unified/unified_languages.json`, which is not
  in the repository.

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
