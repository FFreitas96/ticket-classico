"""UNITÁRIO 5 — Cadastro do jogo (Lei 14.597/2023, art. 143) e reserva de assentos numerados.
Técnica: valor-limite em torno de 48 h de antecedência."""
from datetime import timedelta

import pytest

from ticketclassico.excecoes import AberturaVendasInvalidaError, CapacidadeEsgotadaError
from ticketclassico.modelos import Setor
from tests.conftest import INICIO_JOGO


@pytest.mark.parametrize(
    "antecedencia, valido",
    [
        pytest.param(timedelta(hours=47, minutes=59), False, id="47h59-invalido"),
        pytest.param(timedelta(hours=48), True, id="48h-exatas-valido"),
        pytest.param(timedelta(hours=72), True, id="72h-valido"),
    ],
)
def test_abertura_de_vendas_com_48h_de_antecedencia(criar_jogo, antecedencia, valido):
    abertura = INICIO_JOGO - antecedencia
    if valido:
        assert criar_jogo(abertura=abertura).abertura_vendas == abertura
    else:
        with pytest.raises(AberturaVendasInvalidaError):
            criar_jogo(abertura=abertura)


def test_reserva_entrega_assentos_numerados_sem_repetir():
    setor = Setor("Cadeira", 100.0, 5)
    primeiro = setor.reservar_assentos(2)
    segundo = setor.reservar_assentos(2)
    assert primeiro == [1, 2] and segundo == [3, 4]
    assert setor.assentos_livres() == 1


def test_liberar_assentos_devolve_lugares():
    setor = Setor("Cadeira", 100.0, 3)
    setor.liberar_assentos(setor.reservar_assentos(3))
    assert setor.assentos_livres() == 3


def test_reservar_alem_da_capacidade_lanca_erro():
    setor = Setor("Cadeira", 100.0, 1)
    with pytest.raises(CapacidadeEsgotadaError):
        setor.reservar_assentos(2)
