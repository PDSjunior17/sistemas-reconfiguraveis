#!/usr/bin/env python3
"""Compara a saída port_A de uma simulação do Quartus (.vwf com resultados) com o simulador
de referência (asm262.py).

Uso: python3 conferir.py <programa.asm> <resultado.vwf> [port_b "t=val,..."]
Confere a sequência de valores escritos na port_A e o intervalo, em ciclos, entre eles.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import asm262  # noqa: E402
import gen_vwf  # noqa: E402
import rodar_sim  # noqa: E402


class PinoA(asm262.PUC262):
    """Registra o valor visível no pino port_A (port_reg com todos os bits como saída)."""

    def __init__(self, rom):
        super().__init__(rom)
        self.visivel_a = []

    def escrever(self, a, d):
        super().escrever(a, d)
        if a in (2, 3) and self.mem[3] == 0xFF:
            self.visivel_a.append((self.ciclos, self.mem[2]))


def main():
    asm, vwf = sys.argv[1], sys.argv[2]
    pb = {0.0: 0}
    if len(sys.argv) > 3:
        pb = {float(a): int(b, 16) for a, b in (x.split("=") for x in sys.argv[3].split(","))}
    res = rodar_sim.ler_resultado(vwf)
    fim = max(b for seq in res.values() for _, b, _ in seq)
    # Quartus: valor de port_A a cada ciclo (meio do ciclo)
    hw, t, ant = [], gen_vwf.PERIODO, None
    while t < fim:
        v = rodar_sim.barramento(res, "port_a~result", 8, t)
        if v != ant and v not in ("ZZ", "XX"):
            hw.append((int(t // gen_vwf.PERIODO), int(v, 16)))
        ant = v
        t += gen_vwf.PERIODO
    # referência: o ciclo 1 do simulador corresponde ao primeiro fetch_exec do hardware.
    # port_b muda no tempo dado; converte para ciclos de referência.
    rom, _ = asm262.montar(asm)
    cpu = PinoA(rom)
    mudancas = sorted(pb.items())
    ciclos_max = int(fim // gen_vwf.PERIODO)
    while cpu.ciclos < ciclos_max:
        t_ns = cpu.ciclos * gen_vwf.PERIODO + 50  # início do ciclo de execução no hardware
        cpu.port_b = [v for tt, v in mudancas if tt <= t_ns][-1]
        cpu.passo()
    ref, ant = [], None
    for c, d in cpu.visivel_a:
        if d != ant:
            ref.append((c, d))
        ant = d
    n = len(hw)
    ref = ref[:n]
    ok = [d for _, d in hw] == [d for _, d in ref]
    dh = [b[0] - a[0] for a, b in zip(hw, hw[1:])]
    dr = [b[0] - a[0] for a, b in zip(ref, ref[1:])]
    print(f"{os.path.basename(vwf)}: port_A (Quartus)   =", " ".join(f"{d:02X}" for _, d in hw))
    print(f"{' ' * len(os.path.basename(vwf))}  port_A (referência) =", " ".join(f"{d:02X}" for _, d in ref))
    print(f"{' ' * len(os.path.basename(vwf))}  intervalos (ciclos) Quartus={dh} referência={dr}")
    print("  RESULTADO:", "OK" if ok and dh == dr else "DIFERENTE")
    return 0 if ok and dh == dr else 1


if __name__ == "__main__":
    sys.exit(main())
