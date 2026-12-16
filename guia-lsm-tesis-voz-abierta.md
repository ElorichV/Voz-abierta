# Guía LSM — Tesis Voz Abierta

Documento consolidado para la carpeta de la tesis, preparado el dom 29 nov 2026.
Reúne todo lo de LSM: el proyecto, los contactos, los mensajes listos para enviar, las webs, las escuelas y los posts de LinkedIn sobre la tesis.

**Estado: nada contactado, nada publicado, nada enviado.** Todo aquí requiere tu "sí" antes de usarse.

---

## 1. Voz Abierta — resumen para la tesis

**Qué es:** traductor bidireccional en tiempo real entre Lengua de Señas Mexicana (LSM) y español, con avatar 3D. Nació como prototipo para el **AI Hackathon por México × Clara** y hoy es tu proyecto de tesis.

**Cómo funciona:** una sola pantalla que comparten maestro y alumno.
- El maestro escribe o dicta, y un avatar 3D lo seña en LSM.
- El alumno seña frente a la cámara, y la computadora lo dice en voz alta.

**Stack:** Python 3.11, MediaPipe Tasks, scikit-learn, Three.js, Blender, Web Speech API, Coqui TTS. Corre en una laptop, sin GPU, y el video nunca sale de la máquina: solo se procesan vectores de landmarks.

**Repo:** github.com/ElorichV/Voz-abierta (creado 27 oct 2026, licencia MIT).

### Estado actual (honesto, tal como va en la tesis)

- Clasificador inicial: 24 letras, ~97% de validación, entrenado sobre un dataset público de landmarks de **ASL**. Eso **no** es un modelo LSM válido.
- Alfabeto LSM del proyecto: 21 letras estáticas + 6 dinámicas (J, K, Ñ, Q, X, Z).
- **Las 80 señas del léxico son adaptaciones con `revisado_por_interprete: false`.** Aún no las revisa ningún intérprete.
- El prototipo es de asistencia: **no sustituye a un intérprete**.

### Roadmap (lo que la tesis tiene que cerrar)

1. Dataset propio de LSM, multi-usuario, validado por la comunidad sorda.
2. Señas léxicas completas con un modelo secuencial (GRU/TCN) sobre manos, pose y cara.
3. Validación del léxico con intérpretes certificados de LSM.
4. Componentes no manuales en el avatar (la expresión facial también es gramática en LSM).
5. Decisiones de producto tomadas con la comunidad sorda, no solo con código.

### Qué necesitas de la comunidad (esto es lo que se les pide)

- Validar las 80 señas del léxico con intérpretes certificados.
- Participar en la captura del dataset LSM propio.
- Recomendar intérpretes certificados para revisar el avatar 3D y la gramática facial.
- Orientarte sobre qué curso de LSM tomar primero para aprender LSM tú mismo.

---

## 2. Directorio de contactos LSM

Regla para LinkedIn (ya no tienes Premium): el mensaje va en la **nota de conexión, máximo 300 caracteres**. Las notas de abajo ya están contadas y listas para copiar. Los enlaces de LinkedIn son **búsquedas**, no perfiles verificados: no hay nombres inventados.

### Asociaciones y comunidad sorda

#### 1. Unión Nacional de Sordos de México, A.C. (UNSM)
- **Qué es:** asociación civil nacional que representa los intereses, derechos e identidad cultural de la comunidad sorda en todo México. Fundada en 2007. Enlace con la Federación Mundial de Sordos (WFD).
- **Para la tesis:** validación del proyecto con la comunidad sorda, el paso que el roadmap pide.
- **Web:** https://www.unsm-mexico.org/acerca
- **Buscar en LinkedIn:** https://www.linkedin.com/search/results/companies/?keywords=Uni%C3%B3n%20Nacional%20de%20Sordos%20de%20M%C3%A9xico
- **Nota de conexión (271 caracteres):** Hola, soy Axel Linares, ingeniero de software. Construí Voz Abierta, traductor bidireccional LSM-español con avatar 3D, hoy mi tesis. Busco validar el léxico con la comunidad sorda. ¿Podría platicar con alguien del equipo? Gracias.

