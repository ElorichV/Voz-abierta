# Reporte de Línea Base en CPU — Voz Abierta

- **Fecha (UTC):** 2026-12-31T03:32:05+00:00
- **Alfabeto / Perfil:** `ASL` (modelo listo: `True`)
- **Fuente de cuadros:** `synthetic_640x480` (`40` medidos, `5` warmup)

## Hardware de Referencia

| Parámetro | Valor |
| :--- | :--- |
| Sistema Operativo | `Windows-10-10.0.26300-SP0` |
| Procesador | `Intel64 Family 6 Model 140 Stepping 1, GenuineIntel` |
| Núcleos lógicos | `8` |
| RAM total | `15.66 GB` |
| Python | `3.11.17` |

## Métricas de Rendimiento (Pipeline Percepción + Inferencia + Buffer)

| Métrica | Valor |
| :--- | :--- |
| FPS promedio | **13.55** |
| Latencia media por frame | **73.83 ms** |
| Latencia p50 (mediana) | `65.18 ms` |
| Latencia p95 | `140.59 ms` |
| RAM inicial (RSS) | `350.3 MB` |
| RAM pico (RSS) | **358.7 MB** |
| RAM final (RSS) | `358.7 MB` |
