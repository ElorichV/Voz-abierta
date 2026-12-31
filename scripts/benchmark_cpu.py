"""Benchmark reproducible de rendimiento en CPU para el pipeline de Voz Abierta."""

from __future__ import annotations

import argparse
import json
import os
import platform
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))

from app.config import get_alphabet_spec, load_config
from recognition.predictor import SignPredictor
from recognition.profiles import recognition_profile
from text.buffer import StableTextBuffer


def _rss_mb() -> float:
    import psutil

    return float(psutil.Process(os.getpid()).memory_info().rss) / (1024.0 * 1024.0)


def _hardware_info() -> dict[str, Any]:
    import psutil

    mem = psutil.virtual_memory()
    return {
        "os": platform.platform(),
        "processor": platform.processor() or platform.machine(),
        "cpu_count": os.cpu_count() or 1,
        "ram_total_gb": round(float(mem.total) / (1024.0**3), 2),
        "python": platform.python_version(),
    }


def _format_markdown(report: dict[str, Any]) -> str:
    hw = report["hardware"]
    m = report["metrics"]
    return "\n".join([
        "# Reporte de Línea Base en CPU — Voz Abierta",
        "",
        f"- **Fecha (UTC):** {report['timestamp_utc']}",
        f"- **Alfabeto / Perfil:** `{report['alphabet']}` (modelo listo: `{report['model_ready']}`)",
        f"- **Fuente de cuadros:** `{report['frame_source']}` (`{report['frames_measured']}` medidos, `{report['warmup_frames']}` warmup)",
        "",
        "## Hardware de Referencia",
        "",
        "| Parámetro | Valor |",
        "| :--- | :--- |",
        f"| Sistema Operativo | `{hw['os']}` |",
        f"| Procesador | `{hw['processor']}` |",
        f"| Núcleos lógicos | `{hw['cpu_count']}` |",
        f"| RAM total | `{hw['ram_total_gb']} GB` |",
        f"| Python | `{hw['python']}` |",
        "",
        "## Métricas de Rendimiento (Pipeline Percepción + Inferencia + Buffer)",
        "",
        "| Métrica | Valor |",
        "| :--- | :--- |",
        f"| FPS promedio | **{m['fps_avg']:.2f}** |",
        f"| Latencia media por frame | **{m['frame_ms_avg']:.2f} ms** |",
        f"| Latencia p50 (mediana) | `{m['frame_ms_p50']:.2f} ms` |",
        f"| Latencia p95 | `{m['frame_ms_p95']:.2f} ms` |",
        f"| RAM inicial (RSS) | `{m['rss_start_mb']:.1f} MB` |",
        f"| RAM pico (RSS) | **{m['rss_peak_mb']:.1f} MB** |",
        f"| RAM final (RSS) | `{m['rss_end_mb']:.1f} MB` |",
        "",
    ])


