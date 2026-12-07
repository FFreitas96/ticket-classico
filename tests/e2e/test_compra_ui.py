"""TESTES DE INTERFACE (E2E) com Playwright: o navegador real percorre a loja como um torcedor.
Rodar: pytest tests/e2e   (na primeira vez: playwright install chromium)"""
import re

import pytest
from playwright.sync_api import Page, expect

from tests.conftest import gerar_cpf

pytestmark = [pytest.mark.e2e, pytest.mark.usefixtures("evidencia")]


def preencher_formulario(page: Page, base, cpf, setor="Arquibancada Sol", tipo="INTEIRA", qtd="1",
                         nascimento=None, socio=False):
    page.goto(f"{base}/jogo/CAM-TRE")
    page.get_by_label("Nome completo").fill("Maria Torcedora")
    page.get_by_label("CPF").fill(cpf)
    page.get_by_label("E-mail").fill("maria@teste.com")
    if nascimento:
        page.get_by_label("Data de nascimento").fill(nascimento)
    page.get_by_label("Setor").select_option(setor)
    page.get_by_label("Tipo de ingresso").select_option(tipo)
    page.get_by_label("Quantidade").fill(qtd)
    if socio:
        page.get_by_label("Sou sócio-torcedor").check()


def preencher_compra(page: Page, base, cpf, titular="APRO", **dados):
    """Fluxo completo: formulário -> "Revisar pedido" -> janela de checkout -> "Pagar"."""
    preencher_formulario(page, base, cpf, **dados)
    page.get_by_role("button", name="Revisar pedido").click()
    page.get_by_label("Nome no cartão").fill(titular)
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


# ---------- interface nova: busca, filtros, mapa, checkout e ingresso digital ----------
def test_busca_filtra_os_jogos_e_mostra_aviso_quando_nada_combina(page: Page, servidor):
    page.goto(servidor)
    busca = page.get_by_label("Buscar jogo, time ou estádio")

    busca.fill("sousa")
    expect(page.get_by_test_id("jogo-SOU-CAM")).to_be_visible()
    expect(page.get_by_test_id("jogo-CAM-TRE")).to_be_hidden()

    busca.fill("flamengo")
    expect(page.get_by_text("Nenhum jogo combina com essa busca.")).to_be_visible()


def test_filtro_por_campeonato(page: Page, servidor):
    page.goto(servidor)

    page.get_by_role("button", name="Copa do Nordeste").click()

    expect(page.get_by_test_id("jogo-SOU-CAM")).to_be_visible()
    expect(page.get_by_test_id("jogo-TRE-BOT")).to_be_hidden()


def test_clicar_no_mapa_escolhe_o_setor(page: Page, servidor):
    page.goto(f"{servidor}/jogo/CAM-TRE")

    page.get_by_test_id("mapa-3").locator("path").first.click()  # Cadeira Coberta (lado esquerdo do campo)

    expect(page.get_by_label("Setor")).to_have_value("Cadeira Coberta")
    expect(page.get_by_test_id("mapa-3")).to_have_attribute("aria-pressed", "true")
    expect(page.get_by_test_id("mapa-1")).to_have_attribute("aria-pressed", "false")


def test_checkout_mostra_resumo_com_total_e_cronometro(page: Page, servidor):
    preencher_formulario(page, servidor, gerar_cpf("100200304"), setor="Arquibancada Sombra")
    page.get_by_role("button", name="Um ingresso a mais").click()  # 2 ingressos

    page.get_by_role("button", name="Revisar pedido").click()

    expect(page.get_by_test_id("resumo-total")).to_have_text("R$ 120,00")
    expect(page.get_by_test_id("cronometro")).to_contain_text(re.compile(r"\d{2}:\d{2}"))
    page.get_by_label("PIX").check()
    expect(page.get_by_text("O PIX ainda não está disponível")).to_be_visible()
    expect(page.get_by_role("button", name="Pagar")).to_be_disabled()


def test_ingresso_pago_tem_qr_code_e_abre_ampliado(page: Page, servidor):
    preencher_compra(page, servidor, gerar_cpf("100200305"), qtd="2")
    expect(page.get_by_test_id("qr")).to_have_count(2)

    page.get_by_test_id("ingresso").first.click()

    ampliado = page.get_by_role("dialog", name="Ingresso ampliado")
    expect(ampliado).to_be_visible()
    expect(ampliado.locator("svg.segno")).to_be_visible()


def test_destaque_aparece_na_hora_com_movimento_reduzido(page: Page, servidor):
    """O navegador dos testes pede movimento reduzido: o placar não pode ficar invisível esperando animação."""
    page.goto(servidor)

    opacidades = page.locator(".placar-mandante, .placar-x, .placar-visitante").evaluate_all(
        "els => els.map(e => getComputedStyle(e).opacity)")

    assert opacidades == ["1", "1", "1"]
