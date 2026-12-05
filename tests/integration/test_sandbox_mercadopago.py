"""INTEGRAÇÃO 4 (opcional) — Contrato com o SANDBOX REAL do Mercado Pago.
Só roda se a variável MP_ACCESS_TOKEN tiver um Access Token de TESTE (painel Mercado Pago Developers).
Ex.: MP_ACCESS_TOKEN=TEST-xxxx pytest -m sandbox"""
import os

import pytest

from ticketclassico.config import MercadoPagoConfig
from ticketclassico.mercadopago_client import MercadoPagoClient

pytestmark = [
    pytest.mark.sandbox,
    pytest.mark.skipif(not os.getenv("MP_ACCESS_TOKEN", "").startswith(("TEST-", "APP_USR-")),
                       reason="defina MP_ACCESS_TOKEN com credenciais de teste para rodar no sandbox"),
]


def test_sandbox_lista_meios_de_pagamento_com_pix_e_visa():
    client = MercadoPagoClient(MercadoPagoConfig())
    ids = {m["id"] for m in client.listar_meios_pagamento()}
    assert {"pix", "visa"} <= ids
