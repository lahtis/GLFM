# Changelog

All notable changes to GLFM will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/),
and this project adheres to [Semantic Versioning](https://semver.org/).

---

## [Unreleased]

### Added

- **Documentation:** the page of the POS statistics tells how to update them with a newer file of
  Wiktextract, and that they tell about Wiktionary and not about the languages themselves.

### Changed

- **New data:** `glfm download` fetches the datasets of release 4.1.0. The numbers of the languages
  are the same as in 3.0.3. The research dataset does not have the nearest languages any more.

## [4.1.0] — 2027-01-02

### Added

- **Codes of the related languages:** with `glfm show --json` and `glfm --research`, each language in
  `related_languages` also has `iso639_1`, the code of two letters. It is empty if the language has
  none. The datasets do not change.
- **Manual pages:** `man glfm` tells all commands and their options, and it is also in Finnish. The
  pages are installed with pip too, and not only with the Debian package.
- **Instructions for AI assistants:** they tell how to use the related languages and the region
  language to translate a language that the assistant does not know well.
- **Documentation:** the page of the related languages tells where the project
  [GLFM-lang2vec](https://codeberg.org/lahtis/GLFM-lang2vec) is, and why the nearest languages were
  moved there, such as that their values were not right for translation APIs. The README links to it.

### Fixed

- **`glfm tool NAME --help`:** it shows the right name of the program with every version of Python.
  Python 3.14.4 showed the name of the running module, such as `python3.14 -m glfm`, and because of
  that the tests failed when the package was built on Ubuntu 26.04.
- **`--help`:** every option has an explanation, and the help of `glfm --research` tells its own
  defaults. `glfm --help` also mentions the manual page.
- **Documentation:** the example of the settings has the current `config_version`, 24. It had 23,
  which causes a warning.

## [4.0.0] — 2027-01-02

### Added

- **Everything is on the command line:** the new command `glfm tool NAME` runs one step of the
  pipeline or a helper program with its own options, and `glfm tool` lists them. Before this, they
  were run with `python3 -m glfm.tools...`, which still works. The messages and the documentation
  tell only the `glfm` commands.
- **Documentation:** the README has a summary of the validation reports of both datasets, and
  the page of the validation has a whole report as an example.

### Removed

- **Breaking: `lang2vec` and the nearest languages are only in the project
  [GLFM-lang2vec](https://codeberg.org/lahtis/GLFM-lang2vec).** The
  compute step, its options `--max-neighbors`, `--matrix-chunk-size` and `--checkpoint-interval`,
  the settings in `[nearest]` and the variables `GLFM_NEAREST_*` are removed. The datasets that are
  built now do not have the fields `nearest_languages`, `distance_type`, `distance_source`,
  `distance_bases` and `distance_decimals`. Use `related_languages`, which is in both datasets. The
  published research dataset of release 3.0.3 still has the old fields.
- **Packages:** building the data needs no other packages any more, so the Debian package can also
  do it. The `data` extra has only `msgpack`, for the conversion to MessagePack.

### Changed

- **Settings:** the version of `config.toml` is 24, because `[nearest]` was removed.
- **Related languages:** `--neighbors` and the setting `show.neighbors` tell the number of only
  the related languages.
- **`AGENTS.md`:** `lang2vec` belongs only to the project GLFM-lang2vec, whose commits are never
  merged into GLFM. The work is done on `main`.
- **New data:** `glfm download` fetches the datasets of release 3.0.3. The numbers of the
  languages are the same as in 3.0.2.
- **Documentation:** the README is shorter, and the details are only in `docs/en/`. The
  installation is at the beginning: the PPA and the Debian package, which is also for Linux
  Mint, for use, and PyPI for development and building the data. The pages of the installation and the quick start tell
  the same.

### Fixed

- **`--help` of the steps generate, build and report:** it shows the help. It used to run the step.
- **Memory of the pipeline:** the consumer step no longer runs out of memory when the limit is
  512 MB. It reads and writes the dataset one language at a time. The merge step, the validators
  and the report also read the datasets without having the whole text in memory. The contents of
  the datasets do not change because of this.
- **Documentation:** the virtual environment is in the hidden directory `.venv` in all
  instructions. Some of them had `venv`.

## [3.0.4] — 2027-01-01

### Added

- **Documentation:** the page of the datasets tells where the files are and how to open the
  directory.

### Fixed

- **PPA packages:** the test of the version accepts the version of a PPA package, such as
  `3.0.3ppa1~noble1`. It stopped every build on Launchpad.

## [3.0.3] — 2027-01-01

### Changed

- **Breaking: `glfm download` saves to the current directory.** The new option `--install` saves
  the data to `~/.local/share/glfm/`, where `glfm show` reads it. Before this, an own dataset
  there could prevent the download. `download_data()` works as before, and the new
  `download_here()` saves to the current directory.
- **New data:** `glfm download` fetches the datasets of release 3.0.2, which have all data of
  the languages, such as the alphabets, own names and related languages. The documentation has
  the figures of this data.

### Fixed

- **Debian package:** the tests need `python3-numpy`, which was missing from the build
  dependencies, so Launchpad could not build the package.
- **`glfm download --install`:** a dataset that was built on this computer and is the same as the
  published one is up to date. It used to cause a warning to use `--force`, and newer data
  did not replace it.

## [3.0.1] — 2027-01-01

### Added

- **Documentation in Finnish:** `docs/fi/` has all pages of `docs/en/`. Tests check that both
  languages have the same pages, headings, tables and examples.

### Changed

- **Documentation:** the pages tell that the data of the files is merged into the datasets, where
  `glfm show` and the tools read the datasets, what stops the pipeline, and that the published
  data of version 1.2.0 does not have the merged fields. The example of the plural rules reads
  the dataset.

## [3.0.0] — 2027-01-01

### Added

- The validation report of the consumer dataset tells what was left out of it: the languages by
  reason, and the fields. The same data is in `validation_errors.json` in `consumer.left_out`.
- Each packed dataset has its validation report inside it, in the header of the gzip file. The
  JSON does not change. `glfm download` and the `output` step also write them next to the
  datasets.
- **Validation of the scripts:** the `files` step checks the codes and values in `scripts.json`,
  and that the languages have the direction of their default script.
- **All data in one file:** the new `merge` step of the pipeline adds the writing status, formats,
  own names, plural rules, marks, alphabets, script properties, relatives and fallback chains
  to the research and consumer datasets as new fields. The old fields do not change. The
  `files` step checks the merged data, and `glfm show` uses it.
- **Longer fallback chains:** `related_languages.json` has the new field `region_language`, the
  main language of the region from CLDR. The list of relatives also gets relatives with a code
  of two letters to its end, if the nearest ones have fewer than
  `related.two_letter_languages` of them. `config_version` is now 19.
- **Related languages:** the new `related` step of the pipeline writes
  `related_languages.json`, the nearest relatives of each language from the family tree and
  the coordinates of Glottolog. It does not need lang2vec. `glfm show` shows the relatives,
  and the `files` step checks them. `nearest_languages` does not change. The new settings
  are in `[related]`, and `config_version` is now 18.
  The list is the fallback chain of the language. The field `fallback` does not change.
- **More validation:** the new steps `datasets` and `files` of the pipeline check the datasets,
  the nearest languages, the packed files, the writing status, formats, names, plural rules,
  marks and alphabets. The report has the results of every validator, also of the POS
  statistics, and tells if a file was not checked.
- **Data of macrolanguages:** languages that CLDR has only with the code of their macrolanguage,
  such as Standard Estonian (`ekk`), get the date and time formats, plural rules, marks and
  alphabets of it, if CLDR has them in the script of the language. The build step takes a script that is
  still missing from there too. Known data does not change. The new setting is
  `sources.cldr.aliases_url`, and `config_version` is now 17.
- **Help:** `glfm help`, `glfm help COMMAND`, `glfm --help COMMAND` and `glfm pipeline help`
  show the help. The help of the pipeline tells the type of each step and what the examples do.
- **Missing scripts:** the build step fills in the script of the languages that are written
  according to `writing_status.json` but have no script in the other sources. Known scripts
  do not change. The languages get `written`, `default_script`, `written_scripts` and the
  script in `bcp47`, and they can be nearest languages of others. The `writing` step is now
  before the `build` step, and `writing_status.json` has the new field `main_script`.
- **Faster POS statistics:** `glfm.tools.build_pos_stats` counts the lines in many
  processes. The result does not change. The number of processes is `pos_stats.workers`
  in the settings or `--workers`. A broken dump is always told to be broken.
  `config_version` is now 16.
- **Written and unwritten languages:** the new `writing` step of the pipeline writes
  `writing_status.json` from langtags of SIL and LinguaMeta of Google. `glfm show` shows
  the status. The field `written` of `unified_languages.json` does not change.
  `config_version` is now 15.

### Changed

- **Constructed languages in the consumer dataset:** written constructed languages, such as
  Esperanto, are no longer left out. The types of the languages are in the new setting
  `consumer.language_types`, and `config_version` is now 23.
- **Breaking: each dataset has a validation report of its own,** with its own title, number of
  languages and coverage. Earlier both had the same report, which told about the research
  dataset. The report step runs all validators also for the consumer dataset. The reports are
  now `unified_languages_validation_report` and `languages_top20_validation_report`, and
  `validation_errors.json` has the results in `research` and `consumer`.
- **Breaking: the finished datasets are in `~/.local/share/glfm/`**, and not in the cache, which
  can be emptied. `glfm show` reads only them, and `glfm download` saves them there. A dataset
  that was downloaded with an older version must be downloaded again. The new `output` step of
  the pipeline copies the datasets there, if the validation found no errors. The new settings
  are `paths.output_dir` and `paths.output_dir_name`, and `config_version` is now 22.
- **Breaking: the consumer dataset has no data of lang2vec:** the fields `nearest_languages`,
  `distance_type`, `distance_source`, `distance_bases` and `distance_decimals` are only in the
  research dataset. Use `related_languages` and `region_language` instead. The name of the
  file does not change. The option `-k` of `glfm.tools.build_consumer_dataset` is removed.
- **No sign languages in the consumer dataset:** American Sign Language was there, because it has
  a script of its own. The groups of Glottolog that are left out are in the new setting
  `consumer.left_out_groups`, and `config_version` is now 20.
- **Tests:** the list of the known error kinds no longer has `http_error`, because every
  error in the code gives its own kind.
- **Pipeline output:** the time limit of a step is no longer shown when the step starts.
  The limits do not change, and a step that exceeds its limit is still told.
- **Breaking: the consumer dataset has no unwritten languages.** Languages whose status in
  `writing_status.json` is `unwritten` are left out, also from the nearest languages of the
  others. Languages whose status is not known are kept. The research dataset does
  not change.

### Fixed

- The validation reports have only the names of the files. Earlier they had the whole paths,
  which tell the name of the user.

## [2.1.0] — 2027-01-01

### Added

- **Newest data without a new version:** `glfm download` fetches `download.conf` from the
  repository, so it finds new datasets without an update of GLFM. If the file cannot
  be fetched, the one in the package is used. The address is in the new section
  `[download_conf]` of the settings, and an empty `url` turns this off.
  `config_version` is now 14.
- **Missing packages:** the pipeline checks the packages of the compute step before the
  first step. It used to download the sources first and stop at the compute step.

### Changed

- **Published datasets:** the addresses, SHA-256 sums and sizes that `glfm download` uses
  are in `src/glfm/download.conf` and no longer in `config.py` and `config.toml`. The
  tag of the release is there only once. `[download.consumer]` and
  `[download.research]` in an own `config.toml` work as before.

## [2.0.0] — 2027-01-01

### Fixed

- **Code style:** `ruff check` reports no errors with the rules in `pyproject.toml`. The
  behavior does not change.
- **Type hints:** `mypy src/glfm` reports no errors. The behavior does not change.
- **User-Agent:** `glfm download` sends the `http.user_agent` setting. It used to send the
  default of Python. All programs have the same default, `GLFM/` and the version, and
  two tools no longer have an old version of their own in the code.
- **Breaking: `distance_type` is empty for languages without distances.** The build step
  wrote `fam`, and the compute step changed it only for written languages, so the
  others seemed to have distances of another type. `distance_source` and
  `distance_bases` are empty too.
- **Old lists of errors:** a validator removes its file in `validation/` when there are
  no errors any more. The old file used to remain.
- **SHA-256 sums of the datasets:** the settings have the sums of the files of version
  1.2.0, so `glfm download` checks that a file is the published one. Settings that
  change only the `url` of a dataset must now change `sha256` too, or clear it.
- **Errors in the settings:** a `config.toml` without `config_version` causes a warning.
  A value of a wrong type, such as `show = 5`, no longer stops the program with a
  traceback: a warning names the setting, and the value is not used. The same applies
  to the `GLFM_*` variables. Each warning is given only once.
- **New CLDR versions:** the build step downloads the CLDR file again when
  `sources.cldr.version` or `url` has changed. It used to keep the old file. A file
  from an older version of GLFM is downloaded again once. A file without
  likelySubtags data does not replace the old one.
- **New data versions:** `glfm download` downloads the dataset again when its address in
  the settings has changed. It used to keep the old version until `--force`. A dataset
  that the pipeline has built is no longer replaced without `--force`. Files from
  older versions of GLFM need `--force` once, because their address is not known.
- **Names of the steps:** `--only` and `--skip` do not accept unknown names or an empty
  list. A mistyped name in `--skip` used to run the step, and `--only` without names
  ran all steps.
- **Log of the pipeline:** the file in `logs/` has the output and the errors of the
  steps, and not only their names and results.
- **Wikidata:** it is queried only with `build_glottolog_json --wikidata`. It used to be
  queried also when Glottolog did not answer, which could get the user banned and
  replaced the lineages with empty ones. Now the step fails, the old
  `glottolog.json` is kept, and the pipeline stops. Use `--skip glottolog` to go on
  with the old file.
- **Broken ISO 639 sources:** an error page in place of a source used to empty the
  list of languages, and the build step then replaced the database with an empty
  one. Now the old files are kept and the step fails. The build step does not accept
  an empty list either.
- **Broken downloads:** every download checks that the whole file arrived.
  `glfm.download` also checks that the file is gzipped JSON with languages, and
  `download_wiktextract` that the dump is gzipped. A broken file does not replace the
  old one. After a broken file or a wrong SHA-256 sum, `glfm.download` tries the
  mirror.
- **Backups:** the old database is copied to `backups/` before the build step replaces
  it. The copies used to be made after that step, so they had no nearest languages.
  The gzipped file is copied too, and the compute step makes a copy only if the
  database has nearest languages.
- **`safe_http_post()` and `glfm.utils.safe_local_http`:** they failed because of a
  wrong name of the User-Agent constant, which is now `GLFM_USER_AGENT`. GLFM does
  not call them yet.
- **Download sizes:** `size_kt` and `size_mb` have the sizes of version 1.2.0,
  and the help of `glfm.download` takes the sizes from them.
- **Hints in messages:** the warning about an old `config_version` mentions the
  `config.toml` of the repository, and `research.py` the `glfm-download` command.
- **Default paths:** `all_language_tests`, `convert_to_msgpack` and
  `compress_stdlib` read the datasets from the data directory, and not from
  `unified/` in it, which does not exist. `compress_stdlib` writes to
  `compression/`, so that it does not replace the dataset.
- **`sources.wiktextract.filename`:** the pipeline and `build_pos_stats` also use
  the name in the settings.
- **`logging.level`:** the setting and `GLFM_LOG_LEVEL` now have an effect in all
  programs.
- **Checkpoint:** an interrupted nearest-language run starts from the beginning if the
  languages, `decimals` or `--max-neighbors` have changed. It used to keep the old
  results. Checkpoints of older versions are not used.
- **`glfm.download`:** the files are saved to `paths.data_dir`, where the other
  programs read them, and not always to `data/` in the cache directory. If you
  have changed `paths.data_dir` or `paths.data_subdir`, the files are downloaded
  again to the new place. The default place does not change.
- **Distances of `geo`, `learned` and the `*_average` types:** the formula was
  right only for features that are 0 or 1, and missing values gave `NaN`. The
  distance is now the mean squared difference of the features that are known for
  both languages. The distances of 0 and 1 features, such as the default
  `syntax_knn`, do not change.
- **`--with-pos`:** the POS statistics are computed before the build step, so
  they get into the datasets on the same run.
- **Documentation:** compared with the code and corrected, in the README too.
  - The pipeline writes to the data directory, not to `output/`.
  - `--with-pos` downloads the dump if it is missing.
  - `written_scripts` contains only the default script.
  - `fam` does not help with languages that are not in URIEL.
  - The download sizes are those of version 1.2.0.
  - The bugs that were found are in `docs/en/roadmap.md`.

### Changed

- **Breaking: the ISO files of the pipeline are JSON.** The generate step writes
  `iso_639_1_generated.json`, `iso_639_2_generated.json`, `iso_639_3_generated.json`,
  `iso_639_3_names_generated.json`, `iso_639_3_macrolanguages_generated.json` and
  `iso_639_5_generated.json`. The old `iso_639_*.py` files, which were run as code, are
  not read any more and can be removed. Run the generate step once before the build step.
  The data of the languages does not change.
- **Names of the ISO JSON files:** three tools wrote files with the same names but with
  another structure, so the last one replaced the files of the others. Now
  `glfm.tools.build_iso_data` writes `iso_639_1_downloaded.json`,
  `iso_639_2_downloaded.json` and `iso_639_3_downloaded.json`, `glfm.models.iso_639_2`
  writes `iso_639_2_from_loc.json`, and `glfm.models.iso_639_3` writes
  `iso_639_1_from_sil.json`, `iso_639_2_from_sil.json` and `iso_639_3_from_sil.json`.
  The pipeline does not read these files.
- **Fallback address of `glfm.tools.build_iso_data`:** it is in the setting
  `sources.iso_639_3.fallback_url` or `GLFM_ISO_639_3_FALLBACK_URL`, and no longer in the
  code. An empty value turns it off. `config_version` is now 13.
- **Old backups are removed:** the newest 10 backups of the database are kept. The setting
  `backups.keep` or `GLFM_BACKUPS_KEEP` changes the number, and `0` keeps all. All of them
  used to remain.
- **Breaking: `written_scripts` has all scripts of the language.** The default script
  is the first, and the others are from CLDR. Before, the list had only the default
  script. Use `default_script`, or the first item, to get one script. `glfm show`
  lists the other scripts too. The new setting is `sources.cldr.language_data_url`, and
  `config_version` is 11.
- **Breaking: `research.py` is in the package.** Run it with
  `python3 -m glfm.tools.research` instead of `python3 research.py`. Its options and
  output do not change.
- **Breaking: `glfm` has subcommands.** The pipeline is now `glfm pipeline`, with
  the same options. `glfm` alone shows the help and no longer starts the pipeline.
  `glfm-download` and `python3 -m glfm.run_full_pipeline` work as before.
- **SLSA provenance is opt-in:** the workflow runs only by hand or when the
  repository variable `SLSA_PROVENANCE` is `true`. It builds and signs the Python
  package; before, it read a file that is not in the repository. See
  `docs/en/provenance.md`.
- **`data` extra:** it no longer installs `requests` and `graphviz`, which the code
  does not use. To draw the fallback graph, install the Graphviz program.
- **`AGENTS.md`:** tests are not needed for a commit that updates the roadmap and
  does not change any code.

### Added

- **Debian package:** `scripts/build-deb.sh` builds the package `glfm`, and
  `scripts/publish-ppa.sh` the packages for a Launchpad PPA. See `docs/en/debian.md`.
  The package can now be built with `setuptools` 68, which is in Ubuntu 24.04, so the
  license is in `setup.cfg`.
- **Alphabets:** the `formats` step also writes `alphabets.json`, which has the letters of
  the languages from CLDR. `glfm show --json` has the letters of the default script.
  The CLDR package is downloaded again once.
- **Quotation and punctuation marks:** the `formats` step also writes `punctuation.json`
  from CLDR. `glfm show` shows the quotation marks, and with `--json` also the
  punctuation marks. The CLDR package is downloaded again once.
- **Plural rules:** the `formats` step also writes `plural_rules.json`, which has the
  cardinal and ordinal rules from CLDR, and `glfm.plurals.choose_form` chooses the form
  of a number. `glfm show` shows the forms, and with `--json` also the rules. The CLDR
  package is downloaded again once.
- **`glfm pipeline --continue`:** goes on with an interrupted run from the step that was
  not finished, with the same steps and options. The finished steps are not run again.
  A run with the same command used to start from the beginning.
- **Roadmap:** `docs/en/roadmap.md` tells which data of CLDR is not going to be added,
  such as flags.
- **Time formats, and formats of the regions:** the `formats` step also writes
  `region_formats.json`, which has the date and time formats of every CLDR locale of a
  language, such as `en-GB` and `se-FI`. `glfm show` shows the time format. The CLDR
  package is downloaded again once.
- **Own names of the languages:** the `formats` step also writes `language_names.json`,
  which has the names from CLDR, such as `suomi` and `日本語`. `glfm show` shows them,
  and with `--json` they are in `native_name`.
- **Table of scripts:** the `formats` step also writes `scripts.json`, which has the
  direction of each script, and tells whether it has capital letters, needs an input
  method and lets lines break between letters.
- **Text directions and date formats:** the new pipeline step `formats` writes them
  from CLDR to `language_formats.json`, and `glfm show` shows them. The fields of the
  datasets do not change. The new settings are in `[sources.cldr_package]`, and
  `config_version` is 10.
- **Documentation:** `docs/en/ai.md` tells how an AI assistant can use `glfm`, and has
  instructions to copy to other projects.
- **`--json` for programs and AI:** with `glfm show` and `glfm --research`, the
  answer is always a JSON object. If one language is not found, it has the field
  `error` and the languages that match.
- **`glfm show`:** shows the data of a language, which is given as an ISO 639 code,
  a language tag such as `fi-Latn-FI`, a Glottocode or an English name.
  `glfm download` and `python3 -m glfm` are new too.
- **`glfm --research`:** shows all data of a language in the research dataset, as
  `research.py` does, but also finds languages by other codes and names.
- **`glfm --about`:** shows the version, author, license and links, and the paths of
  the settings and the data. `glfm --version` shows only the version.
- **Search by a part of a name:** `glfm show Greek` and `glfm --research Greek` list
  the languages whose name contains the text. `show.matches` and
  `GLFM_SHOW_MATCHES` are the length of the list.
- **`show.neighbors`** and `GLFM_SHOW_NEIGHBORS`: the number of nearest languages
  that `glfm show` prints. `config_version` is now 9.
- **Documentation:** `docs/en/language-tags.md` and `docs/en/tools.md`, all
  environment variables, the step types and the checks of the validators.
- **Roadmap:** `docs/en/roadmap.md` lists the plans, the known bugs and
  the accepted limitations, such as the `setuptools<80.9` limit of the `data`
  extra. The
  source distribution includes `VENDORED.md`, which the roadmap links to.
- **Documentation in `docs/en/`:** the contents of the README are now also in
  a file of their own for each feature, with a table of contents in
  `docs/en/README.md`. The README links to the files and keeps its contents.
  The source distribution includes the documentation.

## [1.2.1] — 2026-11-21

### Fixed

- Set the PyPI development-status classifier to `Production/Stable` instead
  of `Beta`.
- Include `CHANGELOG.md` in the source distribution so README changelog links
  work on PyPI and the release history is available to source-package users.
- Include the complete `tests/` Python test suite in the source distribution.

## [1.2.0] — 2026-11-21

### Notes

- **Download SHA-256 settings:** The default SHA-256 values for consumer
  and research downloads are empty. Downloads therefore log a warning
  and are not integrity-verified unless a hash is configured. If your
  `~/.config/glfm/config.toml` still contains a SHA-256 value from an
  earlier release, it overrides the new default and can cause a SHA-256
  mismatch. Remove or clear the old `sha256` value under
  `[download.consumer]` or `[download.research]` to use the current
  default. The config-version warning does not automatically rewrite
  this user file.

### Added

- **Memory-bounded nearest-language computation:** pairwise distances are
  computed in configurable row chunks instead of allocating a full N×N
  matrix. Set the chunk size with `--matrix-chunk-size` or
  `[nearest].matrix_chunk_size`; smaller chunks reduce peak matrix memory.
  All language pairs are still compared, so this changes memory use rather
  than the quadratic amount of distance computation.
- **Checkpoint and resume controls:** nearest-language results are saved
  periodically so an interrupted run can resume from completed languages.
  Set the save interval with `--checkpoint-interval` in either CLI or
  `[nearest].checkpoint_interval` in `config.toml`.
- **Configurable neighbor count:** use `--max-neighbors N` with the full
  pipeline or compute command, or set `[nearest].max_neighbors` in
  `config.toml`, to choose how many neighbors to store per language.
- **ISO 639-5 assignment:** the pipeline downloads Glottolog's compact
  Newick tree and languoid catalogue and follows each language's lineage
  to assign the nearest matching ISO 639-5 family/group code. If the
  Glottolog downloads are unavailable, the pipeline falls back to Wikidata.
- **Validation reports:** Markdown, HTML, and JSON now include Glottolog
  metadata checks, ISO 639-5 registry membership, and coverage counts for
  assignments, Glottocodes, and lineages. They also show whether Glottolog
  metadata came from the official source, a local file, or Wikidata fallback.

### Changed

- **Breaking: `family` now reports the Glottolog top-level family.** For
  example, Finnish (`fin`) now has `family = "Uralic"`; the previous value
  was the narrower `"Finnic"`. Consumers that relied on the old meaning
  should use the `glottolog` classification for detailed lineage data.
- **`lang2vec` compatibility:** the `data` extra now pins
  `setuptools<80.9` because `lang2vec` imports `pkg_resources`, which
  emits a deprecation warning in setuptools 80.9 and newer.

## [1.1.0] — 2026-10-31

This release introduces a vendored `safe_http` layer, a proper error
hierarchy, Python 3.11+ requirement, and a config version bump to 3.
All outbound HTTP now goes through `safe_urlopen` (SSRF protection,
redirect validation, response size limits).

### Added

#### Error hierarchy

- **`glfm.errors`** — new module with `GlfmError`, `ConfigError`,
  `OperationalError`, and `DataError`.
  - `OperationalError` carries `source`, `kind`, `status_code`,
    `temporary`, and `retryable`.
  - `DataError` carries `source`.
- **`tests/errors/test_kind_protocol.py`** — guard test that verifies
  all `OperationalError.kind` values are known.

#### Vendored `safe_http` (from SHL v0.3.0)

- **`glfm.utils.safe_http_common`** — vendored. Provides
  `SafeHTTPError`, `MAX_RESPONSE_BYTES`, `MAX_REDIRECTS`,
  `DEFAULT_TIMEOUT`, `resolve_all_ips`, `read_limited_response`.
- **`glfm.utils.safe_http`** — vendored. Provides `safe_urlopen`.
  - HTTPS only, IP-level SSRF prevention, redirect validation,
    response size limits.
- **`glfm.utils.__init__`** — re-exports `SafeHTTPError`,
  `MAX_RESPONSE_BYTES`, `MAX_REDIRECTS`, `read_limited_response`,
  `safe_urlopen`.

#### Configuration

- **`sources.iso_639_2`** and **`sources.iso_639_1`** — new config keys
  with default URLs (LoC and DataHub).
- **`GLFM_ISO_639_2_URL`**, **`GLFM_ISO_639_1_URL`** — new environment
  variables.
- **`CONFIG_VERSION`** bumped to `3`.

#### CLI

- **`[project.scripts]`** — `glfm` and `glfm-download` entry points.
- **`build_glottolog_json.py`** — Content-Type validation
  (`application/sparql-results+json`), 50 MB response size limit.
- **`download_wiktextract.py`** — `--output`, `--timeout` CLI flags.

### Changed

#### Python version

- **`requires-python`** raised from `>=3.9` to `>=3.11`. Python 3.9 and
  3.10 are no longer supported.
- **Classifiers** updated to 3.11, 3.12, 3.13.
- **`setuptools`** raised to `>=77.0.0` (PEP 639 SPDX license support).

#### Configuration

- **`license`** changed from `{ text = "MIT" }` to SPDX `"MIT"`.
- **`sources.wiktextract.url`** changed from a Wikimedia URL (404) to
  `https://kaikki.org/dictionary/raw-wiktextract-data.jsonl.gz`.
  Comment updated: ~3 GB compressed, updated weekly.
- **`dev`/`data` extras split**:
  - `dev`: `pytest`, `pytest-cov`, `ruff`, `mypy`, `build`, `twine`.
  - `data`: `numpy`, `requests`, `msgpack`, `graphviz`, `lang2vec`,
    `setuptools<82` (lang2vec imports `pkg_resources`, removed in
    setuptools 82).

#### HTTP layer

- **`download.py`** — uses `safe_urlopen` + `read_limited_response`.
  Translates `SafeHTTPError` -> `OperationalError`.
- **`build_glottolog_json.py`** — uses `safe_urlopen` +
  `read_limited_response`. 50 MB limit for SPARQL responses.
- **`download_wiktextract.py`** — uses `safe_urlopen` + chunked
  streaming (1 MB). No `read_limited_response` (3 GB file).
- **`generate_iso_files.py`** — uses `safe_urlopen` +
  `read_limited_response`. 10 MB limit.
- **`load_cldr_likely_subtags.py`** — uses `safe_urlopen` +
  `read_limited_response`. 10 MB limit.

#### Loaders

- **`load_pos_stats.py`** — remaps ISO 639-1 keys (`fi`) to ISO 639-3
  (`fin`) using `data/iso_639_1.py`, so POS data aligns with
  `unified_languages.json`.
- **`load_cldr_likely_subtags()`** and **`load_pos_stats()`** now take
  `config: dict` where needed.

#### Core modules

- **`build_unified.py`** — takes `config: dict`. Atomic writes with
  `fsync` for both pretty and gzip JSON.
- **`paths.py`** — `lru_cache` on `_get_cache_dir_cached()` and
  `_get_data_dir_cached()`. Reduces repeated `config.toml` reads.
- **`_version.py`** — version bumped to `1.1.0`. `__version_tuple__` now
  uses `re.findall(r"\d+", ...)` to support PEP 440 pre-releases
  (`dev`, `a`, `b`, `rc`).
- **`__init__.py`** — single import from `glfm._version`. Fallback
  removed (always present in installed package).

#### Pipeline

- **`run_full_pipeline.py`** — `POS_STEP` module corrected from
  `glfm.tools.compute_pos_stats` to `glfm.tools.build_pos_stats`.
  `OUTPUT_ROOT`/`LOG_DIR` moved from module level to `main()`.
  `setup_logging(log_dir)` now takes a parameter.
  `datetime.now(timezone.utc)` for timestamps.

#### Language

- **All comments, docstrings, and log messages** translated from Finnish
  to English across `src/glfm/`.

### Fixed

- **`compute_pos_stats` module name** — pipeline step pointed to a
  non-existent module (`glfm.tools.compute_pos_stats`). Corrected to
  `glfm.tools.build_pos_stats`.
- **`load_pos_stats` did not remap ISO 639-1 keys** — `pos_stats.json`
  uses ISO 639-1 (`fi`), but `unified_languages.json` uses ISO 639-3
  (`fin`). Fixed by reading `data/iso_639_1.py` and remapping.
- **`wiktextract.url` pointed to a 404** — Wikimedia no longer hosts
  Wiktextract dumps. Fixed by pointing to kaikki.org.
- **`config.toml` version warning spam** — `lru_cache` in `paths.py`
  reduces repeated `load_config()` calls (5x -> 1x per run).

### Removed

- **`sys.path.insert`** from all `tools/` and `models/` modules. The
  package is installed via `pip install -e .`, so this is unnecessary.
- **`PROJECT_ROOT`** constants from all modules (dead code).
- **Fallback `__version__ = "1.0.4"`** in `__init__.py` (always present
  in installed package).

### Known issues

- **`build_pos_stats.py` is single-threaded.** On a 88-thread machine
  (Xeon E5-2680 v4), 87 threads are idle. Parallelization
  (`multiprocessing.Pool` + gzip to disk) is planned for 1.2.0.
- **`lang2vec` requires `setuptools<82`** because it imports
  `pkg_resources`, which was removed in setuptools 82. Pinned in the
  `data` extra.

---

## [1.0.7] — 2026-10-31

This release introduces configurable distance computation, optional POS
statistics, and a new config versioning scheme. The default distance
type changed from `fam` to `syntax_knn`, and nearest-language data now
includes a 6-decimal distance field.

### Added

#### Distance computation

- **`distance_6`** — a 6-decimal version of `distance` for each neighbor.
  The original `distance` (4 decimals) is kept for backward compatibility.
  `distance_6` allows precise sorting, since 4-decimal values may tie.
- **`distance_decimals`** — a new per-language field listing the stored
  decimal precisions, currently `[4, 6]`.
- **`_DISTANCE_BASES_MAP`** — maps each `distance_type` to the data sources
  it uses (e.g. `syntax_knn` -> `["WALS", "SSWL", "Ethnologue"]`).
- **`_distance_bases_for(distance_type)`** — returns the correct
  `distance_bases` list for a given distance type. Unknown types fall back
  to the full default list.
- **`--distance-type`** — new CLI flag for `compute_nearest_languages.py`.
- **`decimals`** and **`checkpoint_interval`** — now parameters of
  `build_nearest_map()` and `run()` in `compute_nearest_languages.py`.

#### POS statistics (optional)

- **`glfm.tools.download_wiktextract`** — new module for streaming the
  Wiktextract dump (~3 GB) to the cache. Uses 1 MB chunks, logs
  progress every 100 MB, and computes SHA256 during download.
- **`glfm.tools.build_pos_stats`** — new module for computing POS
  statistics from the Wiktextract dump. Produces `pos_stats.json`.
- **`--with-pos`** — new flag for `run_full_pipeline.py` that inserts
  the POS computation step before validation.

#### Configuration

- **`config_version`** — new top-level key in `config.toml` and
  `DEFAULT_CONFIG`. Tracks the config structure version (not the package
  version). Bumped to `2` in this release.
- **`CONFIG_VERSION`** — new constant in `config.py`.
- **`_check_config_version()`** — new function that warns if
  `config.toml` is older or newer than the current config version.
- **`[nearest]` section** in `config.toml`:
  - `distance_type` (default: `syntax_knn`)
  - `max_neighbors` (default: `100`)
  - `decimals` (default: `[4, 6]`)
  - `checkpoint_interval` (default: `1000`)
- **`[sources.wiktextract]` section** in `config.toml`:
  - `url` (Wiktextract dump URL)
  - `filename` (default: `raw-wiktextract-data.jsonl.gz`)
  - `timeout` (default: `3600`)
- **New environment variables**:
  - `GLFM_NEAREST_DISTANCE_TYPE`
  - `GLFM_NEAREST_MAX_NEIGHBORS`
  - `GLFM_NEAREST_DECIMALS`
  - `GLFM_NEAREST_CHECKPOINT_INTERVAL`
  - `GLFM_WIKTEXTTRACT_URL`
  - `GLFM_WIKTEXTTRACT_FILENAME`
  - `GLFM_WIKTEXTTRACT_TIMEOUT`
- **`_parse_env_value()`** — new function in `config.py` that parses
  environment variables into typed values (int, list of ints, or str).

#### Pipeline

- **Dynamic `--help`** for `run_full_pipeline.py` — the `epilog` is now
  built from `STEPS` and `POS_STEP`, so it stays in sync automatically.
- **`--list`** now shows the full step list, including `pos_stats` when
  `--with-pos` is given.
- **`--only` error message** now lists all available step keys when no
  match is found.

### Changed

#### Defaults

- **Default `distance_type` changed** from `fam` to `syntax_knn`.
  `fam` grouped all languages in the same family with identical distances;
  `syntax_knn` gives more meaningful typological neighbors.
- **`config.toml` download URLs** updated from `v1.0.5` to `v1.0.7`.
- **`config.py` download URLs** updated from `v1.0.5` to `v1.0.7`.
- **User-Agent** now built from `__version__` in `config.py` — not
  hardcoded in `config.toml`.

#### `compute_nearest_languages.py`

- **`MAX_NEIGHBORS`**, **`DISTANCE_TYPE`**, **`DISTANCE_DECIMALS`**, and
  **`CHECKPOINT_INTERVAL`** are no longer hardcoded. They are read from
  `config["nearest"]` in `main()` and passed as parameters to
  `build_nearest_map()`, `attach_metadata()`, and `run()`.
- **`compute_distance_matrix()`** now takes `distance_type` as a parameter
  instead of using a global constant.
- **`attach_metadata()`** now takes `distance_type` and `decimals` as
  parameters.
- **`run()`** now takes `distance_type`, `decimals`, and
  `checkpoint_interval` as parameters.
- **Comments** translated from Finnish to English.

#### `build_consumer_dataset.py`

- **`filter_neighbors()`** now copies all neighbor fields with `dict(n)`
  instead of rebuilding `{"lang": ..., "distance": ...}`. This preserves
  `distance_6` and any future fields.
- **`_neighbor_distance()`** — new helper that prefers `distance_6` over
  `distance` when sorting or filtering.

#### `compute_pos_stats.py`

- **`_get_lang_code()`** — new helper that validates the language code
  from `lang_code` (not `lang`, which is a language name).
- **`used` counter** — now logs how many lines were actually used
  (had both `lang_code` and `pos`).
- **Log messages and comments** translated from Finnish to English.

#### `run_full_pipeline.py`

- **`download` step removed** from the default pipeline. It was redundant
  because the pipeline builds the data itself. Use
  `python3 -m glfm.download --tier consumer|research` separately.
- **`pos_stats` step removed** from the default pipeline. It requires
  ~3 GB of raw data and is now opt-in via `--with-pos`.
- **Comments** translated from Finnish to English.

#### `download_wiktextract.py`

- **All hardcoded values removed** — URL, filename, and timeout are read
  from `config["sources"]["wiktextract"]`.
- **New CLI flags**: `--output`, `--timeout`.
- **`--url` default** now comes from config, not a constant.

### Fixed

- **`syntax_average` no longer produces empty neighbor lists.** The
  `'--'` missing values were converted to `NaN`, which propagated through
  the matrix product and made every distance `NaN`. `syntax_knn` is now
  the default because it fills missing values via KNN prediction.
- **`distance_type` was not passed to `build_nearest_map()`** — it used
  a global constant, so changing `config.toml` had no effect. Fixed by
  passing it as a parameter.
- **`build_consumer_dataset.py` dropped `distance_6`** when filtering
  neighbors. Fixed by copying the full neighbor dict.
- **`download` step in `run_full_pipeline.py` was redundant** — it
  downloaded a pre-built dataset that the pipeline then overwrote. Removed
  from the default pipeline.

### Removed

- **`download` step** from the default `run_full_pipeline.py` pipeline.
  Still available as a standalone command:
  `python3 -m glfm.download --tier consumer|research`.
- **`pos_stats` step** from the default pipeline. Now opt-in via
  `--with-pos`.
- **`sys` import** from `download_wiktextract.py` (unused).

### Documentation

- **README.md** rewritten:
  - Added **Data Structure** example with `syntax_knn`, `distance_6`,
    `distance_decimals`, and correct `distance_bases`.
  - Added **Distance types and their use cases** table (`fam`,
    `syntax_knn`, `phonology_knn`, `inventory_knn`, `geo`, `learned`).
  - Added **Recommendation by use case** (localization, RSS, NLP).
  - Added **`distance_bases`** table showing which sources each
    `distance_type` uses.
  - Added **Coverage limitations** section (3,709 / 7,205 languages in
    URIEL; 3,030 living written languages with 0 neighbors).
  - Added **`distance_6`** section explaining precise sorting.
  - Added **Installation** split into user (PyPI) and developer (source)
    paths.
  - Added **Optional: POS statistics** section.
  - Added **`language_type`** note: `L` follows ISO 639-3, but some
    languages classified as `L` may have no native speakers (e.g. Yokuts).
  - Updated **Key changes** table with rows 11–14.
- **`config.toml`** — all comments translated to English; new sections
  `[nearest]` and `[sources.wiktextract]`; `config_version = 2`.
- **`config.py`** — all comments and docstrings translated to English;
  `CONFIG_VERSION = 2`; `_check_config_version()`.

### Internal

- **`_DISTANCE_BASES_MAP`** and **`_DEFAULT_DISTANCE_BASES`** moved to
  module level in `compute_nearest_languages.py` (were inline).
- **`GLFM_VERSION` fallback** updated from `1.0.5` to `1.0.7`.
- **`CheckpointManager`** now stores `distance_type` and `glfm_version`,
  so checkpoints are invalidated when either changes.

### Known issues

- **`glfm.download` may return 404** in the PyPI version (v1.0.7) because
  the bundled `config.toml` uses `v1.0.7` (no dot) while the release tag
  is `v.1.0.7` (with dot). Workaround: create `~/.config/glfm/config.toml`
  with the correct URLs (see README).

---

## [1.0.6] — (unreleased)

Intermediate version. Superseded by 1.0.7.

---

## [1.0.5] — (previous release)

Initial public release with `fam`-based nearest languages, top-20 consumer
dataset, and validation pipeline.
