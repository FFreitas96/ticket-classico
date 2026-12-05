"""Interface web (Flask) do TicketClássico."""
from __future__ import annotations

from datetime import date, datetime

from flask import Flask, abort, render_template, request

from ticketclassico.carrinho import LIMITE_POR_CPF, Carrinho
from ticketclassico.checkout_service import CheckoutService
from ticketclassico.excecoes import GatewayIndisponivelError, RegraDeVendaError
from ticketclassico.formatacao import formatar_brl
from ticketclassico.gateway_simulado import GatewaySimulado, gerar_token_simulado
from ticketclassico.modelos import TipoIngresso, Torcedor
from ticketclassico.precificacao import CalculadoraPreco
from ticketclassico.repositorio import criar_repositorio_demo
from ticketclassico.validadores import mascarar_cpf


def criar_app(repositorio=None, gateway=None, relogio=datetime.now) -> Flask:
    app = Flask(__name__)
    app.jinja_env.filters["brl"] = formatar_brl
    repo = repositorio or criar_repositorio_demo(relogio())
    checkout = CheckoutService(gateway or GatewaySimulado(), repo)
    calculadora = CalculadoraPreco()

    @app.get("/")
    def lista_jogos():
        return render_template("jogos.html", jogos=repo.listar_jogos(), agora=relogio())

    def _pagina_jogo(jogo, erro=None, form=None, status=200):
        precos = {
            nome: {t: calculadora.preco_unitario(s.preco_inteira, t) for t in TipoIngresso}
            for nome, s in jogo.setores.items()
        }
        return render_template("jogo.html", jogo=jogo, tipos=list(TipoIngresso), precos=precos,
                               erro=erro, form=form or {}, limite=LIMITE_POR_CPF,
                               aberto=jogo.vendas_abertas(relogio())), status

    @app.get("/jogo/<jogo_id>")
    def pagina_jogo(jogo_id):
        jogo = repo.obter_jogo(jogo_id) or abort(404)
        return _pagina_jogo(jogo)

    @app.post("/jogo/<jogo_id>/comprar")
    def comprar(jogo_id):
        jogo = repo.obter_jogo(jogo_id) or abort(404)
        f = request.form
        try:
            nascimento = date.fromisoformat(f["nascimento"]) if f.get("nascimento") else None
            quantidade = int(f.get("quantidade") or 0)
            torcedor = Torcedor(f.get("nome", ""), f.get("cpf", ""), f.get("email", ""),
                                nascimento, socio=bool(f.get("socio")))
            carrinho = Carrinho(jogo, torcedor, repo, calculadora, relogio)
            carrinho.adicionar(f.get("setor", ""), TipoIngresso(f.get("tipo", "INTEIRA")), quantidade)
            pedido = checkout.finalizar_compra(carrinho, gerar_token_simulado(f.get("titular", "")))
        except (RegraDeVendaError, ValueError) as exc:
            return _pagina_jogo(jogo, erro=str(exc), form=f, status=422)
        except GatewayIndisponivelError:
            return _pagina_jogo(jogo, erro="Pagamento indisponível no momento. Nenhum valor foi cobrado; "
                                           "tente novamente em instantes.", form=f, status=503)
        return render_template("resultado.html", pedido=pedido, jogo=jogo,
                               cpf_mascarado=mascarar_cpf(pedido.cpf_comprador))

    return app


if __name__ == "__main__":
    criar_app().run(debug=True, port=5000)
