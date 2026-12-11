LIBRARY IEEE;
USE IEEE.STD_LOGIC_1164.ALL;

ENTITY Trabalho3_RegX IS
	PORT(
		nrst     : IN STD_LOGIC; -- Entrada de reset assincrono, ativa em '0'
		clk_in   : IN STD_LOGIC; -- Entrada de clock para escrita nos registradores
		abus     : IN STD_LOGIC_VECTOR(8 DOWNTO 0) := (OTHERS => '0'); -- Endereco: 000h = reg_xl, 001h = reg_xh
		dbus     : INOUT STD_LOGIC_VECTOR(7 DOWNTO 0); -- Barramento bidirecional de dados
		r_nwr    : IN STD_LOGIC := '1'; -- Selecao de operacao: '0' = escrita, '1' = leitura
		ind_addr : OUT STD_LOGIC_VECTOR(8 DOWNTO 0) -- Saida independente: reg_xh(0) & reg_xl
	);
END ENTITY Trabalho3_RegX;

ARCHITECTURE Reg_X OF Trabalho3_RegX IS

	SIGNAL reg_xl, reg_xh : STD_LOGIC_VECTOR(7 DOWNTO 0); -- Os dois registradores do bloco

BEGIN

	-- Parte sequencial: escrita sincrona dos registradores, com reset assincrono
	escrita : PROCESS(nrst, clk_in)
	BEGIN
		IF nrst = '0' THEN
			reg_xl <= (OTHERS => '0');
			reg_xh <= (OTHERS => '0');
		ELSIF RISING_EDGE(clk_in) THEN
			IF r_nwr = '0' THEN -- escrita somente se o endereco for 000h ou 001h
				IF abus = "000000000" THEN
					reg_xl <= dbus;
				ELSIF abus = "000000001" THEN
					reg_xh <= dbus;
				END IF;
			END IF;
		END IF;
	END PROCESS escrita;

	-- Parte combinacional: leitura assincrona; fora da leitura o barramento fica em alta impedancia
	dbus <= reg_xl WHEN (abus = "000000000" AND r_nwr = '1') ELSE
	        reg_xh WHEN (abus = "000000001" AND r_nwr = '1') ELSE
	        (OTHERS => 'Z');

	-- Saida independente para enderecamento indireto (9 bits)
	ind_addr <= reg_xh(0) & reg_xl;

END ARCHITECTURE Reg_X;
