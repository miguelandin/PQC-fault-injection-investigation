#!/bin/sh
# Campaña completa de la Fase C con el compilador instalado (compila y ataca todas las variantes).
# Uso:  ./campana.sh [carpeta_de_resultados]      (por defecto results/; para gcc 16: results/gcc16)
# Requisito previo: pqm4 compilado (ver README). Duración aproximada: 10-15 min con 2 núcleos.
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
cd "$HERE"
R=${1:-results}
mkdir -p "$R"
arm-none-eabi-gcc --version | head -1 > "$R/toolchain.txt"
qemu-system-arm --version | head -1 >> "$R/toolchain.txt"
./build.sh > "$R/build.log" 2>&1
python3 inject.py --elf fi_H0.elf   --sweep --branch --out "$R/results_H0.csv"
python3 inject.py --elf fi_H1v1.elf --sweep --branch --out "$R/results_H1v1.csv"
python3 inject.py --elf fi_H1v2.elf --sweep --branch --out "$R/results_H1v2.csv"
python3 inject.py --elf fi_H1.elf   --sweep --branch --out "$R/results_H1.csv"
python3 inject.py --elf fi_H2.elf --call 3 --sweep --branch --out "$R/results_H2.csv"
python3 inject.py --elf fi_H2.elf --call 4 --sweep --branch --out "$R/results_H2_call4.csv"
python3 inject.py --elf fi_H2.elf --func verify_policy --call 2 --sweep --branch --out "$R/results_H2_policy.csv"
: > "$R/bench.txt"
for v in H0 H1 H2; do
  printf "%s " $v >> "$R/bench.txt"
  timeout 300 qemu-system-arm -M mps2-an386 -nographic -semihosting -icount shift=0 \
    -kernel bench_$v.elf 2>&1 | tr -d '\r' | grep -o 'BENCH.*' >> "$R/bench.txt"
done
cat "$R/bench.txt"
