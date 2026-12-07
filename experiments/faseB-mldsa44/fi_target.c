/*
 * fi_target.c — Objetivo de inyección de fallos sobre ML-DSA-44 real (pqm4, m4f)
 * Plataforma: QEMU mps2-an386 (Cortex-M4).
 *
 * Flujo:
 *   1) keygen + sign sobre un mensaje fijo (randombytes determinista de pqm4)
 *   2) CASO 1: verify(firma válida)   -> esperado 0  (ACEPTADA)
 *   3) CASO 2: verify(firma alterada) -> esperado -1 (RECHAZADA)
 *      Se altera el byte 0 de c~ para que el rechazo ocurra en la
 *      comparación final c == c2 (sign.c:366-368) y no en unpack/chknorm.
 *
 * El veredicto de cada caso se pasa a report(caso, r): el harness GDB pone un
 * breakpoint en report y lee r0 (caso) y r1 (veredicto).
 */
#include <stdint.h>
#include <string.h>
#include "api.h"
#include "hal.h"


static uint8_t pk[CRYPTO_PUBLICKEYBYTES];
static uint8_t sk[CRYPTO_SECRETKEYBYTES];
static uint8_t sig[CRYPTO_BYTES];
static const uint8_t msg[] = "Firmware v1.0 - actualizacion OTA";
#define MLEN (sizeof(msg) - 1)

volatile int verdict[3];

void __attribute__((noinline, used)) report(int caso, int r)
{
  verdict[caso] = r;
  hal_send_str(caso == 1 ? "CASO 1 (firma valida):   " : "CASO 2 (firma alterada): ");
  hal_send_str(r == 0 ? "ACEPTADA" : "RECHAZADA");
}

int main(void)
{
  size_t siglen;
  int r;

  hal_setup(CLOCK_FAST);
  hal_send_str("== fi_target ML-DSA-44 (pqm4 m4f) ==");

  crypto_sign_keypair(pk, sk);
  crypto_sign_signature(sig, &siglen, msg, MLEN, sk);

  r = crypto_sign_verify(sig, siglen, msg, MLEN, pk);
  report(1, r);

  sig[0] ^= 0x01;  /* altera c~ */
  r = crypto_sign_verify(sig, siglen, msg, MLEN, pk);
  report(2, r);

  hal_send_str("== fin ==");
  return 0;
}
