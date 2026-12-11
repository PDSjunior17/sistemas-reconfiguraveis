#!/usr/bin/env python3
"""Gera arquivos .vwf (Vector Waveform File) para a simulação funcional do PUC-262.

Uso: python3 gen_vwf.py <destino.vwf> <duração_ns> [port_b: "t0=valor,t1=valor,..."]
  ex.: python3 gen_vwf.py sim.vwf 2000 "0=00,600=5A,1200=A5"

Entradas: nrst (0 nos primeiros 25 ns), clk (50 MHz, período de 20 ns), port_a (Z),
port_b (valores dados). Também são incluídos nós internos para acompanhar a execução.
"""
import sys

PERIODO = 20.0
T_RESET = 25.0

# (nome, largura, direção, base) - largura 1 = bit
C = "Trabalho4_Control:control|"
ROM_Q = "rom_2kx16:rom|altsyncram:altsyncram_component|altsyncram_2i71:auto_generated|q_a"
SONDAS = [
    ("port_a~result", 8, "OUTPUT", "Hexadecimal"),
    ("port_b~result", 8, "OUTPUT", "Hexadecimal"),
    (C + "pres_state.reset_state", 1, "BURIED", "Binary"),
    (C + "pres_state.fetch_only", 1, "BURIED", "Binary"),
    (C + "pres_state.fetch_exec", 1, "BURIED", "Binary"),
    ("Trabalho2_ProgCnt:prog_cnt|pc", 11, "BURIED", "Hexadecimal"),
    (ROM_Q, 16, "BURIED", "Hexadecimal"),
    (C + "alu_op", 4, "BURIED", "Binary"),
    (C + "alu_bin_sel", 1, "BURIED", "Binary"),
    (C + "ram_addr_sel", 1, "BURIED", "Binary"),
    (C + "r_nwr", 1, "BURIED", "Binary"),
    (C + "reg_a_on_dext", 1, "BURIED", "Binary"),
    (C + "dext_on_dint", 1, "BURIED", "Binary"),
    (C + "alu_on_dint", 1, "BURIED", "Binary"),
    (C + "reg_wr_ena", 1, "BURIED", "Binary"),
    (C + "stack_push", 1, "BURIED", "Binary"),
    (C + "stack_pop", 1, "BURIED", "Binary"),
    (C + "status_reg_wr_ena", 5, "BURIED", "Binary"),
    ("Trabalho2_RegStatus:status_reg|registradores", 5, "BURIED", "Binary"),
    ("Trabalho2_RegBank:reg_bank|R0", 8, "BURIED", "Hexadecimal"),
    ("Trabalho2_RegBank:reg_bank|R1", 8, "BURIED", "Hexadecimal"),
    ("Trabalho2_RegBank:reg_bank|R2", 8, "BURIED", "Hexadecimal"),
    ("Trabalho2_RegBank:reg_bank|R3", 8, "BURIED", "Hexadecimal"),
    ("Trabalho2_Stack:stack|pilha[0]", 11, "BURIED", "Hexadecimal"),
    ("Trabalho3_RegX:reg_x|reg_xl", 8, "BURIED", "Hexadecimal"),
    ("Trabalho3_RegX:reg_x|reg_xh", 8, "BURIED", "Hexadecimal"),
    ("Trabalho3_PortIO:port_io_A|dir_reg", 8, "BURIED", "Hexadecimal"),
    ("Trabalho3_PortIO:port_io_A|port_reg", 8, "BURIED", "Hexadecimal"),
]


def filho(nome, i):
    """Nome do bit i de um barramento (a saída de pino bidirecional é port_a[i]~result)."""
    if nome.endswith("~result"):
        base = nome[:-len("~result")]
        return f"{base}[{i}]~result"
    return f"{nome}[{i}]"


CAB = """/*
WARNING: Do NOT edit the input and output ports in this file in a text
editor if you plan to continue editing the block that represents it in
the Block Editor! File corruption is VERY likely to occur.
*/

/*
Copyright (C) 1991-2010 Altera Corporation
Your use of Altera Corporation's design tools, logic functions
and other software and tools, and its AMPP partner logic
functions, and any output files from any of the foregoing
(including device programming or simulation files), and any
associated documentation or information are expressly subject
to the terms and conditions of the Altera Program License
Subscription Agreement, Altera MegaCore Function License
Agreement, or other applicable license agreement, including,
without limitation, that your use is for the sole purpose of
programming logic devices manufactured by Altera and sold by
Altera or its authorized distributors.  Please refer to the
applicable agreement for further details.
*/
"""


