# SLSA-alkuperätodistus

Alkuperätodistus on allekirjoitettu tiedosto, joka kertoo, mistä commitista paketti on rakennettu.
Se on valinnainen: todistusta ei tehdä, ellet pyydä sitä.

Työnkulku `.github/workflows/generator-generic-ossf-slsa3-publish.yml` toimii GitHubissa. Se
rakentaa Python-paketin julkaisun tagista, allekirjoittaa todistuksen ja lisää molemmat GitHubin
julkaisuun.

## Käyttöönotto

Yhtä julkaisua varten aja työnkulku sen tagista. Julkaisun on oltava jo GitHubissa.
```bash
gh workflow run generator-generic-ossf-slsa3-publish.yml --repo lahtis/GLFM --ref TAG
```

Jos haluat todistuksen jokaiseen julkaisuun, aseta koodivaraston muuttuja. Kun poistat sen,
todistuksia ei enää tehdä.
```bash
gh variable set SLSA_PROVENANCE --repo lahtis/GLFM --body true
```

## Mitä todistus kattaa

- Todistus koskee vain niitä pakettitiedostoja, jotka työnkulku on rakentanut. Samasta commitista
  muualla rakennetun paketin tarkistussumma voi olla toinen. Jos haluat todistuksen PyPI:n
  käyttäjille, vie PyPI:hin julkaisun tiedostot.
- Aineistoja todistus ei kata, koska niitä ei rakenneta GitHubissa.

## Paketin tarkistaminen

Ohjelmalla [slsa-verifier](https://github.com/slsa-framework/slsa-verifier):
```bash
slsa-verifier verify-artifact PACKAGE_FILE --provenance-path multiple.intoto.jsonl --source-uri github.com/lahtis/GLFM --source-tag TAG
```

---

[Takaisin sisällysluetteloon](README.md)
