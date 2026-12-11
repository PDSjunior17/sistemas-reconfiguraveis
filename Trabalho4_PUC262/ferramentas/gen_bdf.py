#!/usr/bin/env python3
"""Gera o diagrama esquemático do topo (Trabalho4_PUC262.bdf).

Os blocos são lidos dos .bsf do projeto (gerados pelo Quartus) e da biblioteca do
Quartus (BUSMUX, TRI). Cada porta recebe um trecho de fio rotulado com o nome do
nó; fios com o mesmo nome ficam ligados (como no exemplo de topo da aula 15).

Uso: python3 gen_bdf.py <pasta_do_projeto> <pasta_libraries_do_quartus>
"""
import re
import sys

PROJ, LIBS = sys.argv[1], sys.argv[2]

CABECALHO = """/*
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
(header "graphic" (version "1.3"))
"""

STUB = 40  # comprimento do fio rotulado


def ler_simbolo(caminho):
    txt = open(caminho, encoding="latin-1").read()
    i = txt.index("(symbol")
    # pega o bloco (symbol ...) balanceando parênteses
    nivel, j = 0, i
    while True:
        if txt[j] == "(":
            nivel += 1
        elif txt[j] == ")":
            nivel -= 1
            if nivel == 0:
                break
        j += 1
    bloco = txt[i:j + 1]
    m = re.search(r"\(rect (-?\d+) (-?\d+) (-?\d+) (-?\d+)\)", bloco)
    x0, y0, x1, y1 = map(int, m.groups())
    # portas: nome, ponto, direção
    portas = {}
    for pm in re.finditer(r"\(port\s*\(pt (\d+) (\d+)\)\s*\((input|output|bidir)\)\s*\(text \"([^\"]+)\"", bloco):
        px, py, d, nome = int(pm.group(1)), int(pm.group(2)), pm.group(3), pm.group(4)
        nome_curto = re.sub(r"\[.*\]", "", nome)
        portas[nome_curto] = (px, py, d)
    return bloco, (x1 - x0, y1 - y0), portas


