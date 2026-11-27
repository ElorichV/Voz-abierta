# Plan Maestro de 4 Meses (Diciembre – Marzo) — Tesis "Voz Abierta" (LSM)

> **Estrategia Central**:
> - **Mes 1 (Diciembre — Ingeniería y Herramientas de Campo)**: Dejar el demo 100% funcional, estable y presentable; conseguir apoyos de **Firecrawl** y **ElevenLabs**; y construir el **Modo Estudio Comunitario** para que asociaciones de LSM e intérpretes puedan grabar landmarks y validar señas sin tocar código.
> - **Meses 2, 3 y 4 (Enero, Febrero y Marzo — Co-diseño con Asociaciones de LSM + Tesis Lista)**: Tres meses completos iterando con personas sordas e intérpretes certificados de LSM para entrenar la IA con datos reales, corregir animaciones del avatar, correr experimentos científicos y cerrar la tesis antes de que la universidad la pida.

---

## Mapa General (16 Semanas)

| Mes | Periodo | Objetivo Principal | Entregable Verificable |
|---|---|---|---|
| **Mes 1** | **Diciembre** (Sem 1–4) | **Demo blindado + Firecrawl + ElevenLabs + Modo Asociación** | App lista para llevar en laptop a una asociación de LSM (captura por voluntario + revisión de avatar + voz Pro/local) |
| **Mes 2** | **Enero** (Sem 5–8) | **Primer ciclo con Asociación LSM: captura real y re-entrenamiento** | Dataset LSM multi-usuario (sin video), modelo LSM real evaluado con `GroupKFold`, primeras correcciones de señas |
| **Mes 3** | **Febrero** (Sem 9–12) | **Segundo ciclo con Intérpretes: pulido del Avatar 3D y señas de aula** | 30+ señas de aula y abecedario LSM aprobados por intérpretes, avatar optimizado (GLB ligero), voz fluida en aula |
| **Mes 4** | **Marzo** (Sem 13–16) | **Evaluación formal, redacción final y defensa lista** | Experimentos reproducibles, tesis completa en PDF, tag `v1.0-defensa` y presentación ensayada |

---

## MES 1 (DICIEMBRE) — Demo Funcional, APIs (Firecrawl + ElevenLabs) y Modo Asociación

### Semana 1 (Inicio de Diciembre): Base en verde, separación ASL/LSM y gestión de apoyos
- [ ] **Código base limpio**: Confirmar mejoras WebGL de `avatar/web/js/viewer.js`, corregir `test_ensure_recognition_ready_returns_false_when_loader_fails` (100% `pytest` en verde).
- [ ] **Separación explícita ASL vs. LSM**: Mostrar badge visible *"Modo Demo (ASL)"* vs *"Modo Tesis (LSM)"* y refactorizar `recognition/trainer.py` para exigir `user_id` + `session_id` y usar `GroupKFold` (nunca evaluar con los datos de entrenamiento).
- [ ] **Solicitudes enviadas**:
  - Enviar al creador de Firecrawl: `docs/Firecrawl_Academic_Grant_Proposal_Voz_Abierta_LSM.pdf`.
  - Enviar por Discord / Impact Program a ElevenLabs: `docs/ElevenLabs_Impact_Grant_Proposal_Voz_Abierta_LSM.pdf`.
- [ ] **Tesis**: Correr investigación inicial de marco teórico (INEGI, CONADIS, SEP y estado del arte 2020–2026).

### Semana 2 (Mediados de Diciembre): Integración Firecrawl + Importador de bancos LSM
- [ ] **Catálogo SQLite con procedencia (`data/corpus_lsm.db`)**: Campos `termino`, `glosa`, `categoria`, `descripcion_movimiento`, `media_urls`, `fuente`, `url_origen`, `licencia`, `estado` (`extraido | pendiente_revision | aprobado | rechazado`), `revisor`, `notas_interprete`, `version`.
- [ ] **Módulo `avatar/ingest_firecrawl.py`**: Piloto con caché local (sin re-scrapear URLs repetidas) sobre portales públicos de LSM + ingesta local de *"Manos con Voz"* con `avatar/ingest_pdf.py`.
- [ ] **Módulo `recognition/import_external_dataset.py`**: Importar bancos abiertos de LSM (Kaggle / Roboflow / GIFs / MP4) convirtiéndolos offline con MediaPipe a landmarks normalizados.