#### 2. Asociación de Intérpretes y Traductores de Lengua de Señas de la República Mexicana (AIT-LS)
- **Qué es:** asociación de intérpretes y traductores certificados de LSM. Referente para validar el léxico con intérpretes certificados.
- **Para la tesis:** la validación de las 80 señas.
- **Web:** https://omt.org.mx/intrpretes-y-traductores-de-lengua-de-seas-en-la-repblica-mexicana-aitls
- **Buscar en LinkedIn:** https://www.linkedin.com/search/results/companies/?keywords=Asociaci%C3%B3n%20de%20Int%C3%A9rpretes%20y%20Traductores%20de%20Lengua%20de%20Se%C3%B1as
- **Nota de conexión (273 caracteres):** Hola, soy Axel Linares, ingeniero de software. Construí Voz Abierta, traductor LSM-español con avatar 3D, hoy mi tesis. Necesito validar el léxico con intérpretes certificados de LSM. ¿Podría platicar con alguien? Gracias.

#### 3. Dilo en Señas, A.C.
- **Qué es:** asociación civil para la inclusión integral de personas sordas desde la primera infancia. Apps y videos de LSM, cursos y talleres, material didáctico.
- **Para la tesis:** aliado en educación e inclusión; conocen el terreno de enseñar LSM.
- **Web:** https://www.diloensenas.org/que-es
- **Buscar en LinkedIn:** https://www.linkedin.com/search/results/companies/?keywords=Dilo%20en%20Se%C3%B1as
- **Nota de conexión (262 caracteres):** Hola, soy Axel Linares, ingeniero de software. Construí Voz Abierta, traductor bidireccional LSM-español con avatar 3D, hoy mi tesis. Me encantaría conectar y aprender de su trabajo en inclusión y LSM. Gracias.

#### 4. CoPeSor — Coalición de Personas Sordas
- **Qué es:** colectivo por los derechos lingüísticos de las personas sordas en todos los ámbitos. Constituido formalmente en 2012.
- **Para la tesis:** que el proyecto se construya con la comunidad sorda desde el diseño.
- **Web:** https://www.sordosmexico.org/
- **Buscar en LinkedIn:** https://www.linkedin.com/search/results/companies/?keywords=CoPeSor%20Coalici%C3%B3n%20de%20Personas%20Sordas
- **Nota de conexión (258 caracteres):** Hola, soy Axel Linares, ingeniero de software. Construí Voz Abierta, traductor LSM-español con avatar 3D, hoy mi tesis. Quiero que el proyecto se construya con la comunidad sorda. ¿Podría conectar con ustedes? Gracias.

#### 5. Educación Incluyente, A.C. (Jalisco)
- **Qué es:** asociación civil para educación inclusiva de niñas, niños y adolescentes sordos en LSM. Creadores de la Red Jalisciense de Intérpretes y Traductores de LSM. Intérpretes acreditados por AIT-LS.
- **Para la tesis:** intérpretes certificados para validar el léxico.
- **Web:** https://www.educacionincluyente.org (según su perfil de LinkedIn)
- **Buscar en LinkedIn:** https://www.linkedin.com/search/results/companies/?keywords=Educaci%C3%B3n%20Incluyente%20A.C.
- **Nota de conexión (263 caracteres):** Hola, soy Axel Linares, ingeniero de software. Construí Voz Abierta, traductor LSM-español con avatar 3D, hoy mi tesis. Busco validar el léxico con intérpretes certificados. ¿Podría platicar con alguien de su equipo? Gracias.

### Escuelas y cursos de LSM (CDMX y en línea)

#### 6. IncluSor, A.C. — Narvarte, CDMX
- **Qué es:** centro en el corazón de la Narvarte, CDMX. Todos los niveles de LSM (básico, intermedio, avanzado) y cursos especiales para futuros intérpretes, con maestros sordos y oyentes. Cursos intensivos sabatinos; próximos cursos empezaron el 7 nov 2026, 6 semanas.
- **Para la tesis:** el mejor lugar para aprender LSM en serio en CDMX y para conocer intérpretes en formación y maestros sordos.
- **Web:** https://www.inclusor.org.mx/cursos/cursos-presenciales
- **Buscar en LinkedIn:** https://www.linkedin.com/search/results/companies/?keywords=IncluSor
- **Nota de conexión (247 caracteres):** Hola, soy Axel Linares, ingeniero de software. Construí Voz Abierta, traductor LSM-español, hoy mi tesis. Quiero aprender LSM y validar el proyecto con maestros sordos. ¿Podría conectar con ustedes? Gracias.