class Esquema:
    def __init__(self):
        self.itens = []
        self.n = 0

    def texto_rect(self, x, y, s):
        return f"(rect {x} {y} {x + 6 * len(s) + 4} {y + 12})"

    def fio(self, p0, p1, nome=None, bus=False):
        t = ""
        if nome:
            lx = min(p0[0], p1[0]) + 2
            t = f'\t(text "{nome}" {self.texto_rect(lx, p0[1] - 14, nome)}(font "Arial" ))\n'
        b = "\t(bus)\n" if bus else ""
        self.itens.append(f"(connector\n{t}\t(pt {p0[0]} {p0[1]})\n\t(pt {p1[0]} {p1[1]})\n{b})")

    def bloco(self, arquivo, x, y, inst, ligacoes, parametros=None, anotacao=None):
        """ligacoes: {porta: nome_do_no}; a largura do barramento vem do nome do nó."""
        corpo, (w, h), portas = ler_simbolo(arquivo)
        corpo = re.sub(r"\(rect -?\d+ -?\d+ -?\d+ -?\d+\)", f"(rect {x} {y} {x + w} {y + h})", corpo, count=1)
        # segundo texto = nome da instância
        textos = list(re.finditer(r'\(text\s*"([^"]*)"', corpo))
        t2 = textos[1]
        corpo = corpo[:t2.start(1)] + inst + corpo[t2.end(1):]
        if parametros:
            for nome, valor in parametros.items():
                corpo, k = re.subn(r'(\(parameter\s*"' + nome + r'"\s*)"[^"]*"', r'\1"' + valor + '"', corpo)
                assert k == 1, (arquivo, nome)
        if anotacao:
            corpo = re.sub(r"\(annotation_block \(parameter\)\s*\(rect [^)]*\)\)",
                           f"(annotation_block (parameter)(rect {anotacao[0]} {anotacao[1]} {anotacao[2]} {anotacao[3]}))",
                           corpo)
        self.itens.append(corpo)
        for porta, no in ligacoes.items():
            px, py, d = portas[porta]
            ax, ay = x + px, y + py
            bus = "[" in no
            if py == 0:            # porta no topo (OE do TRI)
                self.fio((ax, ay), (ax, ay - STUB), no, bus)
            elif py == h and px not in (0, w):  # porta embaixo (sel do BUSMUX)
                self.fio((ax, ay), (ax, ay + STUB), no, bus)
            elif px == 0:          # lado esquerdo
                self.fio((ax - STUB * 3, ay), (ax, ay), no, bus)
            else:                  # lado direito
                self.fio((ax, ay), (ax + STUB * 3, ay), no, bus)

    def pino(self, tipo, nome, x, y, no=None):
        """tipo: input | output | bidir. (x, y) é o ponto de ligação do pino."""
        no = no or nome
        bus = "[" in nome
        if tipo == "input":
            rx = x - 168
            self.itens.append(f"""(pin
	(input)
	(rect {rx} {y - 8} {x} {y + 8})
	(text "INPUT" (rect 133 0 161 10)(font "Arial" (font_size 6)))
	(text "{nome}" (rect 5 0 {5 + 6 * len(nome)} 12)(font "Arial" ))
	(pt 168 8)
	(drawing
		(line (pt 92 12)(pt 117 12)(line_width 1))
		(line (pt 92 4)(pt 117 4)(line_width 1))
		(line (pt 121 8)(pt 168 8)(line_width 1))
		(line (pt 92 12)(pt 92 4)(line_width 1))
		(line (pt 117 4)(pt 121 8)(line_width 1))
		(line (pt 117 12)(pt 121 8)(line_width 1))
	)
	(text "VCC" (rect 136 7 156 17)(font "Arial" (font_size 6)))
)""")
            self.fio((x, y), (x + STUB * 3, y), no, bus)
        else:
            d = "bidir" if tipo == "bidir" else "output"
            lab = "BIDIR" if tipo == "bidir" else "OUTPUT"
            vcc = '\n\t(text "VCC" (rect 4 7 21 17)(font "Arial" (font_size 6)))' if tipo == "bidir" else ""
            seta = ("""		(line (pt 56 4)(pt 78 4)(line_width 1))
		(line (pt 0 8)(pt 52 8)(line_width 1))
		(line (pt 56 12)(pt 78 12)(line_width 1))
		(line (pt 78 4)(pt 82 8)(line_width 1))
		(line (pt 78 12)(pt 82 8)(line_width 1))
		(line (pt 56 4)(pt 52 8)(line_width 1))
		(line (pt 52 8)(pt 56 12)(line_width 1))""" if tipo == "bidir" else """		(line (pt 0 8)(pt 52 8)(line_width 1))
		(line (pt 52 4)(pt 78 4)(line_width 1))
		(line (pt 52 12)(pt 78 12)(line_width 1))
		(line (pt 52 12)(pt 52 4)(line_width 1))
		(line (pt 78 4)(pt 82 8)(line_width 1))
		(line (pt 82 8)(pt 78 12)(line_width 1))
		(line (pt 78 12)(pt 82 8)(line_width 1))""")
            self.itens.append(f"""(pin
	({d})
	(rect {x} {y - 8} {x + 176} {y + 8})
	(text "{lab}" (rect 1 0 39 10)(font "Arial" (font_size 6)))
	(text "{nome}" (rect 90 0 {90 + 6 * len(nome)} 12)(font "Arial" ))
	(pt 0 8)
	(drawing
{seta}
	){vcc}
)""")
            self.fio((x - STUB * 3, y), (x, y), no, bus)

    def titulo(self, x, y, s, tam=14):
        self.itens.append(f'(text "{s}" (rect {x} {y} {x + 12 * len(s)} {y + 2 * tam})(font "Arial" (font_size {tam})))')

    def salvar(self, caminho):
        with open(caminho, "w", newline="\r\n") as f:
            f.write(CABECALHO + "\n".join(self.itens) + "\n")


def p(nome):
    return f"{PROJ}/{nome}.bsf"


BUSMUX = f"{LIBS}/megafunctions/gates/busmux.bsf"
TRI = f"{LIBS}/primitives/buffer/tri.bsf"

e = Esquema()
e.titulo(700, 0, "CPU PUC-262  -  2o. semestre/2026", 18)

# ---- pinos de entrada
e.pino("input", "nrst", 200, 80)
e.pino("input", "clk", 200, 112)

# ---- coluna 1: periféricos do barramento externo e pilha
X1 = 300
e.bloco(p("Trabalho3_RegX"), X1, 160, "reg_x", {
    "nrst": "nrst", "clk_in": "clk", "abus": "ram_addr[8..0]", "r_nwr": "r_nwr",
    "dbus": "dext[7..0]", "ind_addr": "ind_addr[8..0]"})
e.bloco(p("Trabalho3_Ram480x8"), X1, 360, "ram_480x8", {
    "nrst": "nrst", "clk_in": "clk", "addr": "ram_addr[8..0]", "r_nwr": "r_nwr",
    "dio": "dext[7..0]"})
e.bloco(p("Trabalho3_PortIO"), X1, 560, "port_io_A", {
    "nrst": "nrst", "clk_in": "clk", "abus": "ram_addr[8..0]", "r_nwr": "r_nwr",
    "dbus": "dext[7..0]", "port_io": "port_a[7..0]"},
    parametros={"base_addr": "000000010"}, anotacao=(X1, 520, X1 + 260, 552))
e.bloco(p("Trabalho3_PortIO"), X1, 800, "port_io_B", {
    "nrst": "nrst", "clk_in": "clk", "abus": "ram_addr[8..0]", "r_nwr": "r_nwr",
    "dbus": "dext[7..0]", "port_io": "port_b[7..0]"},
    parametros={"base_addr": "000000100"}, anotacao=(X1, 760, X1 + 260, 792))
