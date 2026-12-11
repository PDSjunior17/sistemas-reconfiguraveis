LIBRARY IEEE;
USE IEEE.STD_LOGIC_1164.ALL;
USE IEEE.NUMERIC_STD.ALL;

ENTITY Trabalho3_PortIO IS
	GENERIC(
		base_addr : STD_LOGIC_VECTOR(8 DOWNTO 0) := "000000010" -- Endereco base do bloco (port_reg); dir_reg fica em base_addr + 1
	);
	PORT(
		nrst    : IN STD_LOGIC; -- Entrada de reset assincrono, ativa em '0'
		clk_in  : IN STD_LOGIC; -- Entrada de clock para escrita nos registradores
		abus    : IN STD_LOGIC_VECTOR(8 DOWNTO 0) := (OTHERS => '0'); -- Endereco dos registradores internos
		dbus    : INOUT STD_LOGIC_VECTOR(7 DOWNTO 0); -- Barramento bidirecional de dados (lado do processador)
		r_nwr   : IN STD_LOGIC := '1'; -- Selecao de operacao: '0' = escrita, '1' = leitura
		port_io : INOUT STD_LOGIC_VECTOR(7 DOWNTO 0) -- Porta bidirecional; direcao de cada bit definida por dir_reg
	);
END ENTITY Trabalho3_PortIO;

ARCHITECTURE Port_IO OF Trabalho3_PortIO IS

	-- Endereco do dir_reg, calculado a partir do generic
	CONSTANT dir_addr : STD_LOGIC_VECTOR(8 DOWNTO 0) := STD_LOGIC_VECTOR(UNSIGNED(base_addr) + 1);

	SIGNAL port_reg : STD_LOGIC_VECTOR(7 DOWNTO 0); -- Dados de saida da porta (somente escrita)
	SIGNAL dir_reg  : STD_LOGIC_VECTOR(7 DOWNTO 0); -- Direcao de cada bit: '0' = entrada, '1' = saida
	SIGNAL latch    : STD_LOGIC_VECTOR(7 DOWNTO 0); -- Latch de leitura do estado dos pinos
	SIGNAL latch_en : STD_LOGIC; -- Habilitacao do latch: '1' = transparente, '0' = travado

BEGIN

	-- Parte sequencial: escrita sincrona de port_reg e dir_reg, com reset assincrono
	escrita : PROCESS(nrst, clk_in)
	BEGIN
		IF nrst = '0' THEN
			port_reg <= (OTHERS => '0');
			dir_reg  <= (OTHERS => '0'); -- todos os pinos como entrada apos o reset
		ELSIF RISING_EDGE(clk_in) THEN
			IF r_nwr = '0' THEN
				IF abus = base_addr THEN
					port_reg <= dbus;
				ELSIF abus = dir_addr THEN
					dir_reg <= dbus;
				END IF;
			END IF;
		END IF;
	END PROCESS escrita;

	-- Latch de leitura: transparente (EN = '1'), exceto durante a leitura em base_addr (EN = '0')
	latch_en <= '0' WHEN (abus = base_addr AND r_nwr = '1') ELSE '1';

	leitura_porta : PROCESS(latch_en, port_io)
	BEGIN
		IF latch_en = '1' THEN
			latch <= port_io;
		END IF;
	END PROCESS leitura_porta;

	-- Buffers tri-state da porta: cada bit e saida (port_reg) se dir_reg = '1', senao alta impedancia
	saida_porta : FOR i IN 0 TO 7 GENERATE
		port_io(i) <= port_reg(i) WHEN dir_reg(i) = '1' ELSE 'Z';
	END GENERATE saida_porta;

	-- Leitura assincrona pelo processador; fora da leitura o barramento fica em alta impedancia
	dbus <= latch   WHEN (abus = base_addr AND r_nwr = '1') ELSE
	        dir_reg WHEN (abus = dir_addr  AND r_nwr = '1') ELSE
	        (OTHERS => 'Z');

END ARCHITECTURE Port_IO;
