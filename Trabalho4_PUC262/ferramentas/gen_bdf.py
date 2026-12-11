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


class W(str):
    """Porta ligada por fio desenhado (rota), sem trecho rotulado."""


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
        self.segs = []      # [p0, p1, nome, bus] de todos os fios
        self.portas = {}    # (instância, porta) -> (ponto, nó esperado)

    def texto_rect(self, x, y, s):
        return f"(rect {x} {y} {x + 6 * len(s) + 4} {y + 12})"

    def fio(self, p0, p1, nome=None, bus=False):
        t = ""
        if nome:
            lx = min(p0[0], p1[0]) + 2
            t = f'\t(text "{nome}" {self.texto_rect(lx, p0[1] - 14, nome)}(font "Arial" ))\n'
        self.segs.append([tuple(p0), tuple(p1), nome, bus])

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
        pos = {}
        for porta, no in ligacoes.items():
            px, py, d = portas[porta]
            ax, ay = x + px, y + py
            pos[porta] = (ax, ay)
            comp = None
            if isinstance(no, tuple):
                no, comp = no
            self.portas[(inst, porta)] = ((ax, ay), str(no))
            if isinstance(no, W):
                continue
            bus = "[" in no
            if py == 0:            # porta no topo (OE do TRI)
                self.fio((ax, ay), (ax, ay - (comp or STUB)), no, bus)
            elif py == h and px not in (0, w):  # porta embaixo (sel do BUSMUX)
                self.fio((ax, ay), (ax, ay + (comp or STUB)), no, bus)
            elif px == 0:          # lado esquerdo
                self.fio((ax - (comp or STUB * 3), ay), (ax, ay), no, bus)
            else:                  # lado direito
                self.fio((ax, ay), (ax + (comp or STUB * 3), ay), no, bus)
        return pos

    def pino(self, tipo, nome, x, y, no=None, desenhado=False):
        """tipo: input | output | bidir. (x, y) é o ponto de ligação do pino.
        desenhado=True: sem trecho rotulado (ligado por rota)."""
        no = no or nome
        self.portas[("pino", nome)] = ((x, y), no)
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
            if not desenhado:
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
            if not desenhado:
                self.fio((x - STUB * 3, y), (x, y), no, bus)

    def titulo(self, x, y, s, tam=14):
        self.itens.append(f'(text "{s}" (rect {x} {y} {x + 12 * len(s)} {y + 2 * tam})(font "Arial" (font_size {tam})))')

    def rota(self, nome, *pts, rotulo=0):
        """Fio desenhado passando pelos pontos (trechos horizontais/verticais).
        rotulo: índice do trecho que recebe o nome do nó (None = sem nome)."""
        bus = "[" in nome
        pts = [q for k, q in enumerate(pts) if k == 0 or tuple(q) != tuple(pts[k - 1])]
        # junta trechos colineares consecutivos (evita dobras falsas)
        k = 1
        while k < len(pts) - 1:
            a0, a1, a2 = pts[k - 1], pts[k], pts[k + 1]
            if (a0[0] == a1[0] == a2[0]) or (a0[1] == a1[1] == a2[1]):
                pts = pts[:k] + pts[k + 1:]
                if rotulo is not None and rotulo >= k:
                    rotulo = max(0, rotulo - 1)
            else:
                k += 1
        for i in range(len(pts) - 1):
            a, b = pts[i], pts[i + 1]
            assert a[0] == b[0] or a[1] == b[1], (nome, a, b)
            assert a != b, (nome, a)
            self.segs.append([tuple(a), tuple(b), nome if i == rotulo else None, bus, nome])

    # ---------------------------------------------------------------- verificação
    @staticmethod
    def _dentro(p, a, b):
        """p está no interior (não nas pontas) do trecho a-b?"""
        if p in (a, b):
            return False
        if a[0] == b[0] == p[0]:
            return min(a[1], b[1]) < p[1] < max(a[1], b[1])
        if a[1] == b[1] == p[1]:
            return min(a[0], b[0]) < p[0] < max(a[0], b[0])
        return False

    def _finalizar(self):
        # quebra os trechos nos pontos em T e registra as junções
        juncoes = set()
        mudou = True
        while mudou:
            mudou = False
            pontas = {s[0] for s in self.segs} | {s[1] for s in self.segs}
            for i, s in enumerate(self.segs):
                for p in pontas:
                    if self._dentro(p, s[0], s[1]):
                        novo = list(s)
                        novo[0] = p
                        novo[2] = None
                        s[1] = p
                        self.segs.append(novo)
                        juncoes.add(p)
                        mudou = True
                        break
                if mudou:
                    break
        # nenhuma porta pode cair no meio de um fio; fios colineares não podem se sobrepor
        pontos_porta = {v[0] for v in self.portas.values()}
        for s in self.segs:
            for p in pontos_porta:
                assert not self._dentro(p, s[0], s[1]), ("porta no meio de um fio", p, s)
        for i, s in enumerate(self.segs):
            for t in self.segs[i + 1:]:
                for p in (t[0], t[1]):
                    assert not self._dentro(p, s[0], s[1]), ("sobreposição", s, t)
        # conectividade: fios por geometria + fios com o mesmo nome
        pai = {}

        def raiz(k):
            pai.setdefault(k, k)
            while pai[k] != k:
                pai[k] = pai[pai[k]]
                k = pai[k]
            return k

        def une(a, b):
            pai[raiz(a)] = raiz(b)

        for s in self.segs:
            une(("pt",) + s[0], ("pt",) + s[1])
            if s[2]:
                une(("pt",) + s[0], ("nome", s[2]))
        grupos = {}
        for chave, (p, no) in self.portas.items():
            pai.setdefault(("pt",) + p, ("pt",) + p)
            grupos.setdefault(no, set()).add(raiz(("pt",) + p))
        for no, rs in grupos.items():
            assert len(rs) == 1, ("nó partido", no, [k for k, v in self.portas.items() if v[1] == no])
        dono = {}
        for no, rs in grupos.items():
            r = rs.pop()
            assert r not in dono, ("nós em curto", no, dono.get(r))
            dono[r] = no
        sozinhos = [k for k, v in self.portas.items() if sum(1 for w in self.portas.values() if w[1] == v[1]) == 1]
        return juncoes, sozinhos

    def salvar(self, caminho):
        juncoes, sozinhos = self._finalizar()
        for p0, p1, nome, bus, *_ in self.segs:
            t = ""
            if nome:
                vertical = p0[0] == p1[0]
                lx = (p0[0] + 4) if vertical else (min(p0[0], p1[0]) + 2)
                ly = (min(p0[1], p1[1]) + 4) if vertical else (p0[1] - 14)
                t = f'\t(text "{nome}" {self.texto_rect(lx, ly, nome)}(font "Arial" ))\n'
            b = "\t(bus)\n" if bus else ""
            self.itens.append(f"(connector\n{t}\t(pt {p0[0]} {p0[1]})\n\t(pt {p1[0]} {p1[1]})\n{b})")
        for j in sorted(juncoes):
            self.itens.append(f"(junction (pt {j[0]} {j[1]}))")
        with open(caminho, "w", newline="\r\n") as f:
            f.write(CABECALHO + "\n".join(self.itens) + "\n")
        return sozinhos


