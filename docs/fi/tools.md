# Työkalut

Kaikki ohjelmat ajetaan komennolla `glfm`.

## Yhden ohjelman ajaminen

`glfm tool` ajaa yhden putken vaiheen tai apuohjelman. Pelkkä `glfm tool` luettelee ne, ja
`glfm tool NAME --help` näyttää ohjelman valitsimet:
```bash
glfm tool
glfm tool bcp47 --help
glfm tool bcp47
```
Vaiheiden nimet ovat sivulla [Putken yleiskuva](pipeline.md). Myös `glfm pipeline --only` ajaa
yksittäisiä vaiheita, mutta ilman niiden omia valitsimia.

## Kielen tietojen haku

Käytä komentoa [`glfm show`](cli.md#kielen-tietojen-näyttäminen) tai
[`glfm --research`](cli.md#kielen-kaikki-tiedot-tutkimusaineistosta).
Vanhempi `glfm tool research` tulostaa yhden kielen tiedot ladatusta tai rakennetusta
aineistosta. Kieli annetaan ISO 639-3 -koodina.
```bash
glfm tool research fin                      # tutkimusaineisto
glfm tool research fin --tier consumer
glfm tool research fin --json               # yhdellä rivillä
```

## Apuohjelmat

| Komento | Kuvaus |
| :---- | :---- |
| `glfm tool languages` | Tarkistaa, että kirjaimistot, alueet ja tunnisteet vastaavat toisiaan, ja kirjoittaa tiiviin luettelon kielistä |
| `glfm tool quick-test` | Ajaa pikatestinä rakennusvaiheen ja osan tarkistuksista |
| `glfm tool msgpack` | Muuntaa aineiston MessagePack-muotoon (tarvitsee lisäosan `data`) |
| `glfm tool compress` | Vertaa gzip-pakatun JSONin ja Picklen kokoja |
| `glfm tool iso-data` | Kirjoittaa ISO 639-1-, 639-2- ja 639-3-koodit tiedostoihin `iso_639_1_downloaded.json`, `iso_639_2_downloaded.json` ja `iso_639_3_downloaded.json`, joita putki ei käytä |
| `glfm tool iso-sil` | Kirjoittaa tiedoston `iso_639_3.tab` koodit tiedostoihin `iso_639_1_from_sil.json`, `iso_639_2_from_sil.json` ja `iso_639_3_from_sil.json`, joita putki ei käytä |
| `glfm tool iso-loc` | Kirjoittaa komennon `glfm tool iso-data` lataaman tiedoston `iso-639-2.txt` koodit tiedostoon `iso_639_2_from_loc.json`, jota putki ei käytä |
| `glfm tool extinct` | Kirjoittaa luettelon kuolleista, muinaisista ja historiallisista kielistä |
| `glfm tool cldr` | Lataa CLDR:n datan; `--force` korvaa vanhan tiedoston |
| `glfm tool wiktextract` | Lataa [sanaluokkatilastojen](pos-statistics.md) lähdetiedoston; `--force` korvaa vanhan tiedoston |
| `glfm tool iso-parse` | Lukee annetut ISO 639:n tiedostot ja kirjoittaa niiden koodit JSONiksi |

Hakutyökalu lukee valmiit aineistot kuten `glfm show`. Apuohjelmat lukevat putken aineistot
[datakansiosta](configuration.md#kansiot) ja myös kirjoittavat sinne: `languages`
kansioon `validation/`, `compress` kansioon `compression/` ja `msgpack`
aineiston viereen. Muut tiedostot voi antaa valitsimilla:
```bash
glfm tool msgpack \
  --input ~/.cache/glfm/data/languages_top20.json \
  --output languages_top20.msgpack
```

---

[Takaisin sisällysluetteloon](README.md)
