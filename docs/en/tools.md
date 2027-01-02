# Tools

All programs are run with the `glfm` command.

## Run one program

`glfm tool` runs one step of the pipeline or a helper program. `glfm tool` alone lists them, and
`glfm tool NAME --help` shows the options of one:
```bash
glfm tool
glfm tool bcp47 --help
glfm tool bcp47
```
The names of the steps are in the [pipeline overview](pipeline.md). `glfm pipeline --only` also
runs single steps, but without their own options.

## Query a language

Use [`glfm show`](cli.md#show-a-language) or
[`glfm --research`](cli.md#show-all-data-of-a-language-in-the-research-dataset).
The older `glfm tool research` prints the data of one language from a downloaded
or built dataset. The language is given as an ISO 639-3 code.
```bash
glfm tool research fin                      # research dataset
glfm tool research fin --tier consumer
glfm tool research fin --json               # on one line
```

## Helper programs

| Command | Description |
| :---- | :---- |
| `glfm tool languages` | Check that the scripts, regions and tags agree, and write a compact list of the languages |
| `glfm tool quick-test` | Run the build step and some of the validators as a quick test |
| `glfm tool msgpack` | Convert a dataset to MessagePack (requires the `data` extra) |
| `glfm tool compress` | Compare the sizes of gzipped JSON and gzipped Pickle |
| `glfm tool iso-data` | Write the ISO 639-1, 639-2 and 639-3 codes to `iso_639_1_downloaded.json`, `iso_639_2_downloaded.json` and `iso_639_3_downloaded.json`, which the pipeline does not use |
| `glfm tool iso-sil` | Write the codes of `iso_639_3.tab` to `iso_639_1_from_sil.json`, `iso_639_2_from_sil.json` and `iso_639_3_from_sil.json`, which the pipeline does not use |
| `glfm tool iso-loc` | Write the codes of `iso-639-2.txt`, which `glfm tool iso-data` downloads, to `iso_639_2_from_loc.json`, which the pipeline does not use |
| `glfm tool extinct` | Write a list of extinct, ancient and historical languages |
| `glfm tool cldr` | Download the CLDR data; `--force` replaces the old file |
| `glfm tool wiktextract` | Download the dump for the [POS statistics](pos-statistics.md); `--force` replaces the old file |
| `glfm tool iso-parse` | Read the files of ISO 639 that are given, and write their codes to JSON |

The query tool reads the finished datasets, as `glfm show` does. The helper programs read the
datasets of the pipeline from the [data directory](configuration.md#directories) and
write there too: `languages` to `validation/`, `compress` to
`compression/` and `msgpack` next to the dataset. Other files can be
given as options:
```bash
glfm tool msgpack \
  --input ~/.cache/glfm/data/languages_top20.json \
  --output languages_top20.msgpack
```

---

[Back to the table of contents](README.md)