def p(nome):
    return f"{PROJ}/{nome}.bsf"


BUSMUX = f"{LIBS}/megafunctions/gates/busmux.bsf"
TRI = f"{LIBS}/primitives/buffer/tri.bsf"

def p(nome):
    return f"{PROJ}/{nome}.bsf"


BUSMUX = f"{LIBS}/megafunctions/gates/busmux.bsf"
TRI = f"{LIBS}/primitives/buffer/tri.bsf"

# Layout no estilo do exemplo de topo da aula 15: caminhos de dados desenhados como fios;
# sinais de controle, clock, reset e campos de rom_q ligados por nome (fios rotulados).
e = Esquema()
e.titulo(640, 8, "CPU PUC-262  -  2o. semestre/2026", 18)

# ---- pinos de entrada (ligados por nome)
e.pino("input", "nrst", 200, 64)
e.pino("input", "clk", 200, 88)

# ---- coluna 1: periféricos do barramento externo (dext)
PERIF = {"nrst": "nrst", "clk_in": "clk", "r_nwr": "r_nwr"}
rx = e.bloco(p("Trabalho3_RegX"), 240, 232, "reg_x", dict(PERIF, abus="ram_addr[8..0]",
             dbus=W("dext[7..0]"), ind_addr=W("ind_addr[8..0]")))
ram = e.bloco(p("Trabalho3_Ram480x8"), 240, 416, "ram_480x8", dict(PERIF, addr="ram_addr[8..0]",
              dio=W("dext[7..0]")))
