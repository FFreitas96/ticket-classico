"""Sobe a aplicação Flask real numa thread para os testes de interface (setup/teardown com yield)."""
import threading
from pathlib import Path

import pytest
from werkzeug.serving import make_server

from ticketclassico.web.app import criar_app

EVIDENCIAS = Path(__file__).resolve().parents[2] / "evidencias"


@pytest.fixture(scope="session")
def browser_context_args(browser_context_args):
    # movimento reduzido: as animações terminam na hora (prints fiéis) e a preferência de acessibilidade é exercitada
    return {**browser_context_args, "locale": "pt-BR", "viewport": {"width": 1100, "height": 800},
            "reduced_motion": "reduce"}


@pytest.fixture(scope="session")
def servidor():
    app = criar_app()  # repositório de demonstração + gateway que imita o sandbox
    srv = make_server("127.0.0.1", 0, app)  # porta 0: o sistema escolhe uma porta livre
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{srv.server_port}"
    srv.shutdown()


@pytest.fixture
def evidencia(page, request):
    """Ao fim de cada teste, salva um print da tela em evidencias/ (seção 9 do relatório)."""
    yield
    EVIDENCIAS.mkdir(exist_ok=True)
    # com uma janela aberta, o print só da parte visível fica mais fiel
    janela_aberta = page.locator("dialog[open]").count() > 0
    if janela_aberta:
        page.wait_for_timeout(400)  # espera a animação de abertura terminar
    page.screenshot(path=EVIDENCIAS / f"e2e_{request.node.originalname}.png", full_page=not janela_aberta)
