# Putken yleiskuva

Putki toimii täysin automaattisesti:

ISO-koodit → Glottolog → kirjoitustiedot → yhtenäinen tietokanta → muotoilut → sukulaiskielet → lähimmät kielet → kielten datan liittäminen → kuluttaja-aineisto → tarkistukset → raportti → aineistojen kopiointi → kuvaaja

| Vaihe | Moduuli | Kuvaus |
| :---- | :---- | :---- |
| generate | `glfm.tools.generate_iso_files` | Lataa ISO 639:n lähteet ja kirjoittaa niiden koodit tiedostoihin `iso_639_*_generated.json` |
| glottolog | `glfm.tools.build_glottolog_json` | Hakee Glottologin sukupuun ja luettelon |
| writing | `glfm.tools.build_writing_status` | Kertoo SIL:n ja Googlen datan perusteella, mitä kieliä kirjoitetaan ja millä kirjaimistoilla (valinnainen) |
| pos_stats | `glfm.tools.build_pos_stats` | Laskee sanaluokkatilastot (vain valitsimella `--with-pos`) |
| build | `glfm.build_unified` | Rakentaa yhtenäisen tietokannan (lataa CLDR:n, jos se puuttuu tai sen asetukset ovat muuttuneet) |
| formats | `glfm.tools.build_language_formats` | Tekee tekstin suunnat, päivämäärien ja kellonaikojen muodot, omakieliset nimet, monikkosäännöt, lainaus- ja välimerkit, aakkoset ja kirjaimistojen taulukon (valinnainen) |
| related | `glfm.tools.build_related_languages` | Etsii jokaisen kielen lähimmät sukulaiset Glottologin sukupuusta ja koordinaateista (valinnainen) |
| compute | `glfm.tools.compute_nearest_languages` | Laskee lähimmät kielet (lang2vec) |
| merge | `glfm.tools.merge_language_data` | Liittää muotoilut, nimet, aakkoset, sukulaiskielet ja muut kielten tiedostot tutkimusaineistoon |
| consumer | `glfm.tools.build_consumer_dataset` | Rakentaa kuluttaja-aineiston (elävät ja keinotekoiset kirjoitetut kielet ilman viittomakieliä ja ilman lang2vecin dataa) |
| bcp47 | `glfm.tools.validate_bcp47` | Tarkistaa BCP-47-tunnisteet |
| fallbacks | `glfm.tools.validate_fallbacks` | Tarkistaa varakielet |
| iso | `glfm.tools.validate_iso_consistency` | Tarkistaa ISO-koodit |
| pos | `glfm.tools.validate_pos_stats` | Tarkistaa sanaluokkatilastot |
| glotto | `glfm.tools.validate_glottolog` | Tarkistaa Glottologin datan |
| datasets | `glfm.tools.validate_datasets` | Tarkistaa aineistot ja niiden lähimmät kielet |
| files | `glfm.tools.validate_language_files` | Tarkistaa kirjoitustiedot, muotoilut, nimet, monikkosäännöt, merkit, aakkoset, kirjaimistot ja sukulaiskielet |
| report | `glfm.tools.generate_report` | Tekee raportit |
| output | `glfm.tools.copy_datasets` | Kopioi tarkistetut aineistot ja niiden raportit kansioon `~/.local/share/glfm/`, josta `glfm show` lukee ne |
| viz | `glfm.tools.visualize_fallbacks` | Piirtää varakielten kuvaajan (valinnainen) |

## Vaiheiden tyypit

| Tyyppi | Vaiheet | Jos vaihe epäonnistuu |
| :---- | :---- | :---- |
| pakollinen | generate, glottolog, build, compute, merge, consumer, output | Putki pysähtyy |
| tarkistus | bcp47, fallbacks, iso, pos, glotto, datasets, files, report | Putki jatkaa raporttiin asti, ja vaihe output pysäyttää sen |
| valinnainen | pos_stats, formats, related, writing, viz | Putki jatkaa |

