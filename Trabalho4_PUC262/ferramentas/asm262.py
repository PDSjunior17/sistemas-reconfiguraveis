#!/usr/bin/env python3
"""Montador e simulador de referência do PUC-262.

Uso:
    python3 asm262.py montar  programa.asm  programa.mif   # gera o .mif (2048 x 16)
    python3 asm262.py listar  programa.asm                  # mostra a listagem (end, hexa, binário, fonte)
    python3 asm262.py simular programa.asm [ciclos] [port_b]  # executa e mostra as escritas na port_A

Sintaxe do fonte (uma instrução por linha):
    ; comentário
    ORG 020h                 ; muda o endereço de montagem
    rotulo: MOVI R0, 0FFh    ; rótulos podem ser usados nos desvios
    EQU NOME, valor          ; constante (pode ser usada no lugar de números)
Números: 0FFh / FFh (hexa com sufixo h), 0x1F, 0b1010 ou decimal.
"""
import re
import sys
import unicodedata

ALU2 = {"MOV": 0, "OR": 1, "XOR": 2, "AND": 3, "ADDC": 4, "ADD": 5, "SUBC": 6, "SUB": 7}
ALUI = {"MOVI": 0, "ORI": 1, "XORI": 2, "ANDI": 3, "ADDCI": 4, "ADDI": 5, "SUBCI": 6, "SUBI": 7}
ALU1 = {"NOT": 0, "SRA": 1, "SRL": 2, "SLL": 3, "RRC": 4, "RLC": 5, "RR": 6, "RL": 7}
MEMD = {"WR": 0, "RD": 1}
MEMX = {"WRX": 0, "RDX": 1}
JUMP = {"JMP": 0, "JC": 1, "JH": 2, "JZ": 3, "JV": 4, "JN": 5, "CALL": 8}
SEM_OPERANDO = {"RET": 0b1110, "NOP": 0b1111}

DEPTH = 2048


def numero(txt, simbolos):
    t = txt.strip()
    if t.upper() in simbolos:
        return simbolos[t.upper()]
    if re.fullmatch(r"[0-9A-Fa-f]+[hH]", t):
        return int(t[:-1], 16)
    return int(t, 0)


def registrador(txt):
    m = re.fullmatch(r"[Rr]([0-3])", txt.strip())
    if not m:
        raise ValueError(f"registrador inválido: {txt!r}")
    return int(m.group(1))


def ler_fonte(caminho):
    """Retorna lista de (linha_no, endereço, mnemônico, operandos, texto) e a tabela de símbolos."""
    linhas = open(caminho, encoding="utf-8").read().splitlines()
    simbolos, itens, end = {}, [], 0
    for n, bruta in enumerate(linhas, 1):
        texto = bruta.split(";")[0].strip()
        if not texto:
            continue
        m = re.match(r"^([A-Za-z_]\w*)\s*:\s*(.*)$", texto)
        if m:
            simbolos[m.group(1).upper()] = end
            texto = m.group(2).strip()
            if not texto:
                continue
        partes = texto.split(None, 1)
        mnem = partes[0].upper()
        ops = [o.strip() for o in partes[1].split(",")] if len(partes) > 1 else []
        if mnem == "ORG":
            end = numero(ops[0], simbolos)
            continue
        if mnem == "EQU":
            simbolos[ops[0].upper()] = numero(ops[1], simbolos)
            continue
        itens.append((n, end, mnem, ops, bruta.strip()))
        end += 1
    return itens, simbolos


def codificar(mnem, ops, s):
    if mnem in ALU2:
        return (registrador(ops[0]) << 11) | (ALU2[mnem] << 8) | (registrador(ops[1]) << 6)
    if mnem in ALUI:
        k = numero(ops[1], s)
        assert 0 <= k <= 255, f"constante fora de 8 bits: {k}"
        return (0b001 << 13) | (registrador(ops[0]) << 11) | (ALUI[mnem] << 8) | k
    if mnem in ALU1:
        return (0b010 << 13) | (registrador(ops[0]) << 11) | (ALU1[mnem] << 8)
    if mnem in MEMD:
        a = numero(ops[1], s)
        assert 0 <= a <= 0x1FF, f"endereço fora de 9 bits: {a}"
        return (0b011 << 13) | (registrador(ops[0]) << 11) | (MEMD[mnem] << 9) | a
    if mnem in MEMX:
        return (0b011 << 13) | (registrador(ops[0]) << 11) | (1 << 10) | (MEMX[mnem] << 9)
    if mnem in JUMP:
        a = numero(ops[0], s)
        assert 0 <= a < DEPTH, f"endereço de ROM inválido: {a}"
        return (1 << 15) | (JUMP[mnem] << 11) | a
    if mnem in SEM_OPERANDO:
        return (1 << 15) | (SEM_OPERANDO[mnem] << 11)
    raise ValueError(f"mnemônico desconhecido: {mnem}")