def gerar(destino, dur, port_b, sondas=None):
    sondas = SONDAS if sondas is None else sondas
    sinais = []      # (nome, largura, direção, base, transições_por_bit ou None)

    def nivel_constante(v):
        return [(v, dur)]

    # nrst
    sinais.append(("nrst", 1, "INPUT", "Binary", [[("0", T_RESET), ("1", dur - T_RESET)]]))
    # clk: começa em 0, sobe em 10 ns, 30 ns, ...
    n = int(dur // PERIODO)
    clk = []
    for _ in range(n):
        clk += [("0", PERIODO / 2), ("1", PERIODO / 2)]
    resto = dur - n * PERIODO
    if resto > 0:
        clk.append(("0", resto))
    sinais.append(("clk", 1, "INPUT", "Binary", [clk]))
    # port_a: só saída -> estímulo em alta impedância
    sinais.append(("port_a", 8, "BIDIR", "Hexadecimal", [nivel_constante("Z")] * 8))
    # port_b: valores dados
    pts = sorted(port_b.items())
    bits = []
    for b in range(7, -1, -1):
        tr = []
        for i, (t, v) in enumerate(pts):
            t1 = pts[i + 1][0] if i + 1 < len(pts) else dur
            tr.append((str((v >> b) & 1), t1 - t))
        bits.append(tr)
    sinais.append(("port_b", 8, "BIDIR", "Hexadecimal", bits))
    for nome, w, d, base in sondas:
        sinais.append((nome, w, d, base, None))

    out = [CAB, "HEADER\n{\n\tVERSION = 1;\n\tTIME_UNIT = ns;\n\tDATA_OFFSET = 0.0;",
           f"\tDATA_DURATION = {dur:.1f};\n\tSIMULATION_TIME = 0.0;\n\tGRID_PHASE = 0.0;",
           f"\tGRID_PERIOD = {PERIODO:.1f};\n\tGRID_DUTY_CYCLE = 50;\n}}\n"]

    def decl(nome, tipo, w, lsb, d, pai):
        out.append(f'SIGNAL("{nome}")\n{{\n\tVALUE_TYPE = NINE_LEVEL_BIT;\n\tSIGNAL_TYPE = {tipo};'
                   f'\n\tWIDTH = {w};\n\tLSB_INDEX = {lsb};\n\tDIRECTION = {d};\n\tPARENT = "{pai}";\n}}\n')

    for nome, w, d, base, _ in sinais:
        if w == 1:
            decl(nome, "SINGLE_BIT", 1, -1, d, "")
        else:
            decl(nome, "BUS", w, 0, d, "")
            for i in range(w - 1, -1, -1):
                decl(filho(nome, i), "SINGLE_BIT", 1, -1, d, nome)

    def lista(nome, tr):
        corpo = "".join(f"\t\tLEVEL {v} FOR {t:.1f};\n" for v, t in tr)
        out.append(f'TRANSITION_LIST("{nome}")\n{{\n\tNODE\n\t{{\n\t\tREPEAT = 1;\n{corpo}\t}}\n}}\n')

    for nome, w, d, base, tr in sinais:
        if tr is None:
            tr = [nivel_constante("X")] * w
        if w == 1:
            lista(nome, tr[0])
        else:
            for k, i in enumerate(range(w - 1, -1, -1)):
                lista(filho(nome, i), tr[k])

    idx = 0
    for nome, w, d, base, _ in sinais:
        filhos = list(range(idx + 1, idx + 1 + w)) if w > 1 else []
        out.append(f'DISPLAY_LINE\n{{\n\tCHANNEL = "{nome}";\n\tEXPAND_STATUS = COLLAPSED;\n\tRADIX = {base};'
                   f'\n\tTREE_INDEX = {idx};\n\tTREE_LEVEL = 0;' +
                   (f"\n\tCHILDREN = {', '.join(map(str, filhos))};" if filhos else "") + "\n}\n")
        pai = idx
        idx += 1
        if w > 1:
            for i in range(w - 1, -1, -1):
                out.append(f'DISPLAY_LINE\n{{\n\tCHANNEL = "{filho(nome, i)}";\n\tEXPAND_STATUS = COLLAPSED;'
                           f'\n\tRADIX = {base};\n\tTREE_INDEX = {idx};\n\tTREE_LEVEL = 1;\n\tPARENT = {pai};\n}}\n')
                idx += 1

    out.append("TIME_BAR\n{\n\tTIME = 0;\n\tMASTER = TRUE;\n}\n;\n")
    with open(destino, "w", newline="\r\n") as f:
        f.write("\n".join(out))


if __name__ == "__main__":
    dest, dur = sys.argv[1], float(sys.argv[2])
    pb = {0.0: 0}
    if len(sys.argv) > 3:
        pb = {}
        for item in sys.argv[3].split(","):
            t, v = item.split("=")
            pb[float(t)] = int(v, 16)
    gerar(dest, dur, pb)
