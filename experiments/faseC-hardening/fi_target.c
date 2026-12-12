/*
 * fi_target.c — Objetivo de la Fase C (contramedidas) sobre ML-DSA-44 (pqm4, m4f)
 * Plataforma: QEMU mps2-an386 (Cortex-M4). Basado en experiments/faseB-mldsa44/fi_target.c.
 *
 * Variantes (las elige build.sh):
 *   H0  pqm4 sin modificar (referencia, igual que la Fase B)
 *   H1  sign_hardened.c: comparación endurecida + borrado de c~/c2
 *   H2  H1 + doble verificación en el llamador (-DDOUBLE_VERIFY)
 *
 * Flujo:
 *   CASO 1: verify(firma válida)   -> esperado 0  (ACEPTADA)
 *   CASO 2: verify(firma alterada) -> esperado -1 (RECHAZADA)
 * El veredicto final de cada caso se pasa a report(caso, r); el harness GDB lee r1.
 *
 * Con -DBENCH se mide además el coste de verify (hal_get_time) en el CASO 1.
 */
#include <stdint.h>
#include <string.h>
#include <stdio.h>
#include "api.h"
#include "hal.h"

static uint8_t pk[CRYPTO_PUBLICKEYBYTES];
static uint8_t sk[CRYPTO_SECRETKEYBYTES];
static uint8_t sig[CRYPTO_BYTES];
/* Mensaje y byte alterado configurables para las pruebas de robustez (robustez.sh);
 * los valores por defecto son los de todas las campañas de la Fase C. */
#ifndef FI_MSG
#define FI_MSG "Firmware v1.0 - actualizacion OTA"
#endif
#ifndef FI_ALT_BYTE
#define FI_ALT_BYTE 0
#endif
static const uint8_t msg[] = FI_MSG;
#define MLEN (sizeof(msg) - 1)

volatile int verdict[3];

void __attribute__((noinline, used)) report(int caso, int r)
{
  verdict[caso] = r;
  hal_send_str(caso == 1 ? "CASO 1 (firma valida):   " : "CASO 2 (firma alterada): ");
  hal_send_str(r == 0 ? "ACEPTADA" : "RECHAZADA");
}

/* Decisión del llamador. Con DOUBLE_VERIFY la firma se verifica dos veces y solo
 * se acepta si ambas llamadas devuelven 0: un único fallo en una de ellas
 * (p. ej. forzar r0=0 al retornar) ya no basta. */
static int __attribute__((noinline)) verify_policy(size_t siglen)
{
#ifdef DOUBLE_VERIFY
  volatile int r1 = crypto_sign_verify(sig, siglen, msg, MLEN, pk);
  volatile int r2 = crypto_sign_verify(sig, siglen, msg, MLEN, pk);
  if (r1 == 0 && r2 == 0)
    return 0;
  return -1;
#else
  return crypto_sign_verify(sig, siglen, msg, MLEN, pk);
#endif
}

int main(void)
{
  size_t siglen;
  int r;

  hal_setup(CLOCK_FAST);
  hal_send_str("== fi_target Fase C (ML-DSA-44, pqm4 m4f) ==");

  crypto_sign_keypair(pk, sk);
  crypto_sign_signature(sig, &siglen, msg, MLEN, sk);

#ifdef BENCH
  uint64_t t0 = hal_get_time();
#endif
  r = verify_policy(siglen);
#ifdef BENCH
  uint64_t t1 = hal_get_time();
  char buf[64];
  snprintf(buf, sizeof buf, "BENCH verify_policy: %llu", (unsigned long long)(t1 - t0));
  hal_send_str(buf);
#endif
  report(1, r);

  sig[FI_ALT_BYTE] ^= 0x01;  /* altera c~ (bytes 0..31) */
  r = verify_policy(siglen);
  report(2, r);

  hal_send_str("== fin ==");
  return 0;
}