def montar(caminho):
    itens, s = ler_fonte(caminho)
    rom, listagem = {}, []
    for n, end, mnem, ops, texto in itens:
        try:
            palavra = codificar(mnem, ops, s)
        except Exception as e:
            raise SystemExit(f"{caminho}:{n}: {e}")
        if end in rom:
            raise SystemExit(f"{caminho}:{n}: endereço {end:03X}h usado duas vezes")
        rom[end] = palavra
        listagem.append((end, palavra, texto))
    return rom, listagem


def binario(p):
    b = f"{p:016b}"
    f = b[:3]
    if f[0] == "1":
        return f"{b[0]} {b[1:5]} {b[5:]}"
    if f in ("000",):
        return f"{f} {b[3:5]} {b[5:8]} {b[8:10]} {b[10:]}"
    if f in ("001", "010"):
        return f"{f} {b[3:5]} {b[5:8]} {b[8:]}"
    return f"{f} {b[3:5]} {b[5]} {b[6]} {b[7:]}"


def gerar_mif(rom, listagem, destino, fonte):
    out = [f"-- PUC-262: memória de programa gerada a partir de {fonte}",
           "-- End  Hexa  Instrução", ]
    out += [f"-- {e:03X}  {p:04X}  {t}" for e, p, t in sorted(listagem)]
    out += ["", "WIDTH=16;", f"DEPTH={DEPTH};", "", "ADDRESS_RADIX=HEX;", "DATA_RADIX=HEX;", "",
            "CONTENT BEGIN"]
    end = 0
    while end < DEPTH:
        if end in rom:
            out.append(f"\t{end:03X}  :   {rom[end]:04X};")
            end += 1
        else:
            fim = end
            while fim + 1 < DEPTH and fim + 1 not in rom:
                fim += 1
            if fim == end:
                out.append(f"\t{end:03X}  :   0000;")
            else:
                out.append(f"\t[{end:03X}..{fim:03X}]  :   0000;")
            end = fim + 1
    out.append("END;")
    texto = "\n".join(out) + "\n"
    # o Quartus 9.1 lê o .mif como ASCII: remove acentos dos comentários
    texto = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    with open(destino, "w", newline="\r\n") as f:
        f.write(texto)


# ---------------------------------------------------------------- simulador
def alu(op, a, b, cin):
    """Mesma ULA do trabalho 1. Retorna (resultado, flags[C,H,Z,V,N] como dict)."""
    c = h = v = 0
    if op == 0:
        r = b
    elif op == 1:
        r = a | b
    elif op == 2:
        r = a ^ b
    elif op == 3:
        r = a & b
    elif op in (4, 5):
        ci = cin if op == 4 else 0
        t = a + b + ci
        r, c = t & 0xFF, (t >> 8) & 1
        h = (((a & 15) + (b & 15) + ci) >> 4) & 1
        v = int((a >> 7) == (b >> 7) and (r >> 7) != (a >> 7))
    elif op in (6, 7):
        ci = cin if op == 6 else 0
        t = (a - b - ci) & 0x1FF
        r, c = t & 0xFF, (t >> 8) & 1
        h = (((a & 15) - (b & 15) - ci) & 0x1F) >> 4
        v = int((a >> 7) != (b >> 7) and (r >> 7) != (a >> 7))
    elif op == 8:
        r = (~a) & 0xFF
    elif op == 9:
        r, c = (a & 0x80) | (a >> 1), a & 1
    elif op == 10:
        r, c = a >> 1, a & 1
    elif op == 11:
        r, c = (a << 1) & 0xFF, a >> 7
    elif op == 12:
        r, c = (cin << 7) | (a >> 1), a & 1
    elif op == 13:
        r, c = ((a << 1) & 0xFF) | cin, a >> 7
    elif op == 14:
        r, c = ((a & 1) << 7) | (a >> 1), a & 1
    else:
        r, c = ((a << 1) & 0xFF) | (a >> 7), a >> 7
    return r, {"C": c, "H": h, "Z": int(r == 0), "V": v, "N": r >> 7}