def run_benchmark(
    *,
    frames: int = 40,
    warmup: int = 5,
    alphabet: str = "ASL",
    frame_source: str = "synthetic",
    tracker: Any,
    predictor: Any,
    text_buffer: Any,
    frame_provider: Any,
    json_out: str | Path | None = None,
    md_out: str | Path | None = None,
) -> dict[str, Any]:
    """Ejecuta `warmup + frames` iteraciones midiendo latencia, FPS y RAM RSS."""
    if frames < 1:
        raise ValueError("frames debe ser >= 1")
    if warmup < 0:
        raise ValueError("warmup debe ser >= 0")

    rss_start = _rss_mb()
    rss_peak = rss_start
    latencies_ms: list[float] = []

    total = warmup + frames
    ts_ms = int(time.perf_counter() * 1000)

    for idx in range(total):
        frame = frame_provider()
        ts_ms += 33
        t0 = time.perf_counter()
        perception = tracker.process_frame(frame, timestamp_ms=ts_ms)
        primary = perception.primary_hand
        if primary is not None:
            pred = predictor.predict(primary.landmarks, handedness=primary.handedness)
        else:
            pred = predictor.predict(None)
        text_buffer.update(
            letter=pred.letter,
            confidence=pred.confidence,
            active_gestures=perception.active_gestures,
        )
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        if idx >= warmup:
            latencies_ms.append(elapsed_ms)
            rss_peak = max(rss_peak, _rss_mb())

    rss_end = _rss_mb()
    rss_peak = max(rss_peak, rss_end)
    arr = np.asarray(latencies_ms, dtype=np.float64)
    avg_ms = float(np.mean(arr))
    fps_avg = 1000.0 / avg_ms if avg_ms > 1e-6 else 0.0

    report: dict[str, Any] = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "alphabet": alphabet,
        "model_ready": bool(getattr(predictor, "is_ready", False)),
        "frame_source": frame_source,
        "warmup_frames": int(warmup),
        "frames_measured": int(frames),
        "hardware": _hardware_info(),
        "metrics": {
            "fps_avg": round(fps_avg, 2),
            "frame_ms_avg": round(avg_ms, 2),
            "frame_ms_p50": round(float(np.percentile(arr, 50)), 2),
            "frame_ms_p95": round(float(np.percentile(arr, 95)), 2),
            "rss_start_mb": round(rss_start, 2),
            "rss_peak_mb": round(rss_peak, 2),
            "rss_end_mb": round(rss_end, 2),
        },
    }

    if json_out is not None:
        out_json = Path(json_out)
        out_json.parent.mkdir(parents=True, exist_ok=True)
        out_json.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    if md_out is not None:
        out_md = Path(md_out)
        out_md.parent.mkdir(parents=True, exist_ok=True)
        out_md.write_text(_format_markdown(report), encoding="utf-8")

    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default="config.yaml")
    parser.add_argument("--alphabet", default=None)
    parser.add_argument("--frames", type=int, default=40)
    parser.add_argument("--warmup", type=int, default=5)
    parser.add_argument("--synthetic", action="store_true", help="Usa cuadros sintéticos 640x480 sin cámara.")
    parser.add_argument("--camera", type=int, default=None, help="Índice de webcam si no se usa --synthetic.")
    parser.add_argument("--json-out", default="docs/cpu_benchmark_report.json")
    parser.add_argument("--md-out", default="docs/cpu_benchmark_report.md")
    args = parser.parse_args(argv)

    cfg = load_config(args.config)
    spec = get_alphabet_spec(cfg, args.alphabet)
    rec_cfg = recognition_profile(cfg, spec["code"])
    feat_cfg = cfg.get("features", {})
    txt_cfg = cfg.get("text", {})
    p_cfg = cfg.get("perception", {})

    from perception.mediapipe_tracker import PerceptionTracker

    tracker = PerceptionTracker(
        models_dir=p_cfg.get("models_dir", "models/mediapipe"),
        max_num_hands=int(p_cfg.get("max_num_hands", 2)),
        min_hand_detection_confidence=float(p_cfg.get("min_hand_detection_confidence", 0.55)),
        min_hand_presence_confidence=float(p_cfg.get("min_hand_presence_confidence", 0.55)),
        min_tracking_confidence=float(p_cfg.get("min_tracking_confidence", 0.50)),
        enable_face=bool(p_cfg.get("enable_face", True)),
        enable_pose=bool(p_cfg.get("enable_pose", True)),
        blendshape_thresholds=p_cfg.get("face_blendshape_thresholds"),
    )
    predictor = SignPredictor(
        static_model_path=rec_cfg["model_path"],
        dynamic_model_path=rec_cfg["dynamic_model_path"],
        alphabet=spec["code"],
        canonical_hand=feat_cfg.get("canonical_hand", "Right"),
        dynamic_window_frames=int(feat_cfg.get("dynamic_window_frames", 25)),
        dynamic_min_motion=float(feat_cfg.get("dynamic_min_motion", 0.08)),
    )
    text_buffer = StableTextBuffer(
        stability_frames=int(txt_cfg.get("stability_frames", 12)),
        confidence_threshold=float(txt_cfg.get("confidence_threshold", 0.70)),
        release_frames=int(txt_cfg.get("release_frames", 4)),
        control_gesture_hold_frames=int(txt_cfg.get("control_gesture_hold_frames", 20)),
        gestures_config=txt_cfg.get("gestures"),
    )

    use_synthetic = bool(args.synthetic or args.camera is None)
    camera = None
    try:
        if use_synthetic:
            synth_frame = np.zeros((480, 640, 3), dtype=np.uint8)
            frame_provider = lambda: synth_frame
            source_label = "synthetic_640x480"
        else:
            from capture.camera import CameraStream

            c_cfg = cfg.get("camera", {})
            camera = CameraStream(
                device_index=args.camera,
                width=int(c_cfg.get("width", 640)),
                height=int(c_cfg.get("height", 480)),
                fps=int(c_cfg.get("fps", 30)),
                use_dshow_on_windows=bool(c_cfg.get("use_dshow_on_windows", True)),
                mirror_display=bool(c_cfg.get("mirror_display", True)),
            )
            camera.open()
            frame_provider = camera.read
            source_label = f"camera_{args.camera}"

        report = run_benchmark(
            frames=args.frames,
            warmup=args.warmup,
            alphabet=spec["code"],
            frame_source=source_label,
            tracker=tracker,
            predictor=predictor,
            text_buffer=text_buffer,
            frame_provider=frame_provider,
            json_out=args.json_out,
            md_out=args.md_out,
        )
    finally:
        tracker.close()
        if camera is not None:
            camera.close()

    m = report["metrics"]
    print(
        f"[BENCHMARK CPU] {m['fps_avg']:.2f} FPS | "
        f"avg {m['frame_ms_avg']:.2f} ms | p95 {m['frame_ms_p95']:.2f} ms | "
        f"RAM pico {m['rss_peak_mb']:.1f} MB -> {args.json_out}, {args.md_out}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