### Semana 3 (Diciembre): Voz Pro (ElevenLabs + fallback local) y confirmación segura
- [ ] **Proveedores intercambiables en `speech/`**:
  - `LocalSpeechProvider` (funciona 100% sin internet).
  - `ElevenLabsSpeechProvider` (clave solo en backend, `Flash v2.5` con streaming hacia el navegador, cola acotada, cancelación y fallback automático).
- [ ] **UX de confirmación**: El alumno ve/edita el texto reconocido y confirma antes de hablar (cero consumo en letras parciales; indicador visible de estado de voz y consentimiento de nube).

### Semana 4 (Cierre de Diciembre): Modo "Estudio Comunitario" para Asociaciones de LSM
- [ ] **Módulo web/local sin terminal (`frontend/` + API en `avatar/server.py`)** diseñado para llevar en laptop a una asociación:
  1. **Pestaña "Aportar señas (Entrenar IA)"**:
     - Registro con pseudónimo anónimo (`participante_01`, mano dominante, casilla de consentimiento de privacidad: *"Solo se guardan puntos numéricos, nunca video"*).
     - Selector visual de letra/seña LSM con barra de progreso y botón "Grabar lote" + botón "Re-entrenar y probar ahora".
  2. **Pestaña "Revisar Avatar (Intérpretes)"**:
     - Reproduce cada seña del catálogo en el avatar 3D.
     - Botones de dictamen: **Aprobada en LSM**, **Comprensible con ajustes**, **Incorrecta** + campo de comentario del intérprete guardado directo en SQLite (`revisor`, `notas_interprete`).
- [ ] **Primer contacto con 2–3 asociaciones de LSM / intérpretes** (con tu demo ya funcionando de principio a fin) para agendar sesiones de Enero a Marzo.

---

## MES 2 (ENERO) — Primer Ciclo con Asociaciones: Dataset Real LSM y Modelo Base

### Semana 5: Primer taller presencial/remoto con Asociación de LSM (Captura Fase 1)
- [ ] **Sesión guiada de captura**: 5–8 voluntarios usando el **Modo Estudio Comunitario** para capturar las 21 letras estáticas y 6 dinámicas (`J, K, Ñ, Q, X, Z`) de LSM con variación real de manos, ángulos e iluminación.
- [ ] **Respaldo y auditoría**: Verificar que cada muestra tiene `user_id` y `session_id`, cero PII y cero videos guardados.

### Semana 6: Entrenamiento LSM real y análisis de confusiones
- [ ] **Benchmark científico en `trainer.py`**: Evaluar `KNN`, `MLP` y `RandomForest` con `GroupKFold` por participante (probando el modelo sobre personas que nunca vio durante el entrenamiento).
- [ ] **Identificar pares críticos** (`M/N/T/S/A/E`, `U/V/R`, `G/H`) y planear capturas dirigidas en la siguiente visita.
- [ ] **Tesis (Escritura)**: Redactar **Capítulo 1 (Planteamiento del problema y objetivos)** y **Capítulo 2 (Marco teórico y estado del arte)**.

### Semana 7: Captura de 20–30 señas léxicas de aula (Fase 2 dinámica)
- [ ] **Co-diseño del vocabulario prioritario de aula** junto con intérpretes (ej. *hola, buenos días, gracias, pregunta, repetir, no entiendo, permiso, tarea, examen, ayuda, sí, no, despacio, maestro, alumno*).
- [ ] **Captura de secuencias dinámicas** (ventanas de 25–30 frames de manos + pose de brazos) con varios voluntarios.

### Semana 8: Primera ronda de dictamen del Avatar 3D con intérpretes
- [ ] **Sesión de revisión en la pestaña "Revisar Avatar"**: Los intérpretes evalúan las 25–30 señas núcleo de aula y dejan notas precisas en SQLite (orientación de palma, punto de contacto, expresión facial).
- [ ] **Clasificación de hallazgos**: Separar qué señas se arreglan ajustando parámetros en `avatar/lexicon.py` / `handshapes.py` y cuáles requieren clips dedicados en Blender.

---

## MES 3 (FEBRERO) — Pulido con Intérpretes, Optimización 3D y Pruebas de Aula