class PUC262:
    def __init__(self, rom, port_b=0):
        self.rom, self.port_b = rom, port_b
        self.r = [0] * 4
        self.f = {"C": 0, "H": 0, "Z": 0, "V": 0, "N": 0}
        self.mem = [0] * 512  # 0..1 reg_x, 2..5 portas, 32..511 RAM
        self.pc, self.pilha, self.ciclos = 0, [], 0
        self.escritas_a = []  # (ciclo, valor) de cada escrita em port_reg A

    def ler(self, a):
        if a == 4:
            return self.port_b
        return self.mem[a] if (a < 6 or a >= 32) else 0

    def escrever(self, a, d):
        if a < 6 or a >= 32:
            self.mem[a] = d
        if a == 2:
            self.escritas_a.append((self.ciclos, d))

    def passo(self):
        p = self.rom.get(self.pc, 0)
        end = self.pc
        self.pc = (self.pc + 1) % DEPTH
        self.ciclos += 1
        ra = (p >> 11) & 3
        op = (p >> 8) & 7
        if p >> 15:
            j = (p >> 11) & 15
            cond = {0: True, 1: self.f["C"], 2: self.f["H"], 3: self.f["Z"], 4: self.f["V"],
                    5: self.f["N"], 8: True}.get(j, False)
            if j == 14:
                self.pc = self.pilha.pop(0) if self.pilha else 0
                self.ciclos += 1
            elif cond:
                if j == 8:
                    self.pilha.insert(0, self.pc)
                    self.pilha = self.pilha[:8]
                self.pc = p & 0x7FF
                self.ciclos += 1
            return end
        fmt = p >> 13
        if fmt in (0, 1, 2):
            b = self.r[(p >> 6) & 3] if fmt == 0 else p & 0xFF
            aluop = op | (8 if fmt == 2 else 0)
            r, fl = alu(aluop, self.r[ra], b, self.f["C"])
            self.r[ra] = r
            if fmt == 2:
                upd = "Z" if op == 0 else "CZ"
            else:
                upd = "CHZVN" if op >= 4 else "Z"
            for k in upd:
                self.f[k] = fl[k]
        else:
            ind = (p >> 10) & 1
            a = ((self.mem[1] & 1) << 8 | self.mem[0]) if ind else p & 0x1FF
            if (p >> 9) & 1:
                self.r[ra] = self.ler(a)
            else:
                self.escrever(a, self.r[ra])
        return end


def main():
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    cmd, fonte = sys.argv[1], sys.argv[2]
    rom, listagem = montar(fonte)
    if cmd == "montar":
        gerar_mif(rom, listagem, sys.argv[3], fonte.split("/")[-1])
        print(f"{sys.argv[3]}: {len(rom)} palavras")
    elif cmd == "listar":
        for e, p, t in sorted(listagem):
            print(f"{e:03X}  {p:04X}  {binario(p):<24} {t}")
    elif cmd == "simular":
        ciclos = int(sys.argv[3]) if len(sys.argv) > 3 else 1000
        pb = int(sys.argv[4], 0) if len(sys.argv) > 4 else 0
        cpu = PUC262(rom, pb)
        while cpu.ciclos < ciclos:
            cpu.passo()
        ant = None
        for c, d in cpu.escritas_a:
            dt = "" if ant is None else f"  (+{c - ant} ciclos = {(c - ant) * 20e-9 * 1e3:.4f} ms a 50 MHz)"
            print(f"ciclo {c:>10}: port_A <= {d:02X}h  {d:08b}{dt}")
            ant = c
        print("R =", [f"{x:02X}" for x in cpu.r], "flags", cpu.f)
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main()
