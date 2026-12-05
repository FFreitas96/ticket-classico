"""Interface web (Flask) do TicketClássico."""
from __future__ import annotations

from datetime import date, datetime

from flask import Flask, abort, jsonify, render_template, request

from ticketclassico.carrinho import LIMITE_POR_CPF, Carrinho
from ticketclassico.checkout_service import CheckoutService
from ticketclassico.excecoes import GatewayIndisponivelError, RegraDeVendaError
from ticketclassico.formatacao import formatar_brl
from ticketclassico.gateway_simulado import GatewaySimulado, gerar_token_simulado
from ticketclassico.modelos import StatusPedido, TipoIngresso, Torcedor
from ticketclassico.precificacao import CalculadoraPreco
from ticketclassico.repositorio import criar_repositorio_demo
from ticketclassico.validadores import mascarar_cpf
from ticketclassico.web import apresentacao

DIAS_SEMANA = ["seg", "ter", "qua", "qui", "sex", "sáb", "dom"]
MESES = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]


def _data_curta(d: datetime) -> str:
    return f"{DIAS_SEMANA[d.weekday()]}, {d.day} {MESES[d.month - 1]}"


def criar_app(repositorio=None, gateway=None, relogio=datetime.now) -> Flask:
    app = Flask(__name__)
    app.jinja_env.filters["brl"] = formatar_brl
    app.jinja_env.filters["data_curta"] = _data_curta
    app.jinja_env.globals["escudo"] = apresentacao.escudo  # usado dentro das macros importadas
    repo = repositorio or criar_repositorio_demo(relogio())
    checkout = CheckoutService(gateway or GatewaySimulado(), repo)
    calculadora = CalculadoraPreco()

    @app.context_processor
    def utilitarios():
        return {"agora": relogio()}

    @app.get("/")
    def lista_jogos():
        agora = relogio()
        jogos = repo.listar_jogos()
        cards = [{
            "jogo": j,
            "situacao": apresentacao.situacao(j, agora),
            "a_partir_de": apresentacao.preco_a_partir_de(j, calculadora),
            "dias": (j.inicio.date() - agora.date()).days,
        } for j in jogos]
        destaque = next((c for c in cards if c["jogo"].vendas_abertas(agora)), cards[0] if cards else None)
        campeonatos = sorted({j.campeonato for j in jogos if j.campeonato})
        return render_template("jogos.html", cards=cards, destaque=destaque, campeonatos=campeonatos)

    def _pagina_jogo(jogo, erro=None, form=None, status=200):
        precos = {
            nome: {t.value: calculadora.preco_unitario(s.preco_inteira, t) for t in TipoIngresso}
            for nome, s in jogo.setores.items()
        }
        faixas = {nome: apresentacao.disponibilidade_setor(s) for nome, s in jogo.setores.items()}
        return render_template("jogo.html", jogo=jogo, tipos=list(TipoIngresso), precos=precos, faixas=faixas,
                               erro=erro, form=form or {}, limite=LIMITE_POR_CPF,
                               situacao=apresentacao.situacao(jogo, relogio()),
                               aberto=jogo.vendas_abertas(relogio())), status

    @app.get("/jogo/<jogo_id>")
    def pagina_jogo(jogo_id):
        jogo = repo.obter_jogo(jogo_id) or abort(404)
        return _pagina_jogo(jogo)

    @app.get("/jogo/<jogo_id>/cotacao")
    def cotacao(jogo_id):
        """Preço do pedido para o resumo do checkout. Usa a mesma CalculadoraPreco do domínio,
        para a tela nunca mostrar um valor diferente do que será cobrado."""
        jogo = repo.obter_jogo(jogo_id) or abort(404)
        setor = jogo.setores.get(request.args.get("setor", ""))
        try:
            tipo = TipoIngresso(request.args.get("tipo", "INTEIRA"))
            quantidade = int(request.args.get("quantidade", "1"))
        except ValueError:
            return jsonify({"erro": "Tipo de ingresso ou quantidade inválidos."}), 422
        if setor is None or quantidade < 1:
            return jsonify({"erro": "Escolha um setor e pelo menos 1 ingresso."}), 422
        unitario = calculadora.preco_unitario(setor.preco_inteira, tipo, request.args.get("socio") == "1")
        total = round(unitario * quantidade, 2)
        return jsonify({"setor": setor.nome, "tipo": tipo.rotulo, "quantidade": quantidade,
                        "preco_unitario": unitario, "total": total,
                        "preco_unitario_brl": formatar_brl(unitario), "total_brl": formatar_brl(total)})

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
        qrs = {i.codigo: apresentacao.qr_svg(i) for i in pedido.ingressos} if pedido.status is StatusPedido.PAGO else {}
        return render_template("resultado.html", pedido=pedido, jogo=jogo, qrs=qrs,
                               cpf_mascarado=mascarar_cpf(pedido.cpf_comprador))

    return app


if __name__ == "__main__":
    import os

    # O depurador do Werkzeug executa código pelo navegador: só liga quando pedido (FLASK_DEBUG=1).
    criar_app().run(debug=os.getenv("FLASK_DEBUG") == "1", port=5000)
