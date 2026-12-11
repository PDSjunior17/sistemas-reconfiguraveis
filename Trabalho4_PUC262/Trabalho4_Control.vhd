LIBRARY IEEE;
USE IEEE.STD_LOGIC_1164.ALL;

-- Unidade de controle do processador PUC-262
-- Recebe os bits 15 a 8 da instrucao (saida registrada da ROM, que funciona como IR)
-- e os registradores de status, e gera todos os sinais de controle do caminho de dados.
--
-- Maquina de estados:
--   reset_state : estado apos o reset; nada e executado e o PC fica parado
--   fetch_only  : apenas busca (PC + 1); a instrucao presente em rom_q e ignorada.
--                 Usado depois do reset e no segundo ciclo dos desvios tomados.
--   fetch_exec  : executa a instrucao presente em rom_q e busca a seguinte

ENTITY Trabalho4_Control IS
	PORT(
		nrst              : IN STD_LOGIC; -- Reset assincrono, ativo em '0'
		clk               : IN STD_LOGIC; -- Clock
		opcode            : IN STD_LOGIC_VECTOR(15 DOWNTO 8); -- Bits 15 a 8 da instrucao (rom_q)
		status_in         : IN STD_LOGIC_VECTOR(4 DOWNTO 0);  -- [4]=RC [3]=RH [2]=RZ [1]=RV [0]=RN
		reg_a_on_dext     : OUT STD_LOGIC; -- Coloca a saida a_do do banco no barramento externo (WR/WRX)
		alu_on_dint       : OUT STD_LOGIC; -- Coloca a saida da ULA no barramento interno
		dext_on_dint      : OUT STD_LOGIC; -- Liga o barramento externo ao interno (RD/RDX)
		alu_bin_sel       : OUT STD_LOGIC; -- Entrada B da ULA: '0' = b_do, '1' = constante rom_q[7..0]
		ram_addr_sel      : OUT STD_LOGIC; -- Endereco da RAM/E-S: '0' = reg_x, '1' = rom_q[8..0]
		reg_wr_ena        : OUT STD_LOGIC; -- Habilita escrita no banco de registradores
		status_reg_wr_ena : OUT STD_LOGIC_VECTOR(4 DOWNTO 0); -- Habilita escrita de cada flag
		alu_op            : OUT STD_LOGIC_VECTOR(3 DOWNTO 0); -- Operacao da ULA
		stack_push        : OUT STD_LOGIC; -- Empilha o PC (CALL)
		stack_pop         : OUT STD_LOGIC; -- Desempilha (RET)
		pc_ctrl           : OUT STD_LOGIC_VECTOR(1 DOWNTO 0); -- 00 mantem, 01 pilha, 10 desvio, 11 incrementa
		r_nwr             : OUT STD_LOGIC  -- '1' = leitura, '0' = escrita na RAM/E-S
	);
END ENTITY Trabalho4_Control;

ARCHITECTURE Control OF Trabalho4_Control IS

	TYPE state_type IS (reset_state, fetch_only, fetch_exec);
	SIGNAL pres_state, next_state : state_type;

	-- Constantes para os campos da instrucao
	CONSTANT FMT_ALU_2REG : STD_LOGIC_VECTOR(2 DOWNTO 0) := "000";
	CONSTANT FMT_ALU_IMED : STD_LOGIC_VECTOR(2 DOWNTO 0) := "001";
	CONSTANT FMT_ALU_1REG : STD_LOGIC_VECTOR(2 DOWNTO 0) := "010";
	CONSTANT FMT_MEMORIA  : STD_LOGIC_VECTOR(2 DOWNTO 0) := "011";

	CONSTANT OP_JMP  : STD_LOGIC_VECTOR(3 DOWNTO 0) := "0000";
	CONSTANT OP_JC   : STD_LOGIC_VECTOR(3 DOWNTO 0) := "0001";
	CONSTANT OP_JH   : STD_LOGIC_VECTOR(3 DOWNTO 0) := "0010";
	CONSTANT OP_JZ   : STD_LOGIC_VECTOR(3 DOWNTO 0) := "0011";
	CONSTANT OP_JV   : STD_LOGIC_VECTOR(3 DOWNTO 0) := "0100";
	CONSTANT OP_JN   : STD_LOGIC_VECTOR(3 DOWNTO 0) := "0101";
	CONSTANT OP_CALL : STD_LOGIC_VECTOR(3 DOWNTO 0) := "1000";
	CONSTANT OP_RET  : STD_LOGIC_VECTOR(3 DOWNTO 0) := "1110";

	-- Habilitacao dos flags: [4]=RC [3]=RH [2]=RZ [1]=RV [0]=RN
	CONSTANT FLAGS_NENHUM : STD_LOGIC_VECTOR(4 DOWNTO 0) := "00000";
	CONSTANT FLAGS_Z      : STD_LOGIC_VECTOR(4 DOWNTO 0) := "00100";
	CONSTANT FLAGS_CZ     : STD_LOGIC_VECTOR(4 DOWNTO 0) := "10100";
	CONSTANT FLAGS_TODOS  : STD_LOGIC_VECTOR(4 DOWNTO 0) := "11111";

