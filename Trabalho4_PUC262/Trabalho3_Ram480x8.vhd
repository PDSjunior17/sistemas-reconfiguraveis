LIBRARY IEEE;
USE IEEE.STD_LOGIC_1164.ALL;
USE IEEE.NUMERIC_STD.ALL;

ENTITY Trabalho3_Ram480x8 IS
	PORT(
		nrst   : IN STD_LOGIC; -- Entrada de reset assincrono, ativa em '0'; zera todas as posicoes
		clk_in : IN STD_LOGIC; -- Entrada de clock para escrita na memoria
		addr   : IN STD_LOGIC_VECTOR(8 DOWNTO 0) := (OTHERS => '0'); -- Endereco; faixa valida de 020h a 1FFh
		dio    : INOUT STD_LOGIC_VECTOR(7 DOWNTO 0); -- Barramento bidirecional de dados
		r_nwr  : IN STD_LOGIC := '1' -- Selecao de operacao: '0' = escrita, '1' = leitura
	);
END ENTITY Trabalho3_Ram480x8;

ARCHITECTURE Ram OF Trabalho3_Ram480x8 IS

	-- 480 posicoes de 8 bits, indexadas diretamente pelo endereco (32 a 511)
	TYPE tipo_ram IS ARRAY (32 TO 511) OF STD_LOGIC_VECTOR(7 DOWNTO 0);
	SIGNAL ram : tipo_ram;

BEGIN

	-- Parte sequencial: escrita sincrona, com reset assincrono que zera toda a memoria
	escrita : PROCESS(nrst, clk_in)
		VARIABLE endereco : INTEGER RANGE 0 TO 511; -- Endereco convertido para inteiro
	BEGIN
		IF nrst = '0' THEN
			ram <= (OTHERS => (OTHERS => '0'));
		ELSIF RISING_EDGE(clk_in) THEN
			endereco := TO_INTEGER(UNSIGNED(addr));
			IF r_nwr = '0' AND endereco >= 32 THEN -- escrita somente na faixa 020h a 1FFh
				ram(endereco) <= dio;
			END IF;
		END IF;
	END PROCESS escrita;

	-- Parte combinacional: leitura assincrona; fora da leitura o barramento fica em alta impedancia
	leitura : PROCESS(addr, r_nwr, ram)
		VARIABLE endereco : INTEGER RANGE 0 TO 511; -- Endereco convertido para inteiro
	BEGIN
		endereco := TO_INTEGER(UNSIGNED(addr));
		IF r_nwr = '1' AND endereco >= 32 THEN -- leitura somente na faixa 020h a 1FFh
			dio <= ram(endereco);
		ELSE
			dio <= (OTHERS => 'Z');
		END IF;
	END PROCESS leitura;

END ARCHITECTURE Ram;
