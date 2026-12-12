/* Fase 0 — arranque minimo Cortex-M4 (sin newlib).
 * Tabla de vectores: [0] = puntero de pila inicial, [1] = Reset_Handler.
 * El programa solo usa variables locales (pila) y literales en FLASH,
 * por lo que no se inicializan .data ni .bss (se mantiene trivial).
 */

extern int main(void);
extern unsigned long _estack;

void Reset_Handler(void)
{
    main();
    for (;;) { }
}

__attribute__((section(".isr_vector"), used))
const void *const vectors[] = {
    (const void *)&_estack,     /* SP inicial               */
    (const void *)Reset_Handler /* vector de reset          */
};
