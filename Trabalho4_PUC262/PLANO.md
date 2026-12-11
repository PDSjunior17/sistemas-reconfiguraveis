# Trabalho 4 – Microcontrolador PUC-262: planejamento

## Decisões de projeto

| Item | Decisão |
|---|---|
| Ferramenta | Quartus II 9.1 SP2, Cyclone II EP2C35F672C6 (DE2) |
| Topo da hierarquia | Diagrama esquemático `Trabalho4_PUC262.bdf` |
| Blocos reaproveitados | ULA (T1); RegBank, ProgCnt, Stack, RegStatus (T2); RegX, PortIO, Ram480x8 (T3), sem alterações |
| Bloco novo em VHDL | `Trabalho4_Control.vhd` (unidade de controle, FSM) |
| Megafunções / primitivas | ROM `rom_2kx16` (MegaWizard, altsyncram 2048x16, endereço e saída q registrados; q funciona como IR), 2 × BUSMUX (8 e 9 bits), 3 × TRI de 8 bits |
| Endereço de E/S | `ram_addr` (saída do BUSMUX de 9 bits) vai para RAM, reg_x, port_A e port_B; assim o RDX/WRX também alcança as portas |
| port_A | `base_addr = 002h` (dir_reg 003h), LEDR[7..0] |
| port_B | `base_addr = 004h` (dir_reg 005h): SW17, SW16, SW15, SW14, SW13, KEY2, KEY1, KEY0 |
| Sentido do anel | `port_b[7]` = SW17 |
| nrst / clk | KEY[3] / CLOCK_50 |

## Temporização (igual às formas de onda da aula 15)

A FSM do controle tem três estados: `reset_state`, `fetch_only` e `fetch_exec`.

* O endereço da ROM vem de `next_pc_out` e a saída `q` é registrada, então `rom_q` contém a instrução
  do endereço `pc - 1`. O PC aponta sempre para a próxima instrução.
* `fetch_exec`: executa a instrução em `rom_q` (1 ciclo) e incrementa o PC.
* Desvio tomado (JMP, Jcc verdadeiro, CALL, RET): carrega o PC (`pc_ctrl = 10` ou `01`) e passa para
  `fetch_only`. Esse estado ignora `rom_q`, só incrementa o PC e busca a instrução do destino.
  Por isso o desvio ocupa 2 ciclos.
* CALL empilha `pc_out` (endereço da instrução seguinte ao CALL); RET desempilha esse endereço.

## Etapas (um commit ao fim de cada uma)

1. **Estrutura**: pasta do projeto, cópia dos módulos dos trabalhos 1 a 3, este plano.
2. **Unidade de controle** (`Trabalho4_Control.vhd`): decodificação de `rom_q[15..8]` e `status[4..0]`,
   geração de todos os sinais de controle, FSM de 3 estados.
3. **Montador e programas**: montador em Python (`ferramentas/asm262.py`) que gera os `.mif`;
   programas `progteste1`, `progteste2`, `progteste3`, `progfinal` (atraso de ~0,1 s) e
   `progfinal_sim` (o mesmo programa com atraso curto, só para simulação).
4. **ROM** `rom_2kx16` gerada com o MegaWizard (`qmegawiz`) e símbolos `.bsf` de todos os blocos.
5. **Topo esquemático** `Trabalho4_PUC262.bdf` + `.qpf`/`.qsf`; compilação (Analysis & Synthesis).
6. **Simulação funcional** (`.vwf`) de cada programa de teste, conferida sinal a sinal (VCD).
7. **Programa final + pinagem DE2**, compilação completa e geração do `.sof`.
8. **Entrega**: `README.md` com instruções (gravação na DE2 e apresentação) e o `.zip` do projeto.
