# Como apresentar o Trabalho 4 – PUC-262

Roteiro para a apresentação do microcontrolador PUC-262 na DE2. Tempo estimado: 10 a 15 minutos.
Detalhes técnicos completos (arquivos, pinagem, como rodar simulações) estão no `README.md`.

## Antes da aula

- [ ] Copiar a pasta `Trabalho4_PUC262/` (ou extrair `entrega/Trabalho4_PUC262.zip`) para um
      caminho **sem acentos e sem espaços** no computador do laboratório.
- [ ] Abrir `Trabalho4_PUC262.qpf` no Quartus II 9.1 SP2 e rodar **Processing → Start Compilation**
      uma vez (garante que o `.sof` foi gerado na máquina do laboratório). Deve terminar com 0 erros.
- [ ] Conferir em **Assignments → Pin Planner** que os 18 pinos estão atribuídos.
- [ ] Deixar abertos, em abas: `Trabalho4_PUC262.bdf`, `Trabalho4_Control.vhd`, `asm/progfinal.asm`
      e as simulações `simulacao/sim_progteste2.vwf`, `sim_progteste4.vwf` e `sim_progfinal_sim.vwf`.
- [ ] Ligar a DE2, cabo no conector **USB Blaster**, chave **RUN/PROG em RUN**, **SW17 para baixo**.

## Roteiro

### 1. Visão geral (1 min)

O que dizer:

- O PUC-262 é um microcontrolador RISC de 8 bits, arquitetura Harvard: programa numa ROM de
  2k × 16 e dados numa RAM de 480 × 8, com 4 registradores de uso geral.
- O topo foi feito em **diagrama esquemático**, reaproveitando sem alteração os blocos dos
  trabalhos anteriores; o único bloco novo em VHDL é a **unidade de controle**.
- Toda instrução executa em 1 ciclo de clock; desvios tomados, CALL e RET gastam 2.

### 2. Esquemático (3 min) — `Trabalho4_PUC262.bdf`

Mostrar, nesta ordem:

1. **Blocos reaproveitados**: ULA (T1); banco de registradores, PC, pilha e status (T2);
   reg_x, RAM e as duas portas de E/S (T3).
2. **ROM do MegaWizard** (`rom_2kx16`): o endereço é o `next_pc` e a saída é registrada, então a
   saída `q` **é o IR**. Por isso o PC já aponta para a instrução seguinte quando a atual executa.
3. **Barramentos e TRI**:
   - `dext` (externo): liga reg_x, RAM, port_A e port_B;
   - `dint` (interno): entrada de dados do banco de registradores;
   - `reg_a_on_dext` (escrita, WR/WRX), `dext_on_dint` (leitura, RD/RDX), `alu_on_dint` (resultado da ULA).
4. **Dois BUSMUX**:
   - 9 bits: endereço de memória/E-S = constante da instrução (direto) ou reg_x (indireto);
   - 8 bits: entrada B da ULA = registrador RB ou constante (instruções imediatas).
5. **Mapa de E/S**: reg_x em 000h/001h, port_A em 002h/003h, port_B em 004h/005h, RAM de 020h a 1FFh.

Diferença em relação à figura do professor (mencionar se perguntarem): o endereço de reg_x e das
portas vem da saída do mux de 9 bits (`ram_addr`), e não direto de `rom_q[8..0]`. Assim RDX/WRX
também alcançam as portas e o reg_x.

### 3. Unidade de controle (3 min) — `Trabalho4_Control.vhd`

- **Três estados**:
  - `reset_state`: enquanto `nrst` = 0;
  - `fetch_only`: só busca a próxima instrução (o que está no IR é ignorado). Acontece depois do
    reset e depois de todo desvio tomado, CALL e RET;
  - `fetch_exec`: executa a instrução do IR e busca a próxima ao mesmo tempo.
- **Decodificação** pelos bits 15..8 do IR:
  - bit 15 = 1: desvios (op nos bits 14..11);
  - bits 15..13 = 000 (dois registradores), 001 (imediato), 010 (um registrador), 011 (memória);
  - `alu_op` = bits 10..8, com o bit 3 em 1 nas instruções de um registrador;
  - memória: bit 10 = indireto (reg_x), bit 9 = leitura/escrita.
- **Flags** (ordem C H Z V N): lógicas atualizam só Z; aritméticas atualizam todas; NOT só Z;
  deslocamentos e rotações atualizam C e Z.

### 4. Simulações (4 min)

Os `.vwf` já contêm o resultado; basta abrir (**File → Open**). Sinais principais: estado da
FSM, PC, saída da ROM (IR), sinais de controle, R0–R3, flags, pilha e `port_a~result`.

1. **`sim_progteste2.vwf` — desvios em 2 ciclos**
   - Logo após o reset aparece um `fetch_only`.
   - No CALL: `stack_push` = 1, o PC (endereço seguinte ao CALL) vai para o topo da pilha e o
     próximo ciclo é `fetch_only`.
   - No RET: `stack_pop` = 1, o PC volta e de novo `fetch_only`.
   - port_A anda 01, 02, 04 … 80, 01, um passo a cada 8 ciclos.
2. **`sim_progteste4.vwf` — todas as instruções**
   - Programa feito para testar ULA, flags, desvios condicionais, RAM, reg_x, RDX/WRX e CALL aninhado.
   - Cada teste escreve um resultado na port_A. Sequência esperada:
     `34 EF 00 9A 01 A5 5A A5 30 3C FF 03`.
