#!/usr/bin/env python3
"""Roda a simulação funcional do PUC-262 no Quartus 9.1 (via wine) e mostra o resultado.

Uso:
  python3 rodar_sim.py <programa.mif> <duração_ns> [port_b "t=val,..."] [--salvar destino.vwf]

O projeto é copiado para uma pasta temporária, a ROM é apontada para <programa.mif>,
o netlist funcional é gerado e o simulador roda com --overwrite_waveform (o .vwf passa a
conter as formas de onda resultantes). Sondas que não existem no netlist são removidas.
Ao final é impressa uma tabela com o estado a cada ciclo de clock (amostrado na borda de
descida, no meio do ciclo).
"""
import os
import re
import shutil
import subprocess
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(AQUI)
sys.path.insert(0, AQUI)
import gen_vwf  # noqa: E402

Q = os.environ.get("QUARTUS_BIN", "/home/paulo/Downloads/altera/91sp2/quartus/bin")
TMP = os.environ.get("SIM_TMP", os.path.expanduser("~/.cache/tp4-scratch/sim"))


def wine(exe, *args):
    r = subprocess.run(["wine", f"{Q}/{exe}", *args], cwd=TMP, capture_output=True, text=True,
                       errors="replace")
    return r.stdout + r.stderr


def preparar(mif):
    shutil.rmtree(TMP, ignore_errors=True)
    os.makedirs(TMP)
    for f in os.listdir(PROJ):
        if f.endswith((".vhd", ".bsf", ".bdf", ".qpf", ".qsf", ".qip", ".mif")):
            shutil.copy(os.path.join(PROJ, f), TMP)
    for f in ("rom_2kx16.vhd", "Trabalho4_PUC262.qsf"):
        c = os.path.join(TMP, f)
        s = open(c, encoding="latin-1").read().replace("progfinal.mif", mif)
        open(c, "w", encoding="latin-1").write(s)
    out = wine("quartus_map.exe", "Trabalho4_PUC262", "--generate_functional_sim_netlist")
    if "was successful" not in out:
        raise SystemExit("\n".join(l for l in out.splitlines() if l.startswith("Error")))


def simular(dur, port_b, sondas):
    vwf = os.path.join(TMP, "Trabalho4_PUC262.vwf")
    gen_vwf.gerar(vwf, dur, port_b, sondas)
    out = wine("quartus_sim.exe", "Trabalho4_PUC262", "--mode=functional",
               "--vector_source=Trabalho4_PUC262.vwf", "--overwrite_waveform=on")
    if "Simulator was successful" not in out:
        raise SystemExit("\n".join(l for l in out.splitlines() if "Error" in l))
    faltando = set(re.findall(r'Can\'t find (?:corresponding )?node(?: name)? "([^"]+)"', out))
    return vwf, faltando


def ler_niveis(corpo):
    """Expande a lista de transições (com NODE/REPEAT aninhados) em [(t_ini, t_fim, valor)]."""
    # parser simples por pilha, usando o texto original
    pilha = [[1, []]]
    for m in re.finditer(r"NODE\s*\{|REPEAT = (\d+);|LEVEL (\S+) FOR ([\d.]+);|\}", corpo):
        g = m.group(0)
        if g.startswith("NODE"):
            pilha.append([1, []])
        elif m.group(1):
            pilha[-1][0] = int(m.group(1))
        elif m.group(2):
            pilha[-1][1].append((m.group(2), float(m.group(3))))
        elif g == "}" and len(pilha) > 1:
            rep, itens = pilha.pop()
            pilha[-1][1].extend(itens * rep)
    seq, t = [], 0.0
    for v, d in pilha[0][1]:
        seq.append((t, t + d, v))
        t += d
    return seq


def valor_em(seq, t):
    for a, b, v in seq:
        if a <= t < b:
            return v
    return seq[-1][2] if seq else "?"


def ler_resultado(vwf):
    s = open(vwf, encoding="latin-1").read()
    r = {}
    for m in re.finditer(r'TRANSITION_LIST\("([^"]+)"\)\s*\{(.*?)\n\}', s, re.S):
        r[m.group(1)] = ler_niveis(m.group(2))
    return r


