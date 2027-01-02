# Sanaluokkatilastot

Sanaluokkatilastoihin tarvitaan noin 3 Gt Wiktextractin raakadataa. Ne **eivät** kuulu putken
oletusvaiheisiin.

1. Lataa Wiktextractin tiedosto:

```bash
glfm tool wiktextract
```

2. Laske sanaluokkatilastot:
```bash
glfm tool pos_stats
```
    
3. Aja putki. Rakennusvaihe lisää tiedoston `pos_stats.json` aineistoihin:
```bash
glfm pipeline
```

Valitsin `--with-pos` tekee kaikki kolme vaihetta yhdellä komennolla:
```bash
glfm pipeline --with-pos
```

## Tilastojen päivittäminen

Putki ei lataa Wiktextractin tiedostoa uudelleen, jos se on jo olemassa. Päivitä tilastot lataamalla
uusin tiedosto ja laskemalla ne uudelleen:
```bash
glfm tool wiktextract --force
glfm pipeline --with-pos
```

- Vanha tiedosto korvataan vasta, kun uusi on ladattu kokonaan, joten lataus tarvitsee vapaata tilaa
  toiselle tiedostolle.
- Tilastot muuttuvat vain, jos lähteessä on uudempi tiedosto kuin sinulla.
- Ilman valitsinta `--with-pos` putki käyttää vanhaa tiedostoa `pos_stats.json`.

## Prosessien määrä

Rivejä lasketaan monessa prosessissa yhtä aikaa, ja yksi lisäprosessi purkaa tiedostoa. Prosessien
määrä ei vaikuta tulokseen.

- [Asetus](configuration.md) `pos_stats.workers` on laskevien prosessien enimmäismäärä,
  oletuksena `8`. Niitä ei ole koskaan enempää kuin tietokoneessa on ytimiä. `0` käyttää kaikkia
  ytimiä ja `1` vain yhtä.
- `--workers` antaa määrän yhdelle ajolle:
  ```bash
  glfm tool pos_stats --workers 4
  ```
- Suuri määrä ei auta, koska gzip-tiedoston voi purkaa vain yhdessä prosessissa.
- Jokainen prosessi tarvitsee muistia muutamalle tiedoston lohkolle. Jos muisti loppuu, käytä
  vähemmän prosesseja tai pienennä asetusta `pos_stats.block_size_mb`.

## Mitä lasketaan

Hakusanat lasketaan Wiktextractin kenttien `lang_code` ja `pos` mukaan. Kaksikirjaimiset koodit
muutetaan ISO 639-3 -koodeiksi, kun aineistot rakennetaan.

Luvut kertovat, montako hakusanaa englanninkielisessä Wikisanakirjassa on, eivätkä sitä, millainen
kieli itse on. Pienillä kielillä hakusanoja voi olla vain muutama, joten älä päättele niiden
tilastoista paljon.

Ilman sanaluokkadataa `pos_stats` on jokaisella kielellä tyhjä `{}`.

---

[Takaisin sisällysluetteloon](README.md)