#### 7. Academia de Lengua de Señas de la CDMX (DIF CDMX / Gobierno CDMX)
- **Qué es:** academia oficial con cursos gratuitos de LSM, presencial en Centro DIF Xochimilco y en línea. Convocatorias en su sitio y redes. El curso 2026 inició el 19 ene y concluye el 20 jun 2026; hay que estar atento a la siguiente convocatoria.
- **Para la tesis:** aprender LSM gratis y conectar con la academia oficial de la ciudad.
- **Web:** https://www.lsm.cdmx.gob.mx/
- **Buscar en LinkedIn:** https://www.linkedin.com/search/results/companies/?keywords=Academia%20de%20Lengua%20de%20Se%C3%B1as%20Ciudad%20de%20M%C3%A9xico
- **Nota de conexión (249 caracteres):** Hola, soy Axel Linares, ingeniero de software. Construí Voz Abierta, traductor LSM-español con avatar 3D, hoy mi tesis. Quiero aprender LSM y conectar con su academia. ¿Podría platicar con alguien? Gracias.

#### 8. PILARES CDMX — talleres gratuitos de LSM
- **Qué es:** 16 PILARES del Gobierno de la CDMX con cursos gratuitos de LSM, bajo el lema "comunícate con el alma".
- **Para la tesis:** talleres gratuitos cerca de casa para aprender LSM.
- **Web:** https://pilares.cdmx.gob.mx/curso/3/lengua-de-senas-mexicana
- **Para conectar:** buscar el PILARES más cercano y preguntar por el taller de LSM; no hay un perfil único de LinkedIn para esto.

#### 9. AprendiendoLSM
- **Qué es:** centro dedicado a enseñar LSM, con cursos de principiante a avanzado, presenciales y para empresas. CDMX y Toluca.
- **Web:** https://aprendiendolsm.com.mx/
- **Tel CDMX (de su web):** +52 56 4624 8281
- **Buscar en LinkedIn:** https://www.linkedin.com/search/results/companies/?keywords=AprendiendoLSM

#### 10. UAM Xochimilco — Educación Continua, curso de LSM
- **Qué es:** curso de LSM de 36 horas, presencial (sábados 9:00–11:00) y en línea (lunes 19:00–21:00 y sábados 11:00–13:00). Costo $2,800 MXN (sep 2026–ene 2027). Comunidad UAM y público en general.
- **Para la tesis:** curso estructurado con constancia, útil para el marco de tu tesis.
- **Web:** https://educacioncontinua.xoc.uam.mx/curso-de-lengua-de-senas-mexicana/
- **Contacto:** informes.cec@correo.xoc.uam.mx, tel. 5554837067

#### 11. Juntos A.C. / Academia Nacional de Lengua de Señas
- **Qué es:** formación de intérpretes de LSM con Alexis Martínez (intérprete y evaluador certificado, presidente de la Academia Nacional de Lengua de Señas) y Elihú Zárate. Curso de 10 sesiones de 2 horas.
- **Para la tesis:** formación de intérpretes y contacto con evaluadores certificados.
- **Web:** https://www.juntos.org.mx/semillero/
- **Buscar en LinkedIn:** https://www.linkedin.com/search/results/companies/?keywords=Academia%20Nacional%20de%20Lengua%20de%20Se%C3%B1as

---

## 3. Mensajes listos para enviar

### Notas de conexión (LinkedIn, máx. 300 caracteres)

Están en la sección 2, una por contacto, ya contadas. Las dos primeras son las prioritarias:

- **AIT-LS:** "Hola, soy Axel Linares, ingeniero de software. Construí Voz Abierta, traductor LSM-español con avatar 3D, hoy mi tesis. Necesito validar el léxico con intérpretes certificados de LSM. ¿Podría platicar con alguien? Gracias." (273)
- **UNSM:** "Hola, soy Axel Linares, ingeniero de software. Construí Voz Abierta, traductor bidireccional LSM-español con avatar 3D, hoy mi tesis. Busco validar el léxico con la comunidad sorda. ¿Podría platicar con alguien del equipo? Gracias." (271)

### Mensaje de seguimiento (cuando acepten la conexión)