BEGIN

	-- Registrador de estado, com reset assincrono
	Sequencial : PROCESS(nrst, clk)
	BEGIN
		IF nrst = '0' THEN
			pres_state <= reset_state;
		ELSIF RISING_EDGE(clk) THEN
			pres_state <= next_state;
		END IF;
	END PROCESS Sequencial;

	-- Logica combinacional: proximo estado e sinais de controle
	Combinacional : PROCESS(pres_state, opcode, status_in)
		VARIABLE formato  : STD_LOGIC_VECTOR(2 DOWNTO 0); -- bits 15..13
		VARIABLE op_alu   : STD_LOGIC_VECTOR(2 DOWNTO 0); -- bits 10..8
		VARIABLE op_jump  : STD_LOGIC_VECTOR(3 DOWNTO 0); -- bits 14..11
		VARIABLE desvia   : BOOLEAN; -- desvio tomado nesta instrucao
	BEGIN
		-- Valores padrao: nenhuma acao, leitura, PC parado
		reg_a_on_dext     <= '0';
		alu_on_dint       <= '0';
		dext_on_dint      <= '0';
		alu_bin_sel       <= '0';
		ram_addr_sel      <= '1';
		reg_wr_ena        <= '0';
		status_reg_wr_ena <= FLAGS_NENHUM;
		alu_op            <= "0000";
		stack_push        <= '0';
		stack_pop         <= '0';
		pc_ctrl           <= "00";
		r_nwr             <= '1';
		next_state        <= fetch_exec;

		formato := opcode(15 DOWNTO 13);
		op_alu  := opcode(10 DOWNTO 8);
		op_jump := opcode(14 DOWNTO 11);
		desvia  := FALSE;

		CASE pres_state IS

			WHEN reset_state =>
				-- Saida do reset: primeiro ciclo so busca a instrucao do endereco 000h
				next_state <= fetch_only;

			WHEN fetch_only =>
				-- Ignora rom_q e incrementa o PC
				pc_ctrl    <= "11";
				next_state <= fetch_exec;

			WHEN fetch_exec =>
				pc_ctrl <= "11"; -- padrao: segue para a proxima instrucao

				IF opcode(15) = '0' THEN
					CASE formato IS

						-- ALU com dois registradores: RA <= RA op RB
						WHEN FMT_ALU_2REG =>
							alu_op      <= '0' & op_alu;
							alu_bin_sel <= '0';
							alu_on_dint <= '1';
							reg_wr_ena  <= '1';
							IF op_alu(2) = '1' THEN -- ADDC, ADD, SUBC, SUB
								status_reg_wr_ena <= FLAGS_TODOS;
							ELSE                    -- MOV, OR, XOR, AND
								status_reg_wr_ena <= FLAGS_Z;
							END IF;

						-- ALU com valor imediato: RA <= RA op constante
						WHEN FMT_ALU_IMED =>
							alu_op      <= '0' & op_alu;
							alu_bin_sel <= '1';
							alu_on_dint <= '1';
							reg_wr_ena  <= '1';
							IF op_alu(2) = '1' THEN -- ADDCI, ADDI, SUBCI, SUBI
								status_reg_wr_ena <= FLAGS_TODOS;
							ELSE                    -- MOVI, ORI, XORI, ANDI
								status_reg_wr_ena <= FLAGS_Z;
							END IF;

						-- ALU com um registrador: NOT, deslocamentos e rotacoes
						WHEN FMT_ALU_1REG =>
							alu_op      <= '1' & op_alu;
							alu_on_dint <= '1';
							reg_wr_ena  <= '1';
							IF op_alu = "000" THEN  -- NOT: so RZ
								status_reg_wr_ena <= FLAGS_Z;
							ELSE                    -- deslocamentos e rotacoes: RC e RZ
								status_reg_wr_ena <= FLAGS_CZ;
							END IF;

						-- Memoria / E-S: bit 10 = indireto (reg_x), bit 9 = '0' WR / '1' RD
						WHEN FMT_MEMORIA =>
							ram_addr_sel <= NOT opcode(10);
							IF opcode(9) = '0' THEN -- WR / WRX: RA vai para o barramento externo
								reg_a_on_dext <= '1';
								r_nwr         <= '0';
							ELSE                    -- RD / RDX: barramento externo vai para RA
								dext_on_dint  <= '1';
								reg_wr_ena    <= '1';
							END IF;

						WHEN OTHERS => NULL;

					END CASE;

				ELSE
					-- Desvios, CALL, RET e NOP (codigos nao definidos tambem sao NOP)
					CASE op_jump IS
						WHEN OP_JMP  => desvia := TRUE;
						WHEN OP_JC   => desvia := (status_in(4) = '1');
						WHEN OP_JH   => desvia := (status_in(3) = '1');
						WHEN OP_JZ   => desvia := (status_in(2) = '1');
						WHEN OP_JV   => desvia := (status_in(1) = '1');
						WHEN OP_JN   => desvia := (status_in(0) = '1');
						WHEN OP_CALL =>
							desvia     := TRUE;
							stack_push <= '1';
						WHEN OP_RET  =>
							stack_pop  <= '1';
						WHEN OTHERS  => NULL; -- NOP
					END CASE;

					IF op_jump = OP_RET THEN
						pc_ctrl    <= "01"; -- PC recebe o topo da pilha
						next_state <= fetch_only;
					ELSIF desvia THEN
						pc_ctrl    <= "10"; -- PC recebe o endereco da instrucao
						next_state <= fetch_only;
					END IF;
				END IF;

		END CASE;
	END PROCESS Combinacional;

END ARCHITECTURE Control;
