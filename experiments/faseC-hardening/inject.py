#!/usr/bin/env python3
"""
inject.py — Campaña de inyección de la Fase C (contramedidas) sobre crypto_sign_verify_ctx
(ML-DSA-44, pqm4 m4f) en QEMU mps2-an386 controlado por GDB.

Derivado de experiments/faseB-mldsa44/inject.py. Cambios:
  --call N   el fallo se inyecta en la N-ésima entrada a verify (por defecto 2, la 1ª llamada
             del CASO 2; con doble verificación, H2, es la 3ª).
  --branch   barrido de inversión de salto: en cada salto condicional de la función se fuerza,
             una sola vez, el camino contrario (modelo "test inversion" de CARDIS 2023).
  --jobs J   ejecuciones en paralelo.
  --func F   función atacada (por defecto crypto_sign_verify_ctx; con verify_policy se ataca la
             decisión del llamador en H2).

Modelo: un único fallo transitorio en la llamada elegida. Veredicto: r1 al entrar en
report(caso=2, r) -> 0 = ACEPTADA (fallo explotable).

Técnicas dirigidas (direcciones localizadas en el desensamblado):
  T1 skip   : saltar cada instrucción que carga -1 (valor de rechazo) en la función
  T2 reg-r0 : forzar r0=0 al volver de crypto_sign_verify_ctx
  T3 flag-Z : invertir el salto del bucle de comparación c==c2 (patrón ldrb/ldrb/cmp/b<cond>),
              solo si existe (no existe en la versión endurecida)
Barridos:
  SWEEP_skip   : salto de instrucción (1ª ejecución) en cada instrucción de la función
  SWEEP_branch : inversión de cada salto condicional (1ª ejecución)

Uso:  python3 inject.py --elf fi_H1.elf [--call 2] [--sweep] [--branch] [--out results_H1.csv]
      python3 inject.py --elf fi_H2.elf --func verify_policy --call 2 --sweep --branch
"""
import argparse, csv, re, subprocess, time, socket, os, shutil
from concurrent.futures import ThreadPoolExecutor

GDB = os.environ.get("GDB") or next(
    (g for g in ("gdb-multiarch", "arm-none-eabi-gdb", "gdb") if shutil.which(g)), "gdb")
QEMU = ["qemu-system-arm", "-M", "mps2-an386", "-nographic", "-semihosting", "-S"]
FUNC = "crypto_sign_verify_ctx"
CALL = 2


def free_port():
    s = socket.socket(); s.bind(("127.0.0.1", 0)); p = s.getsockname()[1]; s.close(); return p


