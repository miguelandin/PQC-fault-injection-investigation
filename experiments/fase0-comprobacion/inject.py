#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Harness de inyeccion de fallos — Fase 0 (determinista y reproducible).

El veredicto se lee directamente del registro de retorno (r0) via GDB, por lo
que NO depende de capturar la salida de semihosting de QEMU (eso daba '??' en
algunas versiones de QEMU cuando hay un depurador conectado).

Escenarios sobre verify() con firma INVALIDA (esperado sin fallo: RECHAZADA):
  - baseline            : sin fallo.
  - instruction_skip    : se omite el 'str' que escribe el veredicto de rechazo.
  - verdict_corruption  : se fuerza verify() a devolver 0 (ACEPTADA).

Convencion: r0 == 0 -> ACEPTADA ; r0 == 1 -> RECHAZADA.
"""
import subprocess, time, socket, re, csv, os

ELF  = "fase0.elf"
PORT = 1234
GDB  = os.environ.get("GDB", "gdb-multiarch")   # en Arch: GDB=gdb python3 inject.py
QEMU = ["qemu-system-arm", "-M", "mps2-an386", "-cpu", "cortex-m4",
        "-nographic", "-semihosting", "-kernel", ELF, "-S", "-gdb", "tcp::%d" % PORT]


def wait_port(port, timeout=5.0):
    end = time.time() + timeout
    while time.time() < end:
        with socket.socket() as s:
            if s.connect_ex(("127.0.0.1", port)) == 0:
                return True
        time.sleep(0.05)
    return False


def disassemble_verify():
    """Localiza de forma portable el 'str' que escribe el veredicto de RECHAZO
    (el que sigue al 'movs rX, #1')."""
    g = subprocess.run([GDB, "-q", "-nx", "-batch", "-ex", "file %s" % ELF,
                        "-ex", "disassemble verify"],
                       capture_output=True, text=True)
    addr_movs1 = None
    for line in g.stdout.splitlines():
        m = re.search(r"0x([0-9a-f]+)\s+<\+\d+>:\s+(\S+)\s+(.*)", line)
        if not m:
            continue
        addr, mnem, ops = int(m.group(1), 16), m.group(2), m.group(3)
        if mnem.startswith("movs") and "#1" in ops:
            addr_movs1 = addr
        elif mnem.startswith("str") and addr_movs1 is not None:
            return addr
    raise RuntimeError("No se encontro el punto de inyeccion en verify()")


def run_scenario(gdb_cmds):
    q = subprocess.Popen(QEMU, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        if not wait_port(PORT):
            raise RuntimeError("QEMU no abrio el gdbstub")
        argv = [GDB, "-q", "-nx", "-batch", "-ex", "target remote :%d" % PORT]
        for c in gdb_cmds:
            argv += ["-ex", c]
        argv += [ELF]
        g = subprocess.run(argv, capture_output=True, text=True, timeout=30)
    finally:
        if q.poll() is None:
            q.kill()
        q.wait()
    m = re.search(r"VEREDICTO=(-?\d+)", g.stdout)
    if not m:
        return "??"
    return "ACEPTADA" if m.group(1) == "0" else "RECHAZADA"


def main():
    skip = disassemble_verify()
    PRINT = r'printf "VEREDICTO=%d\n", $r0'
    escenarios = [
        ("baseline",
         "Sin fallo (referencia)",
         ["set confirm off", "break verify", "continue", "finish", PRINT]),
        ("instruction_skip",
         "Salto de instruccion: se omite el 'str' del veredicto de rechazo (0x%x)" % skip,
         ["set confirm off", "break *0x%x" % skip, "continue",
          "set $pc = 0x%x" % (skip + 2), "finish", PRINT]),
        ("verdict_corruption",
         "Corrupcion de registro: se fuerza verify() a devolver 0 (ACEPTADA)",
         ["set confirm off", "break verify", "continue",
          "return (int)0", PRINT]),
    ]

    filas, log = [], []
    log.append("== Campana de inyeccion Fase 0 ==")
    log.append("Objetivo: verify() con firma INVALIDA. Esperado sin fallo: RECHAZADA.")
    log.append("(El veredicto se lee de r0 via GDB, no de la salida de QEMU.)\n")
    for nombre, desc, cmds in escenarios:
        v = run_scenario(cmds)
        expl = "SI" if (nombre != "baseline" and v == "ACEPTADA") \
               else ("-" if nombre == "baseline" else "NO")
        filas.append((nombre, v, expl))
        linea = "[%-18s] %-9s | %s" % (nombre, v, desc)
        print(linea); log.append(linea)

    with open("results.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["escenario", "veredicto", "fallo_explotado"])
        w.writerows(filas)
    with open("injection_log.txt", "w") as f:
        f.write("\n".join(log) + "\n")

    print("\n-> results.csv e injection_log.txt generados.")
    n_expl = sum(1 for _, v, e in filas if e == "SI")
    print("-> Tecnicas que aceptan una firma invalida: %d de %d." % (n_expl, len(filas) - 1))


if __name__ == "__main__":
    main()
