# Use with AI assistants

An AI assistant that can run commands can look up language data with `glfm`, instead
of answering from memory. The lookup reads the downloaded dataset and does not use
the network.

## Set it up

1. Install `glfm` so that the assistant finds it. In a clone of the repository,
   [pipx](https://pipx.pypa.io/) makes the command available in every project:
   ```bash
   pipx install --editable .
   ```
   If you install it in a virtual environment, start the assistant in the same
   environment. If `glfm show` is an unknown command, the installed version is too
   old.
2. Download the data once. The consumer dataset is enough for most uses:
   ```bash
   glfm download --install
   ```
3. Check that it works in the folder of another project:
   ```bash
   glfm show fi --json --neighbors 5
   ```
4. Copy the instructions below to the other project.

## Instructions to copy

Add this to the file that the assistant reads in the project, such as `AGENTS.md` or
`CLAUDE.md`:

```markdown
## Language data

Use the `glfm` command for facts about languages: ISO 639 codes, BCP 47 tags,
default scripts and regions, language families, related languages, plural rules and
alphabets. Do not answer them from memory.

- Look up one language: `glfm show "LANGUAGE" --json --neighbors 5`
- LANGUAGE is an ISO 639 code (`fi`, `fin`), a tag (`fi-Latn-FI`), a Glottocode
  (`finn1318`) or an English name (`Finnish`). Always put it in quotes.
- The answer is one JSON object. If it has no `error` field, it is the data of the
  language.
- `"error": "not_found"` or `"ambiguous"`: choose the right language from `matches`
  and look it up again by its `code`. If none of them is clearly right, ask the user.
- `"error": "dataset"`, or the command is missing: tell the user. Do not download or
  install anything without asking.
- An empty value means that the fact is unknown. Say so, and do not guess it.
- `related_languages` has the nearest relatives. Use them, and then `region_language`, when
  you need a fallback language. Each relative has `lang` (ISO 639-3) and `iso639_1`, which is
  empty if the language has no code of two letters.
- `default_script` and `default_region` are the most likely ones, not the only ones.

### Translating a language that you do not know well

1. Look it up without `--neighbors`, because a relative that you know can be far down the
   list: `glfm show "LANGUAGE" --json`
2. To understand the text, go through `related_languages` from the beginning and choose the
   first one that you know well. Those with `iso639_1` are the most likely ones. Use its
   words and grammar as help, but do not take the text to be in that language.
3. A small `shared_groups`, compared with the first ones of the list, means a distant
   relative, which may not help.
4. If you need a language between the two, use the relative that you chose or
   `region_language`, which often has more dictionaries and translations. It is usually not
   a relative, so it does not help to understand the words.
5. Tell the user which language you used as help, and that the translation is uncertain.
   Mark the words that you did not understand, and do not guess them. If neither field
   has a language that you know, say that you cannot translate the text.
```

## Fields that are often needed

| Field | Contents |
| :---- | :---- |
| `iso639_1`, `iso639_2B`, `iso639_2T`, `iso639_3` | ISO 639 codes |
| `bcp47` | Language tag with the default script and region |
| `name` | English name |
| `default_script`, `default_region` | ISO 15924 script and the region |
| `written_scripts` | All scripts of the language, the default first |
| `plural_locale`, `plural_rules` | Plural rules of CLDR. Only if the dataset has it or `plural_rules.json` exists |
| `punctuation_locale`, `quotation_marks`, `punctuation_marks` | Marks of CLDR. Only if the dataset has it or `punctuation.json` exists |
| `writing_status`, `sil_unwritten`, `scripts_in_use`, `main_script` | Whether the language is [written](language-tags.md#written-and-unwritten-languages), and its scripts. An empty status is not known. Only if the dataset has it or `writing_status.json` exists |
| `alphabet_locale`, `letters`, `other_letters`, `index_letters` | Letters of CLDR, separated by spaces. Only if the dataset has it or `alphabets.json` exists |
| `native_name` | Name in the language itself. Only if the dataset has it or `language_names.json` exists |
| `text_direction` | `ltr` or `rtl`. Only if the dataset has it or `language_formats.json` exists |
| `date_formats` | Date patterns of CLDR. Only if the dataset has it or `language_formats.json` exists |
| `time_formats` | Time patterns of CLDR. Only if the dataset has it or `region_formats.json` exists |
| `format_locales` | The locales of the language in `region_formats.json` |
| `family`, `glottocode` | Glottolog family and code |
| `language_type` | `L` living, `E` extinct, `H` historical, `A` ancient, `C` constructed, `S` special |
| `lineage_of`, `related_languages` | [Nearest relatives](related-languages.md), the nearest first. Only if the dataset has it or `related_languages.json` exists |
| `region_language` | Main language of the region, which is usually not a relative. Only if the dataset has it or `related_languages.json` exists |

All fields are in [Data structure](data-structure.md), and the errors and exit codes in
[Output for programs and AI](cli.md#output-for-programs-and-ai).

## Good to know

- The part about translating is for languages that the assistant does not know well. For example,
  German is among the relatives of Swiss German (`gsw`), but not among the first five.
- Use `--neighbors` to keep the answer short. Without it, `--json` gives all
  related languages of the dataset.
- `glfm show` uses the research dataset if it exists, and otherwise the consumer
  dataset. `glfm --research` uses only the research dataset.
- An assistant that cannot run commands cannot use `glfm`.

---

[Back to the table of contents](README.md)
