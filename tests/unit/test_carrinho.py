"""UNITÁRIO 4 — Regras do carrinho: quantidade, limite por CPF, cota de meia e capacidade.
Técnicas: valor-limite (0, 1, 4, 5 ingressos), fixtures de setup e teste parametrizado com xfail."""
from datetime import timedelta

import pytest

from ticketclassico.carrinho import LIMITE_POR_CPF, Carrinho
from ticketclassico.excecoes import (
    CapacidadeEsgotadaError,
    CotaMeiaEsgotadaError,
    CpfInvalidoError,
    LimitePorCpfExcedidoError,
    QuantidadeInvalidaError,
    SetorInexistenteError,
    VendasFechadasError,
)
from ticketclassico.modelos import Pedido, StatusPedido, TipoIngresso, Torcedor

INTEIRA = TipoIngresso.INTEIRA
MEIA = TipoIngresso.MEIA_ESTUDANTE


@pytest.fixture
def carrinho(jogo, torcedor, repositorio, relogio):
    return Carrinho(jogo, torcedor, repositorio, relogio=relogio)


# ---------- quantidade por compra (valores-limite) ----------
@pytest.mark.parametrize(
    "quantidade, aceita",
    [
        pytest.param(-1, False, id="negativo"),
        pytest.param(0, False, id="zero"),
        pytest.param(1, True, id="minimo-1"),
        pytest.param(4, True, id="limite-4"),
        pytest.param(5, False, id="acima-do-limite-5"),
    ],
)
def test_quantidade_por_compra(carrinho, quantidade, aceita):
    if aceita:
        carrinho.adicionar("Arquibancada Sol", INTEIRA, quantidade)
        assert carrinho.quantidade_total == quantidade
    else:
        with pytest.raises((QuantidadeInvalidaError, LimitePorCpfExcedidoError)):
            carrinho.adicionar("Arquibancada Sol", INTEIRA, quantidade)


def test_limite_por_cpf_soma_itens_ja_no_carrinho(carrinho):
    carrinho.adicionar("Arquibancada Sol", INTEIRA, 3)
    with pytest.raises(LimitePorCpfExcedidoError):
        carrinho.adicionar("Cadeira Coberta", INTEIRA, 2)  # 3 + 2 = 5 > 4


def test_limite_por_cpf_considera_compras_anteriores(jogo, torcedor, repositorio, relogio):
    pedido = Pedido("PED-ANT", jogo.id, torcedor.cpf, 120.0, StatusPedido.PAGO)
    pedido.ingressos = [object()] * 3  # 3 ingressos já pagos
    repositorio.salvar_pedido(pedido)
    carrinho = Carrinho(jogo, torcedor, repositorio, relogio=relogio)
    carrinho.adicionar("Arquibancada Sol", INTEIRA, 1)  # 3 + 1 = 4: ok
    with pytest.raises(LimitePorCpfExcedidoError):
        carrinho.adicionar("Arquibancada Sol", INTEIRA, 1)  # 5: bloqueia


def test_pedido_recusado_nao_conta_no_limite(jogo, torcedor, repositorio, relogio):
    recusado = Pedido("PED-REC", jogo.id, torcedor.cpf, 160.0, StatusPedido.PAGAMENTO_RECUSADO)
    repositorio.salvar_pedido(recusado)
    carrinho = Carrinho(jogo, torcedor, repositorio, relogio=relogio)
    carrinho.adicionar("Arquibancada Sol", INTEIRA, LIMITE_POR_CPF)
    assert carrinho.quantidade_total == LIMITE_POR_CPF


# ---------- cota de meia-entrada (Lei 12.933/2013: 40% assegurados) ----------
@pytest.mark.parametrize(
    "capacidades, limite_esperado",
    [
        pytest.param((10, 10, 5), 10, id="25-lugares-40pct-exato"),
        pytest.param((5, 5, 2), 5, id="12-lugares-4.8-arredonda-para-cima"),
        pytest.param((1, 0, 0), 1, id="1-lugar-0.4-arredonda-para-cima"),
    ],
)
def test_limite_da_cota_de_meia(criar_jogo, capacidades, limite_esperado):
    jogo = criar_jogo(*capacidades)
    assert jogo.limite_meias_lei == limite_esperado


