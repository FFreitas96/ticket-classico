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
    "tipo, nascimento",
    [
        pytest.param(TipoIngresso.MEIA_IDOSO, date(1966, 12, 13), id="idoso-60-exatos"),
        pytest.param(TipoIngresso.MEIA_IDOSO, date(1950, 1, 1), id="idoso-76-anos"),
        pytest.param(TipoIngresso.MEIA_JOVEM_BAIXA_RENDA, date(2011, 12, 13), id="jovem-15-exatos"),
        pytest.param(TipoIngresso.MEIA_JOVEM_BAIXA_RENDA, date(1996, 12, 14), id="jovem-29-anos"),
        pytest.param(TipoIngresso.MEIA_ESTUDANTE, None, id="estudante-sem-data"),
        pytest.param(TipoIngresso.INTEIRA, None, id="inteira-sem-data"),
    ],
)
def test_elegivel_nao_lanca_erro(tipo, nascimento):
    assert verificar_elegibilidade(tipo, nascimento, DATA_JOGO) is None


@pytest.mark.parametrize(
    "tipo, nascimento",
    [
        pytest.param(TipoIngresso.MEIA_IDOSO, date(1966, 12, 14), id="idoso-59-anos"),
        pytest.param(TipoIngresso.MEIA_JOVEM_BAIXA_RENDA, date(2011, 12, 14), id="jovem-14-anos"),
        pytest.param(TipoIngresso.MEIA_JOVEM_BAIXA_RENDA, date(1996, 12, 13), id="jovem-30-exatos"),
        pytest.param(TipoIngresso.MEIA_IDOSO, None, id="idoso-sem-data"),
    ],
)
def test_inelegivel_lanca_erro(tipo, nascimento):
    with pytest.raises(ElegibilidadeMeiaError):
        verificar_elegibilidade(tipo, nascimento, DATA_JOGO)
