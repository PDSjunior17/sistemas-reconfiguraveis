; PUC-262 - progfinal_sim (SÓ PARA SIMULAÇÃO, atraso curto): contador em anel nos LEDs (port_A), um passo a cada ~0,1 s
; A chave SW17 (port_B bit 7) define o sentido:
;   SW17 = 0 (para baixo): anel para a esquerda (LED0 -> LED7)
;   SW17 = 1 (para cima) : anel para a direita  (LED7 -> LED0)
; O atraso é feito pelo tempo de execução das instruções (clock de 50 MHz = 20 ns por ciclo).

        EQU  N1, 2          ; laço externo
        EQU  N2, 2          ; laço do meio
        EQU  N3, 3          ; laço interno

        ORG 000h
inicio: MOVI R0, 0FFh       ; todos os pinos da porta A como saída
        WR   R0, 003h       ; dir_reg da port_A
        MOVI R0, 01h        ; começa com o LED0 aceso
        WR   R0, 002h       ; port_reg da port_A
loop:   CALL atraso         ; espera ~0,1 s
        RD   R1, 004h       ; lê a porta B
        ANDI R1, 80h        ; isola o bit 7 (SW17); atualiza RZ
        JZ   esq            ; SW17 = 0 -> gira para a esquerda
        RR   R0             ; SW17 = 1 -> gira para a direita
        JMP  mostra
esq:    RL   R0
mostra: WR   R0, 002h       ; atualiza os LEDs
        JMP  loop

; Sub-rotina de atraso: três laços aninhados (usa R1, R2 e R3)
        ORG 020h
atraso: MOVI R1, N1
L1:     MOVI R2, N2
L2:     MOVI R3, N3
L3:     SUBI R3, 01h        ; laço interno: 4 ciclos por volta
        JZ   F3
        JMP  L3
F3:     SUBI R2, 01h
        JZ   F2
        JMP  L2
F2:     SUBI R1, 01h
        JZ   F1
        JMP  L1
F1:     RET