def test_cota_de_meia_esgotada_bloqueia_meia_mas_permite_inteira(jogo, novo_cpf, repositorio, relogio):
    jogo.meias_lei_vendidas = jogo.limite_meias_lei - 1  # resta 1 meia
    torcedor = Torcedor("Ana", novo_cpf(), "ana@teste.com")
    carrinho = Carrinho(jogo, torcedor, repositorio, relogio=relogio)
    carrinho.adicionar("Arquibancada Sol", MEIA, 1)  # última meia: ok
    with pytest.raises(CotaMeiaEsgotadaError):
        carrinho.adicionar("Arquibancada Sol", MEIA, 1)
    carrinho.adicionar("Arquibancada Sol", INTEIRA, 1)  # inteira continua disponível


def test_meia_idoso_nao_consome_cota_da_lei_12933(jogo, novo_cpf, repositorio, relogio):
    from datetime import date
    jogo.meias_lei_vendidas = jogo.limite_meias_lei  # cota esgotada
    idoso = Torcedor("José", novo_cpf(), "jose@teste.com", date(1950, 3, 1))
    carrinho = Carrinho(jogo, idoso, repositorio, relogio=relogio)
    carrinho.adicionar("Arquibancada Sol", TipoIngresso.MEIA_IDOSO, 2)
    assert carrinho.valor_total == 40.00


# ---------- demais regras ----------
def test_capacidade_do_setor(criar_jogo, torcedor, relogio):
    from ticketclassico.repositorio import RepositorioEmMemoria
    jogo = criar_jogo(cadeira=2)
    carrinho = Carrinho(jogo, torcedor, RepositorioEmMemoria(), relogio=relogio)
    with pytest.raises(CapacidadeEsgotadaError):
        carrinho.adicionar("Cadeira Coberta", INTEIRA, 3)


def test_setor_inexistente(carrinho):
    with pytest.raises(SetorInexistenteError):
        carrinho.adicionar("Camarote VIP", INTEIRA, 1)


def test_cpf_invalido_nao_cria_carrinho(jogo, repositorio, relogio):
    with pytest.raises(CpfInvalidoError):
        Carrinho(jogo, Torcedor("X", "111.111.111-11", "x@t.com"), repositorio, relogio=relogio)


@pytest.mark.parametrize(
    "deslocamento, aberto",
    [
        pytest.param(timedelta(minutes=-1), False, id="1-min-antes-da-abertura"),
        pytest.param(timedelta(0), True, id="exatamente-na-abertura"),
    ],
)
def test_janela_de_vendas_abertura(jogo, torcedor, repositorio, deslocamento, aberto):
    carrinho = Carrinho(jogo, torcedor, repositorio, relogio=lambda: jogo.abertura_vendas + deslocamento)
    if aberto:
        carrinho.adicionar("Arquibancada Sol", INTEIRA, 1)
    else:
        with pytest.raises(VendasFechadasError):
            carrinho.adicionar("Arquibancada Sol", INTEIRA, 1)


def test_vendas_fecham_no_inicio_da_partida(jogo, torcedor, repositorio):
    carrinho = Carrinho(jogo, torcedor, repositorio, relogio=lambda: jogo.inicio)
    with pytest.raises(VendasFechadasError):
        carrinho.adicionar("Arquibancada Sol", INTEIRA, 1)


def test_adicionar_mesmo_setor_e_tipo_agrupa_item(carrinho):
    carrinho.adicionar("Arquibancada Sombra", INTEIRA, 1)
    carrinho.adicionar("Arquibancada Sombra", INTEIRA, 2)
    assert len(carrinho.itens) == 1
    assert carrinho.valor_total == 180.00


def test_remover_item(carrinho):
    carrinho.adicionar("Arquibancada Sombra", INTEIRA, 1)
    carrinho.remover("Arquibancada Sombra", INTEIRA)
    assert carrinho.vazio


@pytest.mark.parametrize(
    "tipo",
    [
        pytest.param(TipoIngresso.MEIA_PCD, id="pcd"),
        pytest.param(
            "MEIA_ACOMPANHANTE_PCD",
            marks=pytest.mark.xfail(reason="meia do acompanhante de PcD ainda não implementada", strict=True),
            id="acompanhante-pcd-pendente",
        ),
    ],
)
def test_tipos_de_meia_para_pcd(carrinho, tipo):
    carrinho.adicionar("Arquibancada Sol", TipoIngresso(tipo), 1)
    assert carrinho.valor_total == 20.00
