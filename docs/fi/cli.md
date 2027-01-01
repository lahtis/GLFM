# Komentorivi

| Komento | Kuvaus |
| :---- | :---- |
| `glfm show LANGUAGE` | Näytä kielen tiedot |
| `glfm download` | Lataa valmis aineisto |
| `glfm pipeline` | Rakenna aineistot lähteistä |
| `glfm --research LANGUAGE` | Näytä kielen kaikki tiedot tutkimusaineistosta |
| `glfm --help` | Näytä komennot |
| `glfm --about` | Näytä tekijä, lisenssi, linkit sekä asetusten ja datan polut |
| `glfm --version` | Näytä versio |

Pelkkä `glfm` näyttää ohjeen ja `glfm COMMAND --help` komennon valitsimet.
`glfm help`, `glfm help COMMAND` ja `glfm --help COMMAND` tekevät saman.
`python3 -m glfm` tekee saman kuin `glfm`.

## Kielen tietojen näyttäminen
```bash
glfm show fi                    # ISO 639-1-, 639-2- tai 639-3-koodi
glfm show fi-Latn-FI            # kielitunniste; myös fi-FI ja fi_FI käyvät
glfm show finn1318              # Glottocode
glfm show Northern Sami         # koko englanninkielinen nimi
glfm show Greek                 # nimen osa: luettelee kielet
glfm show fin --neighbors 10
glfm show fin --json            # kaikki tiedot, ohjelmille ja tekoälylle
```
- Aineisto on ensin [ladattava](datasets.md) tai rakennettava. Tutkimusaineistoa käytetään, jos se
  on olemassa, ja muuten kuluttaja-aineistoa. Valitsin `--tier` valitsee aineiston.
