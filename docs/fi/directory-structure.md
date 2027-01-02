# Kansiorakenne
```text
GLFM/
├── pyproject.toml
├── setup.cfg                      # Lisenssi setuptoolsin vanhoja versioita varten
├── debian/                        # Debian-paketti
├── scripts/                       # Debian- ja PPA-pakettien rakentaminen
├── config.toml                    # Oletusasetukset
├── README.md
├── LICENSE
├── CHANGELOG.md                   # Versiohistoria
├── VENDORED.md 
├── docs/
│   ├── en/                        # Dokumentaatio ja manuaalisivu glfm.1 englanniksi
│   └── fi/                        # Samat suomeksi
├── tests/
├── src/
│   └── glfm/
│       ├── __init__.py
│       ├── _version.py
│       ├── cli.py                 # Komento glfm
│       ├── tool.py                # Komento glfm tool
│       ├── show.py                # glfm show
│       ├── paths.py               # Välimuistin ja datan polut
│       ├── config.py              # Asetukset
│       ├── errors.py              # Virheluokat
│       ├── logs.py                # Ohjelmien lokit
│       ├── backups.py             # Vanhan tietokannan kopiot
│       ├── iso_files.py           # Putken ISO 639 -tiedostot
│       ├── plurals.py             # Luvun monikkomuoto
│       ├── download_records.py    # Mistä tiedostot on ladattu
│       ├── error_lists.py         # Tarkistusten kirjoittamat virheluettelot ja JSONin luku
│       ├── packages.py            # Tarkistusraportit pakattujen aineistojen sisällä
│       ├── responses.py           # Ladattujen tiedostojen tarkistukset
│       ├── download.py            # Datan lataaminen
│       ├── download.conf          # Julkaistujen aineistojen osoitteet ja summat
│       ├── build_unified.py       # Yhtenäisen tietokannan rakentaminen
│       ├── run_full_pipeline.py   # Koko putki
│       ├── data/                  # Ohjelman oma data (paketissa)
│       │   ├── iso639_5_glottolog_map.json
│       │   ├── override_scripts.json
│       │   └── uralic_languages.json
│       ├── utils/                 # Turvalliset HTTP-haut (kopioitu toisesta projektista)
│       ├── loaders/               # Tietolähteiden lukeminen
│       ├── logic/                 # Päättely (kirjaimisto, alue, varakieli, BCP-47)
│       ├── models/                # Tietomallit (Language)
│       └── tools/                 # Tarkistukset, raportit, apuohjelmat
│           ├── build_language_formats.py # Muotoilut, nimet, monikot, merkit, kirjaimet ja kirjaimistot
│           ├── build_writing_status.py # Kirjoitetut ja kirjoittamattomat kielet
│           ├── build_related_languages.py # Lähimmät sukulaiset
│           ├── merge_language_data.py # Liittää kielten tiedostot aineistoon
│           ├── build_consumer_dataset.py # Kuluttaja-aineisto
│           ├── generate_report.py # Kummankin aineiston tarkistusraportti
│           ├── copy_datasets.py   # Kopioi tarkistetut aineistot kansioon ~/.local/share/glfm/
│           ├── build_pos_stats.py        # Sanaluokkatilastot (valinnainen)
│           ├── download_wiktextract.py   # Wiktextractin lataus (noin 3 Gt)
│           └── research.py               # Aineistojen hakutyökalu
```

Ladattu data ja kaikki putken tuottama ovat datakansiossa eivätkä koodivarastossa:
```text
~/.cache/glfm/data/
├── unified_languages.json(.gz)    # Tutkimusaineisto
├── languages_top20.json(.gz)      # Kuluttaja-aineisto
├── iso_639_*.tab, .tsv            # ISO 639:n lähteet
├── iso_639_*_generated.json       # ISO 639 -koodit, jotka rakennusvaihe lukee
├── glottolog.json                 # Glottologin metatiedot
├── glottolog_source.json          # Mistä Glottologin metatiedot tulivat
├── language_formats.json          # Tekstin suunnat ja päivämäärämuodot
├── region_formats.json            # Alueiden päivämäärä- ja kellonaikamuodot
├── language_names.json             # Kielten omakieliset nimet
├── plural_rules.json              # Kielten monikkosäännöt
├── punctuation.json               # Lainaus- ja välimerkit
├── alphabets.json                 # Kielten kirjaimet
├── writing_status.json            # Kirjoitetut ja kirjoittamattomat kielet
├── related_languages.json         # Kielten lähimmät sukulaiset
├── scripts.json                   # Kirjaimistojen ominaisuudet
├── cldr/likelySubtags.json.gz     # CLDR: oletuskirjaimistot ja oletusalueet
├── cldr/languageData.json.gz      # CLDR: kielten kaikki kirjaimistot
├── cldr/aliases.json.gz           # CLDR: makrokielten koodit
├── cldr/*.source.json             # CLDR-tiedostojen versiot ja osoitteet
├── cldr/package_parts.*           # CLDR-paketin tarvittavat osat ja paketin osoite
├── raw-wiktextract-data.jsonl.gz  # Wiktextractin tiedosto (valinnainen)
├── pos_stats.json                 # Sanaluokkatilastot (valinnainen)
├── pipeline_state.json            # Keskeytyneen ajon jäljellä olevat vaiheet
├── backups/                       # Vanhan tietokannan kopiot
├── validation/                    # Tarkistusraportit ja virheet
└── logs/                          # Loki jokaisesta putken ajosta
```

Valmiit aineistot ovat omassa kansiossaan, koska välimuistin voi tyhjentää:
```text
~/.local/share/glfm/
├── unified_languages.json.gz                  # Tutkimusaineisto
├── languages_top20.json.gz                    # Kuluttaja-aineisto
└── *_validation_report.md/html                # Tarkistusraportit, myös aineistojen sisällä
```

> Huomaa: ohjelman mukana tuleva data (`iso639_5_glottolog_map.json`, `override_scripts.json`, `uralic_languages.json`) on paketissa (`src/glfm/data/`).

> `download` **ei** kuulu putken oletusvaiheisiin.
> - `download`: aja erikseen `glfm download --install --tier consumer|research`.
> - Sanaluokkatilastot ovat valinnaisia; käytä valitsinta `--with-pos` (lataa noin 3 Gt raakadataa, jos se puuttuu).

---

[Takaisin sisällysluetteloon](README.md)
