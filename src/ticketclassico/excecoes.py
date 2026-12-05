"""Exceções de regra de negócio. Cada uma vira uma mensagem clara para o torcedor na interface."""


class RegraDeVendaError(Exception):
    """Base para qualquer violação de regra de venda."""


class CpfInvalidoError(RegraDeVendaError):
    pass


class QuantidadeInvalidaError(RegraDeVendaError):
    pass


class LimitePorCpfExcedidoError(RegraDeVendaError):
    pass


class CotaMeiaEsgotadaError(RegraDeVendaError):
    pass


class CapacidadeEsgotadaError(RegraDeVendaError):
    pass


class VendasFechadasError(RegraDeVendaError):
    pass


class SetorInexistenteError(RegraDeVendaError):
    pass


class ElegibilidadeMeiaError(RegraDeVendaError):
    pass


class CarrinhoVazioError(RegraDeVendaError):
    pass


class AberturaVendasInvalidaError(RegraDeVendaError):
    pass


class GatewayIndisponivelError(Exception):
    """Falha de comunicação com o gateway de pagamento (rede, timeout ou HTTP 5xx)."""
