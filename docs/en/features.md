# Features

- **6,554–7,928 Languages (version 1.2.0 of the data):** Consumer and research datasets are consolidated from ISO 639-1/2/3, Glottolog, CLDR, and other language metadata.
- **ISO 639-5 Family and Group Codes:** The full pipeline loads the LOC ISO 639-5 code list and maps languages through their Glottolog classification lineage.
- **Audit Reports:** Markdown and HTML reports include code-list membership, ISO 639-5 coverage, Glottolog source selection, metadata checks, and lineage coverage.
- **Nearest Language Neighbors (research dataset):** Languages covered by URIEL include typologically nearest languages based on lang2vec features (syntax, phonology, inventory, family).
- **Accurate BCP-47 Tags:** Language, script, and region combined automatically.  
- **Fallback Chains:** The nearest relatives of each language, the nearest first, from the family tree and the map.  
- **Uralic (including Finno-Ugric) Support:** Detailed mapping for Finnish, Karelian, Estonian, and related languages.
- **Validation Pipeline:** Full automated checks for ISO consistency, BCP-47 compliance, fallback correctness, POS stats, and Glottolog data.  
- **Checkpoint/Resume Support:** Long-running nearest-language computations can be resumed automatically from a checkpoint.  
- **Config Versioning:** `config.toml` carries a `config_version` key, separate from the package version.  
- **Optional POS Statistics:** Compute POS statistics from Wiktextract (~3 GB) with `--with-pos`.

---

[Back to the table of contents](README.md)
