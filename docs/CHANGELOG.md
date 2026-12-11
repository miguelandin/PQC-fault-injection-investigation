# Changelog

Registro de avances de la investigación *Inyección de fallos sobre la
verificación de firmas PQC en emulación y diseño de contramedidas de software*.
Formato basado en [Keep a Changelog](https://keepachangelog.com/es-ES/).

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
  `crypto_sign_verify_ctx`: 145 RECHAZADA, 26 sin veredicto, 2 ACEPTADA
  (`0x4dd0` y `0x4c9e`; esta última por lectura de una c̃ válida residual en
  pila).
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