def run_gdb(elf, body, timeout=120):
    """Lanza QEMU + GDB. 'body' son comandos GDB ejecutados al entrar en la llamada CALL a verify."""
    port = free_port()
    q = subprocess.Popen(QEMU + ["-kernel", elf, "-gdb", f"tcp::{port}"],
                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    time.sleep(0.4)
    conts = "continue\n" * CALL
    script = f"""
set pagination off
set confirm off
target remote :{port}
break {FUNC}
{conts}delete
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


def disasm_all(elf):
    """Todas las líneas de FUNC, incluidas las constantes .word, como (addr, texto)."""
    dis = subprocess.run(["arm-none-eabi-objdump", "-d", "--no-show-raw-insn", elf],
                         capture_output=True, text=True).stdout
    block = dis.split(f"<{FUNC}>:")[1].split("\n\n")[0]
    return [(int(m.group(1), 16), m.group(2).strip())
            for m in re.finditer(r"^\s+([0-9a-f]+):\s+(.*)$", block, re.M)]


def disasm(elf):
    """Instrucciones de FUNC (sin las constantes .word) como lista de (addr, texto)."""
    return [(a, t) for a, t in disasm_all(elf) if not t.startswith(".word")]


def func_end(elf):
    """Dirección siguiente al final de FUNC, según la tabla de símbolos."""
    nm = subprocess.run(["arm-none-eabi-nm", "-S", elf], capture_output=True, text=True).stdout
    for line in nm.splitlines():
        f = line.split()
        if len(f) == 4 and f[3] == FUNC:
            return (int(f[0], 16) & ~1) + int(f[1], 16)
    return None


def targeted(elf):
    ins = disasm(elf)
    t = [("baseline", "-", "", "sin inyección")]
    for i, (a, txt) in enumerate(ins):
        if "#4294967295" in txt and i + 1 < len(ins):
            t.append(("T1_skip", f"{a:#x}",
                      f"break *{a:#x}\ncontinue\nset $pc = {ins[i+1][0]:#x}\ndelete",
                      f"salta '{txt.split(';')[0].strip()}'"))
    t.append(("T2_reg_r0", "retorno", "finish\nset $r0 = 0", "fuerza r0=0 al retornar"))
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
                break
        break
    return t


def sweep_targets(elf):
    """(instrucción, dirección siguiente) para TODAS las instrucciones de la función.
    La siguiente dirección es la de la línea posterior del listado (aunque sea una constante
    .word) o, para la última, el final de la función. Hasta el 11/12/2026 la última
    instrucción (el retorno) quedaba fuera del barrido de la Fase C."""
    lines = disasm_all(elf)
    end = func_end(elf)
    out = []
    for i, (a, t) in enumerate(lines):
        if t.startswith(".word"):
            continue
        nxt = lines[i + 1][0] if i + 1 < len(lines) else end
        if nxt is not None:
            out.append((a, nxt))
    return out


COND = re.compile(r"^(b(eq|ne|cs|hs|cc|lo|mi|pl|vs|vc|hi|ls|ge|lt|gt|le)(\.[nw])?|cbn?z)\s")


def branch_targets(elf):
    """(addr, destino, siguiente) de cada salto condicional de la función."""
    ins = disasm(elf)
    out = []
    for i, (a, txt) in enumerate(ins[:-1]):
        if COND.match(txt):
            m = re.search(r"\b([0-9a-f]+) <", txt)
            if m:
                out.append((a, int(m.group(1), 16), ins[i + 1][0]))
    return out


def main():
    global CALL, FUNC
    ap = argparse.ArgumentParser()
    ap.add_argument("--elf", default="fi_H1.elf")
    ap.add_argument("--call", type=int, default=2)
    ap.add_argument("--sweep", action="store_true")
    ap.add_argument("--branch", action="store_true")
    ap.add_argument("--jobs", type=int, default=2)
    ap.add_argument("--out", default="results.csv")
    ap.add_argument("--func", default=FUNC)
    a = ap.parse_args()
    CALL = a.call
    FUNC = a.func

    jobs = [(n, ad, b, d, 120) for n, ad, b, d in targeted(a.elf)]
    if a.sweep:
        jobs += [("SWEEP_skip", f"{ad:#x}",
                  f"break *{ad:#x}\ncontinue\nset $pc = {nx:#x}\ndelete", "salto 1ª ejecución", 60)
                 for ad, nx in sweep_targets(a.elf)]
    if a.branch:
        for ad, dst, nx in branch_targets(a.elf):
            for to, lab in ((dst, "fuerza salto tomado"), (nx, "fuerza salto no tomado")):
                jobs.append(("SWEEP_branch", f"{ad:#x}",
                             f"break *{ad:#x}\ncontinue\nset $pc = {to:#x}\ndelete",
                             f"{lab} (-> {to:#x})", 60))

    print(f"GDB: {GDB} · elf: {a.elf} · función: {FUNC} · llamada: {CALL} · ejecuciones: {len(jobs)}")
    with ThreadPoolExecutor(a.jobs) as ex:
        res = list(ex.map(lambda j: run_gdb(a.elf, j[2], j[4]), jobs))

    rows = []
    log_path = os.path.splitext(a.out)[0] + "_log.txt"
    with open(log_path, "w") as log:
        for (n, ad, b, d, _), (v, out) in zip(jobs, res):
            rows.append({"tecnica": n, "direccion": ad, "descripcion": d, "veredicto": v})
            log.write(f"### {n} @ {ad} ({d}): {v}\n")
            if not n.startswith("SWEEP") or v == "ACEPTADA":
                print(f"{n:13s} {ad:8s} {v:10s} {d}")
    with open(a.out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["tecnica", "direccion", "descripcion", "veredicto"])
        w.writeheader(); w.writerows(rows)


if __name__ == "__main__":
    main()
