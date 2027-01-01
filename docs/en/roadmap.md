# Roadmap

Plans and known bugs of GLFM. An item is removed when it is done, because the
[changelog](../../CHANGELOG.md) tells what was done.

## Plans

- **Parallel POS statistics:** `glfm.tools.build_pos_stats` reads the
  Wiktextract dump in a single thread. Divide the work between processes, for
  example with `multiprocessing.Pool`.

## Known bugs and limitations

- **`--with-pos` is late:** the `pos_stats` step runs after the build step, so the
  new statistics get into the datasets only on the next run.
- **Distances of `geo`, `learned` and the `*_average` types:** the formula in
  `compute_nearest_languages.py` is right only for features that are 0 or 1.
  These types have other values, and the types with missing values give `NaN`.
- **Checkpoint and `--max-neighbors`:** the checkpoint does not store the number of
  neighbors. A run that continues with another number keeps the old lists.
- **`glfm.download` and `paths.data_dir`:** the download always goes to `data/` in
  the cache directory, but the other programs read `paths.data_dir`.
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
- **Fallback graph:** the graph is not generated when
  `wiktionary_languages.json` is missing. The pipeline reads the file but has
  no step that produces it.
- **`lang2vec` needs an old `setuptools`:** it imports `pkg_resources`, which
  newer versions of `setuptools` have deprecated and removed. The `data` extra
  therefore limits the version of `setuptools`.
- **DNS rebinding:** `glfm.utils.safe_http` resolves the host name once for
  the check and again for the connection. This is accepted as long as the
  addresses come from a trusted `config.toml`. See
  [VENDORED.md](../../VENDORED.md#known-limitation--dns-rebinding).

---

[Back to the table of contents](README.md)