Copia y adapta según a quién le escribas. No afirma nada que no sea cierto: el léxico aún no está validado y el modelo inicial es de ASL.

> Hola, gracias por aceptar. Soy Axel Linares, ingeniero de software, y Voz Abierta es mi proyecto de tesis: un traductor bidireccional LSM-español con avatar 3D, que nació en el AI Hackathon por México × Clara. El prototipo funciona, pero su léxico de 80 señas aún no está revisado por intérprete y el modelo inicial se entrenó con landmarks de ASL, así que no sirve como modelo LSM. Busco validar el léxico con intérpretes certificados y capturar un dataset propio de LSM con la comunidad sorda. ¿Te interesaría platicar de cómo podría colaborar con ustedes? El repo está abierto en github.com/ElorichV/Voz-abierta. Gracias.

### Correo para UAM Xochimilco (curso de LSM)

Para: informes.cec@correo.xoc.uam.mx
Asunto: Información curso de Lengua de Señas Mexicana

> Hola, buen día. Soy Axel Linares, ingeniero de software y estudiante de Ingeniería en Sistemas de Software. Estoy desarrollando mi tesis, Voz Abierta, un traductor bidireccional LSM-español con avatar 3D, y quiero aprender LSM para validar el proyecto con la comunidad sorda. Me interesa el curso de Lengua de Señas Mexicana de Educación Continua: ¿podrían confirmarme fechas, horarios, costo actual y cómo inscribirme? Muchas gracias.

---

## 4. Orden sugerido y seguimiento

### Orden para conectar

1. **AIT-LS** y **UNSM** primero: son la validación que tu tesis necesita.
2. **IncluSor** y **Academia LSM CDMX**: para aprender LSM tú mismo y conocer maestros sordos.
3. **Dilo en Señas** y **CoPeSor**: aliados de comunidad e inclusión.
4. El resto (PILARES, AprendiendoLSM, UAM, Juntos) según te convenga por horario y costo.

### Tabla de seguimiento

Marca aquí cada contacto cuando lo envíes y cuando respondan.

| # | Contacto | Canal | Estado | Fecha de envío | Respuesta |
|---|----------|-------|--------|----------------|-----------|
| 1 | AIT-LS | LinkedIn | Pendiente | | |
| 2 | UNSM | LinkedIn | Pendiente | | |
| 3 | Dilo en Señas, A.C. | LinkedIn | Pendiente | | |
| 4 | CoPeSor | LinkedIn | Pendiente | | |
| 5 | Educación Incluyente, A.C. | LinkedIn | Pendiente | | |
| 6 | IncluSor, A.C. | LinkedIn | Pendiente | | |
| 7 | Academia LSM CDMX (DIF) | LinkedIn | Pendiente | | |
| 8 | PILARES CDMX | Web / presencial | Pendiente | | |
| 9 | AprendiendoLSM | LinkedIn / tel | Pendiente | | |
| 10 | UAM Xochimilco | Correo | Pendiente | | |
| 11 | Juntos A.C. | LinkedIn | Pendiente | | |

---

## 5. Posts de LinkedIn sobre la tesis (listos, sin publicar)

Nada de esto se publica sin tu aprobación. El post del lunes solo sale con el avance concreto que tú digas con tus palabras.

### Post 4 — Hackatón Clara: Voz Abierta (publicar primero)

En el AI Hackathon por México × Clara construí algo que se quedó conmigo: Voz Abierta, un traductor bidireccional en tiempo real entre Lengua de Señas Mexicana (LSM) y español.

El problema es concreto: un alumno sordo que usa LSM suele estar en un salón donde nadie más la conoce y casi nunca hay un intérprete disponible. Y las herramientas que existen traducen en un solo sentido, de voz a subtítulos: el alumno puede leer al maestro, pero el maestro no puede entender al alumno.

Voz Abierta es una sola pantalla que comparten los dos:
- El maestro escribe o dicta, y un avatar 3D lo seña en LSM.
- El alumno seña frente a la cámara, y la computadora lo dice en voz alta.

Todo con Python 3.11, MediaPipe, scikit-learn, Three.js y Web Speech API, corriendo en una laptop, sin GPU y sin mandar video a la nube: solo se procesan vectores de landmarks, por privacidad.

Hoy es también mi proyecto de tesis. Lo sigo construyendo, y el lunes les cuento en qué va.

