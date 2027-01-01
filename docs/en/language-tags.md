# Language tags, scripts and fallbacks

The build step chooses the script, region, BCP-47 tag and fallback of each
language. The first source that gives a value is used.

## Default script

1. `src/glfm/data/override_scripts.json`
2. `written_languages.json`
3. CLDR likely subtags
4. `wiktionary_languages.json`

A script is an ISO 15924 code, such as `Latn`. Special codes, such as `Zxxx`, are
not used. If no source gives a script, `default_script` is empty and `written` is
false.

## Default region

1. CLDR likely subtags
2. `wiktionary_languages.json`
3. `001`, which means the whole world

## BCP-47 tag

The tag is `lang[-Script][-Region]`, for example `fi-Latn-FI`. The language is the
ISO 639-1 code, or the ISO 639-3 code if there is no shorter one. The region `001`
is left out of the tag.

## Fallback

The fallback is the `parent` of the language in `wiktionary_languages.json`. If
there is none, the fallback is the language itself.

## Uralic languages

`uralicNLP` is true for the languages in `src/glfm/data/uralic_languages.json`.

## Optional source files

`written_languages.json` and `wiktionary_languages.json` are read from the data
directory if they exist. The pipeline does not produce them.

---

[Back to the table of contents](README.md)
