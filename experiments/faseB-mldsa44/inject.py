#!/usr/bin/env python3
"""
inject.py — Campaña de inyección de fallos sobre crypto_sign_verify_ctx (ML-DSA-44, pqm4 m4f)
en QEMU mps2-an386 controlado por GDB.

Modelo: un único fallo transitorio durante la 2ª llamada a verify (firma ALTERADA).
Veredicto: se lee r1 al entrar en report(caso=2, r) -> 0 = ACEPTADA (fallo explotable).

Técnicas dirigidas (las direcciones se localizan solas en el desensamblado, así que
funciona con cualquier versión de arm-none-eabi-gcc):
  T1 skip      : saltar cada instrucción que carga -1 (valor de rechazo) en la función
  T2 reg-r0    : forzar r0=0 justo al volver de crypto_sign_verify_ctx
  T3 flag-Z    : invertir el salto condicional del bucle de comparación c==c2
                 (patrón ldrb/ldrb/cmp/b<cond>) en la iteración que difiere
Barrido:
  SWEEP        : salto de instrucción (1ª ejecución) en cada instrucción de la función

Uso:  python3 inject.py [--sweep] [--elf fi_target.elf]
Salida: results.csv + injection_log.txt
"""
import argparse, csv, re, subprocess, time, socket, os, shutil

GDB = os.environ.get("GDB") or next(
    (g for g in ("gdb-multiarch", "arm-none-eabi-gdb", "gdb") if shutil.which(g)), "gdb")
QEMU = ["qemu-system-arm", "-M", "mps2-an386", "-nographic", "-semihosting", "-S"]
FUNC = "crypto_sign_verify_ctx"


def free_port():
    s = socket.socket(); s.bind(("127.0.0.1", 0)); p = s.getsockname()[1]; s.close(); return p


def run_gdb(elf, body, timeout=120):
    """Lanza QEMU + GDB. 'body' son comandos GDB ejecutados al entrar en la 2ª llamada a verify."""
    port = free_port()
    q = subprocess.Popen(QEMU + ["-kernel", elf, "-gdb", f"tcp::{port}"],
                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    time.sleep(0.4)
    script = f"""
set pagination off
set confirm off
target remote :{port}
break {FUNC}
continue
continue
delete
{body}
break report if caso == 2
continue
printf "VERDICT %d\\n", $r1
kill
quit
"""
    path = f"/tmp/fi_{port}.gdb"
    open(path, "w").write(script)
    try:
        out = subprocess.run([GDB, "-q", "-batch", "-x", path, elf],
                             capture_output=True, text=True, timeout=timeout).stdout
    except subprocess.TimeoutExpired:
        out = "TIMEOUT"
    q.kill(); q.wait(); os.remove(path)
    m = re.search(r"VERDICT (-?\d+)", out)
    if m:
        return ("ACEPTADA" if int(m.group(1)) == 0 else "RECHAZADA"), out
    if "TIMEOUT" in out:
        return "TIMEOUT", out
    return "CRASH", out


def disasm(elf):
    """Instrucciones de FUNC como lista de (addr, texto)."""
    dis = subprocess.run(["arm-none-eabi-objdump", "-d", "--no-show-raw-insn", elf],
                         capture_output=True, text=True).stdout
    block = dis.split(f"<{FUNC}>:")[1].split("\n\n")[0]
    return [(int(m.group(1), 16), m.group(2).strip())
            for m in re.finditer(r"^\s+([0-9a-f]+):\s+(.*)$", block, re.M)]


def targeted(elf):
    ins = disasm(elf)
    t = [("baseline", "-", "", "sin inyección")]
    # T1: cada carga de -1 (0xffffffff) en la función
    for i, (a, txt) in enumerate(ins):
        if "#4294967295" in txt and i + 1 < len(ins):
            t.append(("T1_skip", f"{a:#x}",
                      f"break *{a:#x}\ncontinue\nset $pc = {ins[i+1][0]:#x}\ndelete",
                      f"salta '{txt.split(';')[0].strip()}'"))
    # T2: r0 = 0 al volver de la función (independiente del compilador)
    t.append(("T2_reg_r0", "retorno", "finish\nset $r0 = 0", "fuerza r0=0 al retornar"))
    # T3: salto condicional del bucle de comparación byte a byte.
    # Patrón: ldrb, ldrb, cmp y, en las 4 instrucciones siguientes, el primer beq/bne
    # (gcc 13 lo pone justo detrás del cmp; gcc 16 intercala los incrementos de puntero).
    for i in range(len(ins) - 2):
        w = [x[1] for x in ins[i:i+3]]
        if not (w[0].startswith("ldrb") and w[1].startswith("ldrb") and w[2].startswith("cmp")):
            continue
        for a, txt in ins[i+3:i+7]:
            if re.match(r"b(eq|ne)", txt):
                t.append(("T3_flag_Z", f"{a:#x}",
                          f"break *{a:#x} if ($xpsr & 0x40000000) == 0\ncontinue\n"
                          f"set $xpsr = $xpsr | 0x40000000\ndelete",
                          f"fuerza Z=1 en '{txt.split(';')[0].strip()}' del bucle c==c2"))
                break
            if re.match(r"\w+s(\.\w)?\s", txt) or txt.startswith(("cmp", "tst", "b")):
                break   # otra instrucción toca los flags o salta: no es el patrón
        break
    return t


def sweep_targets(elf):
    """Lista (addr, siguiente_addr) de cada instrucción de la función."""
    addrs = [a for a, _ in disasm(elf)]
    return [(a, b) for a, b in zip(addrs, addrs[1:])]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--elf", default="fi_target.elf")
    ap.add_argument("--sweep", action="store_true")
    a = ap.parse_args()

    rows, log = [], open("injection_log.txt", "w")
    print(f"GDB: {GDB}")
    for name, addr, body, desc in targeted(a.elf):
        v, out = run_gdb(a.elf, body)
        rows.append({"tecnica": name, "direccion": addr, "descripcion": desc, "veredicto": v})
        log.write(f"### {name} @ {addr}: {v}\n{out}\n")
        print(f"{name:12s} {addr:8s} {v:10s} {desc}")

    if a.sweep:
        tg = sweep_targets(a.elf)
        print(f"Barrido: {len(tg)} instrucciones")
        for addr, nxt in tg:
            body = f"break *{addr:#x}\ncontinue\nset $pc = {nxt:#x}\ndelete"
            v, out = run_gdb(a.elf, body, timeout=60)
            rows.append({"tecnica": "SWEEP_skip", "direccion": f"{addr:#x}",
                         "descripcion": "salto 1ª ejecución", "veredicto": v})
            log.write(f"### SWEEP {addr:#x}: {v}\n")
            if v != "RECHAZADA":
                print(f"  {addr:#x} -> {v}")

    with open("results.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["tecnica", "direccion", "descripcion", "veredicto"])
        w.writeheader(); w.writerows(rows)
    log.close()


if __name__ == "__main__":
    main()
