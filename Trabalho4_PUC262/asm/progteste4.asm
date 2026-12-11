; PUC-262 - progteste4: exercita todas as instruções (verificação por simulação)
; Cada resultado é escrito na porta A; a sequência esperada é calculada pelo
; simulador de referência (ferramentas/asm262.py simular asm/progteste4.asm).
        ORG 000h
        MOVI  R0, 0FFh
        WR    R0, 003h      ; port_A como saída
; --- ALU com imediato
        MOVI  R1, 5Ah
        ORI   R1, 0A0h      ; FA
        XORI  R1, 0Fh       ; F5
        ANDI  R1, 3Ch       ; 34
        WR    R1, 002h      ; -> 34
        ADDI  R1, 0CCh      ; 34+CC = 00, C=1 Z=1
        ADDCI R1, 10h       ; 00+10+1 = 11
        SUBI  R1, 12h       ; 11-12 = FF, C=1 (borrow), N=1
        SUBCI R1, 0Fh       ; FF-0F-1 = EF
        WR    R1, 002h      ; -> EF
; --- ALU com dois registradores
        MOVI  R2, 0Fh
        MOV   R3, R1        ; R3 = EF
        AND   R3, R2        ; 0F
        OR    R3, R1        ; EF
        XOR   R3, R2        ; E0
        ADD   R3, R2        ; EF
        ADDC  R3, R2        ; EF+0F+0 = FE, C=0
        SUB   R3, R2        ; EF
        SUBC  R3, R1        ; EF-EF-0 = 00, Z=1
        JZ    ok1
        WR    R2, 002h      ; (não deve executar)
ok1:    WR    R3, 002h      ; -> 00
; --- ALU com um registrador
        MOVI  R0, 96h       ; 1001 0110
        NOT   R0            ; 69
        SRA   R0            ; 34, C=1
        RRC   R0            ; 9A (C entra no bit 7), C=0
        SRA   R0            ; CD, C=0
        SRL   R0            ; 66, C=1
        RLC   R0            ; CD, C=0
        SLL   R0            ; 9A, C=1
        RL    R0            ; 35, C=1
        RR    R0            ; 9A, C=1
        WR    R0, 002h      ; -> 9A
        JC    ok2
        WR    R2, 002h      ; (não deve executar)
; --- desvios condicionais com flags
ok2:    MOVI  R0, 7Fh
        ADDI  R0, 01h       ; 80: V=1, N=1, H=1
        JV    ok3
        WR    R2, 002h
ok3:    JN    ok4
        WR    R2, 002h
ok4:    JH    ok5
        WR    R2, 002h
ok5:    MOVI  R0, 01h       ; Z=0
        JZ    erro          ; não desvia
        WR    R0, 002h      ; -> 01
; --- RAM com endereçamento direto
        MOVI  R0, 0A5h
        WR    R0, 020h      ; primeira posição de RAM
        MOVI  R0, 5Ah
        WR    R0, 1FFh      ; última posição de RAM
        RD    R1, 020h
        RD    R2, 1FFh
        WR    R1, 002h      ; -> A5
        WR    R2, 002h      ; -> 5A
; --- endereçamento indireto via reg_x
        MOVI  R0, 0FFh
        WR    R0, 000h      ; reg_xl = FF
        MOVI  R0, 01h
        WR    R0, 001h      ; reg_xh = 01 -> RX = 1FF
        RDX   R3            ; R3 = mem[1FF] = 5A
        XORI  R3, 0FFh      ; A5
        MOVI  R0, 30h
        WR    R0, 000h      ; reg_xl = 30
        MOVI  R0, 00h
        WR    R0, 001h      ; RX = 030
        WRX   R3            ; mem[030] = A5
        RD    R0, 030h
        WR    R0, 002h      ; -> A5
        RD    R1, 000h      ; lê reg_xl
        WR    R1, 002h      ; -> 30
        MOVI  R0, 02h
        WR    R0, 000h      ; RX = 002 (port_reg A)
        MOVI  R1, 3Ch
        WRX   R1            ; escreve na porta A por endereçamento indireto -> 3C
        RD    R2, 003h      ; lê dir_reg A
        WR    R2, 002h      ; -> FF
; --- sub-rotinas aninhadas
        MOVI  R0, 00h
        CALL  sub1
        WR    R0, 002h      ; -> 03
        NOP
        JMP   fim
erro:   MOVI  R0, 0EEh
        WR    R0, 002h
fim:    JMP   fim

        ORG 100h
sub1:   ADDI  R0, 01h
        CALL  sub2
        ADDI  R0, 01h
        RET
sub2:   ADDI  R0, 01h
        RET
