# Pikaopas

## 1. Asenna
```bash
pip install glfm
```

## 2. Hae data

Valitse toinen näistä. Valmiin aineiston lataaminen ei tarvitse valinnaista lisäosaa `data`.

Vaihtoehto A: lataa valmis data (suositus)
```bash
python3 -m glfm.download                    # kuluttaja-aineisto (1 104,3 kt versiossa 1.2.0)
python3 -m glfm.download --tier research    # tutkimusaineisto (2 528,4 kt versiossa 1.2.0)
```
Vaihtoehto B: rakenna data lähteistä (hidas, tarvitsee verkkoyhteyden)
```bash
pip install "glfm[data]"
python3 -m glfm.run_full_pipeline
```
Jos haluat ladata vain ISO 639:n ja Glottologin lähteet etkä rakentaa aineistoja, käytä
valitsinta `--only generate glottolog`.

## 3. Rakenna aineistot itse (valinnainen)

Lähimpien kielten laskenta tarvitsee lisäosan `data`.

```bash
python3 -m glfm.run_full_pipeline --matrix-chunk-size 16 --checkpoint-interval 100
```

Valitsimista kerrotaan kohdassa
[Muistin käyttö ja tallennuskohdat](nearest-languages.md#muistin-käyttö-ja-tallennuskohdat).

## 4. Lue data Pythonilla

```python
import gzip, json
from pathlib import Path

cache = Path.home() / ".local/share/glfm"
with gzip.open(cache / "languages_top20.json.gz", "rt") as f:
    languages = json.load(f)

fin = languages["fin"]
print(fin["bcp47"])                  # fi-Latn-FI
print(fin["family"])                 # Uralic
print(fin["glottocode"])             # finn1318
print(fin["related_languages"][:5])  # 5 lähintä sukulaista
```

> Julkaistussa datassa, jonka versio on 1.2.0, ei ole [liitettyjä kenttiä](data-structure.md#liitetyt-kentät),
> kuten `related_languages` ja `region_language`. Itse rakentamassasi datassa ne ovat.

## Seuraavaksi

- [Kuluttaja- ja tutkimusaineisto](datasets.md)
- [Datan rakenne](data-structure.md)
- [Sanaluokkatilastot](pos-statistics.md)

---

[Takaisin sisällysluetteloon](README.md)
