# Työkalut

Nämä ohjelmat eivät ole [putken](pipeline.md) vaiheita. Jokainen niistä näyttää valitsimensa
valitsimella `--help`.

## Kielen tietojen haku

Käytä komentoa [`glfm show`](cli.md#kielen-tietojen-näyttäminen) tai
[`glfm --research`](cli.md#kielen-kaikki-tiedot-tutkimusaineistosta).
Vanhempi `glfm.tools.research` tulostaa yhden kielen tiedot ladatusta tai rakennetusta
aineistosta. Kieli annetaan ISO 639-3 -koodina.
```bash
python3 -m glfm.tools.research fin                      # tutkimusaineisto
python3 -m glfm.tools.research fin --tier consumer
python3 -m glfm.tools.research fin --json               # yhdellä rivillä
```

## Apuohjelmat

| Moduuli | Kuvaus |
| :---- | :---- |
| `glfm.tools.all_language_tests` | Tarkistaa, että kirjaimistot, alueet ja tunnisteet vastaavat toisiaan, ja kirjoittaa tiiviin luettelon kielistä |
| `glfm.tools.run_full_pipeline_test` | Ajaa pikatestinä rakennusvaiheen ja osan tarkistuksista |
| `glfm.tools.convert_to_msgpack` | Muuntaa aineiston MessagePack-muotoon (tarvitsee lisäosan `data`) |
| `glfm.tools.compress_stdlib` | Vertaa gzip-pakatun JSONin ja Picklen kokoja |
| `glfm.tools.build_iso_data` | Kirjoittaa ISO 639-1-, 639-2- ja 639-3-koodit tiedostoihin `iso_639_1_downloaded.json`, `iso_639_2_downloaded.json` ja `iso_639_3_downloaded.json`, joita putki ei käytä |
| `glfm.models.iso_639_3` | Kirjoittaa tiedoston `iso_639_3.tab` koodit tiedostoihin `iso_639_1_from_sil.json`, `iso_639_2_from_sil.json` ja `iso_639_3_from_sil.json`, joita putki ei käytä |
| `glfm.models.iso_639_2` | Kirjoittaa ohjelman `build_iso_data` lataaman tiedoston `iso-639-2.txt` koodit tiedostoon `iso_639_2_from_loc.json`, jota putki ei käytä |
| `glfm.logic.build_extinct_json` | Kirjoittaa luettelon kuolleista, muinaisista ja historiallisista kielistä |
| `glfm.loaders.load_cldr_likely_subtags` | Lataa CLDR:n datan; `--force` korvaa vanhan tiedoston |

Hakutyökalu lukee valmiit aineistot kuten `glfm show`. Apuohjelmat lukevat putken aineistot
[datakansiosta](configuration.md#kansiot) ja myös kirjoittavat sinne: `all_language_tests`
kansioon `validation/`, `compress_stdlib` kansioon `compression/` ja `convert_to_msgpack`
aineiston viereen. Muut tiedostot voi antaa valitsimilla:
```bash
python3 -m glfm.tools.convert_to_msgpack \
  --input ~/.cache/glfm/data/languages_top20.json \
  --output languages_top20.msgpack
```

---

[Takaisin sisällysluetteloon](README.md)
