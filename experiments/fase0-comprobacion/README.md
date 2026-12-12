# Fase 0 — Harness de inyección de fallos (QEMU + GDB)

Demostración **determinista y reproducible** del modelo de fallo sobre un
objetivo trivial *bare-metal* (Cortex-M4). `verify()` decide sobre una firma
**inválida**; sin fallo debe **RECHAZAR**. El harness demuestra que un único
fallo en el punto de decisión la hace **ACEPTAR**.

## 1. Requisitos (Arch Linux)
```
sudo pacman -S --needed arm-none-eabi-gcc arm-none-eabi-binutils qemu-system-arm gdb
```
El `gdb` de Arch habla ARM por *target* remoto. Si se queja de arquitectura,
instala `arm-none-eabi-gdb` (AUR) y usa `GDB=arm-none-eabi-gdb`.

## 2. Compilar
```
make                # genera fase0.elf
```

## 3. Ejecución de referencia (sin fallo)
```
make run            # -> RESULTADO: FIRMA RECHAZADA
```
Salir de QEMU: `Ctrl-A` y luego `X`.

## 4. Campaña de inyección (automática)
```
GDB=gdb python3 inject.py
```
Genera `results.csv` e `injection_log.txt`. El veredicto se lee del registro
`r0` vía GDB (no de la salida de QEMU), por lo que es determinista e
independiente de la versión de QEMU.

### Resultado esperado
| escenario           | veredicto | fallo explotado |
|---------------------|-----------|-----------------|
| baseline            | RECHAZADA | –               |
| instruction_skip    | ACEPTADA  | SÍ              |
| verdict_corruption  | ACEPTADA  | SÍ              |

## 5. Modo manual (para capturas de pantalla)
Terminal 1:
```
make gdbserver          # QEMU detenido, gdbstub en :1234; su salida sale aqui
```
Terminal 2:
```
make GDB=gdb inject1    # inyecta (fuerza aceptacion) y continua
```
En **Terminal 1** aparecerá `RESULTADO: FIRMA ACEPTADA`: la firma inválida ha
sido aceptada por el fallo. Si gdb se detiene en un SIGTRAP, escribe `continue`
una vez más.

## Ficheros
- `verify.c`  — objetivo trivial + salida por semihosting
- `startup.c` — tabla de vectores y reset
- `link.ld`   — mapa de memoria (FLASH 0x0, RAM 0x20000000)
- `Makefile`  — `build` / `run` / `dis` / `gdbserver` / `inject`
- `inject.py` — harness: lanza QEMU+GDB, inyecta y registra resultados
