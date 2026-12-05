"""TESTES DE INTERFACE (E2E) com Playwright: o navegador real percorre a loja como um torcedor.
Rodar: pytest tests/e2e   (na primeira vez: playwright install chromium)"""
import pytest
from playwright.sync_api import Page, expect

from tests.conftest import gerar_cpf

pytestmark = [pytest.mark.e2e, pytest.mark.usefixtures("evidencia")]


def preencher_compra(page: Page, base, cpf, setor="Arquibancada Sol", tipo="INTEIRA", qtd="1",
                     titular="APRO", nascimento=None, socio=False):
    page.goto(f"{base}/jogo/CAM-TRE")
    page.get_by_label("Nome completo").fill("Maria Torcedora")
    page.get_by_label("CPF").fill(cpf)
    page.get_by_label("E-mail").fill("maria@teste.com")
    if nascimento:
        page.get_by_label("Data de nascimento").fill(nascimento)
    page.get_by_label("Setor").select_option(setor)
    page.get_by_label("Tipo de ingresso").select_option(tipo)
    page.get_by_label("Quantidade").fill(qtd)
    page.get_by_label("Nome no cartão").fill(titular)
    if socio:
        page.get_by_label("Sou sócio-torcedor").check()
    page.get_by_role("button", name="Pagar").click()


def test_lista_de_jogos_mostra_vendas_abertas_e_futuras(page: Page, servidor):
    page.goto(servidor)
    expect(page.get_by_test_id("jogo-CAM-TRE").get_by_role("link", name="Comprar ingressos")).to_be_visible()
    expect(page.get_by_test_id("jogo-SOU-CAM")).to_contain_text("Vendas abrem em")


def test_compra_aprovada_de_duas_meias(page: Page, servidor):
    preencher_compra(page, servidor, gerar_cpf("100200300"), setor="Arquibancada Sombra",
                     tipo="MEIA_ESTUDANTE", qtd="2")
    expect(page.get_by_test_id("status")).to_have_text("Pagamento aprovado! Seus ingressos foram emitidos.")
    expect(page.get_by_test_id("ingresso")).to_have_count(2)
    expect(page.get_by_test_id("total")).to_have_text("R$ 60,00")
    expect(page.get_by_test_id("comprovante")).to_contain_text("***.200.300-**")


def test_cpf_invalido_mostra_erro(page: Page, servidor):
    preencher_compra(page, servidor, "123.456.789-00")
    expect(page.get_by_test_id("erro")).to_have_text("CPF inválido.")


def test_cartao_sem_saldo_recusa_pagamento(page: Page, servidor):
    preencher_compra(page, servidor, gerar_cpf("100200301"), titular="FUND")
    expect(page.get_by_test_id("status")).to_contain_text("Pagamento recusado")
    expect(page.get_by_test_id("ingresso")).to_have_count(0)


def test_limite_de_4_ingressos_por_cpf(page: Page, servidor):
    cpf = gerar_cpf("100200302")
    preencher_compra(page, servidor, cpf, qtd="3")
    expect(page.get_by_test_id("status")).to_contain_text("aprovado")
    preencher_compra(page, servidor, cpf, qtd="2")
    expect(page.get_by_test_id("erro")).to_contain_text("Limite de 4 ingressos por CPF")


def test_meia_idoso_recusada_abaixo_de_60_anos(page: Page, servidor):
    preencher_compra(page, servidor, gerar_cpf("100200303"), tipo="MEIA_IDOSO", nascimento="1990-01-01")
    expect(page.get_by_test_id("erro")).to_contain_text("60 anos ou mais")
