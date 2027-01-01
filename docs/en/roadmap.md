# Roadmap

Plans and known bugs of GLFM. An item is removed when it is done, because the
[changelog](../../CHANGELOG.md) tells what was done.

## Plans

- **Parallel POS statistics:** `glfm.tools.build_pos_stats` reads the
  Wiktextract dump in a single thread. Divide the work between processes, for
  example with `multiprocessing.Pool`.

## Known bugs and limitations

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
