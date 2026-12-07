"""Entidades do domínio: Jogo, Setor, Torcedor, Ingresso e Pedido."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from enum import Enum

from ticketclassico.excecoes import AberturaVendasInvalidaError, CapacidadeEsgotadaError

# Lei Geral do Esporte (Lei 14.597/2023, art. 143): ingressos à venda até 48 h antes da partida.
ANTECEDENCIA_MINIMA_VENDAS = timedelta(hours=48)
# Lei da Meia-Entrada (Lei 12.933/2013, art. 1º, §10): meia assegurada em 40% dos ingressos do evento.
PERCENTUAL_COTA_MEIA = 40  # em %


class TipoIngresso(str, Enum):
    INTEIRA = "INTEIRA"
    MEIA_ESTUDANTE = "MEIA_ESTUDANTE"
    MEIA_PCD = "MEIA_PCD"
    MEIA_JOVEM_BAIXA_RENDA = "MEIA_JOVEM_BAIXA_RENDA"
    MEIA_IDOSO = "MEIA_IDOSO"

    @property
    def eh_meia(self) -> bool:
        return self is not TipoIngresso.INTEIRA

    @property
    def conta_na_cota_lei_12933(self) -> bool:
        """Estudante, PcD e jovem de baixa renda entram na cota de 40%.
        A meia da pessoa idosa vem do Estatuto da Pessoa Idosa (art. 23) e não entra nessa cota."""
        return self in (
            TipoIngresso.MEIA_ESTUDANTE,
            TipoIngresso.MEIA_PCD,
            TipoIngresso.MEIA_JOVEM_BAIXA_RENDA,
        )

    @property
    def rotulo(self) -> str:
        return {
            TipoIngresso.INTEIRA: "Inteira",
            TipoIngresso.MEIA_ESTUDANTE: "Meia - Estudante",
            TipoIngresso.MEIA_PCD: "Meia - Pessoa com deficiência",
            TipoIngresso.MEIA_JOVEM_BAIXA_RENDA: "Meia - Jovem de baixa renda (15 a 29 anos)",
            TipoIngresso.MEIA_IDOSO: "Meia - Pessoa idosa (60+)",
        }[self]


class StatusPedido(str, Enum):
    PAGO = "PAGO"
    AGUARDANDO_PAGAMENTO = "AGUARDANDO_PAGAMENTO"
    PAGAMENTO_RECUSADO = "PAGAMENTO_RECUSADO"


@dataclass
class Setor:
    nome: str
    preco_inteira: float
    capacidade: int
    assentos_ocupados: set[int] = field(default_factory=set)

    def assentos_livres(self) -> int:
        return self.capacidade - len(self.assentos_ocupados)

    def reservar_assentos(self, quantidade: int) -> list[int]:
        """Reserva os menores números de assento livres (ingresso numerado — LGE)."""
        if quantidade > self.assentos_livres():
            raise CapacidadeEsgotadaError(
                f"Setor {self.nome} tem apenas {self.assentos_livres()} lugar(es) livre(s)."
            )
        livres = [n for n in range(1, self.capacidade + 1) if n not in self.assentos_ocupados]
        escolhidos = livres[:quantidade]
        self.assentos_ocupados.update(escolhidos)
        return escolhidos

    def liberar_assentos(self, assentos: list[int]) -> None:
        self.assentos_ocupados.difference_update(assentos)


@dataclass
class Jogo:
    id: str
    mandante: str
    visitante: str
    estadio: str
    inicio: datetime
    abertura_vendas: datetime
    setores: dict[str, Setor]
    meias_lei_vendidas: int = 0
    campeonato: str = ""

    def __post_init__(self) -> None:
        if self.abertura_vendas > self.inicio - ANTECEDENCIA_MINIMA_VENDAS:
            raise AberturaVendasInvalidaError(
                "As vendas devem abrir com pelo menos 48 horas de antecedência (Lei 14.597/2023, art. 143)."
            )

    @property
    def descricao(self) -> str:
        return f"{self.mandante} x {self.visitante}"

    @property
    def capacidade_total(self) -> int:
        return sum(s.capacidade for s in self.setores.values())

    @property
    def lugares_livres(self) -> int:
        return sum(s.assentos_livres() for s in self.setores.values())

    @property
    def percentual_vendido(self) -> int:
        """Percentual de lugares ocupados (0 a 100), usado na barra de disponibilidade."""
        if self.capacidade_total == 0:
            return 100
        return round(100 * (self.capacidade_total - self.lugares_livres) / self.capacidade_total)

    @property
    def limite_meias_lei(self) -> int:
        """A lei ASSEGURA 40%: arredonda para cima para nunca oferecer menos que isso.
        Conta com inteiros para evitar erro de ponto flutuante."""
        return -(-self.capacidade_total * PERCENTUAL_COTA_MEIA // 100)  # teto da divisão inteira

    @property
    def meias_lei_disponiveis(self) -> int:
        return max(self.limite_meias_lei - self.meias_lei_vendidas, 0)

    def vendas_abertas(self, agora: datetime) -> bool:
        return self.abertura_vendas <= agora < self.inicio


@dataclass
class Torcedor:
    nome: str
    cpf: str
    email: str
    data_nascimento: date | None = None
    socio: bool = False


@dataclass
class ItemCarrinho:
    setor: str
    tipo: TipoIngresso
    quantidade: int
    preco_unitario: float

    @property
    def subtotal(self) -> float:
        return round(self.quantidade * self.preco_unitario, 2)


@dataclass
class Ingresso:
    codigo: str
    jogo_id: str
    setor: str
    assento: int
    tipo: TipoIngresso
    valor: float


@dataclass
class Pedido:
    id: str
    jogo_id: str
    cpf_comprador: str
    valor_total: float
    status: StatusPedido
    id_transacao_gateway: str | None = None
    ingressos: list[Ingresso] = field(default_factory=list)

    @property
    def quantidade_ingressos(self) -> int:
        return len(self.ingressos)