- Tunnisteen kirjaimisto ja alue eivät vaikuta tulokseen: myös `fi-SE` on suomi.
- Aineisto luetaan [aineistojen kansiosta](configuration.md#kansiot), joka on oletuksena
  `~/.local/share/glfm/`.
- Koodeja etsitään ennen nimiä. Jos monella kielellä on sama nimi, ne luetellaan, ja voit valita
  niistä yhden koodin perusteella.
- Jos mikään ei täsmää, näytetään luettelona kielet, joiden nimessä on annettu teksti, ja niiden
  koodit. Tietoja ei näytetä, vaikka kieliä olisi vain yksi, jotta väärän koodin antanut ohjelma
  ei saa toista kieltä. [Asetus](configuration.md) `show.matches` on luettelon pituus.
- Tuntemattomat tiedot jätetään pois yhteenvedosta.
- [Asetus](configuration.md) `show.neighbors` on lähimpien kielten ja sukulaiskielten määrä
  yhteenvedossa. Valitsimella `--json` tulostetaan kaikki, ellet käytä valitsinta `--neighbors`.
- Paluukoodi on 1, jos kieltä ei löydy.

## Kielen kaikki tiedot tutkimusaineistosta
```bash
glfm --research fin
glfm --research fin --neighbors 10
```
Kielen voi antaa samoilla tavoilla kuin komennolle `glfm show`, ja data on aina JSONia. Lisää
`--json`, jos haluat myös virheet ja kieliluettelot JSONina. Komento tarvitsee tutkimusaineiston:
`glfm download --install --tier research`.

## Tulostus ohjelmille ja tekoälylle
```bash
glfm show fi --json
glfm --research Greek --json
```
Valitsimella `--json` vastaus on aina yksi JSON-objekti perustulosteessa:
- **Yksi kieli löytyi:** paluukoodi on 0, ja objektissa ovat [kielen kentät](data-structure.md)
  ja [liitetyt kentät](data-structure.md#liitetyt-kentät). Jos aineistossa ei ole jotakin
  liitettyä kenttää, se otetaan datakansiossa olevasta tiedostostaan, jos tiedosto on olemassa.
  [Merkit](language-tags.md#lainausmerkit-ja-välimerkit), [kirjaimet](language-tags.md#aakkoset)
  ja [muotoilut](language-tags.md#alueiden-muotoilut) ovat vain oletuslokaalista.
- **Muuten:** paluukoodi on 1, ja objektissa on kenttä `error`, jota kielen tiedoissa ei koskaan
  ole.

```json
{
  "error": "not_found",
  "message": "Language not found: Modern Greek",
  "query": "Modern Greek",
  "matches": [
    {
      "code": "ell",
      "name": "Modern Greek (1453-)"
    }
  ],
  "total_matches": 1
}
```

| `error` | Merkitys |
| :---- | :---- |
| `not_found` | Mikään ei täsmää. Kentässä `matches` ovat kielet, joiden nimessä on annettu teksti |
| `ambiguous` | Monella kielellä on sama nimi. Ne ovat kentässä `matches` |
| `dataset` | Aineisto puuttuu tai on rikki. Mukana on vain `message`, joka kertoo, mitä tehdä |

Muihin projekteihin kopioitavat ohjeet ovat sivulla
[Käyttö tekoälyavustajien kanssa](ai.md).

Valitse kieli kentästä `matches` ja anna sen `code`. `total_matches` on suurempi kuin luettelon
`matches` pituus, jos `show.matches` rajoittaa luetteloa. Varoitukset menevät virhetulosteeseen.
Väärät valitsimet antavat paluukoodin 2 ja tekstin, eivät JSONia.

## Aineiston lataaminen
```bash
glfm download                        # kuluttaja-aineisto nykyiseen kansioon
glfm download --tier research        # tutkimusaineisto nykyiseen kansioon
glfm download --install              # kuluttaja-aineisto komentoa glfm show varten
glfm download --install --tier research
```
Katso [Aineistot](datasets.md). Komento `glfm-download` tekee saman.

## Aineistojen rakentaminen

`glfm pipeline` tekee saman kuin alla olevissa esimerkeissä käytetty
`python3 -m glfm.run_full_pipeline`, ja niillä on samat valitsimet.

## Koko putki
```bash
python3 -m glfm.run_full_pipeline
```
## Tallennettavien lähimpien kielten määrä
```bash
python3 -m glfm.run_full_pipeline --max-neighbors 50
```
Oletus tutkimusaineistossa on 100. Jos haluat muuttaa oletusta, aseta tiedoston `config.toml`
kohtaan `[nearest]` arvo `max_neighbors = 50`. Pelkän laskennan voit ajaa näin:
```bash
python3 -m glfm.tools.compute_nearest_languages --max-neighbors 50
```
## Sanaluokkatilastot mukaan (lataa noin 3 Gt Wiktextractin raakadataa, jos se puuttuu)
```bash
python3 -m glfm.run_full_pipeline --with-pos
```
## Vaiheiden luettelo (lisää --with-pos, jos haluat mukaan vaiheen pos_stats)
```bash
python3 -m glfm.run_full_pipeline --list
python3 -m glfm.run_full_pipeline --list --with-pos
```
## Lähimpien kielten laskennan ohittaminen
```bash
python3 -m glfm.run_full_pipeline --skip compute
```
Rakennusvaihe kirjoittaa tutkimusaineiston uudelleen, ja sen `nearest_languages`-luettelot ovat
tyhjiä. Ilman laskentavaihetta ne myös jäävät tyhjiksi.
## Keskeytyneen ajon jatkaminen
```bash
glfm pipeline --continue
```
Putki jatkaa siitä vaiheesta, joka jäi kesken.
## Vain valitut vaiheet
```bash
python3 -m glfm.run_full_pipeline --only build bcp47
```
Vaiheiden avaimet ovat sivulla [Putken yleiskuva](pipeline.md). Vaihe `pos_stats` on käytössä vain
valitsimen `--with-pos` kanssa. Jos annat sekä valitsimen `--only` että `--skip`, `--skip` ei
vaikuta. Tuntematon avain, tai `--only` tai `--skip` ilman avaimia, on virhe, eikä mitään vaihetta
ajeta.

## Muistin käytön rajoittaminen ja tiheämpi tallennus
```bash
python3 -m glfm.run_full_pipeline --matrix-chunk-size 16 --checkpoint-interval 100
```
Katso [Muistin käyttö ja tallennuskohdat](nearest-languages.md#muistin-käyttö-ja-tallennuskohdat).

## Ohjeen näyttäminen
```bash
python3 -m glfm.run_full_pipeline --help
```

---

[Takaisin sisällysluetteloon](README.md)
