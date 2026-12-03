# Patristic Text Archive: An open access digital archive of antique Christian texts

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.4066796.svg)](https://doi.org/10.5281/zenodo.4066796)

This is the data repository for all texts in the [Patristic Text Archive](https://pta.bbaw.de).

All texts and metadata are distributed according to [Capitains](https://capitains.org) guidelines and encoded according to the [Patristic Text Archive Schema](https://github.com/PatristicTextArchive/Schema).

The original files are stored in the folder **data**. In the folder **analyzed**, a version of each TEI file in **data** is stored, which has been either only automatically tokenized or *automatically* tokenized and linguistically analyzed; information on the used models can be found in the header of each file. The files in **analyzed** are used for search and dictionary lookup at <https://pta.bbaw.de>. 

LICENSE: The individual files are licensed by different Creative Commons Licenses. The respective license is mentioned in the header of each file.


This repository is work in progress. Please file issues with the texts [here](https://github.com/PatristicTextArchive/pta_data/issues).

## Dapytains / DTS layout

- `pta.xml` is the root collection (authors → works → editions/witnesses) used by [Dapytains](https://github.com/distributed-text-services/MyDapytains) and the CLLG HookTest. It is generated: `python scripts/build_collections.py`.
- Citation schemes are declared with `citeStructure` in each file (`refsDecl n="default"`), derived from the former `cRefPattern`: `python scripts/refs_to_citestructure.py data`.
- Authors are identified by their [Biblissima](https://data.biblissima.fr) authority id (via Wikidata P11493) in `authors.tsv`; fall-back `urn:cts:pta:pta####`.
- Modern-language translations (`deu`, `eng`, …, `*Bibex`) and the English commentary `pta0200.pta001.pta-com1` are not part of the catalog.
- A weekly workflow merges `PatristicTextArchive/pta_data`, regenerates all of the above and opens a PR (`.github/workflows/sync-upstream.yml`).
