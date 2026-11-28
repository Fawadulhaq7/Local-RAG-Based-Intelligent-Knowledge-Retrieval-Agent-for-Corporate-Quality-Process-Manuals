# Corpus sources

All documents were downloaded from the official publisher sites below into `data/raw/`
on 28 Nov 2026. PDFs are not committed to Git (see `.gitignore`).

Checked after download: every file is a real text PDF (no scanned pages).
Total: **13 files, 332 pages, about 114,000 words**.

| # | File name | Title | Publisher, year | Pages | Words | URL |
|---|---|---|---|---|---|---|
| 1 | `FDA_21CFR211_2025.pdf` | 21 CFR Part 211: Current Good Manufacturing Practice for Finished Pharmaceuticals | US Govt (govinfo), CFR edition of 1 Apr 2025 | 23 | 14,841 | https://www.govinfo.gov/content/pkg/CFR-2025-title21-vol4/pdf/CFR-2025-title21-vol4-part211.pdf |
| 2 | `FDA_QualitySystemsApproach_2006.pdf` | Quality Systems Approach to Pharmaceutical CGMP Regulations | FDA guidance, 2006 | 32 | 10,631 | https://www.fda.gov/media/71023/download |
| 3 | `FDA_OOS_2022.pdf` | Investigating Out-of-Specification (OOS) Test Results for Pharmaceutical Production | FDA guidance, May 2022 | 17 | 6,652 | https://www.fda.gov/media/158416/download |
| 4 | `FDA_DataIntegrity_QA_2018.pdf` | Data Integrity and Compliance With Drug CGMP: Questions and Answers | FDA guidance, Dec 2018 | 17 | 5,934 | https://www.fda.gov/media/119267/download |
| 5 | `FDA_ProcessValidation_2011.pdf` | Process Validation: General Principles and Practices | FDA guidance, 2011 | 22 | 8,064 | https://www.fda.gov/media/71021/download |
| 6 | `ICH_Q10_PQS_2009.pdf` | Q10 Pharmaceutical Quality System | ICH guideline, FDA edition, 2009 | 22 | 5,784 | https://www.fda.gov/media/71553/download |
| 7 | `ICH_Q9R1_QRM_2023.pdf` | Q9(R1) Quality Risk Management | ICH guideline, FDA edition, 2023 | 34 | 10,156 | https://www.fda.gov/media/167721/download |
| 8 | `ICH_Q7_API_GMP_2016.pdf` | Q7 Good Manufacturing Practice Guidance for Active Pharmaceutical Ingredients | ICH guideline, FDA edition, 2016 | 58 | 18,600 | https://www.fda.gov/media/71518/download |
| 9 | `EU_GMP_Ch1_PQS_2013.pdf` | EudraLex Vol. 4, Part I, Chapter 1: Pharmaceutical Quality System | European Commission, 2013 | 8 | 2,482 | https://health.ec.europa.eu/system/files/2016-11/vol4-chap1_2013-01_en_0.pdf |
| 10 | `EU_GMP_Ch4_Documentation_2011.pdf` | EudraLex Vol. 4, Part I, Chapter 4: Documentation | European Commission, 2011 | 9 | 2,972 | https://health.ec.europa.eu/system/files/2016-11/chapter4_01-2011_en_0.pdf |
| 11 | `EU_GMP_Annex11_CompSys_2011.pdf` | EudraLex Vol. 4, Annex 11: Computerised Systems | European Commission, 2011 | 5 | 1,602 | https://health.ec.europa.eu/system/files/2016-11/annex11_01-2011_en_0.pdf |
| 12 | `WHO_TRS986_A2_GMP_2014.pdf` | WHO GMP for pharmaceutical products: main principles (TRS 986, Annex 2) | WHO, 2014 | 60 | 19,008 | https://cdn.who.int/media/docs/default-source/medicines/norms-and-standards/guidelines/inspections/trs986annex2.pdf |
| 13 | `WHO_TRS1033_A4_DataIntegrity_2021.pdf` | WHO Guideline on data integrity (TRS 1033, Annex 4) | WHO, 2021 | 25 | 8,125 | https://cdn.who.int/media/docs/default-source/medicines/norms-and-standards/guidelines/inspections/trs1033-annex4-guideline-on-data-integrity.pdf |

Files 9 to 11 come from one source (EU GMP), so the corpus is 10 sources in 13 files.

## Reuse terms

| Publisher | Terms | Fine for this project? |
|---|---|---|
| FDA and US CFR | US government works, public domain in the US | Yes |
| ICH (Q7, Q9, Q10) | ICH copyright; reuse allowed with acknowledgement of ICH | Yes, cite ICH |
| European Commission | Reuse allowed with acknowledgement (Commission Decision 2011/833/EU) | Yes, cite the Commission |
| WHO | Check the notice inside each PDF. Newer WHO documents use CC BY-NC-SA 3.0 IGO (non-commercial) | Yes for a course. Do not redistribute the PDFs; review again before any commercial use |

## Notes

- Not used: ISO 9001 and ISO 13485 (copyrighted standards).
- Not used: the new 21 CFR 820 (QMSR, effective 2 Feb 2026). The 2026 CFR edition was not yet on govinfo, and the rule mostly points to ISO 13485, which cannot be included.
- EU Chapter 4 and Annex 11 are the 2011 versions still in force. Revisions and a new Annex 22 on AI were in draft as of Nov 2026.
- Deliberate overlap: data integrity appears in the FDA Q&A, WHO TRS 1033, EU Chapter 4 and Annex 11. Quality systems and CAPA appear in Q10, the FDA 2006 guidance and EU Chapter 1. This makes "which document?" retrieval harder and more realistic.
- `FDA_QualitySystemsApproach_2006.pdf` prints a harmless MuPDF warning ("No default Layer config") when opened. The text extracts normally.
- `WHO_TRS986_A2_GMP_2014.pdf` has one near-empty page (probably a blank or title page). Check it during ingestion.
