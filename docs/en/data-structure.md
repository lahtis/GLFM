# Data Structure (`unified_languages.json`)

Each language is represented as a JSON object keyed by its ISO 639-3 code:
```json
"fin": {
  "bcp47": "fi-Latn-FI",
  "default_region": "FI",
  "default_script": "Latn",
  "distance_bases": ["WALS", "SSWL", "Ethnologue"],
  "distance_decimals": [4, 6],
  "distance_source": "lang2vec / URIEL",
  "distance_type": "syntax_knn",
  "fallback": "fin",
  "family": "Uralic",
  "glottocode": "finn1318",
  "glottolog": {  },
  "id": "fin",
  "iso639_1": "fi",
  "iso639_2B": "fin",
  "iso639_2T": "fin",
  "iso639_3": "fin",
  "iso639_5": "urj",
  "language_type": "L",
  "name": "Finnish",
  "nearest_languages": [
    {"lang": "izh", "distance": 0.0097, "distance_6": 0.009709},
    {"lang": "vep", "distance": 0.0097, "distance_6": 0.009709},
    ...
  ],
  "official_name": "Finnish",
  "pos_stats": {},
  "uralicNLP": true,
  "written": true,
  "written_scripts": ["Latn"]
}
```
> The example above is abbreviated for readability, and it is from the research dataset. The
> full JSON contains up to 100 neighbors per language. The consumer dataset has no
> `nearest_languages` and no fields that begin with `distance_`.
> See `languages_top20.json.gz` and `unified_languages.json.gz` for the complete data.


- `bcp47` is automatically generated: `lang[-Script][-Region]`.
- `fallback` is the default fallback language. It is the language itself when
  the sources give no parent language.
- `uralicNLP` is true if the language belongs to the Uralic/Finno-Ugric family.
- `written` is true if the sources give the language a script.
- `written_scripts` contains all scripts of the language that the sources give. The
  default script is the first, and the less common and historical ones are the last.
  It is empty if the language has no default script.
- `language_type` is SIL Language Type (L = Living, E = Extinct, H = Historical, A = Ancient, C = Constructed, S = Special).
  Note: `L` follows ISO 639-3 classification; some languages classified as `L` may have no native speakers (e.g. Yokuts).
- `family` is the Glottolog top-level family name (e.g. "Uralic"), not an ISO 639-5 code.
- `glottocode` is Glottolog language code (e.g. "finn1318").
- `iso639_5` is an ISO 639-5 family/group code when the Glottolog lineage
  maps to one (e.g. `urj` for Uralic); it is empty when the data has no
  unambiguous match.

- `official_name` is the name in `wiktionary_languages.json`, or else `name`.
- `glottolog` contains the Glottolog metadata: `glottocode`, `iso639_3`,
  `family`, `macroarea`, `latitude`, `longitude`, `lineage`, `lineage_names`
  and `status`. `lineage` goes from the nearest group up to the family.
- `pos_stats` contains the number of Wiktionary entries for each part of speech.
  See [POS statistics](pos-statistics.md).

Text directions, date and time formats and the names of the languages in the languages themselves
are in files of their own. See
[Text direction and date formats](language-tags.md#text-direction-and-date-formats),
[Formats of the regions](language-tags.md#formats-of-the-regions) and
[Own names of the languages](language-tags.md#own-names-of-the-languages).

An unknown fact is an empty string, an empty list, an empty object or `null`.

See also [Language tags, scripts and fallbacks](language-tags.md), [ISO 639-5 family and group assignment](iso-639-5.md) and the
[distance fields](nearest-languages.md#distance-fields).

## Merged fields

The `merge` step of the pipeline adds these fields to every language. A field is missing if
the step that makes its file has not been run.

| Fields | File of the pipeline |
| :---- | :---- |
| `writing_status`, `sil_unwritten`, `scripts_in_use`, `main_script` | [`writing_status.json`](language-tags.md#written-and-unwritten-languages) |
| `text_direction`, `date_locale`, `date_formats`, `date_numbers` | [`language_formats.json`](language-tags.md#text-direction-and-date-formats) |
| `native_name`, `name_locale` | [`language_names.json`](language-tags.md#own-names-of-the-languages) |
| `plural_locale`, `plural_rules` | [`plural_rules.json`](language-tags.md#plural-rules) |
| `punctuation_locale`, `punctuation` | [`punctuation.json`](language-tags.md#quotation-and-punctuation-marks) |
| `alphabet_locale`, `alphabets` | [`alphabets.json`](language-tags.md#alphabets) |
| `lineage_of`, `related_languages`, `region_language` | [`related_languages.json`](nearest-languages.md#related-languages) |
| `region_formats` | [`region_formats.json`](language-tags.md#formats-of-the-regions). The keys are locales |
| `script_properties` | `scripts.json`. The keys are the scripts in `written_scripts` |

The fields have the same contents as the files. `glfm show --json` shows `punctuation`,
`alphabets` and `region_formats` only for the default locale.

---

[Back to the table of contents](README.md)
