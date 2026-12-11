; PUC-262 - progteste1: lê a porta B e escreve na porta A, em loop
        ORG 000h
        MOVI R0, 0FFh       ; configura todos os pinos da porta A como saída
        WR   R0, 003h       ; escreve em dir_reg (port_A)
loop:   RD   R1, 004h       ; lê porta B e escreve em R1
        WR   R1, 002h       ; transfere R1 para a porta A
        JMP  loop           ; salta para o endereço 002h
