"""Repositório em memória (o foco do trabalho são os testes, não a persistência)."""
from __future__ import annotations

from datetime import datetime, timedelta

from ticketclassico.modelos import Jogo, Pedido, Setor, StatusPedido
from ticketclassico.validadores import somente_digitos


class RepositorioEmMemoria:
    def __init__(self):
        self.jogos: dict[str, Jogo] = {}
        self.pedidos: list[Pedido] = []

    def adicionar_jogo(self, jogo: Jogo) -> None:
        self.jogos[jogo.id] = jogo

    def obter_jogo(self, jogo_id: str) -> Jogo | None:
        return self.jogos.get(jogo_id)

    def listar_jogos(self) -> list[Jogo]:
        return sorted(self.jogos.values(), key=lambda j: j.inicio)

    def salvar_pedido(self, pedido: Pedido) -> None:
        self.pedidos.append(pedido)

    def ingressos_comprados(self, jogo_id: str, cpf: str) -> int:
        """Conta ingressos pagos ou aguardando pagamento (reservados) do CPF no jogo."""
        cpf = somente_digitos(cpf)
        return sum(
            p.quantidade_ingressos
            for p in self.pedidos
            if p.jogo_id == jogo_id
            and p.cpf_comprador == cpf
            and p.status in (StatusPedido.PAGO, StatusPedido.AGUARDANDO_PAGAMENTO)
        )


def _setores(sol: int, sombra: int, cadeira: int) -> dict[str, Setor]:
    return {
        "Arquibancada Sol": Setor("Arquibancada Sol", 40.00, sol),
        "Arquibancada Sombra": Setor("Arquibancada Sombra", 60.00, sombra),
        "Cadeira Coberta": Setor("Cadeira Coberta", 100.00, cadeira),
    }


def _ocupar(jogo: Jogo, ocupados: dict[str, int]) -> Jogo:
    """Simula vendas anteriores para a demonstração (barras de disponibilidade e mapa)."""
    for nome, quantidade in ocupados.items():
        jogo.setores[nome].reservar_assentos(quantidade)
    return jogo


def criar_repositorio_demo(agora: datetime | None = None) -> RepositorioEmMemoria:
    """Jogos fictícios para a demonstração e para os testes de interface."""
    agora = agora or datetime.now()
    hoje_19h = agora.replace(hour=19, minute=0, second=0, microsecond=0)
    repo = RepositorioEmMemoria()
    repo.adicionar_jogo(_ocupar(
        Jogo("CAM-TRE", "Campinense", "Treze", "Estádio Amigão", hoje_19h + timedelta(days=7),
             agora - timedelta(days=2), _setores(60, 40, 20), campeonato="Campeonato Paraibano"),
        {"Arquibancada Sol": 30, "Arquibancada Sombra": 18, "Cadeira Coberta": 17}))
    repo.adicionar_jogo(_ocupar(
        Jogo("TRE-BOT", "Treze", "Botafogo-PB", "Estádio Amigão", hoje_19h + timedelta(days=14),
             agora - timedelta(days=1), _setores(50, 30, 20), campeonato="Campeonato Paraibano"),
        {"Arquibancada Sol": 46, "Arquibancada Sombra": 27, "Cadeira Coberta": 18}))
    repo.adicionar_jogo(Jogo("SOU-CAM", "Sousa", "Campinense", "Estádio Marizão", hoje_19h + timedelta(days=21),
                             agora + timedelta(days=3), _setores(40, 30, 10), campeonato="Copa do Nordeste"))
    return repo
