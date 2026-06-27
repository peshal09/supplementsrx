# Data Attribution & Licensing

This project's corpus (built by `Code/build_open_corpus.py`) is assembled from open sources:

## Wikipedia
Article text is retrieved via the Wikimedia API and is licensed under
**Creative Commons Attribution-ShareAlike 4.0 (CC BY-SA 4.0)**.
- Source: https://en.wikipedia.org
- License: https://creativecommons.org/licenses/by-sa/4.0/
- Each document chunk stores its source article in its `id` field
  (e.g., `Source: Wikipedia-Creatine-Overview-0`).
- Per CC BY-SA, derivative use must attribute Wikipedia and share alike.

## PubMed / NCBI E-utilities
Research abstracts are retrieved via the NCBI Entrez E-utilities.
- Source: https://pubmed.ncbi.nlm.nih.gov
- PubMed abstracts produced by U.S. federal employees are generally in the
  **public domain**; individual abstracts may carry the copyright of their
  publisher. Abstracts here are used for research/educational retrieval and
  each chunk references its PMID (e.g., `Source: PubMed-99999-Abstract-0`).
- NCBI usage policy: https://www.ncbi.nlm.nih.gov/home/about/policies/

## Reddit (r/Supplements)
Community discussion text collected for this project.
User-generated content; used for research/educational purposes only.

## Excluded: Natural Medicines (NatMedPro)
The proprietary Natural Medicines database used in an earlier version of this
project is **NOT included** in this repository and must not be redistributed.
