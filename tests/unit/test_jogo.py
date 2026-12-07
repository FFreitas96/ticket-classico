"""UNITÁRIO 5 — Cadastro do jogo (Lei 14.597/2023, art. 143) e reserva de assentos numerados.
Técnica: valor-limite em torno de 48 h de antecedência."""
from datetime import timedelta

import pytest

from tests.conftest import INICIO_JOGO
from ticketclassico.excecoes import AberturaVendasInvalidaError, CapacidadeEsgotadaError
from ticketclassico.modelos import Setor


@pytest.mark.parametrize(
    "antecedencia",
    [timedelta(hours=48), timedelta(hours=72)],
    ids=["48h-exatas", "72h"],
)
def test_abertura_com_48h_ou_mais_e_aceita(criar_jogo, antecedencia):
    abertura = INICIO_JOGO - antecedencia

    jogo = criar_jogo(abertura=abertura)

    assert jogo.abertura_vendas == abertura


def test_abertura_com_47h59_e_recusada(criar_jogo):
    with pytest.raises(AberturaVendasInvalidaError):
        criar_jogo(abertura=INICIO_JOGO - timedelta(hours=47, minutes=59))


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


def test_percentual_vendido_e_lugares_livres(criar_jogo):
    jogo = criar_jogo(sol=10, sombra=10, cadeira=5)
    jogo.setores["Arquibancada Sol"].reservar_assentos(10)

    assert jogo.lugares_livres == 15
    assert jogo.percentual_vendido == 40
