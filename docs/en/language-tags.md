# Language tags, scripts and fallbacks

The build step chooses the script, region, BCP-47 tag and fallback of each
language. The first source that gives a value is used.

## Default script

1. `src/glfm/data/override_scripts.json`
2. `written_languages.json`
3. CLDR likely subtags
4. `wiktionary_languages.json`
5. `main_script` of [`writing_status.json`](#written-and-unwritten-languages), if the status is `written`
6. CLDR likely subtags of the [macrolanguage](#languages-that-cldr-has-as-a-macrolanguage)

The last two sources only fill in scripts that the others do not have. CLDR often knows only a
macrolanguage, such as Albanian (`sqi`), and not its languages, such as Tosk Albanian (`als`).
If `writing_status.json` is missing, a warning tells that the scripts are not filled in.

A script is an ISO 15924 code, such as `Latn`. Special codes, such as `Zxxx`, are
not used. If no source gives a script, `default_script` is empty and `written` is
false.

## All scripts

`written_scripts` has the default script first, and then the scripts of
`written_languages.json` and CLDR language data. The secondary scripts of CLDR come
last. They are less common, historical or used only for a special purpose: Chinese, for
example, has `Latn` and `Bopo`, which show the pronunciation. If the default script was
filled in from `writing_status.json`, the other `scripts_in_use` are here too. A language
without a default script has no scripts here either.

## Default region

1. CLDR likely subtags
2. `wiktionary_languages.json`
3. `001`, which means the whole world

## BCP-47 tag

The tag is `lang[-Script][-Region]`, for example `fi-Latn-FI`. The language is the
ISO 639-1 code, or the ISO 639-3 code if there is no shorter one. The region `001`
is left out of the tag.

## Fallback

The fallback chain of a language is in
the datasets, in the fields of the [related languages](nearest-languages.md#related-languages).
It has these parts:

1. The nearest relatives, in `related_languages`.
2. At the end of the same list, some relatives that have a code of two letters, if the
   nearest ones have too few of them. Programs support these languages more often.
3. The main language of the region, in `region_language`. It is usually not a relative, but
   a language that the readers are likely to know.

Go through the chain from the beginning, and use the first language that your program has.
For Karelian, it begins with Ludian, Livvi, Veps, Ingrian and Finnish (Glottolog 5.4), and
ends with Russian (CLDR 48). If the program has none of them, use its default language.

The field `fallback` of the datasets is older and has only one language. It is the
`parent` of the language in `wiktionary_languages.json`. No step makes that file, and
without it the fallback is the language itself.

## Uralic languages

`uralicNLP` is true for the languages in `src/glfm/data/uralic_languages.json`.

## Text direction and date formats

The formats step writes them to `language_formats.json` in the data directory. The merge step
adds the data of this file, and of the other files on this page, to the
[datasets](data-structure.md#merged-fields) as fields of each language. Each key is an
ISO 639-3 code:
```json
{
  "fin": {
    "text_direction": "ltr",
    "date_locale": "fi",
    "date_formats": {
      "full": "cccc d. MMMM y",
      "long": "d. MMMM y",
      "medium": "d.M.y",
      "short": "d.M.y"
    },
    "date_numbers": {}
  }
}
```

- `text_direction` is `ltr` (left to right) or `rtl` (right to left). It is the
  direction of `default_script` in CLDR.
- `date_formats` has the date patterns of CLDR for the Gregorian calendar. The letters
  are explained in
  [Unicode date format patterns](https://unicode.org/reports/tr35/tr35-dates.html#Date_Format_Patterns).
- `date_locale` is the CLDR locale that the patterns are from. The locale of the default
  script and region is used if CLDR has it, and otherwise a more general one. A locale
  in another script is not used.
- `date_numbers` has the number system of a pattern if it is not the usual one, for
  example `{"short": "M=romanlow"}` for months in Roman numerals.
- An unknown fact is empty. A language has no date formats if CLDR gives it only the
  formats that all languages inherit.

## Languages that CLDR has as a macrolanguage

CLDR has the data of some languages with the code of their macrolanguage: the data of Standard
Estonian (`ekk`) is under `et`, which is Estonian (`est`). The list of these languages is in
the aliases of CLDR, and the formats step uses it for the date and time formats, plural rules,
marks and alphabets.

- The locale fields, such as `date_locale`, tell where the data is from: it is `et` for `ekk`.
- The data is used only if CLDR has it in the `default_script` of the language. Northern Uzbek
  (`uzn`), for example, has the data of `uz-Cyrl`, although `uz` is in the Latin script.
- `native_name`, `default_region` and `pos_stats` are not taken from the macrolanguage, because
  they can be wrong for a single language. The name can be that of a group of languages.

## Formats of the regions

The same language can have different formats in different regions. The formats step
writes the date and time formats of every CLDR locale of a language to
`region_formats.json`:
```json
{
  "eng": {
    "en-GB": {
      "date_formats": {
        "short": "dd/MM/y"
      },
      "date_numbers": {},
      "time_formats": {
        "short": "HH:mm"
      },
      "time_numbers": {}
    }
  }
}
```
The example is abbreviated: the formats have the lengths `full`, `long`, `medium` and
`short`.

- To find the formats, look for the language with its script and region (`zh-Hant-HK`),
  then with the region (`en-GB`), then with the script (`zh-Hant`), and then alone (`en`).
  CLDR has no locale of its own for the most likely region: the formats of the United
  States are in `en`.
- A locale can be in another script than `default_script`.
- `date_formats` and `date_numbers` are as in `language_formats.json`, and `time_formats`
  and `time_numbers` have the same form.
- The time formats may have special spaces, such as the narrow no-break space in the
  English `h:mm a`.
- `time_formats` is empty if CLDR has only the formats that all languages inherit, and
  does not list the locale or its parents in its coverage levels. The inherited formats
  are then not known to be right.
- A language that CLDR has no formats for has an empty object.

## Own names of the languages

The formats step also writes `language_names.json`, which has the name of each language
in the language itself. The names in the datasets are in English.
```json
{
  "fin": {
    "native_name": "suomi",
    "name_locale": "fi"
  }
}
```

- `native_name` is written as in the middle of a sentence. Many languages do not use a
  capital letter there, so a list or a menu may need one.
- The name is in the default script of the language. `name_locale` is the CLDR locale
  that it is from, and it is chosen in the same way as `date_locale`.
- Both are empty if CLDR does not have the name.

`glfm show` shows the direction, the date and time formats, the own name, the quotation
marks and the plural forms. They come from the dataset, or from these files if the dataset does
not have them. The times are of the locale in `date_locale`. With `--json`, `format_locales`
lists the locales in `region_formats`. To make the files without the rest of the pipeline, for
example for a downloaded dataset:
```bash
python3 -m glfm.tools.build_language_formats
```

## Plural rules

The formats step also writes `plural_rules.json`, which tells which form of a word goes
with a number:
```json
{
  "pol": {
    "plural_locale": "pl",
    "plural_rules": {
      "pl": {
        "cardinal": {
          "one": "i = 1 and v = 0",
          "few": "v = 0 and i % 10 = 2..4 and i % 100 != 12..14",
          "many": "...",
          "other": ""
        },
        "ordinal": {
          "other": ""
        }
      }
    }
  }
}
```
The example is abbreviated.

- `cardinal` is for amounts (1 day, 2 days) and `ordinal` for the order (1st day, 2nd
  day). The rules are in the
  [syntax of CLDR](https://unicode.org/reports/tr35/tr35-numbers.html#Language_Plural_Rules),
  without its examples. `other` has no rule: it is used when no other form fits.
- `plural_rules` has every CLDR locale of the language, such as `pt` and `pt-PT`.
  `plural_locale` is the one for the default script and region.
- If CLDR has no rules, `plural_locale` is empty and `plural_rules` is an empty object.
  `ordinal` can be empty even if `cardinal` is not.

`glfm.plurals` chooses the form:
```python
import gzip
import json

from glfm.plurals import choose_form
from glfm.show import find_dataset

with gzip.open(find_dataset(), "rt", encoding="utf-8") as f:
    polish = json.load(f)["pol"]
rules = polish["plural_rules"][polish["plural_locale"]]
choose_form(rules["cardinal"], 3)       # "few"
choose_form(rules["cardinal"], "1.5")   # "other"
```
Give a number with decimals as text, because `1` and `1.0` can have different forms.

## Quotation and punctuation marks

The formats step also writes `punctuation.json`:
```json
{
  "fin": {
    "punctuation_locale": "fi",
    "punctuation": {
      "fi": {
        "quotation_marks": {
          "start": "”",
          "end": "”",
          "inner_start": "’",
          "inner_end": "’"
        },
        "punctuation_marks": "- ‐ ‑ – , ; : ! ? . … ’ ” » ( ) [ ] § @ * / \\ & #"
      }
    }
  }
}
```

- `inner_start` and `inner_end` are for a quotation inside another one.
- `punctuation_marks` has the marks that are usual in the language, separated by spaces.
  They are not in the order of use, and the text does not tell how to use them.
- `punctuation` has the CLDR locales of the language, and `punctuation_locale` is the one
  for the default script and region. A locale that has the same marks as a more general
  one is left out: if there is no `fr-BE`, use `fr`.
- CLDR gives general marks to the languages that have none of their own. They are used
  only if CLDR lists the locale or its parents in its coverage levels. Otherwise
  `quotation_marks` or `punctuation_marks` is empty, because the marks are not known.

With `--json`, `glfm show` has only the marks of `punctuation_locale`.

## Alphabets

The formats step also writes `alphabets.json`:
```json
{
  "fin": {
    "alphabet_locale": "fi",
    "alphabets": {
      "fi": {
        "letters": "a b c d e f g h i j k l m n o p q r s š t u v w x y z ž å ä ö",
        "other_letters": "á à ă â ...",
        "index_letters": "A B C D E F G H I J K L M N O P Q R S T U V W X Y Z Å Ä Ö"
      }
    }
  }
}
```
The example is abbreviated.

- `letters` are needed to write the language, and `other_letters` are in foreign words
  and names. They are lower case letters if the script has two cases. Chinese, Japanese and
  Korean have thousands of characters.
- `index_letters` are the headings of an alphabetical list, such as an address book.
- The items are separated by spaces. An item can have several characters, such as the
  Hungarian `dzs`. Split the text at the space (`split(" ")`).
- `alphabets` and `alphabet_locale` work like `punctuation` and `punctuation_locale`
  [above](#quotation-and-punctuation-marks).
- A text is empty if CLDR does not have the letters.

`glfm show` has the letters only with `--json`, and only those of `alphabet_locale`.

## Table of scripts

The direction of a text depends on its script and not on its language: Azerbaijani is
written from left to right in Latin and from right to left in Arabic. The formats step
therefore also writes `scripts.json`, whose keys are ISO 15924 codes. Use it with
`default_script` and the other items of `written_scripts`:
```json
{
  "Arab": {
    "direction": "rtl",
    "has_case": false,
    "needs_ime": false,
    "breaks_between_letters": false
  }
}
```

| Field | Contents |
| :---- | :---- |
| `direction` | `ltr` or `rtl`, or empty if CLDR does not know it |
| `has_case` | Whether the script has capital and small letters |
| `needs_ime` | Whether writing needs an input method, as in Chinese and Japanese |
| `breaks_between_letters` | Whether a line can break between any letters, as in Thai. If it is false, the words may still have no spaces between them, as in Tibetan |

The last three are `null` if CLDR does not know the answer. A script that is not in CLDR
is not in the file.

## Written and unwritten languages

The field `written` of `unified_languages.json` tells that the script of the language is
known. Most of the scripts come from CLDR, which also has the likely script of languages
that are not written. `writing_status.json` tells whether the language really is written:
```bash
python3 -m glfm.tools.build_writing_status
```
The pipeline does this in the writing step.
```json
{
  "cic": {
    "writing_status": "",
    "sil_unwritten": true,
    "scripts_in_use": ["Latn"],
    "main_script": "Latn"
  }
}
```

- `sil_unwritten` is `true` if [langtags](https://github.com/silnrsi/langtags) of SIL marks
  all tags of the language as not written, or gives them the script code `Zxxx`. `false`
  means only that there is no mark, and `null` that SIL does not have the language.
- `scripts_in_use` has the scripts of
  [LinguaMeta](https://github.com/google-research/url-nlp/tree/main/linguameta) of Google.
  Scripts that Google has only assumed from the country are left out, and so are those
  that are only historical or for transliteration. Many scripts come from Wiktionary.
  The list is empty if Google does not know the script.
- `main_script` is the script that Google marks as the main one, or the only script. If many
  scripts have the mark, it is the first of them. It is empty if there is no mark.

| `writing_status` | When |
| :---- | :---- |
| `written` | Google has a script, and SIL does not mark the language as not written |
| `unwritten` | SIL marks the language as not written, and Google has no script |
| empty | The sources disagree, as in the example, or neither of them knows |

Languages with the status `unwritten` are left out of the
[consumer dataset](datasets.md#consumer-dataset). The research dataset has
them too. The build step takes the missing scripts of the languages with the status `written`
from this file.

## Optional source files

`written_languages.json` and `wiktionary_languages.json` are read from the data
directory if they exist. The pipeline does not produce them.

---

[Back to the table of contents](README.md)
