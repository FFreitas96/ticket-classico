"""Regras de preço e de elegibilidade à meia-entrada."""
from datetime import date
from decimal import ROUND_HALF_UP, Decimal

from ticketclassico.excecoes import ElegibilidadeMeiaError
from ticketclassico.modelos import TipoIngresso

DESCONTO_MEIA = Decimal("0.50")   # Lei 12.933/2013 e Estatuto da Pessoa Idosa (art. 23)
DESCONTO_SOCIO = Decimal("0.20")  # regra comercial do clube
IDADE_MINIMA_IDOSO = 60
FAIXA_JOVEM = (15, 29)


def calcular_idade(nascimento: date, na_data: date) -> int:
    anos = na_data.year - nascimento.year
    if (na_data.month, na_data.day) < (nascimento.month, nascimento.day):
        anos -= 1
    return anos


def verificar_elegibilidade(tipo: TipoIngresso, nascimento: date | None, data_jogo: date) -> None:
    """Confere a idade na data do jogo. Os demais documentos (carteira de estudante, laudo) são
    conferidos na catraca e ficam fora do sistema."""
    if tipo not in (TipoIngresso.MEIA_IDOSO, TipoIngresso.MEIA_JOVEM_BAIXA_RENDA):
        return
    if nascimento is None:
        raise ElegibilidadeMeiaError("Informe a data de nascimento para este tipo de meia-entrada.")
    idade = calcular_idade(nascimento, data_jogo)
    if tipo is TipoIngresso.MEIA_IDOSO and idade < IDADE_MINIMA_IDOSO:
        raise ElegibilidadeMeiaError(f"Meia da pessoa idosa exige 60 anos ou mais (idade: {idade}).")
    if tipo is TipoIngresso.MEIA_JOVEM_BAIXA_RENDA and not (FAIXA_JOVEM[0] <= idade <= FAIXA_JOVEM[1]):
        raise ElegibilidadeMeiaError(f"Meia de jovem de baixa renda exige 15 a 29 anos (idade: {idade}).")


class CalculadoraPreco:
    def preco_unitario(self, preco_inteira: float, tipo: TipoIngresso, socio: bool = False) -> float:
        """Meia-entrada NÃO é cumulativa com o desconto de sócio: vale o maior benefício (a meia)."""
        if preco_inteira <= 0:
            raise ValueError("O preço da inteira deve ser maior que zero.")
        preco = Decimal(str(preco_inteira))
        if tipo.eh_meia:
            valor = preco * (1 - DESCONTO_MEIA)
        elif socio:
            valor = preco * (1 - DESCONTO_SOCIO)
        else:
            valor = preco
        return float(valor.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))
