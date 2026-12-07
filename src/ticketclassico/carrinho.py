"""Carrinho de compra: aplica todas as regras de venda antes do pagamento."""
from __future__ import annotations

from datetime import datetime
from typing import Callable

from ticketclassico.excecoes import (
    CapacidadeEsgotadaError,
    CotaMeiaEsgotadaError,
    CpfInvalidoError,
    LimitePorCpfExcedidoError,
    QuantidadeInvalidaError,
    SetorInexistenteError,
    VendasFechadasError,
)
from ticketclassico.modelos import ItemCarrinho, Jogo, TipoIngresso, Torcedor
from ticketclassico.precificacao import CalculadoraPreco, verificar_elegibilidade
from ticketclassico.validadores import validar_cpf

LIMITE_POR_CPF = 4  # máximo de ingressos por CPF em um mesmo jogo (combate ao cambismo)


class Carrinho:
    def __init__(
        self,
        jogo: Jogo,
        comprador: Torcedor,
        repositorio,
        calculadora: CalculadoraPreco | None = None,
        relogio: Callable[[], datetime] = datetime.now,
    ):
        if not validar_cpf(comprador.cpf):
            raise CpfInvalidoError("CPF inválido.")
        self.jogo = jogo
        self.comprador = comprador
        self.repositorio = repositorio
        self.calculadora = calculadora or CalculadoraPreco()
        self.relogio = relogio
        self.itens: list[ItemCarrinho] = []

    @property
    def quantidade_total(self) -> int:
        return sum(i.quantidade for i in self.itens)

    @property
    def valor_total(self) -> float:
        return round(sum(i.subtotal for i in self.itens), 2)

    @property
    def vazio(self) -> bool:
        return not self.itens

    def _quantidade_no_carrinho(self, setor: str | None = None, so_cota: bool = False) -> int:
        return sum(
            i.quantidade
            for i in self.itens
            if (setor is None or i.setor == setor) and (not so_cota or i.tipo.conta_na_cota_lei_12933)
        )

    def adicionar(self, nome_setor: str, tipo: TipoIngresso, quantidade: int) -> ItemCarrinho:
        if not self.jogo.vendas_abertas(self.relogio()):
            raise VendasFechadasError("As vendas para este jogo não estão abertas.")
        if quantidade < 1:
            raise QuantidadeInvalidaError("A quantidade deve ser de pelo menos 1 ingresso.")
        setor = self.jogo.setores.get(nome_setor)
        if setor is None:
            raise SetorInexistenteError(f"Setor '{nome_setor}' não existe neste jogo.")

        ja_comprados = self.repositorio.ingressos_comprados(self.jogo.id, self.comprador.cpf)
        if ja_comprados + self.quantidade_total + quantidade > LIMITE_POR_CPF:
            raise LimitePorCpfExcedidoError(
                f"Limite de {LIMITE_POR_CPF} ingressos por CPF neste jogo "
                f"(já comprados: {ja_comprados}, no carrinho: {self.quantidade_total})."
            )

        verificar_elegibilidade(tipo, self.comprador.data_nascimento, self.jogo.inicio.date())

        if tipo.conta_na_cota_lei_12933:
            meias = self.jogo.meias_lei_vendidas + self._quantidade_no_carrinho(so_cota=True) + quantidade
            if meias > self.jogo.limite_meias_lei:
                raise CotaMeiaEsgotadaError(
                    f"Cota de meia-entrada esgotada ({self.jogo.meias_lei_disponiveis} disponível(is))."
                )

        if self._quantidade_no_carrinho(nome_setor) + quantidade > setor.assentos_livres():
            raise CapacidadeEsgotadaError(f"Setor {nome_setor} sem lugares suficientes.")

        preco = self.calculadora.preco_unitario(setor.preco_inteira, tipo, self.comprador.socio)
        for item in self.itens:
            if item.setor == nome_setor and item.tipo is tipo:
                item.quantidade += quantidade
                return item
        item = ItemCarrinho(nome_setor, tipo, quantidade, preco)
        self.itens.append(item)
        return item

    def remover(self, nome_setor: str, tipo: TipoIngresso) -> None:
        self.itens = [i for i in self.itens if not (i.setor == nome_setor and i.tipo is tipo)]
