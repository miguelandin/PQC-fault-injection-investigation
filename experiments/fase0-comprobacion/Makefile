# Fase 0 — harness de inyeccion de fallos en emulacion (QEMU + GDB)
CC      = arm-none-eabi-gcc
OBJDUMP = arm-none-eabi-objdump
CFLAGS  = -mcpu=cortex-m4 -mthumb -ffreestanding -nostartfiles -nostdlib -O0 -g
QEMU    = qemu-system-arm
QFLAGS  = -M mps2-an386 -cpu cortex-m4 -nographic -semihosting
GDB     = gdb-multiarch

ELF = fase0.elf

all: $(ELF)

$(ELF): verify.c startup.c link.ld
	$(CC) $(CFLAGS) -T link.ld -o $(ELF) startup.c verify.c

# Ejecucion de referencia (sin fallo): debe imprimir FIRMA RECHAZADA
run: $(ELF)
	$(QEMU) $(QFLAGS) -kernel $(ELF)

# Desensamblado del punto de decision
dis: $(ELF)
	$(OBJDUMP) -d $(ELF)

# Arranca QEMU detenido con gdbstub en el puerto 1234
gdbserver: $(ELF)
	$(QEMU) $(QFLAGS) -kernel $(ELF) -S -gdb tcp::1234

# Campana de inyeccion automatica (inject.py lanza su propio QEMU)
inject: $(ELF)
	GDB=$(GDB) python3 inject.py

# Inyeccion unica interactiva: requiere 'make gdbserver' en otra terminal.
# Fuerza la aceptacion y continua; QEMU (Terminal 1) imprime FIRMA ACEPTADA.
inject1: $(ELF)
	$(GDB) -q -ex "target remote :1234" -ex "set confirm off" \
	       -ex "break verify" -ex "continue" -ex "return (int)0" -ex "continue" $(ELF)

clean:
	rm -f $(ELF)

.PHONY: all run dis gdbserver inject inject1 clean
