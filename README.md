# TicketClássico — venda de ingressos de futebol

Projeto final da disciplina de **Testes de Software** (IFPB — Campus Campina Grande, Prof. Breno Romero).

Sistema web simples de venda de ingressos (Flask) com regras de meia-entrada, limite por CPF,
assentos numerados e pagamento pelo Mercado Pago, acompanhado de uma suíte de testes
**unitários**, **de integração** e **de interface (Playwright)**.

## Tecnologias

- **Python 3.10+** e **Flask** (aplicação web, templates Jinja)
- **pytest**, **pytest-cov** e **pytest-playwright** (testes e cobertura)
- **responses** e **unittest.mock** (simulação da API HTTP e mocks)
- **Playwright** (testes de interface no navegador)
- **requests** (API de pagamentos do Mercado Pago) e **segno** (QR Code dos ingressos)
- HTML, CSS e JavaScript próprios, sem frameworks; fontes Chakra Petch e Inter (licença OFL) embutidas

## Como rodar

```bash
python -m venv .venv
source .venv/bin/activate          # Windows (PowerShell): .venv\Scripts\Activate.ps1
pip install -r requirements.txt     # versões fixas (as mesmas validadas no Windows da equipe)
playwright install chromium        # só na primeira vez (navegador dos testes de interface)

# aplicação (http://127.0.0.1:5000)
PYTHONPATH=src python -m ticketclassico.web.app        # Windows (PowerShell): $env:PYTHONPATH="src"; python -m ticketclassico.web.app
# modo de depuração (só no seu computador): FLASK_DEBUG=1 antes do comando acima
```

A interface tem tema escuro (padrão) e claro, busca e filtros de jogos, mapa de setores clicável,
checkout com resumo e cronômetro e ingresso digital com QR Code. Fontes e QR Code são gerados
localmente, sem depender de internet.

No checkout, o campo **Nome no cartão** imita o sandbox do Mercado Pago:
`APRO` = aprovado, `CONT` = pendente, `OTHE` = recusado, `FUND` = recusado por saldo.

## Como testar

```bash
pytest tests/unit                  # unitários
pytest tests/integration           # integração (Mercado Pago simulado com `responses` e mocks)
pytest tests/e2e                   # interface com Playwright (abre o navegador)
pytest tests/e2e --headed          # idem, mostrando o navegador
pytest --cov=ticketclassico --cov-report=term-missing --cov-fail-under=90   # tudo + cobertura (falha abaixo de 90%)

# opcional: contrato com o SANDBOX REAL do Mercado Pago (credenciais de TESTE)
MP_ACCESS_TOKEN=APP_USR-xxxx pytest -m sandbox         # Windows: $env:MP_ACCESS_TOKEN="APP_USR-xxxx"; pytest -m sandbox
```

## Estrutura

```
src/ticketclassico/
  modelos.py            Jogo, Setor, Torcedor, Ingresso, Pedido, TipoIngresso
  validadores.py        validação e máscara de CPF (LGPD)
  precificacao.py       preço (meia, sócio) e elegibilidade por idade
  carrinho.py           regras de venda (limite por CPF, cota de meia, capacidade, janela de vendas)
  checkout_service.py   reserva de assentos + pagamento + emissão de ingressos
  mercadopago_client.py cliente HTTP da API do Mercado Pago
  gateway_simulado.py   gateway local que imita o sandbox (APRO/CONT/OTHE/FUND)
  repositorio.py        repositório em memória + jogos de demonstração
  web/                  aplicação Flask
    apresentacao.py     escudos, selos, faixas do mapa e QR Code (só para as telas)
    templates/          páginas Jinja (início, jogo com mapa e checkout, ingressos)
    static/             CSS, JavaScript e fontes embutidas (Chakra Petch e Inter, licença OFL)
tests/
  unit/                 6 arquivos, testes parametrizados (inclusive via CSV)
  integration/          checkout x Mercado Pago, fluxo bottom-up, web x backend, sandbox opcional
  e2e/                  Playwright
evidencias/             prints gerados pelos testes
```

## Regras de negócio e base legal

| Regra | Base |
|---|---|
| Meia-entrada = 50% para estudante, PcD e jovem de baixa renda (15–29) | Lei 12.933/2013 |
| Meia assegurada em 40% dos ingressos do evento (arredondado para cima) | Lei 12.933/2013, art. 1º, §10 |
| Pessoa idosa (60+) tem 50% e não entra na cota de 40% | Lei 10.741/2003, art. 23 |
| Vendas abertas com pelo menos 48 h de antecedência; ingresso numerado; comprovante após a compra | Lei 14.597/2023, art. 143 |
| CPF mascarado no comprovante | LGPD (Lei 13.709/2018) |
| Preço e cota de meia exibidos de forma clara | CDC (Lei 8.078/1990), art. 6º, III |
| Máximo de 4 ingressos por CPF por jogo; sócio-torcedor 20% na inteira, não cumulativo com meia | regra do clube |
