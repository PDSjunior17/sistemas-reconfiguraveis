# Trabalho 4 – Microcontrolador PUC-262

Projeto Quartus II 9.1 SP2 (Cyclone II EP2C35F672C6, placa DE2).
Topo da hierarquia em diagrama esquemático: `Trabalho4_PUC262.bdf`.

* Roteiro detalhado da apresentação: [`APRESENTACAO.md`](APRESENTACAO.md).
* Pacote de entrega (projeto completo, já compilado): [`entrega/Trabalho4_PUC262.zip`](entrega/Trabalho4_PUC262.zip).

## Arquivos

| Arquivo | Conteúdo |
|---|---|
| `Trabalho4_PUC262.qpf` / `.qsf` | Projeto e configurações (dispositivo, pinagem, simulação) |
| `Trabalho4_PUC262.bdf` | Topo da hierarquia (esquemático) |
| `Trabalho1_ULA.vhd` | ULA (trabalho 1) |
| `Trabalho2_RegBank.vhd`, `Trabalho2_ProgCnt.vhd`, `Trabalho2_Stack.vhd`, `Trabalho2_RegStatus.vhd` | Banco de registradores, PC, pilha e status (trabalho 2) |
| `Trabalho3_RegX.vhd`, `Trabalho3_PortIO.vhd`, `Trabalho3_Ram480x8.vhd` | reg_x, portas de E/S e RAM (trabalho 3) |
| `Trabalho4_Control.vhd` | Unidade de controle (novo) |
| `rom_2kx16.vhd` / `.bsf` / `.qip` | ROM 2k x 16 gerada pelo MegaWizard (altsyncram) |
| `*.bsf` | Símbolos dos blocos usados no esquemático |
| `asm/*.asm` | Programas em assembly (fonte) |
| `*.mif` | Programas montados (conteúdo da ROM) |
| `simulacao/sim_*.vwf` | Simulações funcionais (estímulos + resultados) |
| `ferramentas/` | Montador/simulador de referência e scripts auxiliares (Python) |

## Arquitetura

* **Caminho de dados** (como no exemplo da aula 15):
  * barramento externo `dext` liga reg_x, RAM, port_A e port_B;
  * barramento interno `dint` vai para a entrada do banco de registradores;
  * três buffers TRI:
    * `reg_a_on_dext`: RA → dext (WR/WRX);
    * `dext_on_dint`: dext → dint (RD/RDX);
    * `alu_on_dint`: ULA → dint;
  * BUSMUX de 9 bits escolhe o endereço de RAM/E-S: `reg_x` (indireto) ou `rom_q[8..0]` (direto);
  * BUSMUX de 8 bits escolhe a entrada B da ULA: `RB` ou constante `rom_q[7..0]`.
* O endereço (`ram_addr`) vai para RAM, reg_x e as duas portas, então RDX/WRX também acessam as portas.
* **ROM**: endereço = `next_pc`, saída `q` registrada, de modo que `q` funciona como IR.
* **Controle**: FSM com `reset_state`, `fetch_only` e `fetch_exec`. Instruções comuns gastam 1 ciclo.
  Desvio tomado gasta 2 ciclos: carrega o PC e, no ciclo `fetch_only`, busca a instrução de destino.
* **Mapa de E/S**:

  | Endereço | Registrador |
  |---|---|
  | 000h | reg_xl |
  | 001h | reg_xh |
  | 002h | port_reg/latch A |
  | 003h | dir_reg A |
  | 004h | port_reg/latch B |
  | 005h | dir_reg B |
  | 020h–1FFh | RAM |

## Programas

| Programa | O que faz |
|---|---|
| `progteste1` | Configura port_A como saída e copia port_B → port_A em loop |
| `progteste2` | Acende LED0, CALL/RET (sub-rotina só com RET), RL e loop |
| `progteste3` | Igual ao 2, com atraso curto de 3 laços (R1 = R2 = R3 = 2) |
| `progteste4` | Exercita todas as instruções (ULA, flags, desvios, RAM, reg_x, RDX/WRX, CALL aninhado) |
| `progfinal_sim` | Programa final com atraso curto (2, 2, 3), só para simulação |
| `progfinal` | **Programa final**: anel de LEDs com passo de ~0,1 s; SW17 escolhe o sentido |

### Programa final

* Atraso: 3 laços aninhados com R1 = 20, R2 = 249 e R3 = 250.
* Cada passo do anel gasta 5.000.012 ciclos. A 50 MHz (20 ns por ciclo), isso dá 100,0002 ms.
* `SW17 = 0` (para baixo): anel para a esquerda (LEDR0 → LEDR7).
* `SW17 = 1` (para cima): anel para a direita (LEDR7 → LEDR0).

