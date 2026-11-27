"""Genera el PDF de propuesta para ElevenLabs Impact / Discord usando PyMuPDF."""

from __future__ import annotations

from pathlib import Path
import pymupdf

HTML_CONTENT = """<!DOCTYPE html>
<html>
<head>
<style>
  body { font-family: Helvetica, Arial, sans-serif; color: #1e293b; line-height: 1.42; font-size: 10.1pt; }
  h1 { color: #0f172a; font-size: 17pt; margin-bottom: 4pt; border-bottom: 2px solid #2563eb; padding-bottom: 4pt; }
  h2 { color: #1d4ed8; font-size: 12.2pt; margin-top: 11pt; margin-bottom: 4pt; }
  p { margin-top: 3pt; margin-bottom: 5pt; }
  ul { margin-top: 3pt; margin-bottom: 6pt; }
  li { margin-bottom: 3pt; }
  .subtitle { color: #475569; font-size: 9.6pt; margin-bottom: 8pt; }
  table { width: 100%; border-collapse: collapse; margin-top: 6pt; margin-bottom: 8pt; font-size: 9pt; }
  th { background-color: #dbeafe; color: #1e3a8a; text-align: left; padding: 5pt; border: 1px solid #93c5fd; }
  td { padding: 5pt; border: 1px solid #cbd5e1; vertical-align: top; }
  .box { background-color: #eff6ff; border: 1px solid #93c5fd; padding: 8pt; margin-top: 8pt; }
</style>
</head>
<body>
  <h1>ElevenLabs Impact &amp; Academic Grant Proposal: Voz Abierta (LSM)</h1>
  <p class="subtitle"><b>Project:</b> Voz Abierta &mdash; Open-Source Bidirectional Mexican Sign Language (LSM) Classroom Assistant<br>
  <b>Repository:</b> https://github.com/ElorichV/Tesis (MIT License) | <b>Target Language:</b> Mexican Spanish (es-MX) &amp; LSM</p>

  <h2>1. Social Mission &amp; Classroom Problem</h2>
  <p>In Mexico, over <b>2.3 million people</b> live with hearing disabilities (INEGI), yet fewer than <b>500 certified Mexican Sign Language (LSM) interpreters</b> exist nationwide. <b>Voz Abierta</b> is an open-source, local-first bidirectional classroom assistant:</p>
  <ul>
    <li><b>Sign-to-Speech (Student to Teacher):</b> Camera video is processed strictly locally on CPU using MediaPipe 3D hand, face, and arm pose landmarks. Raw video never leaves the laptop. Confirmed Spanish phrases are synthesized aloud so Deaf students can communicate naturally with teachers and peers.</li>
    <li><b>Speech/Text-to-LSM Avatar (Teacher to Student):</b> Spoken or typed Spanish is translated into Mexican Sign Language glosses animated on a 54-bone 3D WebGL avatar.</li>
  </ul>
  <p><b>Why ElevenLabs Matters:</b> Natural, expressive, low-latency Mexican Spanish voices (<code>Flash v2.5</code> / streaming) allow Deaf students to feel genuinely represented in classroom conversations instead of relying on robotic offline synthesizers.</p>

  <h2>2. Four-Month Community Co-Design Plan (December &ndash; March)</h2>
  <ul>
    <li><b>Month 1 (December):</b> Finalize the core classroom demo, integrate <code>ElevenLabsSpeechProvider</code> (backend-only API key, streaming playback in browser, explicit confirmation before synthesis, automatic offline fallback), and deploy our community data-collection tool.</li>
    <li><b>Months 2&ndash;4 (January &ndash; March):</b> Collaborate directly with <b>Mexican Sign Language associations and certified interpreters</b> to collect consented landmark datasets, refine LSM sign accuracy, validate 3D avatar animations, and run formal classroom usability &amp; latency evaluations.</li>
  </ul>

  <h2>3. Transparent 4-Month Usage &amp; Credit Estimate</h2>
  <table>
    <tr>
      <th>Period</th>
      <th>Activity &amp; Participants</th>
      <th>Formula</th>
      <th>Characters</th>
    </tr>
    <tr>
      <td><b>Month 1 (Dec)</b></td>
      <td>API integration, streaming QA, latency benchmark (<code>Flash v2.5</code> vs <code>Multilingual v2</code>)</td>
      <td>300 test phrases &times; 80 chars</td>
      <td><b>24,000</b></td>
    </tr>
    <tr>
      <td><b>Months 2&ndash;3 (Jan&ndash;Feb)</b></td>
      <td>Co-training workshops with LSM associations (15 participants, 8 sessions)</td>
      <td>15 &times; 25 msgs &times; 80 chars &times; 8</td>
      <td><b>240,000</b></td>
    </tr>
    <tr>
      <td><b>Month 4 (Mar)</b></td>
      <td>Formal thesis classroom evaluation (10 participants, 4 sessions) + public demos</td>
      <td>10 &times; 30 &times; 80 &times; 4 + 40k demos</td>
      <td><b>136,000</b></td>
    </tr>
    <tr>
      <td colspan="3"><b>TOTAL 4-MONTH ESTIMATE (~200k credits on Flash v2.5 / ~400k on Multilingual v2)</b></td>
      <td><b>400,000 chars</b></td>
    </tr>
  </table>

  <div class="box">
    <b>Request &amp; Safeguards:</b><br>
    &bull; <b>Ask:</b> ElevenLabs <b>Pro API access (Impact / Academic Grant)</b> for 4 months (Dec&ndash;Mar) to cover ~100,000 characters/month across engineering, LSM association workshops, and public thesis defense.<br>
    &bull; <b>Responsible API Usage:</b> Synthesis runs <i>only</i> after explicit signer confirmation (never on partial letters), with strict timeouts, cancellation, and offline local fallback.<br>
    &bull; <b>Public Attribution:</b> Prominent credit to ElevenLabs (alongside Firecrawl) in the live web app, GitHub README, open-source demo videos, thesis publication, and anonymized Mexican Spanish TTS latency/accessibility benchmarks.
  </div>
</body>
</html>
"""


def main() -> None:
    out_path = Path("docs/ElevenLabs_Impact_Grant_Proposal_Voz_Abierta_LSM.pdf")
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
