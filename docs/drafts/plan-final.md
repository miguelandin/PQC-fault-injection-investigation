# Plan de trabajo — Entrega final (memoria + presentación)

**Asignatura:** Técnicas y Metodologías de Investigación en Ciberseguridad
**Entrega:** paper (memoria completa) + presentación (15 min + preguntas) con demos grabadas de respaldo
**Fecha límite:** 15/12/2026 23:59
**Plan generado:** 05/12/2026

---

## Decisión estratégica (leer antes de arrancar)

El núcleo técnico está congelado desde el 9 nov (Fase 0: harness validado solo
sobre el objetivo de control `verify()`; Dilithium real de `pqm4` sin integrar).
Quedan 10 días.

**No se apuesta la nota a crackear el Dilithium real.** Integrar `pqm4` en
bare-metal sobre QEMU, localizar el punto de decisión real de
`crypto_sign_verify` y conseguir un fault reproducible que lo salte es el trozo
caro e incierto. El profesor ya aceptó el resultado sobre objetivo de control y
lo calificó de "limitaciones": la memoria y la presentación son la nota, no el
exploit sobre Dilithium.

**Jugada:** time-box al intento de Dilithium (puente del 6–8 dic) con *hard
stop*, y blindar paper + presentación para que valgan excelente salga o no salga
el exploit. Si sale, es bonus. Si no sale, el argumento honesto —"validamos el
mecanismo sobre objetivo de control y demostramos por qué el modelo de fallo
transfiere a Dilithium según CARDIS 2023"— es defendible y encaja con lo ya
aceptado.

---

## Calendario maestro (5 → 15 dic)

El puente (6–8 dic) es el bloque técnico fuerte. Meta real de entrega: **14 dic
por la noche**, dejando el 15 de colchón.

| Bloque | Fechas | Qué se cierra |
|---|---|---|
| A — Decisiones + esqueleto | Sáb 5 (hoy) | Alcance congelado y andamiaje del paper |
| B — Intento Dilithium (time-box) | Dom 6 – Mar 8 | Exploit real **o** argumento de transferencia. Hard stop mar 8, 20:00 |
| C — Secciones nuevas que pide el profe | Mié 9 | Estado del arte ampliado + impacto organizacional |
| D — Redacción del paper completo | Jue 10 – Vie 11 | Memoria entera en texto plano, validada |
| E — Presentación + demos grabadas | Sáb 12 – Dom 13 | Slides + vídeo demo + ensayo a 15 min |
| F — QA, formato y entrega | Lun 14 (+ 15 colchón) | Revisión, referencias, anexo IA, entrega |

---

## BLOQUE A — Decisiones y andamiaje (5 dic · ~1,5 h)

- **A1.** Congelar el alcance en una frase: "replicación del fault sobre objetivo
  de control + intento time-boxed sobre Dilithium + análisis de impacto
  organizacional + estado del arte". *Hecho cuando esté pegada arriba del borrador.*
- **A2.** Anotar el **hard stop del intento Dilithium: martes 8 a las 20:00**
  (Madrid). Pasada esa hora se congela el código y se pivota a redacción.
- **A3.** Crear el esqueleto del paper con los **9 puntos del enunciado** como
  encabezados vacíos (título+abstract, descripción+objetivo+cambios, estado del
  arte, metodología, detalles+evidencias, problemas+soluciones, discusión,
  conclusiones, uso de IA).
- **A4.** Marcar qué secciones ya están al 60–80% heredadas de la intermedia
  (metodología, entorno, problemas P1–P3, uso de IA) y cuáles son nuevas de cero
  (estado del arte ampliado, impacto organizacional, discusión y conclusiones).
- **A5.** Resolver el punto de *divulgación coordinada*: "no se descubre
  vulnerabilidad nueva; la sensibilidad de la verificación de Dilithium ya está
  publicada (CARDIS 2023, ePrint 2023/1796), por lo que no aplica embargo".
- **A6.** Listar evidencias ya disponibles (Fig. 1–4, `results.csv`,
  `injection_log.txt`) y las que faltarían si Dilithium sale (tabla antes/después,
  log sobre `crypto_sign_verify`).

## BLOQUE B — Intento Dilithium, time-boxed (6–8 dic · hard stop mar 8, 20:00)

Cada hito tiene criterio de "sigo / paro".

- **B1.** Clonar `pqm4`, localizar la implementación de Dilithium (ML-DSA) y la
  función de verificación (`crypto_sign_verify`). *Hecho cuando tengas la ruta
  del `.c` y la línea del `return 0 / -1`.*
- **B2.** Aislar `crypto_sign_verify` + dependencias mínimas (hash/Keccak,
  polinomios) para compilarlo fuera del HAL de placa, sobre el target bare-metal
  `mps2-an386` de Fase 0. *Parada: si a media tarde del dom 6 no compila el objeto
  de verificación, documentarlo como problema y reducir al siguiente hito.*
- **B3.** Stubs de entorno: `randombytes`, tiempo y salida por semihosting
  reutilizando `startup.c`/`link.ld` de Fase 0.
- **B4.** Caso **válido**: firmar un mensaje en PC e incrustar `(pk, msg, sig)`
  válidos como arrays en el firmware; verificar ACEPTADA en QEMU (veredicto leído
  de `r0`).
