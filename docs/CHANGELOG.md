# Changelog

Registro de avances de la investigación *Inyección de fallos sobre la
verificación de firmas PQC en emulación y diseño de contramedidas de software*.
Formato basado en [Keep a Changelog](https://keepachangelog.com/es-ES/).

## [2026-12-12]
### Añadido
- **Memoria final en LaTeX** (`docs/paper/`): `memoria.tex`, figuras, PDF compilado
  (`20261212_memoria-final.pdf`) e instrucciones de compilación en su README. Sustituye al
  borrador en Markdown, que pasa a `docs/drafts/memoria-final-borrador.md`.
- `experiments/fase0-comprobacion/`: programa de control, harness y resultados de la fase 0
  (entrega intermedia).
### Cambiado
- Memoria revisada a partir de la lectura completa del autor: fases con la numeración de la
  propuesta (0, 1 y 2, 3), términos técnicos definidos en su primer uso y glosario (anexo B),
  fragmentos de código en lugar de números de línea, enlaces a los ficheros del repositorio
  (rama `main`), estilo impersonal, portada de U-tad y nuevo apartado 7.4 (cambiar de
  algoritmo no resuelve el problema).
- `pqm4` se describe como colección optimizada y marco de *benchmarking*, no como
  implementación de referencia.
- Uso de IA (apartado 10): tareas sin IA reescritas (diseño, fuentes, decisiones, revisión y
  verificación independiente en el equipo local); se indica qué experimentos se ejecutaron solo
  en la nube (versiones intermedias, decisión del llamador y robustez).
- Problemas renumerados: el error del barrido es ahora P8 (P9 en el registro del 11/12).
- README: estructura con `fase0-comprobacion` y `docs/paper/`.
### Corregido
- Discusión: el punto `0x4c9e` aprovecha un desafío válido que queda en la pila, no un 0.
- Reproducibilidad con gcc 16.2: entre las dos ejecuciones cambiaron dos instrucciones de H0,
  una de sin veredicto a RECHAZADA y otra de CRASH a TIMEOUT (antes se describían ambas como
  cambios entre RECHAZADA y sin veredicto).

## [2026-12-11]
### Añadido
- **Memoria final** (`docs/memoria-final.md`): los 9 puntos del enunciado más impacto
  organizacional y consideraciones éticas y de divulgación; figura 5
  (`docs/assets/fig5-mapa-barrido.png`) y registro de uso de IA de diciembre
  (`docs/assets/registro-ia-diciembre.md`).
- `experiments/faseC-hardening/campana.sh`: campaña completa (compilación, todas las variantes,
  coste y versiones de las herramientas) en una sola orden.
- `experiments/faseC-hardening/robustez.sh` y `results/robustez/`: H0, H1 y H2 con otros cuatro
  pares mensaje/byte alterado de c̃; mismo patrón de resultados en todos.
- Barrido de la **decisión del llamador** en H2 (`inject.py --func verify_policy`,
  `results/results_H2_policy.csv`): ningún salto de instrucción acepta, pero forzar a 0 el retorno
  de `verify_policy` sí. La doble verificación traslada el punto único, no lo elimina.
- `fi_target.c`: mensaje (`FI_MSG`) y byte alterado (`FI_ALT_BYTE`) configurables; los valores por
  defecto generan un código idéntico al de las campañas anteriores.
- Referencias: Kelassery Valsaraj y Ravi (ePrint 2025/2009); páginas verificadas de Bindel et al.
  (FDTC 2016) y Ravi et al. (COSADE 2019).
### Corregido
- `inject.py`: el barrido no incluía la última instrucción de cada función (el retorno). Campaña
  completa repetida con gcc 13.2.1: las 1 492 ejecuciones anteriores se reproducen idénticas y
  cada variante suma su última instrucción (sin veredicto en todas). H0 vuelve a contar 173
  instrucciones, como en la Fase B.
- README de la Fase C: la diferencia de 172 frente a 173 instrucciones se debía a esa omisión, no a
  la constante `.word`.

## [2026-12-10]
### Añadido
- **Fase C — contramedidas de software** en `experiments/faseC-hardening/`:
  comparación endurecida de c̃ == c2 (`sign_hardened.c`, `hardening.patch`, sin
  tocar el submódulo `pqm4`), doble verificación en el llamador, `build.sh`,
  `inject.py` ampliado (`--call`, `--branch`, `--jobs`) y evidencias en `results/`.
- Barrido de **inversión de salto** (modelo *test inversion*) además del barrido
  de salto de instrucción.
- Resultados (firma alterada, 1 fallo): pqm4 sin modificar (H0) 2 puntos
  explotables en el barrido + T1 + T2; comparación endurecida (H1) **0 puntos
  dentro de la función**, pero T2 (r0=0 al retornar) sigue aceptando; con doble
  verificación (H2) **0 aceptadas** en todas las técnicas, se inyecte el fallo en
  la primera o en la segunda verificación.
- Coste medido con QEMU `-icount`: H1 +0,05 % y +192 B de código; H2 ×2,00.
- Versiones intermedias H1v1 y H1v2 conservadas como evidencia: cada una
  introducía un punto explotable nuevo (valor por defecto residual en la pila y
  reutilización de registro).
- Reproducción con **gcc 16.2** (Arch Linux) en `results/gcc16/`: mismas
  conclusiones — H0 2 puntos explotables (`0x4c36`, `0x4d6c`) + T1 + T2; H1 0 en
  el barrido (221 instrucciones) salvo T2; H2 0 aceptadas.

## [2026-12-08]
### Añadido
- Borrador del **estado del arte y tabla comparativa** de la memoria final
  (Bloque C1–C2) en `docs/drafts/estado-del-arte.md`: ataques de fallo
  sobre firmas en retículos, contexto de migración a ML-DSA (FIPS 204),
  emulación de fallos (ARCHIE) y aportación de este trabajo frente al previo.
- 10 referencias verificadas en formato IEEE (CARDIS 2023, Black Hat USA 2025,
  COSADE 2019, AsiaCCS 2019, TCHES 2018, FDTC 2016 y 2021, FIPS 204, pqm4).
### Corregido
- Entrada del 2026-12-07: "sin veredicto" pasa a "CRASH", como figura en
  `results/results.csv`, y se documentan los resultados con gcc 16.2.

## [2026-12-07]
### Añadido
- **Fase B — inyección de fallos sobre ML-DSA-44 real** (`pqm4`, implementación
  `m4f`, Dilithium2) en QEMU `mps2-an386`, en `experiments/faseB-mldsa44/`:
  firmware objetivo (`fi_target.c`), script de compilación (`build.sh`),
  campaña (`inject.py`) y evidencias (`results/results.csv`,
  `results/injection_log.txt`).
- `pqm4` como submódulo en `third_party/pqm4`, fijado al commit `0dd10ee`.
- Resultados sobre firma alterada (byte 0 de c̃): baseline RECHAZADA; **salto
  de instrucción en `0x4dd0` → ACEPTADA**; **corrupción de `r0` en `0x4dd6` →
  ACEPTADA**; inversión del flag Z en el bucle de comparación (1 fallo) →
  RECHAZADA.
- Barrido de salto de instrucción sobre las 173 instrucciones de
  `crypto_sign_verify_ctx`: 145 RECHAZADA, 26 CRASH, 2 ACEPTADA
  (`0x4dd0` y `0x4c9e`; esta última por lectura de una c̃ válida residual en
  pila).
- Reproducción con un segundo compilador (gcc 16.2, Arch Linux) en
  `results/gcc16/`: mismos veredictos en T1–T3 (`0x4d6c`, retorno, `0x4d6a`);
  barrido de 174 instrucciones: 146 RECHAZADA, 25 CRASH, 1 TIMEOUT, 2 ACEPTADA
  (`0x4d6c` y `0x4c36`).
### Cambiado
- Se usa la plataforma `mps2-an386` nativa de `pqm4` (HAL y *linker script*
  propios) en lugar del `startup.c`/`link.ld` de la Fase 0.
- El objetivo del trabajo pasa de "objetivo de control" a **implementación real
  de ML-DSA**; el argumento de transferencia (CARDIS 2023) queda solo para la
  validación física (O6).

## [2026-12-05]
### Añadido
- Plan de trabajo de la entrega final (`docs/plan-final.md`).

## [2026-11-09]
### Añadido
- **Fase 0 completada:** *harness* de inyección de fallos determinista y
  reproducible (QEMU + GDB) sobre un objetivo de control *bare-metal*
  (Cortex-M4). Dos técnicas —salto de instrucción y corrupción de registro—
  consiguen que una firma inválida sea aceptada (2 de 2).
- Memoria de la entrega intermedia (secciones 1–8) con evidencias: capturas,
  `results.csv` e `injection_log.txt`, en `docs/` y `docs/assets/`.
- Paper de referencia **CARDIS 2023** (IACR ePrint 2023/1796) incorporado como
  fuente técnica.
- Registro de uso de IA (`prompts.md`).
### Cambiado
- El *harness* lee el veredicto directamente del registro `r0` vía GDB (en lugar
  de la salida de texto de QEMU), para resultados deterministas e independientes
  de la versión de QEMU.
### Eliminado
- Fichero de memoria duplicado (`Memoria intermedia.md`).

## [2026-11-07]
### Añadido
- Documento de análisis de conferencias (primera entrega).
- Documento de propuesta: inyección de fallos sobre la verificación de firmas
  PQC en emulación y diseño de contramedidas.
- Estructura inicial del repositorio (README, licencia).
### Cambiado
- Reorientación del enfoque: de inyección física por voltaje (montaje casero)
  a **emulación determinista QEMU + GDB**; alcance acotado a **Dilithium**
  (se descartan SPHINCS+/XMSS). Validación física relegada a objetivo opcional.
