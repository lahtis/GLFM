# Pikaopas

## 1. Asenna
Ubuntussa:
```bash
sudo add-apt-repository ppa:lahtis/glfm
sudo apt update
sudo apt install glfm
```
Katso Debian ja PyPI sivulta [Asennus](installation.md#asennus). Datan luonti
(alla oleva vaihtoehto B) tarvitsee PyPI:n version.

## 2. Hae data

Valitse toinen näistä. Valmiin aineiston lataaminen ei tarvitse valinnaista lisäosaa `data`.

Vaihtoehto A: lataa valmis data (suositus)
```bash
python3 -m glfm.download --install                    # kuluttaja-aineisto (1 893,5 kt versiossa 3.0.3)
python3 -m glfm.download --install --tier research    # tutkimusaineisto (4 126,9 kt versiossa 3.0.3)
```
Vaihtoehto B: rakenna data lähteistä (hidas, tarvitsee verkkoyhteyden)
```bash
pip install glfm
python3 -m glfm.run_full_pipeline
```
Jos haluat ladata vain ISO 639:n ja Glottologin lähteet etkä rakentaa aineistoja, käytä
valitsinta `--only generate glottolog`.

## 3. Rakenna aineistot itse (valinnainen)

Vaihtoehdon B putken voi ajaa uudelleen milloin tahansa. Jos ajo keskeytyy, jatka samasta
vaiheesta:

```bash
glfm pipeline --continue
```

Vaiheista kerrotaan sivulla [Putken yleiskuva](pipeline.md).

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

## Seuraavaksi

- [Kuluttaja- ja tutkimusaineisto](datasets.md)
- [Datan rakenne](data-structure.md)
- [Sanaluokkatilastot](pos-statistics.md)

---

[Takaisin sisällysluetteloon](README.md)