pa = e.bloco(p("Trabalho3_PortIO"), 240, 720, "port_io_A", dict(PERIF, abus="ram_addr[8..0]",
             dbus=W("dext[7..0]"), port_io=W("port_a[7..0]")),
             parametros={"base_addr": "000000010"}, anotacao=(240, 672, 500, 704))
pb = e.bloco(p("Trabalho3_PortIO"), 240, 920, "port_io_B", dict(PERIF, abus="ram_addr[8..0]",
             dbus=W("dext[7..0]"), port_io=W("port_b[7..0]")),
             parametros={"base_addr": "000000100"}, anotacao=(240, 872, 500, 904))
e.pino("bidir", "port_a[7..0]", 560, pa["port_io"][1], desenhado=True)
e.pino("bidir", "port_b[7..0]", 560, pb["port_io"][1], desenhado=True)
e.rota("port_a[7..0]", pa["port_io"], (560, pa["port_io"][1]), rotulo=None)
e.rota("port_b[7..0]", pb["port_io"], (560, pb["port_io"][1]), rotulo=None)

# ---- buffers tri-state
ta = e.bloco(TRI, 376, 168, "tri_reg_a_dext", {"IN": W("reg_a[7..0]"), "OE": ("reg_a_on_dext", 24),
             "OUT": W("dext[7..0]")})
td = e.bloco(TRI, 528, 504, "tri_dext_dint", {"IN": W("dext[7..0]"), "OE": ("dext_on_dint", 24),
             "OUT": W("dint[7..0]")})
tu = e.bloco(TRI, 528, 600, "tri_alu_dint", {"IN": W("alu_out[7..0]"), "OE": ("alu_on_dint", 24),
             "OUT": W("dint[7..0]")})

# barramento externo dext: tronco vertical em x = 480
DX = 480
e.rota("dext[7..0]", ta["OUT"], (DX, ta["OUT"][1]), (DX, pb["dbus"][1]), pb["dbus"], rotulo=0)
for q in (rx["dbus"], ram["dio"], pa["dbus"], td["IN"]):
    e.rota("dext[7..0]", q, (DX, q[1]), rotulo=None)

# ---- multiplexador de endereço de RAM/E-S
mra = e.bloco(BUSMUX, 600, 248, "mux_ram_addr", {
    "dataa": W("ind_addr[8..0]"), "datab": ("rom_q[8..0]", 88), "sel": "ram_addr_sel",
    "result": "ram_addr[8..0]"}, parametros={"WIDTH": "9"}, anotacao=(600, 208, 700, 238))
e.rota("ind_addr[8..0]", rx["ind_addr"], mra["dataa"], rotulo=None)
e.titulo(560, 384, "sel = 0: reg_x (indireto)   sel = 1: rom_q (direto)", 8)

# ---- banco de registradores e barramento interno dint (x = 616)
rb = e.bloco(p("Trabalho2_RegBank"), 800, 504, "reg_bank", {
    "nrst": "nrst", "clk_in": "clk", "di": W("dint[7..0]"), "a_sel": "rom_q[12..11]",
    "b_sel": "rom_q[7..6]", "wr_ena": "reg_wr_ena", "a_do": W("reg_a[7..0]"), "b_do": W("reg_b[7..0]")})
IX = 640
e.rota("dint[7..0]", td["OUT"], (IX, td["OUT"][1]), (IX, tu["OUT"][1]), tu["OUT"], rotulo=0)
e.rota("dint[7..0]", (IX, rb["di"][1]), rb["di"], rotulo=None)

# ---- ULA e multiplexador da entrada B
mab = e.bloco(BUSMUX, 1064, 520, "mux_alu_b", {
    "dataa": W("reg_b[7..0]"), "datab": ("rom_q[7..0]", 72), "sel": "alu_bin_sel",
    "result": W("alu_b[7..0]")}, parametros={"WIDTH": "8"}, anotacao=(1064, 448, 1164, 478))
e.titulo(1000, 664, "sel = 0: RB   sel = 1: constante", 8)
alu = e.bloco(p("Trabalho1_ULA"), 1256, 520, "alu", {
    "entrada1": W("reg_a[7..0]"), "entrada2": W("alu_b[7..0]"), "carry": ("status[4]", 64),
    "operacao": ("alu_op[3..0]", 64), "saida": W("alu_out[7..0]"), "flags": W("flags[4..0]")})
