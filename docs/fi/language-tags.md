# Kielitunnisteet, kirjaimistot ja varakielet

Rakennusvaihe valitsee jokaiselle kielelle kirjaimiston, alueen, BCP-47-tunnisteen ja varakielen.
Arvo otetaan ensimmäisestä lähteestä, jossa se on.

## Oletuskirjaimisto

1. `src/glfm/data/override_scripts.json`
2. `written_languages.json`
3. CLDR:n todennäköiset alitunnisteet (likely subtags)
4. `wiktionary_languages.json`
5. tiedoston [`writing_status.json`](#kirjoitetut-ja-kirjoittamattomat-kielet) `main_script`, jos tila on `written`
6. [makrokielen](#kielet-jotka-cldrssä-ovat-makrokielenä) todennäköiset alitunnisteet CLDR:ssä

Kaksi viimeistä lähdettä vain täydentävät kirjaimistoja, joita muissa ei ole. CLDR tuntee usein vain
makrokielen, kuten albanian (`sqi`), mutta ei sen kieliä, kuten toskialbaniaa (`als`). Jos
`writing_status.json` puuttuu, varoitus kertoo, ettei kirjaimistoja täydennetä.

Kirjaimisto on ISO 15924 -koodi, kuten `Latn`. Erikoiskoodeja, kuten `Zxxx`, ei käytetä. Jos mikään
lähde ei anna kirjaimistoa, `default_script` on tyhjä ja `written` on epätosi.

## Kaikki kirjaimistot

Kentässä `written_scripts` on ensin oletuskirjaimisto ja sitten tiedoston `written_languages.json`
ja CLDR:n kielidatan kirjaimistot. CLDR:n toissijaiset kirjaimistot ovat viimeisinä. Ne ovat
harvinaisempia, historiallisia tai vain erityiskäytössä: esimerkiksi kiinalla on `Latn` ja `Bopo`,
jotka kertovat ääntämisen. Jos oletuskirjaimisto on täydennetty tiedostosta `writing_status.json`,
myös muut kentän `scripts_in_use` kirjaimistot ovat täällä. Kielellä, jolla ei ole
oletuskirjaimistoa, ei ole täälläkään kirjaimistoja.

## Oletusalue

1. CLDR:n todennäköiset alitunnisteet
2. `wiktionary_languages.json`
3. `001`, joka tarkoittaa koko maailmaa

## BCP-47-tunniste

Tunniste on muotoa `lang[-Script][-Region]`, esimerkiksi `fi-Latn-FI`. Kieli on ISO 639-1 -koodi, tai
ISO 639-3 -koodi, jos lyhyempää ei ole. Alue `001` jätetään pois tunnisteesta.

## Varakielet

Kielen varakieliketju on aineistoissa [sukulaiskielten](nearest-languages.md#sukulaiskielet)
kentissä. Siinä on nämä osat:

1. Lähimmät sukulaiset kentässä `related_languages`.
2. Saman luettelon lopussa muutama sukulainen, jolla on kaksikirjaiminen koodi, jos lähimmissä on
   niitä liian vähän. Ohjelmat tukevat näitä kieliä useammin.
3. Alueen pääkieli kentässä `region_language`. Se ei yleensä ole sukulainen vaan kieli, jota lukijat
   todennäköisesti osaavat.

Käy ketju läpi alusta alkaen ja käytä ensimmäistä kieltä, joka ohjelmassasi on. Karjalan ketjun
alussa ovat lyydi, livvi, vepsä, inkeroinen ja suomi (Glottolog 5.4), ja sen lopussa on venäjä
(CLDR 48). Jos ohjelmassa ei ole niistä yhtäkään, käytä sen oletuskieltä.

Aineistojen kenttä `fallback` on vanhempi, ja siinä on vain yksi kieli. Se on kielen `parent`
tiedostossa `wiktionary_languages.json`. Mikään vaihe ei tee sitä tiedostoa, ja ilman sitä varakieli
on kieli itse.

## Uralilaiset kielet

`uralicNLP` on tosi kielillä, jotka ovat tiedostossa `src/glfm/data/uralic_languages.json`.

## Tekstin suunta ja päivämäärät

Vaihe formats kirjoittaa ne datakansion tiedostoon `language_formats.json`. Vaihe merge lisää tämän
ja muiden tällä sivulla kerrottujen tiedostojen datan [aineistoihin](data-structure.md#liitetyt-kentät)
jokaisen kielen kentiksi. Jokainen avain on ISO 639-3 -koodi:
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

- `text_direction` on `ltr` (vasemmalta oikealle) tai `rtl` (oikealta vasemmalle). Se on kentän
  `default_script` kirjaimiston suunta CLDR:ssä.
- `date_formats` sisältää CLDR:n päivämäärämuodot gregoriaaniselle kalenterille. Kirjainten merkitys
  selitetään sivulla
  [Unicode date format patterns](https://unicode.org/reports/tr35/tr35-dates.html#Date_Format_Patterns).
- `date_locale` on CLDR:n lokaali, josta muodot ovat. Oletuskirjaimiston ja oletusalueen lokaalia
  käytetään, jos CLDR:ssä on se, ja muuten yleisempää. Toisella kirjaimistolla kirjoitettua lokaalia
  ei käytetä.
- `date_numbers` kertoo muodon numerojärjestelmän, jos se ei ole tavallinen, esimerkiksi
  `{"short": "M=romanlow"}`, kun kuukaudet ovat roomalaisia numeroita.
- Tuntematon tieto on tyhjä. Kielellä ei ole päivämäärämuotoja, jos CLDR antaa sille vain ne muodot,
  jotka kaikki kielet perivät.

## Kielet, jotka CLDR:ssä ovat makrokielenä

CLDR:ssä on joidenkin kielten data niiden makrokielen koodilla: yleisviron (`ekk`) data on koodilla
`et`, joka on viro (`est`). Näiden kielten luettelo on CLDR:n aliaksissa, ja vaihe formats käyttää
sitä päivämäärien ja kellonaikojen muotoihin, monikkosääntöihin, merkkeihin ja aakkosiin.

- Lokaalikentät, kuten `date_locale`, kertovat, mistä data on: kielellä `ekk` se on `et`.
- Dataa käytetään vain, jos CLDR:ssä on se kielen kirjaimistolla `default_script`. Esimerkiksi
  pohjoisuzbekilla (`uzn`) on lokaalin `uz-Cyrl` data, vaikka `uz` on latinalaisilla kirjaimilla.
- Kenttiä `native_name`, `default_region` ja `pos_stats` ei oteta makrokieleltä, koska ne voivat olla
  väärin yksittäiselle kielelle. Nimi voi olla kieliryhmän nimi.

## Alueiden muotoilut

Samalla kielellä voi olla eri alueilla eri muotoilut. Vaihe formats kirjoittaa kielen jokaisen CLDR:n
lokaalin päivämäärä- ja kellonaikamuodot tiedostoon `region_formats.json`:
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
Esimerkkiä on lyhennetty: muotojen pituudet ovat `full`, `long`, `medium` ja `short`.

- Etsi muotoja ensin kielellä, kirjaimistolla ja alueella (`zh-Hant-HK`), sitten alueella (`en-GB`),
  sitten kirjaimistolla (`zh-Hant`) ja viimeksi pelkällä kielellä (`en`). Todennäköisimmällä alueella
  ei ole CLDR:ssä omaa lokaalia: Yhdysvaltojen muodot ovat lokaalissa `en`.
- Lokaali voi olla toisella kirjaimistolla kuin `default_script`.
- `date_formats` ja `date_numbers` ovat samanlaisia kuin tiedostossa `language_formats.json`, ja
  `time_formats` ja `time_numbers` ovat samaa muotoa.
- Kellonajoissa voi olla erikoisvälejä, kuten kapea sitova välilyönti englannin muodossa `h:mm a`.
- `time_formats` on tyhjä, jos CLDR:ssä on vain kaikkien kielten perimät muodot eikä CLDR luettele
  lokaalia tai sen ylempiä lokaaleja kattavuustasoissaan. Silloin ei tiedetä, ovatko perityt muodot
  oikein.
- Kielellä, jolle CLDR:ssä ei ole muotoja, on tyhjä objekti.

## Kielten omakieliset nimet

Vaihe formats kirjoittaa myös tiedoston `language_names.json`, jossa on jokaisen kielen nimi kielellä
itsellään. Aineistojen muut nimet ovat englanniksi.
```json
{
  "fin": {
    "native_name": "suomi",
    "name_locale": "fi"
  }
}
```

- `native_name` on kirjoitettu niin kuin lauseen keskellä. Monissa kielissä siinä ei ole isoa
  alkukirjainta, joten luettelossa tai valikossa sellainen voi olla tarpeen.
- Nimi on kirjoitettu kielen oletuskirjaimistolla. `name_locale` on CLDR:n lokaali, josta se on, ja se
  valitaan samalla tavalla kuin `date_locale`.
- Molemmat ovat tyhjiä, jos CLDR:ssä ei ole nimeä.

`glfm show` näyttää suunnan, päivämäärien ja kellonaikojen muodot, omakielisen nimen, lainausmerkit ja
monikkomuodot. Ne tulevat aineistosta, tai näistä tiedostoista, jos niitä ei ole aineistossa.
Kellonajat ovat lokaalista `date_locale`. Valitsimella `--json` kenttä `format_locales` luettelee
kentän `region_formats` lokaalit. Näin teet tiedostot ilman putken muita vaiheita, esimerkiksi
ladattua aineistoa varten:
```bash
python3 -m glfm.tools.build_language_formats
```

## Monikkosäännöt

Vaihe formats kirjoittaa myös tiedoston `plural_rules.json`, joka kertoo, mikä sanan muoto kuuluu
millekin luvulle:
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
Esimerkkiä on lyhennetty.

- `cardinal` on määriä varten (1 päivä, 2 päivää) ja `ordinal` järjestystä varten (1. päivä,
  2. päivä). Säännöt ovat [CLDR:n syntaksilla](https://unicode.org/reports/tr35/tr35-numbers.html#Language_Plural_Rules)
  ilman sen esimerkkejä. Muodolla `other` ei ole sääntöä: sitä käytetään, kun mikään muu muoto ei
  sovi.
- `plural_rules` sisältää kielen jokaisen CLDR:n lokaalin, kuten `pt` ja `pt-PT`. `plural_locale` on
  oletuskirjaimiston ja oletusalueen lokaali.
- Jos CLDR:ssä ei ole sääntöjä, `plural_locale` on tyhjä ja `plural_rules` on tyhjä objekti. `ordinal`
  voi olla tyhjä, vaikka `cardinal` ei ole.

`glfm.plurals` valitsee muodon:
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
Anna desimaaliluku tekstinä, koska luvuilla `1` ja `1.0` voi olla eri muoto.

## Lainausmerkit ja välimerkit

Vaihe formats kirjoittaa myös tiedoston `punctuation.json`:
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

- `inner_start` ja `inner_end` ovat lainausta varten, joka on toisen lainauksen sisällä.
- `punctuation_marks` sisältää kielessä tavalliset merkit välilyönnein erotettuina. Ne eivät ole
  käytön mukaisessa järjestyksessä, eikä teksti kerro, miten niitä käytetään.
- `punctuation` sisältää kielen CLDR:n lokaalit, ja `punctuation_locale` on oletuskirjaimiston ja
  oletusalueen lokaali. Lokaali, jolla on samat merkit kuin yleisemmällä, jätetään pois: jos lokaalia
  `fr-BE` ei ole, käytä lokaalia `fr`.
- CLDR antaa yleiset merkit kielille, joilla ei ole omia. Niitä käytetään vain, jos CLDR luettelee
  lokaalin tai sen ylemmät lokaalit kattavuustasoissaan. Muuten `quotation_marks` tai
  `punctuation_marks` on tyhjä, koska merkkejä ei tiedetä.

Valitsimella `--json` komento `glfm show` antaa vain lokaalin `punctuation_locale` merkit.

## Aakkoset

Vaihe formats kirjoittaa myös tiedoston `alphabets.json`:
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
Esimerkkiä on lyhennetty.

- `letters` ovat kirjaimet, joita kielen kirjoittamiseen tarvitaan, ja `other_letters` ovat vieraissa
  sanoissa ja nimissä. Ne ovat pieniä kirjaimia, jos kirjaimistossa on isot ja pienet kirjaimet.
  Kiinassa, japanissa ja koreassa merkkejä on tuhansia.
- `index_letters` ovat aakkosellisen luettelon, kuten osoitekirjan, otsikot.
- Osat on erotettu välilyönnein. Yhdessä osassa voi olla monta merkkiä, kuten unkarin `dzs`. Jaa teksti
  välilyönnin kohdalta (`split(" ")`).
- `alphabets` ja `alphabet_locale` toimivat samoin kuin `punctuation` ja `punctuation_locale`
  [yllä](#lainausmerkit-ja-välimerkit).
- Teksti on tyhjä, jos CLDR:ssä ei ole kirjaimia.

`glfm show` antaa kirjaimet vain valitsimella `--json`, ja vain lokaalin `alphabet_locale` kirjaimet.

## Kirjaimistojen taulukko

Tekstin suunta riippuu kirjaimistosta eikä kielestä: azeria kirjoitetaan latinalaisilla kirjaimilla
vasemmalta oikealle ja arabialaisilla oikealta vasemmalle. Siksi vaihe formats kirjoittaa myös
tiedoston `scripts.json`, jonka avaimet ovat ISO 15924 -koodeja. Käytä sitä kentän `default_script` ja
kentän `written_scripts` muiden kirjaimistojen kanssa:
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

| Kenttä | Sisältö |
| :---- | :---- |
| `direction` | `ltr` tai `rtl`, tai tyhjä, jos CLDR ei tiedä suuntaa |
| `has_case` | Onko kirjaimistossa isot ja pienet kirjaimet |
| `needs_ime` | Tarvitaanko kirjoittamiseen syöttömenetelmä, kuten kiinassa ja japanissa |
| `breaks_between_letters` | Voiko rivi vaihtua minkä tahansa kirjainten välissä, kuten thaissa. Vaikka arvo on epätosi, sanojen välissä ei välttämättä ole välilyöntejä, kuten tiibetissä |

Kolme viimeistä ovat `null`, jos CLDR ei tiedä vastausta. Kirjaimisto, jota ei ole CLDR:ssä, ei ole
tiedostossa.

## Kirjoitetut ja kirjoittamattomat kielet

Tiedoston `unified_languages.json` kenttä `written` kertoo, että kielen kirjaimisto tiedetään. Useimmat
kirjaimistot tulevat CLDR:stä, jossa on todennäköinen kirjaimisto myös kielille, joita ei kirjoiteta.
`writing_status.json` kertoo, kirjoitetaanko kieltä oikeasti:
```bash
python3 -m glfm.tools.build_writing_status
```
Putki tekee tämän vaiheessa writing.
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

- `sil_unwritten` on `true`, jos SIL:n [langtags](https://github.com/silnrsi/langtags) merkitsee kaikki
  kielen tunnisteet kirjoittamattomiksi tai antaa niille kirjaimistokoodin `Zxxx`. `false` tarkoittaa
  vain, ettei merkintää ole, ja `null`, ettei SIL:llä ole kieltä.
- `scripts_in_use` sisältää Googlen
  [LinguaMetan](https://github.com/google-research/url-nlp/tree/main/linguameta) kirjaimistot. Pois on
  jätetty kirjaimistot, jotka Google on vain päätellyt maasta, sekä pelkästään historialliset ja
  translitterointiin käytettävät. Monet kirjaimistot tulevat Wikisanakirjasta. Luettelo on tyhjä, jos
  Google ei tiedä kirjaimistoa.
- `main_script` on kirjaimisto, jonka Google on merkinnyt tärkeimmäksi, tai ainoa kirjaimisto. Jos
  merkintä on monella kirjaimistolla, se on niistä ensimmäinen. Se on tyhjä, jos merkintää ei ole.

| `writing_status` | Milloin |
| :---- | :---- |
| `written` | Googlella on kirjaimisto, eikä SIL merkitse kieltä kirjoittamattomaksi |
| `unwritten` | SIL merkitsee kielen kirjoittamattomaksi, eikä Googlella ole kirjaimistoa |
| tyhjä | Lähteet ovat eri mieltä, kuten esimerkissä, tai kumpikaan ei tiedä |

Kielet, joiden tila on `unwritten`, jätetään pois [kuluttaja-aineistosta](datasets.md#kuluttaja-aineisto).
Tutkimusaineistossa ne ovat mukana. Rakennusvaihe ottaa tästä tiedostosta puuttuvat kirjaimistot
kielille, joiden tila on `written`.

## Valinnaiset lähdetiedostot

`written_languages.json` ja `wiktionary_languages.json` luetaan datakansiosta, jos ne ovat olemassa.
Putki ei tee niitä.

---

[Takaisin sisällysluetteloon](README.md)
