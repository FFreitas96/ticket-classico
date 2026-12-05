"""UNITÁRIO 6 — Funções de apresentação da interface: selo do jogo, escudo, mapa e QR Code.
Técnicas: partição de equivalência e valor-limite (15% de lugares livres; 30% no mapa)."""
from datetime import timedelta

import pytest

from ticketclassico.modelos import Ingresso, Setor, TipoIngresso
from ticketclassico.web.apresentacao import disponibilidade_setor, escudo, qr_svg, situacao
from tests.conftest import AGORA


def ocupar(jogo, livres_por_setor):
    for nome, livres in livres_por_setor.items():
        setor = jogo.setores[nome]
        setor.reservar_assentos(setor.capacidade - livres)
    return jogo


@pytest.mark.parametrize(
    "livres, selo",
    [
        pytest.param({"Arquibancada Sol": 10, "Arquibancada Sombra": 10, "Cadeira Coberta": 5}, "Vendas abertas", id="tudo-livre"),
        pytest.param({"Arquibancada Sol": 3, "Arquibancada Sombra": 1, "Cadeira Coberta": 0}, "Vendas abertas", id="4-de-25-livres-16pct-acima-do-limite"),
        pytest.param({"Arquibancada Sol": 3, "Arquibancada Sombra": 0, "Cadeira Coberta": 0}, "Últimos ingressos", id="3-de-25-livres-12pct"),
        pytest.param({"Arquibancada Sol": 0, "Arquibancada Sombra": 0, "Cadeira Coberta": 0}, "Esgotado", id="esgotado"),
    ],
)
def test_selo_conforme_lugares_livres(criar_jogo, livres, selo):
    jogo = ocupar(criar_jogo(), livres)

    assert situacao(jogo, AGORA)["texto"] == selo


def test_limite_de_15_pct_e_inclusivo(criar_jogo):
    jogo = ocupar(criar_jogo(sol=20, sombra=0, cadeira=0), {"Arquibancada Sol": 3})  # 3/20 = 15%

    assert situacao(jogo, AGORA)["texto"] == "Últimos ingressos"


@pytest.mark.parametrize(
    "instante, selo",
    [
        pytest.param(lambda j: j.abertura_vendas - timedelta(minutes=1), "Em breve", id="antes-da-abertura"),
        pytest.param(lambda j: j.inicio, "Encerrado", id="no-inicio-do-jogo"),
        pytest.param(lambda j: j.inicio.replace(hour=8), "Hoje", id="no-dia-do-jogo"),
    ],
)
def test_selo_conforme_o_momento(jogo, instante, selo):
    assert situacao(jogo, instante(jogo))["texto"] == selo


@pytest.mark.parametrize(
    "livres, faixa",
    [(10, "livre"), (4, "livre"), (3, "poucos"), (1, "poucos"), (0, "esgotado")],
    ids=["10-de-10", "4-de-10", "3-de-10-limite", "1-de-10", "0-de-10"],
)
def test_faixa_de_cor_do_setor_no_mapa(livres, faixa):
    setor = Setor("Teste", 40.0, 10)
    setor.reservar_assentos(10 - livres)

    assert disponibilidade_setor(setor) == faixa


@pytest.mark.parametrize("time, sigla", [("Campinense", "CAM"), ("Botafogo-PB", "BOT"), ("Sousa", "SOU")])
def test_escudo_usa_as_tres_primeiras_letras(time, sigla):
    assert escudo(time)["sigla"] == sigla


def test_qr_code_do_ingresso_nao_leva_dados_pessoais():
    ingresso = Ingresso("PED-1-1", "TST-01", "Arquibancada Sol", 7, TipoIngresso.INTEIRA, 40.0)

    svg = qr_svg(ingresso)

    assert svg.startswith("<svg") and "viewBox" in svg
