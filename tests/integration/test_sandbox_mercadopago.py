"""INTEGRAÇÃO 4 (opcional) — Contrato com o SANDBOX REAL do Mercado Pago.
Só roda se a variável MP_ACCESS_TOKEN tiver um Access Token de TESTE (painel Mercado Pago Developers).
Ex.: $env:MP_ACCESS_TOKEN="APP_USR-..."; pytest -m sandbox -v"""
import os

import pytest

from ticketclassico.config import MercadoPagoConfig
from ticketclassico.mercadopago_client import MercadoPagoClient

pytestmark = [
    pytest.mark.sandbox,
    pytest.mark.skipif(not os.getenv("MP_ACCESS_TOKEN", "").startswith(("TEST-", "APP_USR-")),
                       reason="defina MP_ACCESS_TOKEN com credenciais de teste para rodar no sandbox"),
]


@pytest.fixture(scope="module")
def meios_de_pagamento():
    return MercadoPagoClient(MercadoPagoConfig()).listar_meios_pagamento()


def test_sandbox_aceita_o_token_e_lista_meios_com_contrato_esperado(meios_de_pagamento):
    assert len(meios_de_pagamento) > 0
    for meio in meios_de_pagamento:
        assert {"id", "payment_type_id", "status"} <= meio.keys()


def test_sandbox_oferece_cartao_visa(meios_de_pagamento):
    assert "visa" in {m["id"] for m in meios_de_pagamento}


@pytest.mark.xfail(reason="PIX só aparece se a conta tiver chave PIX cadastrada", strict=False)
def test_sandbox_oferece_pix(meios_de_pagamento):
    assert "pix" in {m["id"] for m in meios_de_pagamento}
