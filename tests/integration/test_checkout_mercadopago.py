"""INTEGRAÇÃO 1 — CheckoutService + MercadoPagoClient + Carrinho + Setor.

A camada HTTP é real (requests); só a rede é interceptada pela biblioteca `responses`.
Assim testamos o contrato com a API (URL, cabeçalhos, corpo JSON) e o efeito no domínio
(assentos e cota de meia), como no exemplo da aula."""
import json

import pytest
import requests
import responses

from ticketclassico.carrinho import Carrinho
from ticketclassico.checkout_service import CheckoutService
from ticketclassico.config import MercadoPagoConfig
from ticketclassico.excecoes import GatewayIndisponivelError
from ticketclassico.mercadopago_client import MercadoPagoClient
from ticketclassico.modelos import StatusPedido, TipoIngresso

URL = "https://api.mercadopago.com/v1/payments"


@pytest.fixture
def checkout(repositorio):
    config = MercadoPagoConfig(base_url="https://api.mercadopago.com", access_token="TEST-token-simulado-aula")
    return CheckoutService(MercadoPagoClient(config), repositorio)


@pytest.fixture
def carrinho(jogo, torcedor, repositorio, relogio):
    c = Carrinho(jogo, torcedor, repositorio, relogio=relogio)
    c.adicionar("Arquibancada Sombra", TipoIngresso.INTEIRA, 1)          # 60,00
    c.adicionar("Arquibancada Sombra", TipoIngresso.MEIA_ESTUDANTE, 2)   # 2 x 30,00
    return c


def resposta_mp(status, detalhe, id_=99887766, http=201):
    responses.add(responses.POST, URL, json={"id": id_, "status": status, "status_detail": detalhe}, status=http)


@responses.activate
def test_pagamento_aprovado_emite_ingressos_e_envia_contrato_correto(checkout, carrinho, jogo, torcedor):
    resposta_mp("approved", "accredited")

    pedido = checkout.finalizar_compra(carrinho, token_cartao="token_valido_123")

    # Regra de negócio
    assert pedido.status is StatusPedido.PAGO
    assert pedido.valor_total == 120.00
    assert pedido.id_transacao_gateway == "99887766"
    assert [i.assento for i in pedido.ingressos] == [1, 2, 3]
    assert jogo.setores["Arquibancada Sombra"].assentos_livres() == 7
    assert jogo.meias_lei_vendidas == 2

    # Contrato HTTP enviado ao Mercado Pago
    assert len(responses.calls) == 1
    req = responses.calls[0].request
    corpo = json.loads(req.body)
    assert req.headers["Authorization"] == "Bearer TEST-token-simulado-aula"
    assert req.headers["X-Idempotency-Key"] == pedido.id  # repetir o mesmo pedido não cobra duas vezes
    assert corpo["transaction_amount"] == 120.00
    assert corpo["payer"]["identification"] == {"type": "CPF", "number": torcedor.cpf}
    assert corpo["external_reference"] == pedido.id


@responses.activate
def test_pagamento_recusado_libera_assentos_e_nao_consome_cota(checkout, carrinho, jogo):
    resposta_mp("rejected", "cc_rejected_insufficient_amount", http=201)

    pedido = checkout.finalizar_compra(carrinho, token_cartao="token_sem_limite")

    assert pedido.status is StatusPedido.PAGAMENTO_RECUSADO
    assert pedido.ingressos == []
    assert jogo.setores["Arquibancada Sombra"].assentos_livres() == 10
    assert jogo.meias_lei_vendidas == 0


@responses.activate
def test_pagamento_pendente_reserva_assentos(checkout, carrinho, jogo, repositorio, torcedor):
    resposta_mp("pending", "pending_contingency")

    pedido = checkout.finalizar_compra(carrinho, token_cartao="token_cont")

    assert pedido.status is StatusPedido.AGUARDANDO_PAGAMENTO
    assert jogo.setores["Arquibancada Sombra"].assentos_livres() == 7
    assert repositorio.ingressos_comprados(jogo.id, torcedor.cpf) == 3  # conta no limite por CPF


@responses.activate
def test_api_fora_do_ar_lanca_erro_e_devolve_assentos(checkout, carrinho, jogo, repositorio):
    responses.add(responses.POST, URL, json={"message": "Service Unavailable"}, status=503)

    with pytest.raises(GatewayIndisponivelError):
        checkout.finalizar_compra(carrinho, token_cartao="token_valido_123")

    assert jogo.setores["Arquibancada Sombra"].assentos_livres() == 10
    assert repositorio.pedidos == []


@responses.activate
def test_timeout_lanca_erro_e_devolve_assentos(checkout, carrinho, jogo):
    responses.add(responses.POST, URL, body=requests.exceptions.ConnectTimeout("Tempo limite excedido"))

    with pytest.raises(GatewayIndisponivelError):
        checkout.finalizar_compra(carrinho, token_cartao="token_valido_123")

    assert jogo.setores["Arquibancada Sombra"].assentos_livres() == 10
