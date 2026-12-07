#!/bin/sh
# Compila fi_target.elf contra pqm4 (submódulo en third_party/pqm4).
# Requisito previo, una vez:  (cd $PQM4 && make PLATFORM=mps2-an386 bin/crypto_sign_ml-dsa-44_m4f_test.bin)
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
PQM4=${PQM4:-$HERE/../../third_party/pqm4}
I=$PQM4/crypto_sign/ml-dsa-44/m4f
cd "$PQM4"
arm-none-eabi-gcc -mcpu=cortex-m4 -mthumb -mfloat-abi=hard -mfpu=fpv4-sp-d16 -std=gnu99 \
  -I"$PQM4/common" -I"$PQM4/mupq/common" -I"$I" -O3 -g3 -fno-common \
  -DMPS2_AN386 -DMUPQ -DMUPQ_NAMESPACE= -DPQM4 \
  --specs=nosys.specs -ffreestanding -Tobj/ldscript.ld -Lobj \
  -o "$HERE/fi_target.elf" "$HERE/fi_target.c" \
  mupq/common/fips202.c common/keccakf1600.S \
  $I/packing.c $I/poly.c $I/polyvec.c $I/rounding.c $I/sign.c $I/smallpoly.c $I/symmetric-shake.c \
  $I/pointwise_mont.s $I/vector.s $I/ntt.S $I/smallntt_769.S \
  -lpqm4hal -lm
echo "OK -> $HERE/fi_target.elf"