Para remontar um programa depois de editar o `.asm`:

```
python3 ferramentas/asm262.py montar asm/progfinal.asm progfinal.mif
python3 ferramentas/asm262.py listar asm/progfinal.asm               # listagem em hexa/binário
python3 ferramentas/asm262.py simular asm/progfinal.asm 26000000 0   # tempos entre passos
```

Depois disso, no Quartus: **Processing → Update Memory Initialization File** e compilar de novo.

## Pinagem (DE2)

| Sinal | Pino FPGA | Componente na DE2 |
|---|---|---|
| `clk` | PIN_N2 | CLOCK_50 (50 MHz) |
| `nrst` | PIN_W26 | KEY[3] (pressionado = reset) |
| `port_a[0]` | PIN_AE23 | LEDR[0] |
| `port_a[1]` | PIN_AF23 | LEDR[1] |
| `port_a[2]` | PIN_AB21 | LEDR[2] |
| `port_a[3]` | PIN_AC22 | LEDR[3] |
| `port_a[4]` | PIN_AD22 | LEDR[4] |
| `port_a[5]` | PIN_AD23 | LEDR[5] |
| `port_a[6]` | PIN_AD21 | LEDR[6] |
| `port_a[7]` | PIN_AC21 | LEDR[7] |
| `port_b[7]` | PIN_V2 | SW[17] (sentido do anel) |
| `port_b[6]` | PIN_V1 | SW[16] |
| `port_b[5]` | PIN_U4 | SW[15] |
| `port_b[4]` | PIN_U3 | SW[14] |
| `port_b[3]` | PIN_T7 | SW[13] |
| `port_b[2]` | PIN_P23 | KEY[2] |
| `port_b[1]` | PIN_N23 | KEY[1] |
| `port_b[0]` | PIN_G26 | KEY[0] |

As atribuições já estão no `.qsf`. Para conferir: **Assignments → Pin Planner**.

## Simulação (Quartus II 9.1)

Os arquivos em `simulacao/` já trazem as formas de onda resultantes. Para só mostrar, basta
abri-los com **File → Open**. Os sinais exibidos:

| Sinal | O que mostra |
|---|---|
| `nrst`, `clk` | Estímulos (clock de 20 ns, ou seja, 50 MHz) |
| `port_b` | Estímulo de entrada |
| `port_a~result`, `port_b~result` | Saídas dos pinos bidirecionais |
| `Trabalho4_Control:control\|pres_state.*` | Estado da FSM |
| `Trabalho2_ProgCnt:prog_cnt\|pc` | PC |
| `…auto_generated\|q_a` | Saída da ROM (= IR) |
| `Trabalho4_Control:control\|*` | Sinais de controle |
| `…registradores` | Flags RC RH RZ RV RN |
| `R0` a `R3` | Banco de registradores |
| `pilha[0]` | Topo da pilha |
| `reg_xl` / `reg_xh` | Registrador reg_x |
| `dir_reg` / `port_reg` | Registradores da port_A |

Não há pinos de saída extras para depuração: os nós internos são observados diretamente na
simulação. Por isso não é preciso apagar nada do esquemático antes de gravar a placa.

| Arquivo | Programa (.mif) | port_b (estímulo) | Resultado esperado em port_A |
|---|---|---|---|
| `sim_progteste1.vwf` | progteste1.mif | 00 → 5A (200 ns) → C3 (360 ns) | 00, 5A, C3 (cópia de port_b) |
| `sim_progteste2.vwf` | progteste2.mif | 00 | 01, 02, 04 … 80, 01 (8 ciclos por passo) |
| `sim_progteste3.vwf` | progteste3.mif | 00 | 01, 02, 04, 08 (64 ciclos por passo) |
| `sim_progteste4.vwf` | progteste4.mif | 00 | 34, EF, 00, 9A, 01, A5, 5A, A5, 30, 3C, FF, 03 |
| `sim_progfinal_sim.vwf` | progfinal_sim.mif | 00 → 80 (6 µs) | 01, 02, 04, 08, depois 04, 02, 01, 80 (inverte com SW17) |

Para **rodar de novo** uma simulação, por exemplo a do progteste3:

1. Trocar o programa da ROM:
   1. **Tools → MegaWizard Plug-In Manager → Edit an existing custom megafunction variation**;
   2. escolher `rom_2kx16.vhd`;
   3. avançar até a página do arquivo de inicialização e trocar para `progteste3.mif`;
   4. clicar em **Finish**.
2. **Assignments → Settings → Simulator Settings**:
   * *Simulation mode* = **Functional**;
   * *Simulation input* = `simulacao/sim_progteste3.vwf`.
