"""Gateway local que imita o sandbox do Mercado Pago, usado na demonstração e nos testes de interface.

No sandbox real, o resultado depende do nome do titular do cartão de teste:
APRO = aprovado, CONT = pendente, OTHE = recusado (erro geral), FUND = recusado (saldo insuficiente).
Aqui o token simulado carrega esse nome.
"""
import itertools

_ids = itertools.count(5_000_000)

RESULTADOS = {
    "APRO": ("approved", "accredited"),
    "CONT": ("pending", "pending_contingency"),
    "OTHE": ("rejected", "cc_rejected_other_reason"),
    "FUND": ("rejected", "cc_rejected_insufficient_amount"),
}


def gerar_token_simulado(nome_titular: str) -> str:
    return f"TEST-{(nome_titular or '').strip().upper()}"


class GatewaySimulado:
    def criar_pagamento(self, payload: dict) -> dict:
        codigo = payload.get("token", "").removeprefix("TEST-")[:4]
        status, detalhe = RESULTADOS.get(codigo, RESULTADOS["OTHE"])
        return {"id": next(_ids), "status": status, "status_detail": detalhe}
