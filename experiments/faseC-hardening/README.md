# Fase C — Contramedidas de software sobre la verificación de ML-DSA-44 (pqm4)

Fecha: 10/12/2026

## Objetivo
Diseñar contramedidas de software contra los fallos explotables de la Fase B y medir:
(1) cuántos puntos explotables quedan con el mismo modelo de fallo y (2) cuánto cuestan.

## Entorno
Mismo que la Fase B: pqm4 `0dd10ee` (`crypto_sign/ml-dsa-44/m4f`), arm-none-eabi-gcc 13.2.1,
QEMU 8.2.2 (`-M mps2-an386`), gdb-multiarch. El submódulo `pqm4` no se modifica: la versión
endurecida se compila desde `sign_hardened.c` (diferencias en `hardening.patch`).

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

## Reproducir
```
cd experiments/faseC-hardening
./build.sh                                   # fi_H0/H1/H2.elf, fi_H1v1/v2.elf y bench_H*.elf
python3 inject.py --elf fi_H0.elf  --sweep --branch --out results/results_H0.csv
python3 inject.py --elf fi_H1.elf  --sweep --branch --out results/results_H1.csv
python3 inject.py --elf fi_H2.elf  --call 3 --sweep --branch --out results/results_H2.csv
python3 inject.py --elf fi_H2.elf  --call 4 --sweep --branch --out results/results_H2_call4.csv
qemu-system-arm -M mps2-an386 -nographic -semihosting -icount shift=0 -kernel bench_H1.elf
```
`inject.py` deriva del de la Fase B y añade `--call N` (llamada a verify en la que se inyecta;
con doble verificación el CASO 2 empieza en la 3ª), `--branch` (inversión de cada salto
condicional, modelo *test inversion* de CARDIS 2023) y `--jobs`.

## Resultados (firma alterada, 1 fallo) — gcc 13.2.1, `results/`
| Variante | T1 salto de carga de -1 | T2 r0=0 al retornar | Barrido salto (ACEPT./total) | Barrido inversión de salto (ACEPT./total) |
|---|---|---|---|---|
| H0 | **ACEPTADA** (0x4dd0) | **ACEPTADA** | **2**/172 (0x4c9e, 0x4dd0) | 0/20 |
| H1v1 | **ACEPTADA** (0x4ddc) | **ACEPTADA** | **3**/231 (0x4dda, 0x4ddc, 0x4de2) | 0/30 |
| H1v2 | CRASH | **ACEPTADA** | **1**/220 (0x4e48) | 0/22 |
| H1 (v3) | RECHAZADA | **ACEPTADA** | **0**/234 | 0/24 |
| H2 | RECHAZADA | RECHAZADA | **0**/234 | 0/24 |
| H2 (fallo en la 2ª verificación) | RECHAZADA | RECHAZADA | **0**/234 | 0/24 |

T3 (forzar Z en el bucle `c==c2`) solo existe en H0: RECHAZADA, como en la Fase B.
En H0 el barrido cuenta 172 instrucciones y no 173 como en la Fase B porque ahora se excluye
la constante `.word` del final de la función, que no es una instrucción.

### Reproducción con gcc 16.2 (Arch Linux, equipo del alumno) — `results/gcc16/`
| Variante | T1 | T2 | Barrido salto (ACEPT./total) | Barrido inversión de salto (ACEPT./total) |
|---|---|---|---|---|
| H0 | **ACEPTADA** (0x4d6c) | **ACEPTADA** | **2**/173 (0x4c36, 0x4d6c) | 0/20 |
| H1 (v3) | RECHAZADA / CRASH | **ACEPTADA** | **0**/221 | 0/24 |
| H2 | RECHAZADA / CRASH | RECHAZADA | **0**/221 | 0/24 |
| H2 (fallo en la 2ª verificación) | RECHAZADA / CRASH | RECHAZADA | **0**/221 | 0/24 |

Mismas conclusiones con los dos compiladores: H0 reproduce los dos puntos de la Fase B, H1 deja
solo T2 y H2 no acepta ninguna firma alterada. Las versiones intermedias H1v1 y H1v2 solo se han
medido con gcc 13.2.1.

Lectura:
- **H1v1** introdujo un punto nuevo: `ret = -1` se guardaba en la pila y, si se salta esa
  escritura, queda el 0 que dejó la verificación válida anterior en la misma posición.
  Es el mismo tipo de fallo que el 0x4c9e de la Fase B (memoria residual).
- **H1v2** quitó el valor por defecto, pero el compilador reutilizó un registro: saltar el último
  `orr` deja en él un parcial nulo. Hizo falta duplicar la decisión (**v3**).
- **H1** elimina todos los puntos explotables dentro de la función, pero **no puede proteger T2**:
  el fallo ocurre después de `return`, en el valor que recibe el llamador.
- **H2** (verificar dos veces y exigir 0 en ambas) cierra T2 con un solo fallo, se inyecte en
  la primera o en la segunda llamada.

## Coste
| Variante | Coste de verify (unidades SysTick bajo `-icount shift=0`) | Tamaño `crypto_sign_verify_ctx` | Tamaño `verify_policy` |
|---|---|---|---|
| H0 | 31 538 (referencia) | 516 B | 44 B |
| H1 | 31 555 (+0,05 %) | 708 B (+192 B) | 44 B |
| H2 | 63 110 (×2,00) | 708 B | 88 B |

Con `-icount shift=0` QEMU avanza el reloj virtual por instrucción ejecutada, así que el coste es
determinista y proporcional al número de instrucciones; **no son ciclos reales** de un Cortex-M4.

## Limitaciones
- Modelo de un solo fallo; dos fallos coordinados (p. ej. T2 en ambas llamadas) no se cubren.
- Solo se barre `crypto_sign_verify_ctx`; la decisión final de `verify_policy` no se ha barrido.
- Resultados para gcc 13.2.1 y 16.2 con -O3. El endurecimiento depende del binario generado
  (H1v1/H1v2 lo demuestran), así que con otro compilador u otras opciones hay que repetir la campaña.
- El coste solo se ha medido con gcc 13.2.1.
