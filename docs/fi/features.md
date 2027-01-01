# Ominaisuudet

- **6 554–7 928 kieltä (datan versio 1.2.0):** Kuluttaja- ja tutkimusaineisto on koottu ISO 639-1/2/3:sta, Glottologista, CLDR:stä ja muista kielitietojen lähteistä.
- **Kaikki data yhdessä tiedostossa:** Kumpikin aineisto on yksi pakattu JSON-tiedosto, jossa ovat myös kielten aakkoset, muotoilut, omakieliset nimet, monikkosäännöt, välimerkit ja sukulaiskielet (katso [liitetyt kentät](data-structure.md#liitetyt-kentät)).
- **ISO 639-5:n kielikunta- ja ryhmäkoodit:** Putki lataa Yhdysvaltain kongressin kirjaston ISO 639-5 -koodiluettelon ja yhdistää kielet siihen Glottologin sukupuun avulla.
- **Tarkistusraportit:** Kummallakin aineistolla on oma tarkistusraporttinsa pakatun tiedoston sisällä. Markdown- ja HTML-raporteissa kerrotaan, ovatko koodit luettelossa, mikä on ISO 639-5:n kattavuus, mitä Glottologin lähdettä käytettiin, mitä metatietojen tarkistuksissa löytyi ja kuinka monella kielellä on sukupuu.
- **Lähimmät kielet (tutkimusaineisto):** URIELissa olevilla kielillä on luettelo rakenteeltaan lähimmistä kielistä. Se perustuu lang2vecin piirteisiin (lauseoppi, äänneoppi, äännevarasto, kielikunta).
- **Tarkat BCP-47-tunnisteet:** Kieli, kirjaimisto ja alue yhdistetään automaattisesti.  
- **Varakieliketjut:** Jokaisen kielen lähimmät sukulaiset lähimmästä alkaen, sukupuun ja kartan mukaan.  
- **Uralilaisten kielten tuki:** Tarkat tiedot suomesta, karjalasta, virosta ja niiden sukulaisista.
- **Tarkistusputki:** Automaattiset tarkistukset ISO-koodeille, BCP-47-tunnisteille, varakielille, sanaluokkatilastoille, Glottologin datalle ja kielten tiedostoille, kummallekin aineistolle.  
- **Keskeytyneen laskennan jatkaminen:** Pitkä lähimpien kielten laskenta jatkuu automaattisesti tallennetusta kohdasta.  
- **Asetusten versiointi:** Tiedostossa `config.toml` on avain `config_version`, joka on erillinen ohjelman versiosta.  
- **Valinnaiset sanaluokkatilastot:** Valitsin `--with-pos` laskee sanaluokkatilastot Wiktextractista (noin 3 Gt).

---

[Takaisin sisällysluetteloon](README.md)