### Semana 9: Refinamiento de animaciones del Avatar 3D según dictamen de intérpretes
- [ ] **Corrección de señas clave**: Aplicar las correcciones de orientación, dedos y rasgos no manuales (cejas/boca) en las 25–30 señas núcleo; crear clips en Blender para las 5–8 señas más complejas.
- [ ] **Segunda ronda de validación rápida** con los intérpretes para elevar el porcentaje de señas en estado `aprobado`.

### Semana 10: Perfilado y optimización medida del Avatar 3D
- [ ] **Benchmark WebGL reproducible** (`renderer.info`, Chrome DevTools, FPS con MediaPipe simultáneo, RAM/VRAM).
- [ ] **Perfil ligero + variante optimizada del `.glb`**: Reducir geometría solo en cabello y ropa (preservando manos y rostro), pausar render en pestaña oculta y verificar con `tests/avatar_viewer.browser.js`.

### Semana 11: Prueba piloto bidireccional en escenario de aula real (o simulado con la asociación)
- [ ] **Dinámica Maestro ↔ Alumno**: Probar 3–5 diálogos completos de aula usando reconocimiento LSM -> confirmación -> voz **ElevenLabs Flash v2.5** y español del maestro -> **Avatar 3D LSM**.
- [ ] **Medición de campo**: Registrar fallos reales de iluminación, tiempos de espera percibidos, falsas detecciones y sugerencias de usuarios sordos.

### Semana 12: Cierre de ingeniería (`Feature Freeze`) + Capítulo 3
- [ ] **Ajustes finales post-piloto** y congelación de funcionalidades (`v1.0-candidato`).
- [ ] **Verificación total**: 100% `pytest`, prueba WebGL y prueba de modo 100% offline desconectando Wi-Fi.
- [ ] **Tesis (Escritura)**: Redactar **Capítulo 3 (Arquitectura, privacidad, modo comunitario y optimización)**.

---

## MES 4 (MARZO) — Experimentación Final, Manuscrito Completo y Defensa Blindada

### Semana 13: Experimentos formales de tesis (Reproducibles)
- [ ] **Experimento 1 (IA LSM)**: Accuracy, Macro-F1 y matriz de confusión con `GroupKFold` por sujeto (estático + dinámico + efecto de data augmentation).
- [ ] **Experimento 2 (Latencia y Voz)**: FPS en CPU y tiempo hasta audio audible comparando `LocalSpeechProvider` vs `ElevenLabs Flash v2.5`.
- [ ] **Experimento 3 (Avatar 3D)**: Comparativa *Antes vs. Después* en FPS, `drawCalls`, peso del `.glb` y memoria.
- [ ] **Experimento 4 (Validación Humana)**: Tasa de aprobación de señas por intérpretes LSM + puntaje SUS (*System Usability Scale*) con participantes.

### Semana 14: Redacción de Capítulos 4 y 5 + Cierre de Tesis
- [ ] **Capítulo 4 (Resultados)** con gráficas y tablas generadas directo desde los reportes JSON del repositorio.
- [ ] **Capítulo 5 (Discusión, limitaciones, ética y trabajo futuro)** incluyendo el agradecimiento y resultados con las asociaciones de LSM, Firecrawl y ElevenLabs.
- [ ] **Revisión bibliográfica y apéndices** (consentimiento informado, licencias de fuentes, manual de despliegue).

### Semana 15: Revisión con Coordinador / Asesor + Kit de Defensa
- [ ] **Presentación previa al coordinador de carrera ejecutiva** (con el manuscrito ya armado y demo en vivo) para afinar formato institucional.
- [ ] **Tag `v1.0-defensa`** en GitHub + videos de respaldo offline de cada módulo.

### Semana 16: Diapositivas ejecutivas y ensayos cronometrados
- [ ] **Deck de defensa (12–15 láminas)** centrado en impacto social, evidencia con la comunidad LSM, arquitectura *local-first* y métricas duras.
- [ ] **3 ensayos cronometrados** (15–20 min + ronda de preguntas de sinodales).
- [ ] **Estado final**: En cuanto la universidad pida la tesis, entregas el documento, defiendes con demo real validada por comunidad LSM y cierras tu titulación sin estrés.
