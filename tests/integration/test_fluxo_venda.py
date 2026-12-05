"""INTEGRAÇÃO 2 — Fluxo completo de venda, abordagem bottom-up:
Repositório + Carrinho + CalculadoraPreco + CheckoutService, com o gateway substituído por um mock
(MagicMock), já que aqui o foco é a conversa entre os componentes internos."""
from unittest.mock import MagicMock

import pytest

from ticketclassico.carrinho import Carrinho
from ticketclassico.checkout_service import CheckoutService
from ticketclassico.excecoes import CotaMeiaEsgotadaError, LimitePorCpfExcedidoError
from ticketclassico.modelos import StatusPedido, TipoIngresso, Torcedor


@pytest.fixture
def gateway():
    mock = MagicMock()
    mock.criar_pagamento.return_value = {"id": 123, "status": "approved", "status_detail": "accredited"}
    return mock


@pytest.fixture
def checkout(gateway, repositorio):
    return CheckoutService(gateway, repositorio)


def comprar(jogo, torcedor, repositorio, relogio, checkout, itens):
    carrinho = Carrinho(jogo, torcedor, repositorio, relogio=relogio)
    for setor, tipo, qtd in itens:
        carrinho.adicionar(setor, tipo, qtd)
    return checkout.finalizar_compra(carrinho, "tok")


def test_segunda_compra_respeita_limite_por_cpf(jogo, torcedor, repositorio, relogio, checkout):
    comprar(jogo, torcedor, repositorio, relogio, checkout, [("Arquibancada Sol", TipoIngresso.INTEIRA, 3)])

    with pytest.raises(LimitePorCpfExcedidoError):
        comprar(jogo, torcedor, repositorio, relogio, checkout, [("Arquibancada Sol", TipoIngresso.INTEIRA, 2)])

    pedido = comprar(jogo, torcedor, repositorio, relogio, checkout, [("Arquibancada Sol", TipoIngresso.INTEIRA, 1)])
    assert pedido.status is StatusPedido.PAGO
    assert repositorio.ingressos_comprados(jogo.id, torcedor.cpf) == 4


def test_compras_diferentes_nunca_repetem_assento(jogo, novo_cpf, repositorio, relogio, checkout):
    assentos = []
    for _ in range(3):
        t = Torcedor("T", novo_cpf(), "t@t.com")
        pedido = comprar(jogo, t, repositorio, relogio, checkout, [("Cadeira Coberta", TipoIngresso.INTEIRA, 1)])
        assentos += [i.assento for i in pedido.ingressos]
    assert sorted(assentos) == [1, 2, 3]
    assert len(set(assentos)) == len(assentos)


def test_cota_de_meia_e_compartilhada_entre_compradores(criar_jogo, novo_cpf, relogio, gateway):
    from ticketclassico.repositorio import RepositorioEmMemoria
    jogo = criar_jogo(sol=5, sombra=0, cadeira=0)  # 5 lugares -> 2 meias da lei
    repo = RepositorioEmMemoria()
    repo.adicionar_jogo(jogo)
    checkout = CheckoutService(gateway, repo)

    comprar(jogo, Torcedor("A", novo_cpf(), "a@t.com"), repo, relogio, checkout,
            [("Arquibancada Sol", TipoIngresso.MEIA_ESTUDANTE, 2)])
    with pytest.raises(CotaMeiaEsgotadaError):
        comprar(jogo, Torcedor("B", novo_cpf(), "b@t.com"), repo, relogio, checkout,
                [("Arquibancada Sol", TipoIngresso.MEIA_PCD, 1)])


def test_payload_enviado_ao_gateway_tem_total_com_desconto_de_socio(jogo, novo_cpf, repositorio, relogio,
                                                                    checkout, gateway):
    socio = Torcedor("Sócio", novo_cpf(), "socio@t.com", socio=True)
    comprar(jogo, socio, repositorio, relogio, checkout, [("Cadeira Coberta", TipoIngresso.INTEIRA, 2)])

    gateway.criar_pagamento.assert_called_once()
    payload = gateway.criar_pagamento.call_args.args[0]
    assert payload["transaction_amount"] == 160.00  # 2 x (100 - 20%)
    assert payload["description"] == "Ingressos Campinense x Treze"


def test_comprovante_mascara_cpf_lgpd(jogo, repositorio, relogio, checkout):
    torcedor = Torcedor("Maria", "529.982.247-25", "m@t.com")
    pedido = comprar(jogo, torcedor, repositorio, relogio, checkout, [("Arquibancada Sol", TipoIngresso.INTEIRA, 1)])

    texto = CheckoutService.comprovante(pedido, jogo.descricao)

    assert "***.982.247-**" in texto
    assert "52998224725" not in texto and "529.982.247-25" not in texto


def test_finalizar_carrinho_vazio_nao_chama_gateway(jogo, torcedor, repositorio, relogio, checkout, gateway):
    from ticketclassico.excecoes import CarrinhoVazioError
    with pytest.raises(CarrinhoVazioError):
        checkout.finalizar_compra(Carrinho(jogo, torcedor, repositorio, relogio=relogio), "tok")
    gateway.criar_pagamento.assert_not_called()
