# Instructions for coding agents

## Git

- `lang2vec`, and everything that needs it, is only in the project
  [GLFM-lang2vec](https://codeberg.org/lahtis/GLFM-lang2vec). That is the compute
  step, the nearest languages, their settings, tests and documentation. GLFM must
  not have any of it.
- Never merge or copy commits from GLFM-lang2vec to GLFM, and do not change the
  files of GLFM-lang2vec from here.
- The branch `glfm-lang2vec` is the old place of that project. Do not change it or
  merge it.
- Do not create branches. Work directly on `main`, and stay there.
- Always commit finished work without asking first. Commit only the files
  that belong to the change, and make one commit for each change.
- Never push. The user pushes, tags and publishes the releases.

## Tests

- Run `python3 -m pytest` before every commit. Do not run or write tests when
  the commit updates the roadmap and does not change any code.
- Add a test for every bug that you fix and every feature that you add.
- Tests must not use the network or the cache of the user.

## Changelog

- Update `CHANGELOG.md` with every change, in the same commit.
- Add entries under `## [Unreleased]`, which is always the topmost section.
  Put the newest entry first.
- Follow [Semantic Versioning](https://semver.org/). On release, rename
  `[Unreleased]` to the new version with its date and add a new, empty
  `[Unreleased]` section above it.

## Documentation

- The documentation is in `docs/en/`. Update it in the same commit as the
  change that it describes.
- `docs/fi/` has the same pages in Finnish. Translate the change there in the same
  commit. The examples of code are the same in both, except for their comments.
- `README.md` has a table of contents that links to the files in `docs/en/`.
  Add every new file to the table. Do not shorten the README or move its
  contents elsewhere, unless the user asks for it.
- Plans and known bugs are in `docs/en/roadmap.md`. Remove an item when it is done,
  because the changelog tells what was done.
- Do not write a number that the program can count, unless you have counted
  it from the data. Tell the version of the data with it.

## Settings

- Do not hard-code addresses, versions, file names, limits or other values that
  someone may want to change. Put them in `config.toml` and in `DEFAULT_CONFIG`
  in `src/glfm/config.py`, and read them from there.
- The addresses, sums and sizes of the published datasets are only in
  `src/glfm/download.conf`.

## Data

- Do not correct the language data by hand, in the produced files or in
  `src/glfm/data/`. The data comes from the pipeline, and it is as the user wants
  it. Do not change the code of the pipeline to give other values for a
  language, and do not write gaps in the data down as bugs.
- Do not hard-code facts about languages in the code. Take them from ISO 639,
  CLDR, Glottolog and the other sources in `config.toml`.
- Leave a missing fact empty. Never guess it.
- Do not add exceptions or lists for single languages.
- The fields of `unified_languages.json` keep their names and meanings, because
  other programs, such as
  [SHL](https://codeberg.org/lahtis/Self_Healing_Localization), read them.
  The steps of the pipeline write new kinds of data to files of their own, and the
  merge step adds them to the datasets as new fields, so that all data is in one file.
  Tell about every change of a
  meaning in the changelog, marked as breaking.
- Every key of `unified_languages.json` is a language.

## Code

- The core uses only the standard library. Import the packages of the `data`
  extra only in the functions that need them.
- Never run the data pipeline or its steps, not even in a temporary folder. The
  user runs it locally. Test the code with made-up data.
- Never send queries to Wikidata: too many queries get the user banned.
- All downloads go through `glfm.utils.safe_http`. Read
  [VENDORED.md](VENDORED.md) before you change `src/glfm/utils/`.
- Write files atomically: first to a temporary file, and then replace.
- Increase `CONFIG_VERSION` when the structure of the settings changes, and
  keep `config.toml` and `DEFAULT_CONFIG` the same.

## Language

- Write everything in English: names, comments, docstrings, log and error
  messages, tests, commit messages and documentation.
  The only exception is the translation in `docs/fi/`.
