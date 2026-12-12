#!/bin/sh
# Compila las variantes de la Fase C contra pqm4 (submódulo en third_party/pqm4).
#   fi_H0.elf  pqm4 sin modificar
#   fi_H1.elf  sign_hardened.c (comparación endurecida + borrado de c~/c2)
#   fi_H2.elf  H1 + doble verificación en el llamador
#   fi_H1v1.elf  1ª versión de H1 (ret = -1 por defecto), vulnerable
#   fi_H1v2.elf  2ª versión de H1 (veredicto derivado, decisión única), vulnerable
# y las mismas con -DBENCH (bench_H*.elf) para medir el coste.
# Requisito previo, una vez:  (cd $PQM4 && make PLATFORM=mps2-an386 bin/crypto_sign_ml-dsa-44_m4f_test.bin)
#   Variables opcionales: OUT (carpeta de salida, por defecto esta) y EXTRA_CFLAGS
#   (p. ej. "-DFI_MSG=\"otro-mensaje\" -DFI_ALT_BYTE=17", lo usa robustez.sh).
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
OUT=${OUT:-$HERE}
PQM4=${PQM4:-$HERE/../../third_party/pqm4}
I=$PQM4/crypto_sign/ml-dsa-44/m4f
cd "$PQM4"

build() {  # build <salida.elf> <sign.c> [flags...]
  out=$1; signc=$2; shift 2
  arm-none-eabi-gcc -mcpu=cortex-m4 -mthumb -mfloat-abi=hard -mfpu=fpv4-sp-d16 -std=gnu99 \
    -I"$PQM4/common" -I"$PQM4/mupq/common" -I"$I" -O3 -g3 -fno-common \
    -DMPS2_AN386 -DMUPQ -DMUPQ_NAMESPACE= -DPQM4 $EXTRA_CFLAGS "$@" \
    --specs=nosys.specs -ffreestanding -Tobj/ldscript.ld -Lobj \
    -o "$OUT/$out" "$HERE/fi_target.c" \
    mupq/common/fips202.c common/keccakf1600.S \
    $I/packing.c $I/poly.c $I/polyvec.c $I/rounding.c "$signc" $I/smallpoly.c $I/symmetric-shake.c \
    $I/pointwise_mont.s $I/vector.s $I/ntt.S $I/smallntt_769.S \
    -lpqm4hal -lm
  echo "OK -> $out"
}

for b in "" BENCH; do
  p=fi; f=""; [ -n "$b" ] && { p=bench; f=-DBENCH; }
  build ${p}_H0.elf "$I/sign.c" $f
  build ${p}_H1.elf "$HERE/sign_hardened.c" $f
  build ${p}_H2.elf "$HERE/sign_hardened.c" -DDOUBLE_VERIFY $f
done
# Primera versión de H1 (documentada como intento fallido en el README)
build fi_H1v1.elf "$HERE/sign_hardened_v1.c"
build fi_H1v2.elf "$HERE/sign_hardened_v2.c"