3. **Processing → Generate Functional Simulation Netlist**.
4. **Processing → Start Simulation**.

Se só o conteúdo de um `.mif` mudou: **Processing → Update Memory Initialization File**, depois
gerar o netlist funcional de novo.

> **Antes de gravar a placa**, volte a ROM para `progfinal.mif` (passo 1) e rode
> **Processing → Start Compilation**. O projeto entregue já está assim, com o
> `Trabalho4_PUC262.sof` compilado com o `progfinal.mif`.

## Gravação na DE2

1. Ligue a DE2 na fonte e o cabo USB no conector **USB Blaster** (o da esquerda). Ligue a placa.
2. Deixe a chave **RUN/PROG** (SW19, ao lado do display LCD) em **RUN**.
3. No Quartus, com o projeto aberto: **Tools → Programmer**.
4. **Hardware Setup…** → escolha **USB-Blaster** → Close. Use *Mode* = **JTAG**.
5. Se o arquivo não estiver na lista, **Add File…** → `Trabalho4_PUC262.sof`.
6. Marque **Program/Configure** e clique em **Start**. A barra deve chegar a 100%.

Na placa:

* Os LEDs vermelhos LEDR0–LEDR7 acendem um por vez, trocando a cada ~0,1 s.
* **SW17 para baixo**: anel para a esquerda (LEDR0 → LEDR7).
* **SW17 para cima**: anel para a direita (LEDR7 → LEDR0).
* **KEY3** (manter pressionado) é o reset. Ao soltar, o programa recomeça com LEDR0 aceso.
* SW16–SW13 e KEY2–KEY0 também estão ligados à port_B, mas o programa final só usa o bit 7 (SW17).

## Roteiro para a apresentação

1. **Arquitetura**: abrir `Trabalho4_PUC262.bdf`.
   * Mostrar os blocos reaproveitados dos trabalhos 1 a 3.
   * Mostrar os barramentos `dext` e `dint` com os três TRI.
   * Mostrar os dois BUSMUX (9 e 8 bits) e a ROM do MegaWizard, cujo registrador de saída é o IR.
   * Mostrar a port_A com `base_addr` 002h e a port_B com 004h.
2. **Controle**: abrir `Trabalho4_Control.vhd`.
   * Explicar os três estados da FSM.
   * Explicar a decodificação pelos bits 15..8, conforme as dicas 1 a 3 da especificação: os bits
     10..8 viram o `alu_op`, com o bit 3 em 1 nas instruções de um registrador.
   * Explicar quais flags cada grupo de instruções atualiza.
3. **Desvios em 2 ciclos**: abrir `simulacao/sim_progteste2.vwf`.
   * No CALL, `stack_push` = 1 e o PC (que já aponta para a instrução seguinte) vai para a pilha.
   * No ciclo seguinte, o estado é `fetch_only` e a instrução que está no IR é ignorada.
   * No RET, `stack_pop` = 1 e depois mais um `fetch_only`.
4. **Todas as instruções**: abrir `simulacao/sim_progteste4.vwf` e seguir a sequência de valores
   em `port_a~result`.
5. **Programa final**:
   * Mostrar `asm/progfinal.asm` e `progfinal.mif`.
   * Cálculo do atraso: laço interno de 4 ciclos (SUBI + JZ não tomado + JMP de 2 ciclos).
   * Sub-rotina: N1 × (N2 × (4 × N3 + 4) + 4) = 20 × (249 × 1004 + 4) = 5.000.000 ciclos.
   * CALL + RET: 4 ciclos. Laço principal: 8 ciclos (9 no sentido direita).
   * Total por passo: 5.000.012 ciclos × 20 ns = 100,0002 ms ≈ 0,1 s.
   * Mostrar `simulacao/sim_progfinal_sim.vwf`, em que o sentido inverte quando port_b[7] vai para 1.
6. **Placa**: gravar o `.sof` e demonstrar o anel, a inversão pelo SW17 e o reset pelo KEY3.

## Verificação feita

* Compilação completa no Quartus II 9.1 SP2:
  * 0 erros;
  * 5.414 elementos lógicos (16%) e 32.768 bits de memória (ROM);
  * **fmax = 56,07 MHz**, com folga de 2,165 ns a 50 MHz.
* Os avisos restantes são esperados:
  * tri-states internos convertidos em lógica (a Cyclone II não tem tri-state interno);
  * latch de leitura das portas, que é parte da especificação do trabalho 3.
* As cinco simulações funcionais foram comparadas com o simulador de referência por
  `ferramentas/conferir.py`: valores da port_A e intervalos em ciclos idênticos.