e.rota("reg_b[7..0]", rb["b_do"], mab["dataa"], rotulo=0)
e.rota("alu_b[7..0]", mab["result"], (1216, mab["result"][1]), (1216, alu["entrada2"][1]), alu["entrada2"],
       rotulo=None)
# reg_a: vai para a ULA (entrada A) e, por cima, para o tri-state que coloca RA em dext
RY = 496
e.rota("reg_a[7..0]", rb["a_do"], (1000, rb["a_do"][1]), (1000, RY), rotulo=None)
e.rota("reg_a[7..0]", (1000, RY), (1232, RY), (1232, alu["entrada1"][1]), alu["entrada1"], rotulo=None)
e.rota("reg_a[7..0]", (1000, RY), (1000, 120), (352, 120), (352, ta["IN"][1]), ta["IN"], rotulo=1)
# saída da ULA volta ao barramento interno pelo tri-state alu_on_dint
AY = 704
e.rota("alu_out[7..0]", alu["saida"], (1448, alu["saida"][1]), (1448, AY), (504, AY), (504, tu["IN"][1]),
       tu["IN"], rotulo=0)

# ---- registrador de status
st = e.bloco(p("Trabalho2_RegStatus"), 1600, 504, "status_reg", {
    "nrst": ("nrst", 48), "clk_in": ("clk", 48), "status_reg_in": W("flags[4..0]"),
    "status_reg_wr_ena": ("st_wr_ena[4..0]", 120), "status_reg_out": "status[4..0]"})
e.rota("flags[4..0]", alu["flags"], st["status_reg_in"], rotulo=0)
e.titulo(1600, 648, "status: [4]=RC [3]=RH [2]=RZ [1]=RV [0]=RN", 8)

# ---- unidade de controle
e.bloco(p("Trabalho4_Control"), 1600, 760, "control", {
    "nrst": "nrst", "clk": "clk", "opcode": "rom_q[15..8]", "status_in": "status[4..0]",
    "reg_a_on_dext": "reg_a_on_dext", "alu_on_dint": "alu_on_dint", "dext_on_dint": "dext_on_dint",
    "alu_bin_sel": "alu_bin_sel", "ram_addr_sel": "ram_addr_sel", "reg_wr_ena": "reg_wr_ena",
    "status_reg_wr_ena": "st_wr_ena[4..0]", "alu_op": "alu_op[3..0]",
    "stack_push": "stack_push", "stack_pop": "stack_pop", "pc_ctrl": "pc_ctrl[1..0]", "r_nwr": "r_nwr"})

# ---- linha de baixo: pilha -> PC -> ROM
sk = e.bloco(p("Trabalho2_Stack"), 240, 1104, "stack", {
    "nrst": "nrst", "clk_in": "clk", "stack_in": W("pc[10..0]"), "stack_push": ("stack_push", 96),
    "stack_pop": ("stack_pop", 96), "stack_out": W("stack_out[10..0]")})
pc = e.bloco(p("Trabalho2_ProgCnt"), 680, 1104, "prog_cnt", {
    "nrst": "nrst", "clk_in": "clk", "pc_ctrl": "pc_ctrl[1..0]", "new_pc_in": "rom_q[10..0]",
    "from_stack": W("stack_out[10..0]"), "next_pc_out": W("next_pc[10..0]"), "pc_out": W("pc[10..0]")})
rom = e.bloco(p("rom_2kx16"), 1040, 1104, "rom", {
    "address": W("next_pc[10..0]"), "clock": ("clk", 48), "q": "rom_q[15..0]"})
e.titulo(1000, 1216, "ROM 2k x 16 (MegaWizard): endereco e saida registrados; q = IR", 8)
e.rota("stack_out[10..0]", sk["stack_out"], (480, sk["stack_out"][1]), (480, 1256), (640, 1256),
       (640, pc["from_stack"][1]), pc["from_stack"], rotulo=0)
e.rota("next_pc[10..0]", pc["next_pc_out"], rom["address"], rotulo=0)
e.rota("pc[10..0]", pc["pc_out"], (936, pc["pc_out"][1]), (936, 1288), (200, 1288),
       (200, sk["stack_in"][1]), sk["stack_in"], rotulo=2)

sozinhos = e.salvar(f"{PROJ}/Trabalho4_PUC262.bdf")
print("ok; portas sem par:", sozinhos)
