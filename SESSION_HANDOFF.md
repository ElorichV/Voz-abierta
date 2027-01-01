# Session Handoff

**Last session**: 2026-11-27 01:46
**Project**: Voz Abierta (LSM Thesis) — `c:\Proyectos\Tesis`
**Branch/repo**: `main` @ `bde8929` (`ElorichV/Voz-abierta`) | Private mirror @ `878cb58` (`ElorichV/Tesis-Privado`)

## Current state
Weeks 1 and 2 of `docs/PLAN_TESIS_16_SEMANAS.md` are merged, verified (`61 passed` in `pytest`), and pushed to both repos. Local research lives privately in `tesis_privado/` (including `CONAPRED_ManosConVoz_2011.pdf`, INEGI/LGIPD PDFs, 9 arXiv papers, `MARCO_TEORICO_Y_METODOLOGIA_TESIS.md`, and `cuaderno_investigacion_lsm.ipynb`). Weekly sync task `\VozAbierta_Sync_TesisPrivado` is active in Windows Task Scheduler (Sundays 20:00).

## What's next
- [ ] Run local ingestion of `tesis_privado/fuentes/CONAPRED_ManosConVoz_2011.pdf` via `scripts/load_lsm_databases.py --pdf` (0 Firecrawl credits).
- [ ] Run small local Firecrawl pilot (`--mode markdown --max-credits 300`) with local `.env` (user has 11,020 credits).
- [ ] Send grant PDFs (`docs/Firecrawl_...pdf`, `docs/ElevenLabs_...pdf`) and add Janet & Giovanna to `ElorichV/Tesis-Privado`.
- [ ] Start Week 3: `SpeechProvider` refactor (`LocalSpeechProvider` + `ElevenLabsSpeechProvider` with browser streaming, confirmation before speaking, and offline fallback).
- [ ] Start Week 4: Community Studio UI tabs in `frontend/` for Jan–Mar LSM association workshops.

## Blockers / notes
- Never commit `.env` or API keys to either repo; keep `tesis_privado/` ignored in public repo.
- User's secondary Devin Cloud account has no GitHub App link; use HTTPS `git clone` + `git format-patch origin/main` when delegating to Devin Cloud.

## Key files touched
- `docs/PLAN_TESIS_16_SEMANAS.md` — 4-month thesis roadmap.
- `docs/Firecrawl_Academic_Grant_Proposal_Voz_Abierta_LSM.pdf` & `docs/ElevenLabs_Impact_Grant_Proposal_Voz_Abierta_LSM.pdf` — sponsor proposals.
- `scripts/load_lsm_databases.py` — cross-platform temp dir fix (`bde8929`).
- `C:\Proyectos\Tesis-Privado\sync_privado.ps1` & `README_PRIVADO_TEMPLATE.md` — weekly private sync & reviewer guide.
