"""Genera el PDF de propuesta para el creador de Firecrawl usando PyMuPDF."""

from __future__ import annotations

from pathlib import Path
import pymupdf

HTML_CONTENT = """<!DOCTYPE html>
<html>
<head>
<style>
  body { font-family: Helvetica, Arial, sans-serif; color: #1e293b; line-height: 1.42; font-size: 10.2pt; }
  h1 { color: #0f172a; font-size: 17pt; margin-bottom: 4pt; border-bottom: 2px solid #ea580c; padding-bottom: 4pt; }
  h2 { color: #c2410c; font-size: 12.5pt; margin-top: 11pt; margin-bottom: 4pt; }
  p { margin-top: 3pt; margin-bottom: 5pt; }
  ul { margin-top: 3pt; margin-bottom: 6pt; }
  li { margin-bottom: 3pt; }
  .subtitle { color: #475569; font-size: 9.8pt; margin-bottom: 8pt; }
  table { width: 100%; border-collapse: collapse; margin-top: 6pt; margin-bottom: 8pt; font-size: 9pt; }
  th { background-color: #fed7aa; color: #7c2d12; text-align: left; padding: 5pt; border: 1px solid #fdba74; }
  td { padding: 5pt; border: 1px solid #cbd5e1; vertical-align: top; }
  .box { background-color: #fff7ed; border: 1px solid #fdba74; padding: 8pt; margin-top: 8pt; }
</style>
</head>
<body>
  <h1>Firecrawl Academic Grant Proposal: Voz Abierta (LSM)</h1>
  <p class="subtitle"><b>Project:</b> Voz Abierta &mdash; Bidirectional Mexican Sign Language (LSM) Classroom Assistant<br>
  <b>Repository:</b> https://github.com/ElorichV/Tesis | <b>Category:</b> Assistive AI &amp; Educational Accessibility Thesis</p>

  <h2>1. Problem Statement &amp; Why Firecrawl is Essential</h2>
  <p>In Mexico, over <b>2.3 million people</b> live with hearing disabilities (INEGI), yet fewer than <b>500 certified Mexican Sign Language (LSM) interpreters</b> exist nationwide. <b>Voz Abierta</b> is an open-source, local-first classroom assistant combining:</p>
  <ul>
    <li><b>Sign-to-Speech (Student to Teacher):</b> Local MediaPipe 3D hand, face, and arm pose landmarks on CPU converted into text and speech without sending raw user video to external servers.</li>
    <li><b>Text/Speech-to-LSM Avatar (Teacher to Student):</b> A 54-bone 3D WebGL avatar that translates Spanish classroom sentences into Mexican Sign Language glosses and skeletal animations.</li>
  </ul>
  <p><b>The Data Bottleneck:</b> Unlike ASL, Mexican Sign Language lacks a unified machine-readable dataset. Official glossaries, regional variants, and visual references (GIFs, MP4s, illustrations, and movement descriptions) are fragmented across JavaScript-heavy web portals, university repositories, and government PDFs (CONADIS, SEP, DIF, UNAM, IPN, SpreadTheSign-MX).</p>

  <h2>2. Firecrawl Architecture (Offline Ingestion &amp; Provenance Pipeline)</h2>
  <p>Firecrawl operates strictly offline in our data engineering pipeline (<code>avatar/ingest_firecrawl.py</code>) to build a provenance-tracked, human-verified LSM corpus:</p>
  <ul>
    <li><b>Step 1 &mdash; Discovery (<code>/v2/map</code> &amp; <code>/v2/search</code>):</b> Map authorized sign language portals and discover public academic LSM glossaries.</li>
    <li><b>Step 2 &mdash; Structured Scraping (<code>/v2/scrape</code> with <code>formats: ["markdown", "json"]</code>):</b> Extract normalized sign records: <code>{term, gloss, category, movement_description, dominant_handshape, non_manual_markers, media_urls, source_url, institution, license}</code>.</li>
    <li><b>Step 3 &mdash; Offline MediaPipe Kinematic Extraction:</b> Public GIF/video/image references discovered by Firecrawl are processed locally with MediaPipe to extract 3D skeletal trajectories for the 54-bone avatar.</li>
    <li><b>Step 4 &mdash; Human Validation Gate:</b> Extracted records enter a SQLite/JSON staging catalog as <code>pending_review</code> until validated by an LSM interpreter.</li>
  </ul>

  <h2>3. Credit &amp; Cost Breakdown</h2>
  <table>
    <tr>
      <th>Phase</th>
      <th>Operation &amp; Target Sources</th>
      <th>Volume</th>
      <th>Unit Rate</th>
      <th>Credits</th>
    </tr>
    <tr>
      <td><b>1. Discovery</b></td>
      <td><code>/v2/map</code> &amp; <code>/v2/search</code> across Mexican &amp; academic sign portals</td>
      <td>150 maps + 500 searches</td>
      <td>1&ndash;2 cr</td>
      <td><b>1,150</b></td>
    </tr>
    <tr>
      <td><b>2. Core Scrape</b></td>
      <td><code>/v2/scrape</code> (Markdown + media URLs) on ~6,000 sign entry pages (2 passes)</td>
      <td>12,000 page scrapes</td>
      <td>1 cr / page</td>
      <td><b>12,000</b></td>
    </tr>
    <tr>
      <td><b>3. JSON Schema</b></td>
      <td><code>/v2/scrape</code> with JSON LLM extraction for kinematic attributes</td>
      <td>3,500 rich sign pages</td>
      <td>5 cr / page</td>
      <td><b>17,500</b></td>
    </tr>
    <tr>
      <td><b>4. Remote PDFs</b></td>
      <td>Institutional LSM glossaries (SEP, CONADIS, DIF, STEM dictionaries)</td>
      <td>2,500 PDF pages</td>
      <td>1 cr / page</td>
      <td><b>2,500</b></td>
    </tr>
    <tr>
      <td><b>5. Buffer / QA</b></td>
      <td>Pagination, JS wait actions, and thesis benchmark re-runs (with local cache)</td>
      <td>QA &amp; evaluation buffer</td>
      <td>1&ndash;5 cr</td>
      <td><b>3,850</b></td>
    </tr>
    <tr>
      <td colspan="4"><b>TOTAL RECOMMENDED THESIS GRANT</b></td>
      <td><b>37,000 cr</b></td>
    </tr>
  </table>

  <div class="box">
    <b>Grant Tiers &amp; Commercial Equivalent:</b><br>
    &bull; <b>Pilot Tier (15,000 credits | ~$25 USD value):</b> Covers 1,500 core classroom LSM signs + 2 institutional PDFs.<br>
    &bull; <b>Full Thesis Tier (37,000&ndash;50,000 credits | ~$60&ndash;$83 USD value):</b> Covers the full 6,000-sign multimodal LSM corpus + JSON kinematic schema extraction.<br>
    &bull; <b>Deliverables to Firecrawl:</b> Open-source <code>ingest_firecrawl.py</code> reference pipeline, strict content-addressed caching (zero duplicate scrapes), and full citation in the repository and published thesis.
  </div>
</body>
</html>
"""


def main() -> None:
    out_path = Path("docs/Firecrawl_Academic_Grant_Proposal_Voz_Abierta_LSM.pdf")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    story = pymupdf.Story(html=HTML_CONTENT)
    writer = pymupdf.DocumentWriter(str(out_path))
    mediabox = pymupdf.paper_rect("letter")
    where = mediabox + (36, 36, -36, -36)
    more = True
    while more:
        device = writer.begin_page(mediabox)
        more, _ = story.place(where)
        story.draw(device)
        writer.end_page()
    writer.close()
    print(f"PDF generado: {out_path.resolve()} ({out_path.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
