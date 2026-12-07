"""Fixtures compartilhadas: relógio fixo, jogo de teste, repositório e torcedores."""
import itertools
from datetime import date, datetime, timedelta

import pytest

from ticketclassico.modelos import Jogo, Setor, Torcedor
from ticketclassico.repositorio import RepositorioEmMemoria

AGORA = datetime(2026, 12, 10, 15, 0)  # relógio fixo: testes não dependem da data real
INICIO_JOGO = datetime(2026, 12, 13, 19, 0)


def gerar_cpf(base9: str) -> str:
    """Calcula os dígitos verificadores para montar CPFs válidos de teste."""
    d = [int(c) for c in base9]
    for posicao in (9, 10):
        soma = sum(d[i] * (posicao + 1 - i) for i in range(posicao))
        d.append((soma * 10) % 11 % 10)
    return "".join(map(str, d))


_bases = (f"{n:09d}" for n in itertools.count(123456780, 7))


@pytest.fixture
def novo_cpf():
    """Cada chamada devolve um CPF válido diferente (evita interferência do limite por CPF)."""
    return lambda: gerar_cpf(next(_bases))


@pytest.fixture
def relogio():
    return lambda: AGORA


@pytest.fixture
def criar_jogo():
    def _criar(sol=10, sombra=10, cadeira=5, inicio=INICIO_JOGO, abertura=AGORA - timedelta(days=1)):
        return Jogo("TST-01", "Campinense", "Treze", "Estádio Amigão", inicio, abertura, {
            "Arquibancada Sol": Setor("Arquibancada Sol", 40.00, sol),
            "Arquibancada Sombra": Setor("Arquibancada Sombra", 60.00, sombra),
            "Cadeira Coberta": Setor("Cadeira Coberta", 100.00, cadeira),
        })
    return _criar


@pytest.fixture
def jogo(criar_jogo):
    return criar_jogo()


@pytest.fixture
def repositorio(jogo):
    repo = RepositorioEmMemoria()
    repo.adicionar_jogo(jogo)
    return repo


@pytest.fixture
def torcedor(novo_cpf):
    return Torcedor("Maria Torcedora", novo_cpf(), "maria@teste.com", date(2000, 5, 20))