def barramento(res, nome, w, t):
    bits = [valor_em(res[gen_vwf.filho(nome, i)], t) for i in range(w - 1, -1, -1)]
    if any(b not in "01" for b in bits):
        # Z ou X em todos os bits: mostra a letra; mistura: "?"
        return (bits[0] if len(set(bits)) == 1 else "?") * ((w + 3) // 4)
    v = int("".join(bits), 2)
    return f"{v:0{(w + 3) // 4}X}"


def tabela(res, dur, sondas):
    C = gen_vwf.C
    nomes = {s[0] for s in sondas}

    def tem(n):
        return n in nomes

    cols = [("t(ns)", lambda t: f"{t:6.0f}")]
    cols.append(("estado", lambda t: "reset" if valor_em(res[C + "pres_state.reset_state"], t) == "1"
                 else "f_only" if valor_em(res[C + "pres_state.fetch_only"], t) == "1" else "f_exec"))
    cols.append(("pc", lambda t: barramento(res, "Trabalho2_ProgCnt:prog_cnt|pc", 11, t)))
    cols.append(("IR", lambda t: barramento(res, gen_vwf.ROM_Q, 16, t)))
    for n, w in (("pc_ctrl", 2), ("alu_op", 4), ("status_reg_wr_ena", 5)):
        if tem(C + n):
            cols.append((n.replace("status_reg_wr_ena", "st_wr"),
                         (lambda nn, ww: lambda t: "".join(valor_em(res[f"{C}{nn}[{i}]"], t)
                                                            for i in range(ww - 1, -1, -1)))(n, w)))
    for n in ("r_nwr", "reg_a_on_dext", "dext_on_dint", "alu_on_dint", "reg_wr_ena", "alu_bin_sel",
              "ram_addr_sel", "stack_push", "stack_pop"):
        if tem(C + n):
            ab = {"reg_a_on_dext": "aDx", "dext_on_dint": "DxI", "alu_on_dint": "uI", "reg_wr_ena": "rW",
                  "alu_bin_sel": "bS", "ram_addr_sel": "mS", "stack_push": "psh", "stack_pop": "pop",
                  "r_nwr": "rNw"}[n]
            cols.append((ab, (lambda nn: lambda t: valor_em(res[C + nn], t))(n)))
    cols.append(("CHZVN", lambda t: "".join(valor_em(res[f"Trabalho2_RegStatus:status_reg|registradores[{i}]"], t)
                                            for i in range(4, -1, -1))))
    for r in "0123":
        cols.append((f"R{r}", (lambda rr: lambda t: barramento(res, f"Trabalho2_RegBank:reg_bank|R{rr}", 8, t))(r)))
    cols.append(("topo", lambda t: barramento(res, "Trabalho2_Stack:stack|pilha[0]", 11, t)))
    cols.append(("RX", lambda t: barramento(res, "Trabalho3_RegX:reg_x|reg_xh", 8, t)[-1] +
                 barramento(res, "Trabalho3_RegX:reg_x|reg_xl", 8, t)))
    cols.append(("port_a", lambda t: barramento(res, "port_a~result", 8, t)))
    cols.append(("port_b", lambda t: barramento(res, "port_b~result", 8, t)))
    linhas = [" ".join(f"{c[0]:>6}" for c in cols)]
    t = gen_vwf.PERIODO
    while t < dur:
        linhas.append(" ".join(f"{c[1](t):>6}" for c in cols))
        t += gen_vwf.PERIODO
    return "\n".join(linhas)


def main():
    args = sys.argv[1:]
    salvar = None
    if "--salvar" in args:
        i = args.index("--salvar")
        salvar = args[i + 1]
        del args[i:i + 2]
    mif, dur = args[0], float(args[1])
    pb = {0.0: 0}
    if len(args) > 2:
        pb = {float(a): int(b, 16) for a, b in (x.split("=") for x in args[2].split(","))}
    preparar(mif)
    sondas = list(gen_vwf.SONDAS)
    vwf, faltando = simular(dur, pb, sondas)
    if faltando:
        def ok(s):
            nome, w = s[0], s[1]
            todos = [nome] if w == 1 else [gen_vwf.filho(nome, i) for i in range(w)]
            return not any(x in faltando for x in todos)
        print("sondas removidas (não existem no netlist):",
              ", ".join(s[0].split("|")[-1] for s in sondas if not ok(s)))
        sondas = [s for s in sondas if ok(s)]
        vwf, faltando = simular(dur, pb, sondas)
    res = ler_resultado(vwf)
    print(tabela(res, dur, sondas))
    if salvar:
        shutil.copy(vwf, salvar)
        print("formas de onda salvas em", salvar)


if __name__ == "__main__":
    main()
