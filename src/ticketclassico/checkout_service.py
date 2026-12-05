"""Finalização da compra: reserva assentos, cobra no gateway e emite os ingressos."""
from __future__ import annotations

import uuid

from ticketclassico.carrinho import LIMITE_POR_CPF, Carrinho
from ticketclassico.excecoes import (
    CarrinhoVazioError,
    CotaMeiaEsgotadaError,
    GatewayIndisponivelError,
    LimitePorCpfExcedidoError,
)
from ticketclassico.formatacao import formatar_brl
from ticketclassico.modelos import Ingresso, Pedido, StatusPedido
from ticketclassico.validadores import mascarar_cpf, somente_digitos

MAPA_STATUS = {
    "approved": StatusPedido.PAGO,
    "pending": StatusPedido.AGUARDANDO_PAGAMENTO,
    "in_process": StatusPedido.AGUARDANDO_PAGAMENTO,
}


class CheckoutService:
    def __init__(self, gateway, repositorio):
        self.gateway = gateway
        self.repositorio = repositorio

    def finalizar_compra(
        self, carrinho: Carrinho, token_cartao: str, metodo_pagamento: str = "visa", parcelas: int = 1
    ) -> Pedido:
        if carrinho.vazio:
            raise CarrinhoVazioError("O carrinho está vazio.")

        self._revalidar(carrinho)
        jogo = carrinho.jogo
        pedido_id = f"PED-{uuid.uuid4().hex[:8].upper()}"
        cpf = somente_digitos(carrinho.comprador.cpf)

        # 1) Reserva os assentos ANTES de cobrar, para não vender o mesmo lugar duas vezes.
        reservas = []
        for item in carrinho.itens:
            setor = jogo.setores[item.setor]
            reservas.append((item, setor.reservar_assentos(item.quantidade)))

        payload = {
            "transaction_amount": carrinho.valor_total,
            "token": token_cartao,
            "description": f"Ingressos {jogo.descricao}",
            "installments": parcelas,
            "payment_method_id": metodo_pagamento,
            "external_reference": pedido_id,
            "payer": {
                "email": carrinho.comprador.email,
                "identification": {"type": "CPF", "number": cpf},
            },
        }

        # 2) Cobra. Se o gateway falhar, devolve os assentos e propaga o erro.
        try:
            resposta = self.gateway.criar_pagamento(payload)
        except GatewayIndisponivelError:
            self._liberar(jogo, reservas)
            raise

        status = MAPA_STATUS.get(resposta.get("status"), StatusPedido.PAGAMENTO_RECUSADO)
        pedido = Pedido(pedido_id, jogo.id, cpf, carrinho.valor_total, status, str(resposta.get("id")))

        # 3) Recusado libera os lugares; aprovado/pendente emite os ingressos numerados.
        if status is StatusPedido.PAGAMENTO_RECUSADO:
            self._liberar(jogo, reservas)
        else:
            for item, assentos in reservas:
                for assento in assentos:
                    pedido.ingressos.append(
                        Ingresso(f"{pedido_id}-{len(pedido.ingressos) + 1}", jogo.id, item.setor,
                                 assento, item.tipo, item.preco_unitario)
                    )
                if item.tipo.conta_na_cota_lei_12933:
                    jogo.meias_lei_vendidas += item.quantidade

        self.repositorio.salvar_pedido(pedido)
        return pedido

    def _revalidar(self, carrinho: Carrinho) -> None:
        """As regras foram conferidas ao montar o carrinho, mas outra compra pode ter sido paga
        nesse meio-tempo. Por isso o limite por CPF e a cota de meia são conferidos de novo aqui."""
        jogo = carrinho.jogo
        ja_comprados = self.repositorio.ingressos_comprados(jogo.id, carrinho.comprador.cpf)
        if ja_comprados + carrinho.quantidade_total > LIMITE_POR_CPF:
            raise LimitePorCpfExcedidoError(
                f"Limite de {LIMITE_POR_CPF} ingressos por CPF atingido por outra compra deste CPF."
            )
        meias = sum(i.quantidade for i in carrinho.itens if i.tipo.conta_na_cota_lei_12933)
        if meias and jogo.meias_lei_vendidas + meias > jogo.limite_meias_lei:
            raise CotaMeiaEsgotadaError("A cota de meia-entrada esgotou enquanto a compra era finalizada.")

    @staticmethod
    def _liberar(jogo, reservas) -> None:
        for item, assentos in reservas:
            jogo.setores[item.setor].liberar_assentos(assentos)

    @staticmethod
    def comprovante(pedido: Pedido, descricao_jogo: str) -> str:
        """LGPD: o comprovante mostra o CPF mascarado."""
        linhas = [
            f"Pedido {pedido.id} - {descricao_jogo}",
            f"CPF: {mascarar_cpf(pedido.cpf_comprador)}",
            f"Status: {pedido.status.value}",
            f"Total: {formatar_brl(pedido.valor_total)}",
        ]
        linhas += [
            f"  {i.setor} - assento {i.assento} - {i.tipo.rotulo} - {formatar_brl(i.valor)}"
            for i in pedido.ingressos
        ]
        return "\n".join(linhas)
