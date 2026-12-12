/* Fase 0 — objetivo trivial bare-metal (Cortex-M4)
 *
 * Analogia del punto de decision de una verificacion de firma:
 *   verify() devuelve 0 = ACEPTADA, 1 = RECHAZADA.
 * Con una firma INVALIDA el resultado correcto es RECHAZADA (1).
 *
 * El harness de inyeccion (GDB) demostrara que un unico fallo
 * (corrupcion de registro o salto de instruccion) en este punto
 * hace que una firma invalida pase a ACEPTARSE.
 *
 * Salida por semihosting ARM (sin newlib): SYS_WRITE0 / SYS_EXIT.
 */

static void sh_write0(const char *s)
{
    register int r0 asm("r0") = 0x04;          /* SYS_WRITE0 */
    register const char *r1 asm("r1") = s;
    asm volatile("bkpt 0xAB" : : "r"(r0), "r"(r1) : "memory");
}

static void sh_exit(void)
{
    register int r0 asm("r0") = 0x18;          /* SYS_EXIT */
    register int r1 asm("r1") = 0x20026;       /* ADP_Stopped_ApplicationExit */
    asm volatile("bkpt 0xAB" : : "r"(r0), "r"(r1) : "memory");
}

/* noinline + volatile para que el punto de decision sea un objetivo
 * estable y visible para el depurador (no se optimiza ni se inlinea). */
__attribute__((noinline))
int verify(int firma_valida)
{
    volatile int veredicto = 0;                /* optimista: ACEPTADA */
    if (firma_valida != 1) {
        veredicto = 1;                         /* corrige a RECHAZADA */
    }
    return veredicto;
}

int main(void)
{
    int firma_valida = 0;                      /* firma INVALIDA */
    int r = verify(firma_valida);

    if (r == 0)
        sh_write0("RESULTADO: FIRMA ACEPTADA\n");
    else
        sh_write0("RESULTADO: FIRMA RECHAZADA\n");

    sh_exit();
    for (;;) { }
    return 0;
}