e.pino("bidir", "port_a[7..0]", X1 + 330, 608)
e.pino("bidir", "port_b[7..0]", X1 + 330, 848)
e.bloco(p("Trabalho2_Stack"), X1, 1040, "stack", {
    "nrst": "nrst", "clk_in": "clk", "stack_in": "pc[10..0]", "stack_push": "stack_push",
    "stack_pop": "stack_pop", "stack_out": "stack_out[10..0]"})

# ---- coluna 2: endereço da RAM, barramentos e banco de registradores
X2 = 860
e.bloco(BUSMUX, X2, 160, "mux_ram_addr", {
    "dataa": "ind_addr[8..0]", "datab": "rom_q[8..0]", "sel": "ram_addr_sel",
    "result": "ram_addr[8..0]"}, parametros={"WIDTH": "9"}, anotacao=(X2, 120, X2 + 100, 150))
e.titulo(X2 - 120, 300, "sel = 0: reg_x (indireto)   sel = 1: rom_q (direto)", 8)

e.bloco(TRI, X2, 380, "tri_reg_a_dext", {"IN": "reg_a[7..0]", "OE": "reg_a_on_dext", "OUT": "dext[7..0]"})
e.bloco(TRI, X2, 480, "tri_dext_dint", {"IN": "dext[7..0]", "OE": "dext_on_dint", "OUT": "dint[7..0]"})
e.bloco(TRI, X2, 580, "tri_alu_dint", {"IN": "alu_out[7..0]", "OE": "alu_on_dint", "OUT": "dint[7..0]"})

e.bloco(p("Trabalho2_RegBank"), X2, 700, "reg_bank", {
    "nrst": "nrst", "clk_in": "clk", "di": "dint[7..0]", "a_sel": "rom_q[12..11]",
    "b_sel": "rom_q[7..6]", "wr_ena": "reg_wr_ena", "a_do": "reg_a[7..0]", "b_do": "reg_b[7..0]"})
e.bloco(p("Trabalho2_ProgCnt"), X2, 1040, "prog_cnt", {
    "nrst": "nrst", "clk_in": "clk", "pc_ctrl": "pc_ctrl[1..0]", "new_pc_in": "rom_q[10..0]",
    "from_stack": "stack_out[10..0]", "next_pc_out": "next_pc[10..0]", "pc_out": "pc[10..0]"})

# ---- coluna 3: ULA e ROM
X3 = 1420
e.bloco(BUSMUX, X3, 380, "mux_alu_b", {
    "dataa": "reg_b[7..0]", "datab": "rom_q[7..0]", "sel": "alu_bin_sel",
    "result": "alu_b[7..0]"}, parametros={"WIDTH": "8"}, anotacao=(X3, 340, X3 + 100, 370))
e.titulo(X3 - 60, 520, "sel = 0: RB   sel = 1: constante", 8)
e.bloco(p("Trabalho1_ULA"), X3, 640, "alu", {
    "entrada1": "reg_a[7..0]", "entrada2": "alu_b[7..0]", "carry": "status[4]",
    "operacao": "alu_op[3..0]", "saida": "alu_out[7..0]", "flags": "flags[4..0]"})
e.bloco(p("rom_2kx16"), X3, 1040, "rom", {
    "address": "next_pc[10..0]", "clock": "clk", "q": "rom_q[15..0]"})
e.titulo(X3 - 60, 1140, "ROM 2k x 16 (MegaWizard): endereco e saida registrados; q = IR", 8)

# ---- coluna 4: registrador de status e controle
X4 = 1980
e.bloco(p("Trabalho2_RegStatus"), X4, 160, "status_reg", {
    "nrst": "nrst", "clk_in": "clk", "status_reg_in": "flags[4..0]",
    "status_reg_wr_ena": "status_reg_wr_ena[4..0]", "status_reg_out": "status[4..0]"})
e.titulo(X4, 300, "status: [4]=RC [3]=RH [2]=RZ [1]=RV [0]=RN", 8)
e.bloco(p("Trabalho4_Control"), X4, 520, "control", {
    "nrst": "nrst", "clk": "clk", "opcode": "rom_q[15..8]", "status_in": "status[4..0]",
    "reg_a_on_dext": "reg_a_on_dext", "alu_on_dint": "alu_on_dint", "dext_on_dint": "dext_on_dint",
    "alu_bin_sel": "alu_bin_sel", "ram_addr_sel": "ram_addr_sel", "reg_wr_ena": "reg_wr_ena",
    "status_reg_wr_ena": "status_reg_wr_ena[4..0]", "alu_op": "alu_op[3..0]",
    "stack_push": "stack_push", "stack_pop": "stack_pop", "pc_ctrl": "pc_ctrl[1..0]", "r_nwr": "r_nwr"})

e.salvar(f"{PROJ}/Trabalho4_PUC262.bdf")
print("ok")
