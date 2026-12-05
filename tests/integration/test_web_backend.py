"""INTEGRAÇÃO 3 — Camada web (Flask) + serviços de domínio, via cliente de teste do Flask.
Verifica se o que o formulário envia chega certo às regras de negócio e volta como resposta
(equivalente ao "Exemplo II — frontend + backend" da aula)."""
from unittest.mock import create_autospec

import pytest

from ticketclassico.excecoes import GatewayIndisponivelError
from ticketclassico.gateway_simulado import GatewaySimulado
from ticketclassico.mercadopago_client import MercadoPagoClient
from ticketclassico.web.app import criar_app


@pytest.fixture
def cliente(repositorio, relogio):
    app = criar_app(repositorio, GatewaySimulado(), relogio)
    return app.test_client()


def formulario(cpf, **extra):
    dados = {"nome": "Maria", "cpf": cpf, "email": "m@t.com", "setor": "Arquibancada Sol",
             "tipo": "INTEIRA", "quantidade": "2", "titular": "APRO"}
    dados.update(extra)
    return dados


def test_compra_aprovada_mostra_comprovante(cliente, novo_cpf):
    resp = cliente.post("/jogo/TST-01/comprar", data=formulario(novo_cpf()))
    html = resp.get_data(as_text=True)
    assert resp.status_code == 200
    assert "Pagamento aprovado" in html
    assert "R$ 80,00" in html


def test_cpf_invalido_volta_ao_formulario_com_erro_422(cliente):
    resp = cliente.post("/jogo/TST-01/comprar", data=formulario("123.456.789-00"))
    assert resp.status_code == 422
    assert "CPF inválido" in resp.get_data(as_text=True)


def test_titular_fund_resulta_em_pagamento_recusado(cliente, novo_cpf, jogo):
    resp = cliente.post("/jogo/TST-01/comprar", data=formulario(novo_cpf(), titular="FUND"))
    assert "Pagamento recusado" in resp.get_data(as_text=True)
    assert jogo.setores["Arquibancada Sol"].assentos_livres() == 10


def test_gateway_fora_do_ar_mostra_mensagem_amigavel_503(repositorio, relogio, novo_cpf):
    gateway = create_autospec(MercadoPagoClient, instance=True)
    gateway.criar_pagamento.side_effect = GatewayIndisponivelError("503")
    cliente = criar_app(repositorio, gateway, relogio).test_client()

    resp = cliente.post("/jogo/TST-01/comprar", data=formulario(novo_cpf()))

    assert resp.status_code == 503
    assert "Nenhum valor foi cobrado" in resp.get_data(as_text=True)


def test_pagina_do_jogo_informa_cota_de_meia(cliente):
    html = cliente.get("/jogo/TST-01").get_data(as_text=True)
    assert "Meia-entrada (Lei 12.933/2013): 10 de 10 disponíveis" in html


def test_cotacao_usa_a_mesma_regra_de_preco_do_dominio(cliente):
    resp = cliente.get("/jogo/TST-01/cotacao?setor=Cadeira Coberta&tipo=INTEIRA&quantidade=2&socio=1")

    dados = resp.get_json()
    assert resp.status_code == 200
    assert dados["preco_unitario"] == 80.00          # 100 - 20% de sócio
    assert dados["total_brl"] == "R$ 160,00"


@pytest.mark.parametrize(
    "consulta",
    ["setor=Camarote&tipo=INTEIRA&quantidade=1", "setor=Cadeira Coberta&tipo=VIP&quantidade=1",
     "setor=Cadeira Coberta&tipo=INTEIRA&quantidade=0"],
    ids=["setor-inexistente", "tipo-invalido", "quantidade-zero"],
)
def test_cotacao_invalida_responde_422(cliente, consulta):
    resp = cliente.get(f"/jogo/TST-01/cotacao?{consulta}")

    assert resp.status_code == 422
    assert "erro" in resp.get_json()
