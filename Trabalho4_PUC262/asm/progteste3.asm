; PUC-262 - progteste3: progteste2 com rotina de atraso curta (3 laços aninhados)
        ORG 000h
        MOVI R0, 0FFh       ; configura todos os pinos da porta A como saída
        WR   R0, 003h       ; escreve em dir_reg (port_A)
        MOVI R0, 01h
loop:   WR   R0, 002h       ; acende o LED
        CALL atraso         ; vai para a sub-rotina no endereço 020h
        RL   R0             ; rotaciona para a esquerda
        JMP  loop           ; salta para o endereço 003h

        ORG 020h
atraso: MOVI R1, 02h        ; carrega R1: primeiro decremento vai a 01
L1:     MOVI R2, 02h        ; carrega R2: primeiro decremento vai a 01
L2:     MOVI R3, 02h        ; carrega R3: primeiro decremento vai a 01
L3:     SUBI R3, 01h        ; decrementa R3
        JZ   F3             ; R3 chegou a zero: sai do laço interno
        JMP  L3
F3:     SUBI R2, 01h        ; decrementa R2
        JZ   F2             ; R2 chegou a zero: sai do laço do meio
        JMP  L2
F2:     SUBI R1, 01h        ; decrementa R1
        JZ   F1             ; R1 chegou a zero: fim do atraso
        JMP  L1
F1:     RET                 ; retorno de sub-rotina
