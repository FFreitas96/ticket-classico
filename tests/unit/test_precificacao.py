"""UNITÁRIO 2 — Cálculo do preço unitário.
Técnica: teste parametrizado lendo um arquivo CSV (equivalente ao @CsvFileSource do JUnit)."""
import csv
from pathlib import Path

import pytest

from ticketclassico.modelos import TipoIngresso
from ticketclassico.precificacao import CalculadoraPreco

ARQUIVO = Path(__file__).parent.parent / "dados" / "precos.csv"


def carregar_casos():
    with ARQUIVO.open(encoding="utf-8") as f:
        for linha in csv.DictReader(f):
            yield pytest.param(
                float(linha["preco_inteira"]),
                TipoIngresso(linha["tipo"]),
                linha["socio"] == "True",
                float(linha["esperado"]),
                id=linha["descricao"],
            )


@pytest.fixture
def calculadora():
    return CalculadoraPreco()


@pytest.mark.parametrize("preco_inteira, tipo, socio, esperado", list(carregar_casos()))
def test_preco_unitario(calculadora, preco_inteira, tipo, socio, esperado):
    assert calculadora.preco_unitario(preco_inteira, tipo, socio) == esperado


@pytest.mark.parametrize("preco_invalido", [0, -10.0], ids=["zero", "negativo"])
def test_preco_inteira_invalido_lanca_erro(calculadora, preco_invalido):
    with pytest.raises(ValueError):
        calculadora.preco_unitario(preco_invalido, TipoIngresso.INTEIRA)
