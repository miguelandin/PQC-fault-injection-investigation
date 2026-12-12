# Fase C — Contramedidas de software sobre la verificación de ML-DSA-44 (pqm4)

Fechas: 10/12/2026 (diseño, implementación y primera campaña) y 11/12/2026 (corrección del barrido,
campaña completa repetida, decisión del llamador y pruebas de robustez).

## Objetivo
Diseñar contramedidas de software contra los fallos explotables de la Fase B y medir:
(1) cuántos puntos explotables quedan con el mismo modelo de fallo y (2) cuánto cuestan.

## Entorno
Mismo que la Fase B: pqm4 `0dd10ee` (`crypto_sign/ml-dsa-44/m4f`), arm-none-eabi-gcc 13.2.1,
QEMU 8.2.2 (`-M mps2-an386`), gdb-multiarch 15.1. Reproducido con gcc 16.2 en Arch Linux
(`results/gcc16/`). El submódulo `pqm4` no se modifica: la versión endurecida se compila desde
`sign_hardened.c` (diferencias en `hardening.patch`).

## Variantes
| Variante | Qué es |
|---|---|
| H0 | pqm4 sin modificar (referencia; reproduce la Fase B) |
| H1 | `sign_hardened.c` (v3): comparación endurecida de c̃ == c2 + borrado de c̃/c2 de la pila |
| H2 | H1 + doble verificación en el llamador (`verify_policy`, `-DDOUBLE_VERIFY`) |
| H1v1, H1v2 | versiones intermedias de H1, vulnerables; se conservan como evidencia del proceso |

Contramedida H1 (v3), en `crypto_sign_verify_ctx`:
- comparación sin salida temprana (`diff |= c[i]^c2[i]`) y segunda pasada en orden inverso;
- comprobación de que ambos bucles completan `CTILDEBYTES` vueltas (integridad del flujo);
- veredicto derivado de los datos, sin valor por defecto en la pila;
- decisión duplicada, recalculada con los términos en otro orden;
- borrado de c̃ y c2 al terminar (contra el punto de memoria residual 0x4c9e de la Fase B).

## Ficheros
| Fichero | Qué es |
|---|---|
| `fi_target.c` | Firmware objetivo; con `-DDOUBLE_VERIFY` verifica dos veces (H2); `FI_MSG` y `FI_ALT_BYTE` cambian el mensaje y el byte alterado |
| `sign_hardened.c`, `sign_hardened_v1.c`, `sign_hardened_v2.c`, `hardening.patch` | Contramedida H1 (versión final e intermedias) |
| `build.sh` | Compila todas las variantes (`fi_*.elf`) y sus versiones de medida (`bench_*.elf`); acepta `OUT` y `EXTRA_CFLAGS` |
| `inject.py` | *Harness*: técnicas dirigidas, barrido de salto (`--sweep`), barrido de inversión de salto (`--branch`), llamada atacada (`--call`), función atacada (`--func`), paralelismo (`--jobs`) |
| `campana.sh` | Campaña completa con el compilador instalado: compila, ataca todas las variantes, mide el coste y guarda versiones (`toolchain.txt`) y coste (`bench.txt`) |
| `robustez.sh` | Repite H0, H1 y H2 con otros mensajes y bytes alterados (`results/robustez/`) |

## Reproducir
```
cd experiments/faseC-hardening
./campana.sh results             # gcc 13.2.1 (o la carpeta que corresponda a tu compilador, p. ej. results/gcc16)
./robustez.sh                    # pruebas de robustez
```
Comandos sueltos equivalentes:
```
./build.sh
python3 inject.py --elf fi_H0.elf  --sweep --branch --out results/results_H0.csv
python3 inject.py --elf fi_H1.elf  --sweep --branch --out results/results_H1.csv
python3 inject.py --elf fi_H2.elf  --call 3 --sweep --branch --out results/results_H2.csv
python3 inject.py --elf fi_H2.elf  --call 4 --sweep --branch --out results/results_H2_call4.csv
python3 inject.py --elf fi_H2.elf  --func verify_policy --call 2 --sweep --branch --out results/results_H2_policy.csv
qemu-system-arm -M mps2-an386 -nographic -semihosting -icount shift=0 -kernel bench_H1.elf
```
Con doble verificación (H2) el caso 2 empieza en la 3.ª llamada a `crypto_sign_verify_ctx`.

## Resultados (firma alterada, 1 fallo) — gcc 13.2.1, `results/`
| Variante | T1 salto de carga de -1 | T2 r0=0 al retornar | Barrido salto (ACEPT./total) | Barrido inversión de salto (ACEPT./total) |
|---|---|---|---|---|
| H0 | **ACEPTADA** (0x4dd0) | **ACEPTADA** | **2**/173 (0x4c9e, 0x4dd0) | 0/20 |
| H1v1 | **ACEPTADA** (0x4ddc) | **ACEPTADA** | **3**/232 (0x4dda, 0x4ddc, 0x4de2) | 0/30 |
| H1v2 | sin veredicto | **ACEPTADA** | **1**/221 (0x4e48) | 0/22 |
| H1 (v3) | RECHAZADA | **ACEPTADA** | **0**/235 | 0/24 |
| H2 | RECHAZADA | RECHAZADA | **0**/235 | 0/24 |
| H2 (fallo en la 2.ª verificación) | RECHAZADA | RECHAZADA | **0**/235 | 0/24 |

