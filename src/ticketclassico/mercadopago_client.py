"""Cliente HTTP da API de pagamentos do Mercado Pago (mesmo padrão da aula de integração)."""
import requests

from ticketclassico.config import MercadoPagoConfig
from ticketclassico.excecoes import GatewayIndisponivelError


class MercadoPagoClient:
    def __init__(self, config: MercadoPagoConfig | None = None):
        self.config = config or MercadoPagoConfig()

    def _headers(self) -> dict:
        return {
            "Authorization": f"Bearer {self.config.access_token}",
            "Content-Type": "application/json",
        }

    def criar_pagamento(self, payload: dict) -> dict:
        url = f"{self.config.base_url}/v1/payments"
        # Mesma compra = mesma chave: se a requisição for repetida, o Mercado Pago não cobra duas vezes.
        headers = {**self._headers(), "X-Idempotency-Key": str(payload["external_reference"])}
        try:
            response = requests.post(url, json=payload, headers=headers, timeout=self.config.timeout)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as exc:
            raise GatewayIndisponivelError(f"Falha ao comunicar com Mercado Pago: {exc}") from exc

    def listar_meios_pagamento(self) -> list[dict]:
        url = f"{self.config.base_url}/v1/payment_methods"
        try:
            response = requests.get(url, headers=self._headers(), timeout=self.config.timeout)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as exc:
            raise GatewayIndisponivelError(f"Falha ao comunicar com Mercado Pago: {exc}") from exc
