# Lähimmät kielet

GLFM:ssä on kaksi luetteloa kielistä, jotka ovat lähellä jotakin kieltä:

| Luettelo | Mitä lähellä tarkoittaa | Lähde |
| :---- | :---- | :---- |
| `nearest_languages` | Samanlainen rakenne. Kielet eivät välttämättä ole sukua. Vain tutkimusaineistossa | lang2vec / URIEL |
| [`related_languages`](#sukulaiskielet) | Sukupuun sama haara ja sitten lyhyt matka kartalla | Glottolog |

URIELissa olevilla kielillä on luettelo rakenteeltaan lähimmistä kielistä. Se perustuu lang2vecin piirteisiin (lauseoppi, äänneoppi, äännevarasto, kielikunta).

Etäisyys on kahden kielen lang2vec-piirteiden keskimääräinen neliöity ero: 0 tarkoittaa, että kaikki
piirteet ovat samat. Kun piirteet ovat vain nollia ja ykkösiä, kuten tyypissä `syntax_knn`, etäisyys on
eroavien piirteiden osuus.

Vain molemmista kielistä tunnettuja piirteitä verrataan. Siksi tyypit, joista puuttuu arvoja, kuten
`syntax_wals` ja `syntax_average`, voivat antaa pienen etäisyyden, joka perustuu harvoihin piirteisiin.
Kielet, joilla ei ole yhtään yhteistä tunnettua piirrettä, eivät ole toistensa lähimpiä kieliä.

## Etäisyyskentät

- `distance_type` on käytetty etäisyystyyppi (oletuksena `syntax_knn`). Tyypit ja niiden käyttökohteet
  ovat kohdassa [Etäisyystyypit ja niiden käyttö](#etäisyystyypit-ja-niiden-käyttö). Kirjoittamattomille
  kielille ei lasketa lähimpiä kieliä: niiden `distance_type`, `distance_source` ja `distance_bases`
  ovat tyhjiä, eikä niillä ole kenttää `distance_decimals`.
- `distance_source` on etäisyyksien lähde (`lang2vec / URIEL`).
- `distance_bases` luettelee tietolähteet, joista etäisyys on laskettu. Arvo riippuu kentästä
  `distance_type` (katso [`distance_bases`](#distance_bases)).
- `distance_decimals` luettelee kentän `nearest_languages` lukujen tarkkuudet. Nyt se on `[4, 6]`:
  `distance` (4 desimaalia) ja `distance_6` (6 desimaalia).
- `nearest_languages` luettelee rakenteeltaan lähimmät kirjoitetut kielet etäisyyden mukaan (enintään
  `max_neighbors`, oletuksena 100). Jokaisessa kohdassa ovat `lang`, `distance` (4 desimaalia) ja
  `distance_6` (6 desimaalia).
- Lähimpien kielten määrän tutkimusaineistossa voit valita valitsimella `--max-neighbors N`, kun ajat
  koko putken tai laskentakomennon. Oletus on 100. Voit myös asettaa arvon `max_neighbors` tiedoston
  `config.toml` kohtaan `[nearest]`.
- Laskenta vertaa silti kaikkia kelpaavia kielipareja löytääkseen lähimmät. `max_neighbors` määrää,
  montako tulosta tallennetaan, ja `--matrix-chunk-size`, kuinka suuri osa etäisyysmatriisista on
  muistissa.
- `distance_6` on kentän `distance` arvo kuudella desimaalilla. Käytä sitä tarkkaan järjestämiseen,
  koska neljällä desimaalilla arvot voivat olla samoja.

## Tallennettavien lähimpien kielten määrä

```bash
python3 -m glfm.run_full_pipeline --max-neighbors 50
```
Oletus tutkimusaineistossa on 100. Jos haluat muuttaa oletusta, aseta tiedoston `config.toml` kohtaan
`[nearest]` arvo `max_neighbors = 50`. Pelkän laskennan voit ajaa näin:
```bash
python3 -m glfm.tools.compute_nearest_languages --max-neighbors 50
```

## Etäisyystyypin valinta

Aseta `distance_type` tiedoston `config.toml` kohtaan `[nearest]` tai käytä laskentakomennon valitsinta.
Koko putkella ei ole valitsinta sitä varten.
```bash
python3 -m glfm.tools.compute_nearest_languages --distance-type fam
```
Komento korvaa tiedoston `unified_languages.json` ja
[kopioi ensin vanhat tiedostot](pipeline.md#varmuuskopiot), jos niissä on lähimmät kielet. Valitsin
`--output` kirjoittaa toiseen tiedostoon, ja `--no-backup` jättää kopion tekemättä.

## Muistin käyttö ja tallennuskohdat

Lähimpien kielten laskenta tarvitsee lisäosan `data`. Se laskee kieliparien etäisyydet muutama rivi
kerrallaan eikä pidä koko etäisyysmatriisia muistissa. Jos muistia on vähän, pienennä kerralla
laskettavien rivien määrää. Työ tallennetaan välillä, joten keskeytynyt ajo voi jatkua:

```bash
python3 -m glfm.run_full_pipeline --matrix-chunk-size 16 --checkpoint-interval 100
```
`--matrix-chunk-size` on oletuksena 128 riviä. Pienempi arvo vähentää etäisyysmatriisin käyttämää
muistia. `--checkpoint-interval` on oletuksena 1000 kieltä, ja pienempi arvo tallentaa työn useammin.
Molemmat valitsimet ovat myös ohjelmassa `glfm.tools.compute_nearest_languages`.

Tallennuskohta on datakansion tiedosto `nearest_languages.checkpoint.json`. Sitä käytetään vain, jos
GLFM:n versio, kielet ja niiden järjestys, `distance_type`, `decimals` ja lähimpien kielten määrä ovat
samat. Muuten laskenta alkaa alusta, ja loki kertoo, mikä on muuttunut. Tallennuskohta poistetaan, kun
laskenta on valmis.

## Etäisyystyypit ja niiden käyttö

GLFM voi laskea lähimmät kielet eri etäisyystyypeillä. Kielen kenttä `distance_type` kertoo, mitä niistä
käytettiin.

| `distance_type` | Mittaa | Sopii parhaiten | Rajoitukset |
|---|---|---|---|
| `fam` | Kielikunta (Glottolog) | Sukulaisuussuhteet, historiallinen kielitiede | Samat arvot kaikille saman kielikunnan kielille; sopii huonosti isolaateille |
| `syntax_knn` | Lauseopin samanlaisuus (WALS, SSWL, Ethnologue) | Kieliteknologian siirto-oppiminen, typologinen vertailu | Ei kerro kulttuurin tai maantieteen läheisyydestä |
| `phonology_knn` | Äänneopin samanlaisuus (WALS, PHOIBLE) | Puheteknologia, ääntämisen mallintaminen | Vain PHOIBLEssa olevat kielet |
| `inventory_knn` | Äännevarasto (PHOIBLE) | Äänteitä käsittelevä kieliteknologia | Kattaa vain osan kielistä |
| `geo` | Maantieteellinen etäisyys (Glottolog) | Lokalisointi, alueittainen ryhmittely | Ei ole kielellinen mitta |
| `learned` | Opitut vektorit (Malaviya ym.) | Yleinen samanlaisuus | Vaatii enemmän laskentaa |

**Suositukset käyttökohteen mukaan:**

- **Lokalisointi:** Käytä tyyppiä `fam` tai `geo`, kun haet kulttuurin tai alueen läheisyyttä. `syntax_knn` voi johtaa harhaan (esimerkiksi viro on suomelle vasta 8. lähin).
- **Varakielet, myös RSS:lle:** Käytä kenttää `related_languages` eli [varakieliketjua](language-tags.md#varakielet). Kentässä `nearest_languages` voi olla kieliä, jotka eivät ole sukua.
- **Kieliteknologia:** Käytä tyyppiä `syntax_knn` tai `learned` siirto-oppimiseen ja monikielisiin malleihin.

## `distance_bases`

Luettelee tietolähteet, joista etäisyys on laskettu. Arvo riippuu kentästä `distance_type`:

| `distance_type` | `distance_bases` |
|---|---|
| `fam` | `["Glottolog"]` |
| `geo` | `["Glottolog"]` |
| `syntax_knn` | `["WALS", "SSWL", "Ethnologue"]` |
| `phonology_knn` | `["WALS", "PHOIBLE", "Ethnologue"]` |
| `inventory_knn` | `["PHOIBLE", "Ethnologue"]` |
| `learned` | `["WALS", "SSWL", "PHOIBLE", "Ethnologue", "Glottolog"]` |
| `syntax_average` | `["WALS", "SSWL", "Ethnologue"]` (arvoja puuttuu; käytä mieluummin tyyppiä `syntax_knn`) |

## Kattavuuden rajat

URIEL, johon laskenta perustuu, kattaa 3 709 GLFM:n 7 205 kirjoitetusta kielestä. Kielillä, joita ei ole
URIELissa, on tyhjä `nearest_languages`.

Datan versiossa 1.2.0:
- kirjoitettuja kieliä on yhteensä 7 205
- 3 709 kielellä on URIELin piirrevektori
- 3 496 kirjoitettua kieltä puuttuu URIELista
- niistä 3 030 on eläviä kieliä

Tämä rajoitus tunnetaan, ja se koskee jokaista etäisyystyyppiä, myös tyyppiä `fam`. Jos tarvitset
sukulaiskieliä kielelle, jota ei ole URIELissa, käytä kenttää [`related_languages`](#sukulaiskielet).

## `distance_6`

Kentän `distance` arvo kuudella desimaalilla. Käytä sitä tarkkaan järjestämiseen (neljällä desimaalilla
arvot voivat olla samoja) ja eri kielten etäisyyksien vertailuun.

`distance` (4 desimaalia) on säilytetty vanhoja ohjelmia varten.

## Sukulaiskielet

Putken vaihe `related` kirjoittaa tiedoston `related_languages.json`, ja vaihe `merge` lisää sen kentät
aineistoihin. Se ei tarvitse lang2vecia eikä muita paketteja, eikä se muuta kenttää `nearest_languages`.
Näin rakennat vain sen ja lisäät sen aineistoihin:
```bash
glfm pipeline --only related merge consumer report output
```
Luettelo on myös kielen [varakieliketju](language-tags.md#varakielet). `glfm show` näyttää
sukulaiskielet lähimpien kielten jälkeen. Tiedostossa on jokainen kieli. Tämä esimerkki on keksitty:
```json
{
  "aaa": {
    "lineage_of": "aaa",
    "related_languages": [
      {"lang": "bbb", "group": "abcd1234", "shared_groups": 3, "distance_km": 120},
      {"lang": "ccc", "group": "efgh1234", "shared_groups": 2, "distance_km": 15}
    ],
    "region_language": "ddd"
  }
}
```

- `group` on pienimmän sellaisen ryhmän Glottocode, jossa ovat molemmat kielet.
- `shared_groups` kertoo, montako yhteistä ryhmää kielillä on kielikunnasta alkaen. Ensimmäisinä ovat
  kielet, joilla niitä on eniten. Vertaa lukuja vain saman kielikunnan sisällä, koska jotkin kielikunnat
  on jaettu useampiin ryhmiin kuin toiset.
- `distance_km` on Glottologin koordinaattien välinen matka maan pintaa pitkin. Se ratkaisee niiden
  kielten järjestyksen, joilla on yhtä monta yhteistä ryhmää. Se on `null`, jos jommankumman paikkaa ei
  tiedetä, ja nämä kielet ovat viimeisinä. Jokaisella kielellä on kartalla vain yksi piste, vaikka sitä
  puhuttaisiin laajalla alueella.
- `lineage_of` on kieli, jonka paikkaa sukupuussa käytettiin. Yleensä se on kieli itse. Useimpia
  makrokieliä ei ole Glottologissa, joten ne saavat sen kielen paikan, jota CLDR käyttää niistä,
  esimerkiksi viro (`est`) yleisviron (`ekk`) paikan. Se on tyhjä, jos kieli ei ole missään sukupuun
  ryhmässä.
- `region_language` on kielen alueen pääkieli, esimerkiksi espanja Meksikon kielille. Se on kentän
  `default_region` todennäköisin kieli CLDR:ssä. CLDR antaa englannin alueille, joille sillä ei ole
  sääntöä, kuten Australialle. Alueella on vain yksi pääkieli, ja se voi olla kieli itse. Se on tyhjä,
  jos aluetta ei tiedetä tai se on koko maailma.

Muiden kielten sukulaisina on vain kuluttaja-aineiston kieliä. Kielellä, jolla ei ole sukupuussa
sukulaisia, kuten baskilla, on tyhjä luettelo. Järjestys kertoo kielten historiasta eikä siitä, kuinka
hyvin puhujat ymmärtävät toisiaan.

Asetuksen `related.ignored_groups` ryhmät eivät tee kielistä sukulaisia. Ne ovat Glottologin ryhmiä,
jotka kertovat vain, että kielet ovat viittomakieliä. Niiden sisällä olevat pienemmät ryhmät otetaan
huomioon. `related.max_languages` on lähimpien sukulaisten määrä. Jos niistä harvemmalla kuin
`related.two_letter_languages` kielellä on kaksikirjaiminen koodi (`iso639_1`), luettelon loppuun
lisätään muista sukulaisista lähimmät, joilla on sellainen, joten luettelo voi olla hieman pidempi.
Joissakin kielikunnissa ei ole sellaisia kieliä.

---

[Takaisin sisällysluetteloon](README.md)
