"""Funções de apresentação usadas só pelas telas (escudos, situação do jogo, mapa, QR Code).
Ficam fora do domínio porque não são regra de negócio."""
from __future__ import annotations

import hashlib
from datetime import datetime

import segno

from ticketclassico.modelos import Ingresso, Jogo, Setor, TipoIngresso
from ticketclassico.precificacao import CalculadoraPreco

# Cores tradicionais dos clubes usados na demonstração. Os escudos são desenhados pelo sistema
# (escudo genérico + sigla); não reproduzem os escudos oficiais.
CORES_CLUBES = {
    "Campinense": ("#C8102E", "#111827"),
    "Treze": ("#111827", "#F8FAFC"),
    "Botafogo-PB": ("#111827", "#F8FAFC"),
}
PALETA_NEUTRA = [("#2563EB", "#E2E8F0"), ("#0F766E", "#E2E8F0"), ("#7C3AED", "#E2E8F0"), ("#B45309", "#F8FAFC")]


def escudo(time: str) -> dict:
    letras = "".join(c for c in time.upper() if c.isalpha())
    if time in CORES_CLUBES:
        cor1, cor2 = CORES_CLUBES[time]
    else:
        indice = int(hashlib.md5(time.encode()).hexdigest(), 16) % len(PALETA_NEUTRA)
        cor1, cor2 = PALETA_NEUTRA[indice]
    return {"sigla": letras[:3], "cor1": cor1, "cor2": cor2}


def situacao(jogo: Jogo, agora: datetime) -> dict:
    """Selo mostrado no card e no destaque."""
    if agora < jogo.abertura_vendas:
        return {"texto": "Em breve", "tom": "info"}
    if agora >= jogo.inicio:
        return {"texto": "Encerrado", "tom": "neutro"}
    if jogo.lugares_livres == 0:
        return {"texto": "Esgotado", "tom": "neutro"}
    if jogo.lugares_livres <= jogo.capacidade_total * 0.15:
        return {"texto": "Últimos ingressos", "tom": "alerta"}
    if jogo.inicio.date() == agora.date():
        return {"texto": "Hoje", "tom": "acao"}
    return {"texto": "Vendas abertas", "tom": "acao"}


def preco_a_partir_de(jogo: Jogo, calculadora: CalculadoraPreco) -> float:
    """Menor preço entre os setores com lugar livre (meia-entrada)."""
    setores = [s for s in jogo.setores.values() if s.assentos_livres() > 0] or list(jogo.setores.values())
    return min(calculadora.preco_unitario(s.preco_inteira, TipoIngresso.MEIA_ESTUDANTE) for s in setores)


def disponibilidade_setor(setor: Setor) -> str:
    """Faixa de cor do setor no mapa: livre, poucos ou esgotado."""
    if setor.assentos_livres() == 0:
        return "esgotado"
    if setor.assentos_livres() <= setor.capacidade * 0.3:
        return "poucos"
    return "livre"


def qr_svg(ingresso: Ingresso) -> str:
    """QR Code do ingresso. Não leva dados pessoais (LGPD): só código, jogo, setor e assento."""
    conteudo = f"TICKETCLASSICO|{ingresso.codigo}|{ingresso.jogo_id}|{ingresso.setor}|{ingresso.assento}"
    return segno.make(conteudo, error="m").svg_inline(scale=4, dark="#0F172A", light="#FFFFFF", border=2, omitsize=True)