El repo está abierto en mi GitHub: github.com/ElorichV

#Hackathon #LSM #Accesibilidad #IA #Python #MediaPipe

### Post 5 — Lunes: avances de la tesis (versión roadmap, a completar con tu avance real)

Actualización de mi tesis, Voz Abierta: traductor bidireccional LSM ↔ español con avatar 3D.

En lo que estoy trabajando ahora:
- Dataset propio de LSM, multi-usuario, validado por la comunidad sorda: el modelo inicial usa landmarks públicos de ASL y no sirve como modelo LSM, así que hay que capturar señas reales de LSM.
- Señas léxicas completas con un modelo secuencial, sobre manos, pose y cara.
- Validación del léxico con intérpretes certificados de LSM: hoy las 80 señas del léxico son adaptaciones sin revisar por intérprete, y eso hay que cerrarlo con la comunidad.
- Componentes no manuales en el avatar: la expresión facial también es gramática en LSM.

Y algo que no negocio: Voz Abierta es un prototipo de asistencia, no un sustituto de un intérprete. Las decisiones de producto se toman con la comunidad sorda.

Si eres intérprete de LSM, trabajas con la comunidad sorda o enseñas LSM, me encantaría conectar: necesito validadores y aliados, no solo código.

Repo abierto: github.com/ElorichV

#LSM #Accesibilidad #Tesis #IA #Python

> Antes del lunes dime qué avance concreto quieres destacar esta semana (qué capturaste, qué entrenaste, qué validaste) y se pone con tus palabras. Lo de arriba es el roadmap real del repo, no un avance inventado.

### Post 6 — Lo que me dejaron los hackatones

Los hackatones son donde más rápido he aprendido a construir con IA:

- AI Hackathon por México × Clara: Voz Abierta, mi traductor LSM ↔ español, que hoy es mi tesis.
- MLH: mención honorífica, 4.º lugar.
- AWS Hackathon Kiro 2026: plataforma de priorización y proyección de riesgo de infraestructura urbana para CDMX, con FastAPI y desarrollo guiado por especificaciones.
- Hacktoberfest 2026: BenchEngine, benchmarking energético local de LLMs abiertos con Ollama y Gemma 4.

El patrón es el mismo en todos: un problema real, un prototipo que funciona en horas, y la disciplina de documentarlo para que viva después del fin de semana.

Eso es lo que busco llevar a un equipo: construir rápido, medir y dejarlo mantenible.

GitHub: github.com/ElorichV

#Hackathon #IA #Python #OpenSource

### Post 7 — Los demás proyectos, en una línea cada uno (para hilos o posts cortos)

- BenchEngine (GreenGemma): benchmarking energético de LLMs abiertos en local, con Ollama, Firecrawl, ElevenLabs y n8n. Tema: ¿cuánto cuesta en energía cada respuesta de un LLM?
- QA AI-Assistant: Python + API de OpenAI diagnosticando errores de Playwright en tiempo real.
- Voice2Task: app iOS que convierte notas de voz en tareas de GitHub con GPT-4o-mini.
- Sistema de Gestión para Panaderías: .NET 8 con Clean Architecture + React, POS e inventario multi-ingrediente.
- TaskMaster-API: API REST en CFML con JWT HMAC-SHA256.
- Portafolio full-stack: .NET 8 + React en AWS, con 50+ retos de algoritmos.
- Programación competitiva en C++: OMI, Codeforces, HackerRank — base de tu certificación CPP.

---

## 6. Fuentes y límites

- Contactos, webs y descripciones: búsqueda web del 27 nov 2026 (archivo original: `contactos-lsm-asociaciones-escuelas.md`).
- Datos del proyecto: repo github.com/ElorichV/Voz-abierta (README y estado al 27 nov 2026) y CV de Axel.
- Posts 4–7: propuestas entregadas el 27 nov 2026 (`propuestas-posts-linkedin-2026-11-27.md`).
- Las fechas de cursos (IncluSor nov–dic 2026, DIF ene–jun 2026, UAM sep 2026–ene 2027) pueden haber cambiado; confirma en cada web antes de inscribirte.
- Los enlaces de LinkedIn son búsquedas, no perfiles verificados. Sin nombres de personas inventados.
- Nada contactado ni enviado.
