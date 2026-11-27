# ElevenLabs Impact & Academic Accessibility Request
**Project**: *Voz Abierta — Open-Source Bidirectional Mexican Sign Language (LSM) Classroom Assistant*  
**Repository**: https://github.com/ElorichV/Tesis  
**Region**: Mexico | **Target Language**: Mexican Spanish (`es-MX`) & Mexican Sign Language (LSM)

---

## 1. Short Message for ElevenLabs Discord (Ready to Paste)

> Hi ElevenLabs team! 👋 I'm a Software Engineering thesis student in Mexico building **Voz Abierta** (https://github.com/ElorichV/Tesis), an open-source, real-time bidirectional classroom assistant for Deaf students who use **Mexican Sign Language (LSM)**:
> - **Sign -> Speech**: Local MediaPipe 3D landmarks on CPU (raw video never leaves the device) -> confirmed Spanish text -> natural Mexican Spanish TTS.
> - **Speech/Text -> 3D LSM Avatar**: Spanish classroom speech translated into glosses animated on a 54-bone 3D WebGL avatar.
>
> Over the next **3–4 months (Dec–Mar)**, we are partnering with local Mexican Sign Language associations and certified interpreters to co-train and validate the prototype in real classroom scenarios. Because Mexico has 2.3M+ people with hearing disabilities and <500 certified LSM interpreters, natural, low-latency Mexican Spanish voice synthesis (`Flash v2.5` / streaming) is critical so Deaf students feel truly represented when speaking to teachers and peers.
>
> Would it be possible to apply for **ElevenLabs Impact Program / Pro API access for 3–4 months** for this public open-source thesis? We would gladly credit ElevenLabs prominently in the app UI, GitHub repository, thesis publication, and public demo videos (alongside Firecrawl, who is supporting our offline LSM glossary curation), and share anonymized latency/accessibility benchmarks back with the team. I have a 1-page proposal PDF ready if helpful!

---

## 2. Formal 1-Page Grant Proposal (Email / Impact Application)

### Executive Summary
In Mexico, over **2.3 million people** live with hearing disabilities (INEGI), yet fewer than **500 certified Mexican Sign Language (LSM) interpreters** serve the entire country. Deaf students frequently abandon higher education because teachers and classmates cannot understand LSM, and robotic offline TTS voices fail to convey clear, dignified spoken communication in noisy classrooms.

**Voz Abierta** is a public, MIT-licensed bidirectional classroom assistant designed to run on standard laptops:
1. **Privacy-First Computer Vision**: All camera processing runs locally via MediaPipe (`HandLandmarker`, `FaceLandmarker` with blendshapes, `PoseLandmarker`). **Raw video is never recorded or transmitted.**
2. **Human-Confirmed Speech Output**: Recognized sign sequences are reviewed and explicitly confirmed by the signer before any text is sent to ElevenLabs (zero character waste on partial letters or typos).
3. **3-Month Community Co-Design (Jan–Mar)**: We are dedicating three full months to live workshops with Mexican Sign Language associations and certified interpreters to co-train the LSM recognition model and validate 3D avatar animations.

### Estimated API Usage & Resource Request (4-Month Pilot: Dec – Mar)

| Stage | Activity & Participants | Volume Calculation | Estimated Characters |
|---|---|---|---|
| **Month 1 (Dec): Engineering & Demo Integration** | Backend streaming integration (`ElevenLabsSpeechProvider`), timeout/fallback QA, latency benchmarking (`Flash v2.5` vs `Multilingual v2`) | ~300 test sentences × 80 chars | **24,000 chars** |
| **Months 2–3 (Jan–Feb): LSM Association Co-Training & Workshops** | 15 Deaf participants & interpreters × 25 confirmed messages/session × 80 chars × 8 workshop sessions | 15 × 25 × 80 × 8 | **240,000 chars** |
| **Month 4 (Mar): Classroom Evaluation & Public Thesis Defense** | 10 evaluation participants × 30 messages × 80 chars × 4 sessions + public demo recordings | 10 × 30 × 80 × 4 + 40k demo | **136,000 chars** |
| **TOTAL 4-MONTH NEED** | **Pro Tier API access for 4 months (Dec–Mar)** | **~100,000 chars/month average** | **~400,000 chars total** |

*Note: Using **ElevenLabs Flash v2.5** (0.5 credits/character), 400,000 characters corresponds to ~200,000 credits across 4 months — comfortably covered by a **Pro / Creator Impact Grant** for 4 months.*

### Technical Safeguards & Architectural Responsibility
- **Backend-only API Key**: `ELEVENLABS_API_KEY` stays strictly server-side; never exposed in browser JS.
- **Explicit Consent & Editable Confirmation**: Text is only sent to ElevenLabs after user confirmation and explicit cloud-audio consent.
- **Bounded Queue, Cancellation & Offline Fallback**: If network or quota is unavailable, the system seamlessly switches to `LocalSpeechProvider` so classroom communication never breaks.
- **Public Attribution & Open Benchmarks**: ElevenLabs will receive visible credit in the live app (`frontend/fuentes.html`), GitHub repository (`README.md`), public demo videos, and published thesis, plus an anonymized accessibility & latency benchmark comparing `Flash v2.5` against local TTS in Mexican Spanish.
