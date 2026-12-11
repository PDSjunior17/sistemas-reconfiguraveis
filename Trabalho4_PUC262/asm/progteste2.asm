; PUC-262 - progteste2: liga o LED(0), chama sub-rotina, roda para a esquerda e repete
        ORG 000h
        MOVI R0, 0FFh       ; configura todos os pinos da porta A como saída
        WR   R0, 003h       ; escreve em dir_reg (port_A)
        MOVI R0, 01h
loop:   WR   R0, 002h       ; acende o LED
        CALL atraso         ; vai para a sub-rotina no endereço 020h
        RL   R0             ; rotaciona para a esquerda
        JMP  loop           ; salta para o endereço 003h

        ORG 020h
atraso: RET                 ; retorna