- **B5.** Caso **inválido**: alterar un byte de la firma; verificar RECHAZADA
  estable (baseline sin falsos positivos).
- **B6.** Localizar el **punto de decisión explotable** desensamblando
  `crypto_sign_verify` (comparación final del challenge `c == c'`, o chequeo de
  normas/hint). Apuntar la dirección. CARDIS 2023 indica dónde mirar.
- **B7.** Apuntar `inject.py` a esa dirección y lanzar las dos técnicas
  (instruction skip + corrupción de `r0`) sobre Dilithium real.
- **B8.** Si ≥1 técnica consigue ACEPTADA sobre firma inválida: capturar
  evidencia (tabla, log, `results.csv` ampliado) → exploit real. Si no:
  documentar hasta dónde se llegó y por qué.
- **B9. (hard stop, mar 8, 20:00)** `git commit` del estado, salga como salga.
  Escribir 5 líneas de "resultado del intento". A partir de aquí no se toca código.

> Si B2–B6 se atascan pronto, pasar a Bloque C el mismo lunes. El exploit sobre
> Dilithium es bonus, no la nota.

## BLOQUE C — Secciones nuevas que pidió el profe (9 dic · texto plano, validar antes de montar)

- **C1.** Estado del arte ampliado: de "2 charlas" a un relato con (a) ataques de
  fallo a verificación de firma (Garipay BH USA 2025 + CARDIS 2023), (b) contexto
  de migración PQC/NIST ML-DSA, (c) qué aporta este trabajo (harness reproducible
  de coste cero). *~1,5 páginas, ≥5 referencias.*
- **C2.** Tabla comparativa "trabajo previo vs. este trabajo" (físico vs. emulado,
  coste, reproducibilidad, algoritmo).
- **C3.** **Impacto organizacional** (lo que pidió el profe): qué significa que un
  fault salte una verificación de firma en el mundo real — secure boot, firma de
  firmware/actualizaciones OTA, HSMs, cadena de suministro; por qué la robustez
  matemática PQC no basta si la implementación es frágil. *~1,5–2 páginas.*
- **C4.** Conexión con gobernanza (charla de Aumasson): agilidad criptográfica,
  "harvest now decrypt later", auditar *implementaciones* y no solo algoritmos.
  *2–3 párrafos.*
- **C5.** Recomendaciones accionables para una organización (verificación
  redundante, detección de fallos, revisión de implementaciones embebidas).

## BLOQUE D — Redacción del paper completo (10–11 dic)

- **D1.** Título definitivo + **abstract** (qué/cómo/resultado principal, ~150–200
  palabras).
- **D2.** Descripción + objetivo inicial + **cambios y su motivo** (reutiliza §1.5
  intermedia, añade "intento Dilithium time-boxed").
- **D3.** Metodología reproducible (reutiliza §3–4 intermedia; añade pasos del
  Bloque B tal como quedaron).
- **D4.** Detalles + evidencias: integrar Fig. 1–4 + lo que saliera de B8/B9.
- **D5.** Problemas y soluciones: P1–P3 intermedia + nuevos del Bloque B.
- **D6.** **Discusión**: significado de los resultados, validez y **limitaciones
  explícitas** (objetivo de control vs. Dilithium real; emulación vs. físico) —
  convertir la limitación en honestidad metodológica.
- **D7.** **Conclusiones**: impacto + trabajo futuro (validación física O6,
  segundo algoritmo, contramedidas con métricas de ciclos).
- **D8.** **Uso de IA**: actualizar §8 intermedia + adjuntar `prompts.md`.
- **D9.** Revisión de coherencia + validación del texto plano antes de maquetar.
- **D10.** Montaje final del paper (formato, figuras, numeración, referencias).

## BLOQUE E — Presentación + demos grabadas (12–13 dic)

- **E1.** Guion de 15 min: contexto/problema (3) · estado del arte e impacto
  organizacional (4) · metodología y demo (5) · resultados, limitaciones y
  conclusiones (3).
- **E2.** Esqueleto de slides (~12–15): 1 idea por slide, sin texto denso.
- **E3.** **Grabar demo de respaldo**: harness sobre objetivo de control (baseline
  RECHAZADA → inyección ACEPTADA). Demo garantizada.
- **E4.** Si salió B8: grabar demo sobre Dilithium. Si no: slide del intento +
  argumento de transferencia.
- **E5.** Preparar 3–4 preguntas difíciles y su respuesta (¿por qué emulación y no
  físico? ¿esto rompe la cripto PQC? ¿transfiere a hardware real?).
- **E6.** Ensayo cronometrado a 15 min. Ajustar. Segundo ensayo.

## BLOQUE F — QA y entrega (14 dic · 15 de colchón)

- **F1.** Checklist contra el enunciado: ¿los 9 puntos del paper? ¿los 15 min?
  ¿demos grabadas? ¿registro de IA adjunto? ¿nota de divulgación?
- **F2.** Repaso de referencias y citas (CARDIS, Black Hat, pqm4, NIST ML-DSA).
- **F3.** Revisión de forma (ortografía, figuras legibles, numeración).
- **F4.** Exportar paper (PDF) y presentación. Nombrar ficheros con formato
  `AAAAMMDD_...`.
- **F5.** **Entregar la noche del 14.** El 15 queda de colchón, no para producir.