Vaihe output ei kopioi aineistoja, joissa on virheitä, joten epäonnistunut tarkistus ei koskaan
muuta [valmiita aineistoja](#valmiit-aineistot).

Jokainen vaihe on oma prosessinsa. Kaikilla vaiheilla paitsi compute ja pos_stats on aikaraja.
Jokaisen ajon loki on datakansion kansiossa `logs/`. Siinä on sama teksti kuin päätteessä, myös
jokaisen vaiheen tulosteet ja virheet.

## Puuttuvat paketit

Vaihe compute tarvitsee lisäosan `data` paketit (katso [asennus](installation.md)). Putki
tarkistaa ne ennen ensimmäistä vaihetta. Jos jokin puuttuu, putki kertoo paketin ja käytössä olevan
Pythonin eikä aja mitään. Asenna paketit sille Pythonille tai jätä vaihe pois valitsimella
`--skip compute`.

## Keskeytyneen ajon jatkaminen

Jos pakollinen vaihe epäonnistuu tai ajo keskeytyy, jatka samasta vaiheesta:
```bash
glfm pipeline --continue
```
Valmiita vaiheita ei ajeta uudelleen. Vaiheet ja valitsimet ovat samat kuin keskeytyneessä ajossa.
Vain `--checkpoint-interval` ja `--matrix-chunk-size` voi antaa yhdessä valitsimen `--continue`
kanssa, esimerkiksi muistin säästämiseksi.

- Myös vaihe compute jatkaa [tallennuskohdastaan](nearest-languages.md#muistin-käyttö-ja-tallennuskohdat).
  Muut vaiheet alkavat alusta.
- Epäonnistuneita tarkistuksia ja valinnaisia vaiheita ei ajeta uudelleen, koska ne eivät pysäytä
  putkea. Aja ne valitsimella `--only`. Ajon tulos kertoo niistä silti.
- Uusi ajo ilman valitsinta `--continue` alkaa alusta, eikä keskeytynyttä ajoa voi enää jatkaa.
  Tämä koskee myös valitsimia `--only` ja `--skip`.
- Jäljellä olevat vaiheet ovat datakansion tiedostossa `pipeline_state.json`. Se poistetaan, kun
  ajo on valmis. Ilman sitä `--continue` on virhe.

## Rikkinäiset lähteet

Vaihe generate korvaa vanhat ISO 639 -tiedostot vasta, kun kaikki uudet on ladattu ja niissä on
tietoja. Jos jokin niistä on virhesivu tai lataus keskeytyy, vaihe pysähtyy eivätkä vanhat
tiedostot muutu. Vaihe build ei hyväksy tyhjää kieliluetteloa.

Vaihe glottolog säilyttää vanhan tiedoston `glottolog.json`, jos Glottolog ei vastaa, ja putki
pysähtyy. Jos haluat jatkaa vanhalla tiedostolla, aja putki valitsimella `--skip glottolog`.

Wikidatasta ei koskaan haeta mitään automaattisesti, koska liian monesta hausta seuraa esto. Sitä
käytetään vain, jos pyydät sitä, eikä sen datassa ole sukupuita:
```bash
python3 -m glfm.tools.build_glottolog_json --wikidata
```

Vaihe formats lataa CLDR-paketin (82,5 Mt versiossa 48.0.0) vain kerran ja uudelleen, kun sen
osoite muuttuu. Jos vaihe epäonnistuu, vanhat tiedostot `language_formats.json`,
`region_formats.json`, `language_names.json`, `plural_rules.json`, `punctuation.json`,
`alphabets.json` ja `scripts.json` säilyvät ja putki jatkaa.

Vaihe writing lataa molemmat lähteensä joka kerta. Jos toinen epäonnistuu, vanha
`writing_status.json` säilyy ja putki jatkaa. Vaihe build
[täydentää puuttuvia kirjaimistoja](language-tags.md#oletuskirjaimisto) tästä tiedostosta, joten
vaihe writing on ennen sitä.

## Liitetty data

Vaiheet writing, formats ja related kirjoittavat omat tiedostonsa, jotta yhden epäonnistuminen ei
hävitä muiden työtä. Vaihe merge lisää niiden datan
[aineistoihin](data-structure.md#liitetyt-kentät). Jos jokin tiedosto puuttuu tai on rikki, varoitus
kertoo, ettei sitä liitetty. Jos ajat jonkin näistä vaiheista yksin, liitä myös data:
```bash
glfm pipeline --only related merge consumer report output
```

## Valmiit aineistot

Vaihe output kopioi molemmat pakatut aineistot [aineistojen kansioon](configuration.md#kansiot),
joka on oletuksena `~/.local/share/glfm/`. `glfm show` lukee vain sitä, ja
`glfm download --install` tallentaa sinne.
Datakansion tiedostot ovat putkea varten. Vain tarkistetut aineistot kopioidaan: raportin on oltava
tehty samoista tiedostoista, eikä mikään tarkistus saa olla löytänyt virheitä. Muuten vaihe
pysähtyy ja vanhat aineistot jäävät paikoilleen.

Vaihe laittaa [kummankin aineiston tarkistusraportin sen sisään](validation.md#raportit-aineistojen-sisällä).

## Varmuuskopiot

Vaihe build korvaa tietokannan, jonka lähimmät kielet ovat tyhjiä, kunnes vaihe compute on valmis.
Siksi vaihe build kopioi ensin vanhat tiedostot `unified_languages.json` ja
`unified_languages.json.gz` datakansion kansioon `backups/` ja lisää niiden nimiin ajan. Jos
kopiointi epäonnistuu, vaihe pysähtyy eikä tietokanta muutu.

Uusimmat 10 varmuuskopiota säilytetään, ja vanhemmat poistetaan, kun uusi tehdään. Saman ajan kaksi
tiedostoa ovat yksi varmuuskopio. Määrää voi muuttaa asetuksella `backups.keep`; `0` säilyttää
kaikki. Jokainen vaiheen build ajo tekee varmuuskopion, myös silloin, kun vaihetta compute ei ole
ajettu edellisen jälkeen. Jos haluat säilyttää varmuuskopion, kopioi se toiseen kansioon.

Palauta varmuuskopio kopioimalla sen molemmat tiedostot takaisin ilman nimessä olevaa aikaa:
```bash
cd ~/.cache/glfm/data
cp backups/unified_languages.TIME.json unified_languages.json
cp backups/unified_languages.TIME.json.gz unified_languages.json.gz
```
Rakenna sitten kuluttaja-aineisto uudelleen:
```bash
glfm pipeline --only consumer report output
```

> `download` **ei** kuulu putken oletusvaiheisiin.
> - `download`: aja erikseen `python3 -m glfm.download --install --tier consumer|research`.
> - Sanaluokkatilastot ovat valinnaisia; käytä valitsinta `--with-pos` (lataa noin 3 Gt raakadataa, jos se puuttuu).

Valitsimista kerrotaan sivulla [Komentorivi](cli.md) ja tarkistuksista sivulla
[Tarkistukset ja raportit](validation.md).

---

[Takaisin sisällysluetteloon](README.md)
