# Fase B — Inyección de fallos sobre ML-DSA-44 real (pqm4) en QEMU

Fecha: 07/12/2026

## Entorno (reproducible)
- pqm4 commit `0dd10ee5c4572bcf3abb80f46b997edc3055d48c` + submódulos `mupq` (`0a7c576`) y `pqclean` (`2cc6471`)
- Implementación: `crypto_sign/ml-dsa-44/m4f` (Dilithium2)
- arm-none-eabi-gcc 13.2.1 · QEMU 8.2.2 (`-M mps2-an386`) · GDB 15.1 (gdb-multiarch)
- Se usa la plataforma `mps2-an386` nativa de pqm4 (`make PLATFORM=mps2-an386` genera `obj/ldscript.ld` y `obj/libpqm4hal.a`); no hizo falta portar `startup.c`/`link.ld` de Fase 0.

## Ficheros
- `fi_target.c` — firmware objetivo: keygen + sign en el dispositivo; CASO 1 verifica firma válida, CASO 2 la verifica con el byte 0 de c̃ alterado. Veredicto reportado en `report(caso, r)`.
- `build.sh` — compila `fi_target.elf` con las flags de pqm4.
- `inject.py` — campaña: baseline + 3 técnicas dirigidas + barrido de salto de instrucción (`--sweep`).
- `results/results.csv`, `results/injection_log.txt` — evidencias.

## Reproducir (desde la raíz del repo)
```
git submodule update --init third_party/pqm4
(cd third_party/pqm4 && git submodule update --init --recursive mupq \
   && make PLATFORM=mps2-an386 bin/crypto_sign_ml-dsa-44_m4f_test.bin)   # genera obj/ (HAL + ldscript)
cd experiments/faseB-mldsa44
./build.sh
qemu-system-arm -M mps2-an386 -nographic -semihosting -kernel fi_target.elf   # baseline
python3 inject.py --sweep     # escribe results.csv e injection_log.txt en el directorio actual
```
Las evidencias de la ejecución del 07/12/2026 están en `results/`.
`inject.py` localiza solo los puntos de inyección en el desensamblado (cargas de -1, retorno de la función y patrón `ldrb/ldrb/cmp/b<cond>` del bucle c==c2), así que funciona con cualquier versión de `arm-none-eabi-gcc`. Las direcciones de este README corresponden a gcc 13.2.1; con otra versión cambiarán, pero el resultado esperado es el mismo. El GDB se elige solo (`gdb-multiarch` o `arm-none-eabi-gdb`) o con la variable `GDB`.

## Punto de decisión (desensamblado de fi_target.elf)
```
4dc4  ldrb r0,[r3],#1     ; c[i]
4dc8  ldrb r1,[r2],#1     ; c2[i]
4dcc  cmp  r0, r1
4dce  beq  4dc0           ; iguales -> sigue el bucle
4dd0  mov  r5, #-1        ; distintos -> return -1
4dd4  mov  r0, r5         ; valor de retorno
```
Corresponde a `sign.c:366-368` (bucle `c[i] != c2[i]`).

## Resultados

Ejecutado con dos compiladores. Las direcciones cambian; el resultado no.

| Técnica | gcc 13.2.1 (`results/`) | gcc 16.2 (`results/gcc16/`) |
|---|---|---|
| Baseline (sin fallo) | RECHAZADA | RECHAZADA |
| T1 salto de `mov r5,#-1` | **ACEPTADA** (0x4dd0) | **ACEPTADA** (0x4d6c) |
| T2 `r0=0` al retornar | **ACEPTADA** | **ACEPTADA** |
| T3 flag Z en el `beq` del bucle (1 fallo) | RECHAZADA (0x4dce) | RECHAZADA (0x4d6a) |

Barrido de salto de instrucción (1 fallo, 1ª ejecución) sobre todas las instrucciones de `crypto_sign_verify_ctx`:

| | gcc 13.2.1 | gcc 16.2 |
|---|---|---|
| Instrucciones | 173 | 174 |
| RECHAZADA | 145 | 146 |
| Sin veredicto (crash / no alcanzada / timeout) | 26 | 26 |
| **ACEPTADA** | **2** (0x4dd0, 0x4c9e) | **2** (0x4d6c, 0x4c36) |

En ambos compiladores los dos puntos aceptados son las mismas instrucciones: `mov r5,#-1` (T1) y `mov r1, r8` antes de `unpack_sig_c` (desplazamiento +0xbe dentro de la función).

## Observaciones
- **T3 no basta con un fallo:** al alterar c̃, el c2 recalculado difiere de c en (casi) todos los bytes; forzar una iteración del bucle no evita el `return -1` en la siguiente. El bucle de comparación byte a byte ofrece resistencia natural frente a fallos sobre el flag, pero no frente a saltar la asignación del resultado (T1) ni frente a corromper el registro de retorno (T2).
- **`mov r1, r8` antes de `unpack_sig_c` (0x4c9e / 0x4c36):** al saltarla, `r1` apunta a un resto en pila de la verificación válida previa, que contiene la c̃ original. El verificador "lee" una c̃ válida y acepta. Es dependiente del escenario (requiere una c̃ válida residual en memoria) — se discute como riesgo de memoria residual, no como resultado principal.
- **Columna "CRASH"** agrupa fallos que desestabilizan la ejecución y direcciones no alcanzadas en el CASO 2 (p. ej. 0x4dc0/0x4dc2, solo se ejecutan si los bytes coinciden). Pendiente de separar si se quiere precisión en la tabla.
