"""UNITÁRIO 3 — Elegibilidade por idade na data do jogo.
Técnica: análise de valor-limite (59/60 anos; 14/15 e 29/30 anos), com aniversário no dia do jogo."""
from datetime import date

import pytest

from ticketclassico.excecoes import ElegibilidadeMeiaError
from ticketclassico.modelos import TipoIngresso
from ticketclassico.precificacao import calcular_idade, verificar_elegibilidade

DATA_JOGO = date(2026, 12, 13)


@pytest.mark.parametrize(
    "nascimento, idade",
    [
        pytest.param(date(1966, 12, 13), 60, id="aniversario-no-dia"),
        pytest.param(date(1966, 12, 14), 59, id="aniversario-no-dia-seguinte"),
        pytest.param(date(1966, 12, 12), 60, id="aniversario-na-vespera"),
        pytest.param(date(2000, 2, 29), 26, id="nascido-em-29-fev"),
    ],
)
def test_calcular_idade(nascimento, idade):
    assert calcular_idade(nascimento, DATA_JOGO) == idade


@pytest.mark.parametrize(
    "tipo, nascimento, elegivel",
    [
        pytest.param(TipoIngresso.MEIA_IDOSO, date(1966, 12, 14), False, id="idoso-59-anos"),
        pytest.param(TipoIngresso.MEIA_IDOSO, date(1966, 12, 13), True, id="idoso-60-exatos"),
        pytest.param(TipoIngresso.MEIA_IDOSO, date(1950, 1, 1), True, id="idoso-76-anos"),
        pytest.param(TipoIngresso.MEIA_JOVEM_BAIXA_RENDA, date(2011, 12, 14), False, id="jovem-14-anos"),
        pytest.param(TipoIngresso.MEIA_JOVEM_BAIXA_RENDA, date(2011, 12, 13), True, id="jovem-15-exatos"),
        pytest.param(TipoIngresso.MEIA_JOVEM_BAIXA_RENDA, date(1996, 12, 14), True, id="jovem-29-anos"),
        pytest.param(TipoIngresso.MEIA_JOVEM_BAIXA_RENDA, date(1996, 12, 13), False, id="jovem-30-exatos"),
        pytest.param(TipoIngresso.MEIA_ESTUDANTE, None, True, id="estudante-sem-data"),
        pytest.param(TipoIngresso.INTEIRA, None, True, id="inteira-sem-data"),
        pytest.param(TipoIngresso.MEIA_IDOSO, None, False, id="idoso-sem-data"),
    ],
)
def test_verificar_elegibilidade(tipo, nascimento, elegivel):
    if elegivel:
        verificar_elegibilidade(tipo, nascimento, DATA_JOGO)
    else:
        with pytest.raises(ElegibilidadeMeiaError):
            verificar_elegibilidade(tipo, nascimento, DATA_JOGO)
