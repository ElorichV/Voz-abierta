# Firecrawl Academic & Open-Accessibility Grant Proposal
**Project**: *Voz Abierta — Bidirectional Mexican Sign Language (LSM) Classroom Assistant*  
**Repository**: https://github.com/ElorichV/Tesis  
**Domain**: Assistive AI / Computer Vision / Educational Accessibility (Higher Education Thesis)

---

## 1. Executive Summary & Social Problem
In Mexico, over **2.3 million people** live with hearing disabilities (INEGI Census), yet fewer than **500 certified Mexican Sign Language (LSM) interpreters** exist nationwide. In classrooms, deaf students face a dual barrier:
1. **Student -> Teacher**: Teachers and peers do not understand LSM finger-spelling or lexical signs.
2. **Teacher -> Student**: Spoken explanations and technical terminology lack real-time LSM interpretation.

**Voz Abierta** is an open-source, privacy-first bidirectional prototype:
- **Camera -> Landmarks -> Text -> Speech**: Uses MediaPipe 3D hand/face/pose landmarks locally on CPU (never sending raw user video to the cloud) to recognize signs and synthesize speech.
- **Text/Speech -> 3D Rigged LSM Avatar**: Translates spoken/written Spanish into Mexican Sign Language glosses animated on a 54-bone 3D WebGL avatar (`avatar/kinematics.py`, `avatar/lexicon.py`).

### Why We Need Firecrawl
Unlike American Sign Language (ASL), **Mexican Sign Language (LSM) lacks a unified, machine-readable dataset**. Institutional dictionaries, regional variations, and educational glossaries are scattered across dynamic government portals, university repositories, JS-heavy web encyclopedias, and scattered multimedia pages (CONADIS, SEP, DIF, IPN, UNAM, SpreadTheSign, Handspeak, Lifeprint).

We are building an **offline, human-verified Sign Language Knowledge & Media Corpus Pipeline** powered by **Firecrawl (`/v2/map`, `/v2/scrape`, `/v2/extract`, `/v2/search`)** to turn fragmented public LSM web resources into a structured, provenance-tracked multimodal dataset (term, gloss, movement description, handshape ID, image/GIF/video reference URL, institution, license, and interpreter validation status).

---

## 2. Technical Architecture: How Firecrawl Integrates into *Voz Abierta*

Firecrawl operates strictly **offline during corpus ingestion and curation** (never inside the real-time classroom loop), feeding a local SQLite + JSON staging catalog (`avatar/data/lexicon_staging.json`) before human interpreter approval:

```text
[Authorized LSM & Sign Portals]
   │  (SEP, CONADIS, UNAM, IPN, SpreadTheSign-MX, Academic Repos)
   ▼
[1. Discovery: Firecrawl /v2/map & /v2/search]
   │  Discovers sign entry URLs, regional glossaries, and public PDFs/media pages
   ▼
[2. Structured Extraction: Firecrawl /v2/scrape (formats: ["markdown", "json"])]
   │  Extracts structured schema:
   │  { term, gloss, category, movement_description, handshape,
   │    media_urls (gif/mp4/png), source_url, institution, license }
   ▼
[3. Vision-to-Kinematics Bootstrapping (Local MediaPipe Batch)]
   │  Downloads referenced GIFs/videos/images -> runs MediaPipe offline
   │  -> extracts 3D hand/arm keyframe trajectories for the 54-bone avatar
   ▼
[4. Human-in-the-Loop Validation Gate]
   │  Status: "extracted" -> "pending_review" -> "approved_by_interpreter"
   ▼
[5. Production Classroom Lexicon (avatar/data/lexicon_lsm.json)]
```

---

## 3. Target Data Sources & Credit / Cost Breakdown

We follow Firecrawl's billing structure carefully:
- **`/v2/map`**: 1 credit per sitemap/domain discovery call.
- **`/v2/search`**: 2 credits per 10 search results (+ scrape cost if hydrated).
- **`/v2/scrape` (Markdown/HTML)**: 1 credit per page.
- **`/v2/scrape` with JSON Schema extraction (`formats: ["json"]`)**: ~5 credits per page (1 base + 4 LLM structured extraction).
- **`/v2/scrape` on hosted institutional PDFs**: 1 credit per PDF page.

### Detailed Estimate by Phase

| Phase | Target Sources & Task | Estimated Pages / Calls | Credits per Unit | Subtotal Credits |
|---|---|---|---|---|
| **Phase 1: Domain Mapping & Discovery** | Map & search Mexican and international sign portals (`spreadthesign.com/es.mx`, SEP Educación Especial, CONADIS, UNAM, IPN, academic thesis portals) | 150 `/map` calls + 500 `/search` queries | 1–2 credits | **1,150** |
| **Phase 2: Core LSM Lexical Scraping (Markdown + Media URLs)** | Scrape ~6,000 sign entry pages across multilingual/regional sign encyclopedias (extracting gloss, Spanish term, usage notes, and `.mp4`/`.gif`/`.png` reference URLs) | 6,000 pages × 2 passes (initial + schema refinement) | 1 credit / page | **12,000** |
| **Phase 3: Schema-Guided JSON Extraction (`formats: ["json"]`)** | Extract normalized kinematic attributes (dominant/non-dominant handshape, contact point, movement vector, facial non-manual markers) on 3,500 rich sign pages | 3,500 pages | 5 credits / page | **17,500** |
| **Phase 4: Institutional PDF & Glossary Ingestion** | Crawl and parse remote government & educational LSM glossaries (DIF, SEP, state academies, STEM glossaries) | ~2,500 PDF pages | 1 credit / page | **2,500** |
| **Phase 5: Incremental Change Detection & Re-runs** | Validation re-scrapes, handling pagination/JS actions, and testing edge cases during thesis evaluation | ~3,850 buffer credits | 1–5 credits | **3,850** |
| **TOTAL PROJECT BUDGET** | **Complete Multimodal LSM Thesis Corpus (~6,000+ documented signs)** | — | — | **37,000 credits** |

---

## 4. Budget Tiers (Equivalent Dollar Value)

To give total transparency on what our request represents in Firecrawl resources:

| Tier | Scope Covered | Total Credits | Approx. Commercial Equivalent |
|---|---|---|---|
| **Minimum Viable Pilot (Student Tier)** | Core 1,500 classroom LSM signs + 2 institutional glossaries | **10,000 – 15,000 credits** | **~$16 – $30 USD** (Hobby Plan range) |
| **Recommended Thesis Grant (Full LSM Corpus)** | Complete 6,000-sign multimodal LSM dataset + JSON kinematic extraction + STEM classroom glossaries | **35,000 – 50,000 credits** | **~$55 – $83 USD** (< 1 month of Standard Plan) |
| **Extended Multi-Dialect Benchmark** | Full LSM + ASL/LSE cross-lingual comparison + automated periodic refresh | **100,000 credits** | **~$83 USD** (1 month Standard Plan) |

---

## 5. Commitments & Deliverables Back to Firecrawl
1. **Open-Source Attribution & Case Study**: Prominent attribution in the repository (`README.md`, `frontend/fuentes.html`, and the published thesis document) showcasing how Firecrawl powers assistive AI datasets for low-resource sign languages.
2. **Reproducible Firecrawl Pipeline Module (`avatar/ingest_firecrawl.py`)**: Clean, open-source reference implementation using Firecrawl v2 (`scrape` + JSON schema + local caching + deduplication) that other researchers can reuse.
3. **Zero Abuse / Strict Caching**: Content-addressed local SQLite/JSON cache so no URL is ever scraped twice unnecessarily.
