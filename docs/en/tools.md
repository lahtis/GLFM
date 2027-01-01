# Tools

These programs are not steps of the [pipeline](pipeline.md). Each of them shows its
options with `--help`.

## Query a language

Use [`glfm show`](cli.md#show-a-language) or
[`glfm --research`](cli.md#show-all-data-of-a-language-in-the-research-dataset).
The older `glfm.tools.research` prints the data of one language from a downloaded
or built dataset. The language is given as an ISO 639-3 code.
```bash
python3 -m glfm.tools.research fin                      # research dataset
python3 -m glfm.tools.research fin --tier consumer
python3 -m glfm.tools.research fin --json               # on one line
```

## Helper programs

| Module | Description |
| :---- | :---- |
| `glfm.tools.all_language_tests` | Check that the scripts, regions and tags agree, and write a compact list of the languages |
| `glfm.tools.run_full_pipeline_test` | Run the build step and some of the validators as a quick test |
| `glfm.tools.convert_to_msgpack` | Convert a dataset to MessagePack (requires the `data` extra) |
| `glfm.tools.compress_stdlib` | Compare the sizes of gzipped JSON and gzipped Pickle |
| `glfm.tools.build_iso_data` | Write the ISO 639-1, 639-2 and 639-3 codes to `iso_639_1_downloaded.json`, `iso_639_2_downloaded.json` and `iso_639_3_downloaded.json`, which the pipeline does not use |
| `glfm.models.iso_639_3` | Write the codes of `iso_639_3.tab` to `iso_639_1_from_sil.json`, `iso_639_2_from_sil.json` and `iso_639_3_from_sil.json`, which the pipeline does not use |
| `glfm.models.iso_639_2` | Write the codes of `iso-639-2.txt`, which `build_iso_data` downloads, to `iso_639_2_from_loc.json`, which the pipeline does not use |
| `glfm.logic.build_extinct_json` | Write a list of extinct, ancient and historical languages |
| `glfm.loaders.load_cldr_likely_subtags` | Download the CLDR data; `--force` replaces the old file |

The query tool reads the finished datasets, as `glfm show` does. The helper programs read the
datasets of the pipeline from the [data directory](configuration.md#directories) and
write there too: `all_language_tests` to `validation/`, `compress_stdlib` to
`compression/` and `convert_to_msgpack` next to the dataset. Other files can be
given as options:
```bash
python3 -m glfm.tools.convert_to_msgpack \
  --input ~/.cache/glfm/data/languages_top20.json \
  --output languages_top20.msgpack
```

---

[Back to the table of contents](README.md)