3. **`sim_progfinal_sim.vwf` — programa final com atraso curto**
   - Mesmo código do programa final, mas com contadores 2, 2, 3 para caber na simulação.
   - port_A: `01 02 04 08`; quando `port_b[7]` (SW17) vai a 1 em 6 µs, o anel inverte: `04 02 01 80`.

Como foi verificado: um montador/simulador de referência em Python (`ferramentas/asm262.py`) gera
os `.mif` e calcula a saída esperada; `ferramentas/conferir.py` comparou cada simulação do Quartus
com ele — valores e intervalos em ciclos idênticos nas cinco simulações.

### 5. Programa final e cálculo do atraso (2 min) — `asm/progfinal.asm`

- Inicializa port_A como saída (escreve FFh em 003h) e acende LEDR0.
- Laço principal: chama o atraso, lê port_B, testa o bit 7 (`ANDI R1,80h`) e faz `RL` ou `RR` em R0.
- Atraso: 3 laços aninhados com N1 = 20, N2 = 249, N3 = 250.

Conta para mostrar no quadro:

```
laço interno = SUBI (1) + JZ não tomado (1) + JMP (2) = 4 ciclos

sub-rotina = N1 × (N2 × (4 × N3 + 4) + 4)
           = 20 × (249 × 1004 + 4) = 5.000.000 ciclos

+ CALL + RET (4) + laço principal (8)  =  5.000.012 ciclos por passo
5.000.012 × 20 ns = 100,0002 ms ≈ 0,1 s
```

(No sentido para a direita o laço principal tem 1 ciclo a mais: 5.000.013 ciclos.)

### 6. Demonstração na placa (2 min)

1. **Tools → Programmer** → **Hardware Setup** = USB-Blaster, *Mode* = JTAG.
2. `Trabalho4_PUC262.sof` na lista, **Program/Configure** marcado → **Start** (até 100%).
3. Mostrar:
   - LEDR0 a LEDR7 acendendo um por vez, ~10 passos por segundo;
   - **SW17 para cima**: o anel inverte (LEDR7 → LEDR0); para baixo volta ao sentido original;
   - **KEY3** pressionado segura o reset; ao soltar, recomeça em LEDR0.

| Sinal | Pino | Na placa |
|---|---|---|
| clk | PIN_N2 | CLOCK_50 |
| nrst | PIN_W26 | KEY3 |
| port_a[0..7] | AE23, AF23, AB21, AC22, AD22, AD23, AD21, AC21 | LEDR0 … LEDR7 |
| port_b[7..3] | V2, V1, U4, U3, T7 | SW17 … SW13 |
| port_b[2..0] | P23, N23, G26 | KEY2 … KEY0 |

## Números para citar

| Item | Valor |
|---|---|
| Dispositivo | Cyclone II EP2C35F672C6 |
| Elementos lógicos | 5.414 (16%) |
| Bits de memória | 32.768 (ROM 2k × 16) |
| Pinos | 18 |
| fmax | 56,07 MHz (folga de 2,165 ns a 50 MHz) |
| Passo do anel | 5.000.012 ciclos = 100,0002 ms |

## Perguntas prováveis

**Por que desvio gasta 2 ciclos?**
Como a saída da ROM é registrada, quando o desvio executa a instrução seguinte já foi buscada.
O controle carrega o PC com o destino e passa por `fetch_only`, que descarta a instrução já
buscada e busca a do destino.

**Por que o CALL empilha o PC e não PC + 1?**
O PC já aponta para a instrução seguinte ao CALL (a ROM busca a próxima enquanto a atual executa),
então o endereço de retorno é o próprio PC.

**Por que aparecem avisos de tri-state?**
A Cyclone II não tem tri-state interno; o Quartus converte os TRI dos barramentos internos em
multiplexadores (lógica OR). O comportamento é o mesmo. Só os pinos de port_A/port_B usam
tri-state de verdade.

**E o aviso de latch?**
Vem do latch de leitura das portas de E/S do trabalho 3, que faz parte da especificação.

**Como vocês sabem que todas as instruções funcionam?**
O `progteste4` exercita todas, e a saída da simulação do Quartus foi comparada automaticamente
com o simulador de referência (`ferramentas/conferir.py`).

**Como trocar o programa?**
Editar o `.asm`, montar com `python3 ferramentas/asm262.py montar asm/x.asm x.mif`, apontar a ROM
para o `.mif` (MegaWizard) ou usar **Processing → Update Memory Initialization File**, e recompilar.

## Se algo der errado

| Problema | O que fazer |
|---|---|
| Programmer sem hardware ("No Hardware") | Hardware Setup → USB-Blaster; conferir cabo no conector USB Blaster e driver instalado |
| Gravou mas nada acende | Conferir chave RUN/PROG em RUN; soltar KEY3; regravar |
| LEDs todos acesos/fracos ou parados | ROM pode estar com outro `.mif`: MegaWizard → `progfinal.mif`, recompilar e regravar |
| Erro de caminho ao compilar | Mover o projeto para pasta sem acentos/espaços |
| Simulação com outro programa | Ver seção "Simulação" do `README.md`; voltar para `progfinal.mif` antes de gravar |