T3 (forzar Z en el bucle `c==c2`) solo existe en H0: RECHAZADA, como en la Fase B.

Decisión del llamador en H2 (`results_H2_policy.csv`): T1 RECHAZADA, barrido de salto 0/33,
inversión de salto 0/2, pero **T2 sobre el retorno de `verify_policy` ACEPTADA**: la doble
verificación traslada el punto único al llamador, no lo elimina.

Lectura:
- **H1v1** introdujo puntos nuevos: `ret = -1` se guardaba en la pila y, si se salta esa escritura
  o el cálculo de su dirección, queda el 0 que dejó la verificación válida anterior en la misma
  posición; si se salta la carga de -1, se guarda `r2`, que ya vale 0.
- **H1v2** quitó el valor por defecto, pero el compilador reutilizó un registro: saltar el último
  `orr` deja en él un parcial nulo. Hizo falta duplicar la decisión (**v3**).
- **H1** elimina todos los puntos explotables dentro de la función, pero **no puede proteger T2**:
  el fallo ocurre después de `return`, en el valor que recibe el llamador.
- **H2** cierra T2 con un solo fallo, se inyecte en la primera o en la segunda verificación.

### Reproducción con gcc 16.2 (Arch Linux, equipo del alumno) — `results/gcc16/`
| Variante | T1 | T2 | Barrido salto (ACEPT./total) | Barrido inversión de salto (ACEPT./total) |
|---|---|---|---|---|
| H0 | **ACEPTADA** (0x4d6c) | **ACEPTADA** | **2**/173 (0x4c36, 0x4d6c) | 0/20 |
| H1 (v3) | RECHAZADA / CRASH | **ACEPTADA** | **0**/221 | 0/24 |
| H2 | RECHAZADA / CRASH | RECHAZADA | **0**/221 | 0/24 |
| H2 (fallo en la 2.ª verificación) | RECHAZADA / CRASH | RECHAZADA | **0**/221 | 0/24 |

Ejecutado el 10/12, antes de corregir el barrido: cada barrido excluye la última instrucción de la
función (ver *Historial*). Mismas conclusiones que con gcc 13.2.1.

### Robustez — `results/robustez/` (gcc 13.2.1)
| Mensaje firmado | Byte de c̃ alterado | H0 | H1 | H2 |
|---|---|---|---|---|
| `Firmware-v1.0-actualizacion-OTA` | 17 | 2 / 173 · T1 A · T2 A | 0 / 235 · T1 R · T2 A | 0 / 235 · T1 R · T2 R |
| `Firmware-v1.0-actualizacion-OTA` | 31 | 2 / 173 · T1 A · T2 A | 0 / 235 · T1 R · T2 A | 0 / 235 · T1 R · T2 R |
| `Bootloader-stage2-build-20261211` | 0 | 2 / 173 · T1 A · T2 A | 0 / 235 · T1 R · T2 A | 0 / 235 · T1 R · T2 R |
| `x` | 0 | 2 / 173 · T1 A · T2 A | 0 / 235 · T1 R · T2 A | 0 / 235 · T1 R · T2 R |

Cada celda: puntos explotables en el barrido de salto / instrucciones barridas · resultado de T1 · resultado de T2 (A = ACEPTADA, R = RECHAZADA o sin veredicto).

En las cuatro combinaciones el patrón es el mismo que con la firma original: H0 tiene dos puntos explotables y acepta con T1 y T2; H1 no tiene ninguno y solo acepta con T2; H2 no acepta con ninguna técnica. Ninguna inversión de salto acepta la firma en ninguna variante. En las combinaciones probadas, los resultados no dependen del mensaje firmado ni del byte de c̃ que se altere.

## Coste
| Variante | Coste de verify (unidades SysTick bajo `-icount shift=0`) | Tamaño `crypto_sign_verify_ctx` | Tamaño `verify_policy` |
|---|---|---|---|
| H0 | 31 538 (referencia) | 516 B | 44 B |
| H1 | 31 555 (+0,05 %) | 708 B (+192 B) | 44 B |
| H2 | 63 110 (×2,00) | 708 B | 88 B |

Con `-icount shift=0` QEMU avanza el reloj virtual por instrucción ejecutada, así que el coste es
determinista y proporcional al número de instrucciones; **no son ciclos reales** de un Cortex-M4.

## Historial
- **11/12/2026 — corrección del barrido.** Hasta esta fecha, al filtrar las constantes `.word` del
  desensamblado, el barrido no incluía la última instrucción de cada función (el retorno): por eso
  la primera campaña contaba 172 instrucciones en H0 frente a las 173 de la Fase B. `inject.py`
  calcula ahora la instrucción siguiente a partir del listado completo y del tamaño de la función.
  La campaña completa repetida con gcc 13.2.1 reprodujo idénticas las 1 492 ejecuciones anteriores
  y solo añadió la última instrucción de cada variante (sin veredicto en todas).

## Limitaciones
- Modelo de un solo fallo; dos fallos coordinados (p. ej. T2 en ambas llamadas) no se cubren.
- Se barren `crypto_sign_verify_ctx` y, en H2, `verify_policy`; no las funciones a las que llaman.
- El endurecimiento depende del binario generado (H1v1/H1v2 lo demuestran): con otro compilador
  u otras opciones hay que repetir la campaña.
- El coste solo se ha medido con gcc 13.2.1 y en instrucciones, no en ciclos reales.
