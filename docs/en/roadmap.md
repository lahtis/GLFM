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

## Known bugs

### Can lose or damage data

- **Broken downloads are accepted:** `glfm.download` saves an interrupted download or
  an error page as the dataset, because it checks only the SHA-256 sum, which is not
  set. Compare the length with `Content-Length`, check that the file is gzipped
  JSON, and set the sums. `glfm.tools.download_wiktextract` does not check the length
  either.
- **An error page can empty the database:** `glfm.tools.generate_iso_files` accepts
  any answer of at least 500 bytes. A page that is not an ISO table gives no
  languages, and the build step then replaces the database with an empty one. Stop
  if a source has no languages.
- **Backups have no nearest languages:** the build step replaces
  `unified_languages.json` before the compute step makes the backup. If the compute
  step fails, the old nearest languages are lost. Make the backup before the build
  step. Old backups are never removed either.
- **Wikidata is used without asking:** `glfm.tools.build_glottolog_json` sends a query
  to Wikidata if Glottolog does not answer. Too many queries get the user banned,
  and the result has no lineages. Use Wikidata only with `--wikidata`.
- **The compute step can continue with old results:** the checkpoint does not notice
  that the languages or `nearest.decimals` have changed.

### Others

- **A new data version is not downloaded:** `glfm download` skips the download if any
  version of the file exists. Only `--force` replaces it.
- **The log of the pipeline is almost empty:** the output and the errors of the steps
  go to the terminal, but not to the file in `logs/`.
- **Wrong step names are ignored:** `--skip` with a mistyped name still runs the step,
  `--only` skips the mistyped ones, and `--only` without names runs all steps.
- **CLDR is not updated:** a new `sources.cldr.version` or `url` has no effect if the
  file exists. Only `glfm.loaders.load_cldr_likely_subtags --force` replaces it.
- **Errors in the settings:** a `config.toml` without `config_version` causes no
  warning, although the code says so, and a value of a wrong type, such as
  `show = 5`, stops the program with a traceback.
- **Old error lists remain:** the validators do not remove their file in
  `validation/` when the errors are gone.
- **`distance_type` of languages without distances:** the build step writes `fam`, and
  the compute step changes it only for written languages.

## Cleanup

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
