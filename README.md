# PQC-fault-injection-investigation

Deterministic fault injection framework (QEMU+GDB) for evaluating and hardening Post-Quantum Cryptography (Dilithium/ML-DSA) signature verification on bare-metal ARM Cortex-M4.

Investigación de la asignatura *Técnicas y Metodologías de Investigación en Ciberseguridad*: resistencia de la verificación de firmas ML-DSA (Dilithium) frente a inyección de fallos, en emulación determinista QEMU + GDB.

## Estructura

```
docs/                       memoria intermedia, propuesta, análisis de fuentes, plan, CHANGELOG
  paper/                    memoria final en LaTeX (memoria.tex, figuras y PDF compilado)
experiments/
  fase0-comprobacion/       fase 0: harness sobre un programa de control mínimo (sin pqm4)
  faseB-mldsa44/            fases 1 y 2: inyección de fallos sobre ML-DSA-44 real (pqm4)
  faseC-hardening/          fase 3: contramedidas de software, campaña completa y pruebas de robustez
third_party/pqm4/           submódulo pqm4 (commit 0dd10ee)
```

## Dependencias (Arch Linux)

| Paquete | Para qué |
|---|---|
| `git`, `make` | clonar submódulos y compilar pqm4 |
| `arm-none-eabi-gcc` | compilador cruzado Cortex-M4 |
| `arm-none-eabi-binutils` | `objdump` (el desensamblado lo usa `inject.py`) |
| `arm-none-eabi-newlib` | librería C bare-metal (`nosys.specs`); sin ella falla la compilación |
| `qemu-system-arm` | emulador de la placa `mps2-an386` (Cortex-M4) |
| `gdb` | control de QEMU e inyección de fallos (el `gdb` de Arch ya soporta ARM; `arm-none-eabi-gdb` es alternativa) |
| `python` (≥ 3.8) | `inject.py` (solo librería estándar, sin `pip`) |

```
sudo pacman -S --needed git make arm-none-eabi-gcc arm-none-eabi-binutils \
    arm-none-eabi-newlib qemu-system-arm gdb python
```

En Debian/Ubuntu el equivalente es `gcc-arm-none-eabi libnewlib-arm-none-eabi qemu-system-arm gdb-multiarch python3`.
`inject.py` usa `gdb-multiarch`, `arm-none-eabi-gdb` o `gdb`, el primero que encuentre; se puede forzar con `GDB=/ruta/al/gdb`.

## Puesta en marcha (una sola vez)

```
git clone --recurse-submodules https://github.com/miguelandin/PQC-fault-injection-investigation.git
cd PQC-fault-injection-investigation/third_party/pqm4
git submodule update --init --recursive mupq        # Keccak/SHAKE y código común
make PLATFORM=mps2-an386 bin/crypto_sign_ml-dsa-44_m4f_test.bin
qemu-system-arm -M mps2-an386 -nographic -semihosting \
    -kernel elf/crypto_sign_ml-dsa-44_m4f_test.elf  # debe imprimir "OK Signature did verify correctly!" (Ctrl-A X para salir)
```

El `make` genera `obj/libpqm4hal.a` y `obj/ldscript.ld`, que necesitan los experimentos.

## Experimentos

| Experimento | Qué hace | Instrucciones |
|---|---|---|
| `experiments/fase0-comprobacion` | Modelo de fallo sobre un programa de control mínimo (no necesita pqm4) | [README](experiments/fase0-comprobacion/README.md) |
| `experiments/faseB-mldsa44` | Fallos sobre `crypto_sign_verify` de ML-DSA-44 (pqm4 `m4f`) | [README](experiments/faseB-mldsa44/README.md) |
| `experiments/faseC-hardening` | Contramedidas (comparación endurecida y doble verificación), campaña completa, coste y robustez | [README](experiments/faseC-hardening/README.md) |

Resumen rápido:

```
cd experiments/faseB-mldsa44
bash build.sh
qemu-system-arm -M mps2-an386 -nographic -semihosting -kernel fi_target.elf   # baseline
python inject.py            # técnicas dirigidas
python inject.py --sweep    # + barrido de salto de instrucción (~2 min)
```

Resultado esperado: baseline RECHAZADA; T1 (salto) y T2 (corrupción de `r0`) ACEPTADA; T3 (flag Z, 1 fallo) RECHAZADA.

```
cd experiments/faseC-hardening
./campana.sh results/<compilador>   # todas las variantes, barridos y coste (~15 min)
./robustez.sh                       # otros mensajes y bytes alterados (~25 min)
```

Resultado esperado: H0 con 2 puntos explotables más T1 y T2; H1 sin puntos explotables salvo T2; H2 sin ninguna aceptación.

## Problemas conocidos

- `cannot read spec file 'nosys.specs'` → falta `arm-none-eabi-newlib`.
- `No rule to make target 'mupq/common/...'` → falta `git submodule update --init --recursive mupq` dentro de `third_party/pqm4`.
- `obj/ldscript.ld: No such file` al ejecutar `build.sh` → no se ha compilado pqm4 (paso `make` de la puesta en marcha).
- Las direcciones de los resultados en `results/` corresponden a `arm-none-eabi-gcc` 13.2.1 y las de `results/gcc16/` a 16.2; `inject.py` las recalcula solo para el binario que compiles.
- Al reproducir con otro compilador, guarda los resultados en otra carpeta (`./campana.sh results/gcc16`) para no sobrescribir los versionados.
