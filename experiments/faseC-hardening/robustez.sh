#!/bin/sh
# Pruebas de robustez de la Fase C: repite T1-T3 y los barridos de H0, H1 y H2 con otros
# mensajes firmados y otros bytes de c~ alterados, para comprobar que los resultados no
# dependen de una firma concreta. Escribe results/robustez/<caso>_H*.csv
# Uso: ./robustez.sh   (requiere haber compilado pqm4, ver README)
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
cd "$HERE"
mkdir -p results/robustez build-robustez
run_case() {  # run_case <nombre> <mensaje sin espacios> <byte alterado>
  name=$1; msg=$2; byte=$3
  mkdir -p build-robustez/$name
  OUT="$HERE/build-robustez/$name" EXTRA_CFLAGS="-DFI_MSG=\"$msg\" -DFI_ALT_BYTE=$byte" ./build.sh >/dev/null 2>&1
  for v in H0 H1 H2; do
    call=2; [ $v = H2 ] && call=3
    python3 inject.py --elf build-robustez/$name/fi_$v.elf --call $call --sweep --branch \
      --out results/robustez/${name}_$v.csv | grep -E "ACEPTADA|ejecuciones"
  done
}
run_case caso1_byte17 "Firmware-v1.0-actualizacion-OTA" 17
run_case caso2_byte31 "Firmware-v1.0-actualizacion-OTA" 31
run_case caso3_byte0 "Bootloader-stage2-build-20261211" 0
run_case caso4_byte0 "x" 0
