import os
from dataclasses import dataclass, field


@dataclass
class MercadoPagoConfig:
    base_url: str = field(default_factory=lambda: os.getenv("MP_BASE_URL", "https://api.mercadopago.com"))
    access_token: str = field(default_factory=lambda: os.getenv("MP_ACCESS_TOKEN", "TEST-token-padrao-local"))
    timeout: float = 5.0
