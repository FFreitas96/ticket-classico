"""INTEGRAÇÃO 2 — Fluxo completo de venda, abordagem bottom-up:
Repositório + Carrinho + CalculadoraPreco + CheckoutService, com o gateway substituído por um mock
(create_autospec), já que aqui o foco é a conversa entre os componentes internos."""
from unittest.mock import create_autospec

import pytest

from ticketclassico.carrinho import Carrinho
from ticketclassico.checkout_service import CheckoutService
from ticketclassico.excecoes import CotaMeiaEsgotadaError, LimitePorCpfExcedidoError
from ticketclassico.mercadopago_client import MercadoPagoClient
from ticketclassico.modelos import StatusPedido, TipoIngresso, Torcedor


@pytest.fixture
def gateway():
    # spec do cliente real: chamar um método que não existe faz o teste falhar
    mock = create_autospec(MercadoPagoClient, instance=True)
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


# ---------- encontrados na auditoria: regras revalidadas no pagamento ----------
def test_dois_carrinhos_simultaneos_nao_ultrapassam_a_cota_de_meia(criar_jogo, novo_cpf, relogio, gateway):
    from ticketclassico.repositorio import RepositorioEmMemoria
    jogo = criar_jogo(sol=5, sombra=0, cadeira=0)  # cota = 2 meias
    repo = RepositorioEmMemoria()
    repo.adicionar_jogo(jogo)
    checkout = CheckoutService(gateway, repo)
    # Arrange: os dois carrinhos são montados ANTES de qualquer pagamento
    c1 = Carrinho(jogo, Torcedor("A", novo_cpf(), "a@t.com"), repo, relogio=relogio)
    c2 = Carrinho(jogo, Torcedor("B", novo_cpf(), "b@t.com"), repo, relogio=relogio)
    c1.adicionar("Arquibancada Sol", TipoIngresso.MEIA_ESTUDANTE, 2)
    c2.adicionar("Arquibancada Sol", TipoIngresso.MEIA_ESTUDANTE, 2)
    # Act
    checkout.finalizar_compra(c1, "tok")
    with pytest.raises(CotaMeiaEsgotadaError):
        checkout.finalizar_compra(c2, "tok")
    # Assert: só a 1ª compra foi cobrada e os lugares da 2ª não ficaram presos
    assert jogo.meias_lei_vendidas == 2
    assert gateway.criar_pagamento.call_count == 1
    assert jogo.setores["Arquibancada Sol"].assentos_livres() == 3


def test_dois_carrinhos_do_mesmo_cpf_nao_ultrapassam_o_limite(jogo, torcedor, repositorio, relogio, checkout, gateway):
    # Arrange
    c1 = Carrinho(jogo, torcedor, repositorio, relogio=relogio)
    c2 = Carrinho(jogo, torcedor, repositorio, relogio=relogio)
    c1.adicionar("Arquibancada Sol", TipoIngresso.INTEIRA, 4)
    c2.adicionar("Arquibancada Sombra", TipoIngresso.INTEIRA, 4)
    # Act
    checkout.finalizar_compra(c1, "tok")
    with pytest.raises(LimitePorCpfExcedidoError):
        checkout.finalizar_compra(c2, "tok")
    # Assert
    assert repositorio.ingressos_comprados(jogo.id, torcedor.cpf) == 4
    assert gateway.criar_pagamento.call_count == 1
