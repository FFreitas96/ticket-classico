/* TicketClássico — interações da interface. Sem dependências externas. */
(function () {
  "use strict";
  var $ = function (sel, raiz) { return (raiz || document).querySelector(sel); };
  var $$ = function (sel, raiz) { return Array.prototype.slice.call((raiz || document).querySelectorAll(sel)); };

  /* ---------- tema claro/escuro ---------- */
  var botaoTema = $("[data-alternar-tema]");
  if (botaoTema) {
    botaoTema.addEventListener("click", function () {
      var raiz = document.documentElement;
      raiz.dataset.tema = raiz.dataset.tema === "claro" ? "escuro" : "claro";
      try { localStorage.setItem("tema", raiz.dataset.tema); } catch (e) { /* armazenamento indisponível */ }
    });
  }

  /* ---------- busca e filtros da lista de jogos ---------- */
  var cards = $$(".card-jogo");
  var busca = $("#busca");
  var vazio = $("[data-vazio]");
  var filtros = { campeonato: "", periodo: "" };

  function normalizar(texto) {
    return (texto || "").toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "");
  }

  function aplicarFiltros() {
    if (!cards.length) return;
    var termo = normalizar(busca ? busca.value.trim() : "");
    var visiveis = 0;
    cards.forEach(function (card) {
      var ok = (!termo || normalizar(card.dataset.busca).indexOf(termo) !== -1) &&
               (!filtros.campeonato || card.dataset.campeonato === filtros.campeonato) &&
               (!filtros.periodo || Number(card.dataset.dias) <= Number(filtros.periodo));
      card.hidden = !ok;
      if (ok) visiveis++;
    });
    if (vazio) vazio.hidden = visiveis > 0;
  }

  if (cards.length) {
    if (busca) {
      busca.addEventListener("input", aplicarFiltros);
      busca.form.addEventListener("submit", function (e) { e.preventDefault(); aplicarFiltros(); });
    }
    $$("[data-filtro]").forEach(function (grupo) {
      grupo.addEventListener("click", function (e) {
        var chip = e.target.closest(".chip");
        if (!chip) return;
        $$(".chip", grupo).forEach(function (c) { c.setAttribute("aria-pressed", String(c === chip)); });
        filtros[grupo.dataset.filtro] = chip.dataset.valor;
        aplicarFiltros();
      });
    });
    var limpar = $("[data-limpar-filtros]");
    if (limpar) {
      limpar.addEventListener("click", function () {
        if (busca) busca.value = "";
        filtros = { campeonato: "", periodo: "" };
        $$("[data-filtro]").forEach(function (grupo) {
          $$(".chip", grupo).forEach(function (c, i) { c.setAttribute("aria-pressed", String(i === 0)); });
        });
        aplicarFiltros();
      });
    }
    aplicarFiltros();
  }

  /* ---------- mapa de setores (página do jogo) ---------- */
  var seletorSetor = $("#setor");
  function marcarSetor(nome, animar) {
    $$("[data-setor]").forEach(function (el) {
      var ativo = el.dataset.setor === nome;
      el.setAttribute("aria-pressed", String(ativo));
      if (ativo && animar && el.classList.contains("setor")) {
        el.classList.remove("selecionado-agora");
        void el.getBBox();
        el.classList.add("selecionado-agora");
      }
    });
  }
  function escolherSetor(el) {
    if (!el || el.getAttribute("aria-disabled") === "true" || el.disabled) return;
    if (seletorSetor) seletorSetor.value = el.dataset.setor;
    marcarSetor(el.dataset.setor, true);
  }
  $$(".setor, .legenda-item").forEach(function (el) {
    el.addEventListener("click", function () { escolherSetor(el); });
    if (el.classList.contains("setor")) {
      el.addEventListener("keydown", function (e) {
        if (e.key === "Enter" || e.key === " ") { e.preventDefault(); escolherSetor(el); }
      });
    }
  });
  if (seletorSetor) seletorSetor.addEventListener("change", function () { marcarSetor(seletorSetor.value, true); });

  /* ---------- contador de quantidade ---------- */
  var quantidade = $("#quantidade");
  $$("[data-passo]").forEach(function (botao) {
    botao.addEventListener("click", function () {
      var min = Number(quantidade.min) || 1, max = Number(quantidade.max) || 99;
      var valor = (Number(quantidade.value) || 0) + Number(botao.dataset.passo);
      quantidade.value = Math.min(max, Math.max(min, valor));
    });
  });

  /* ---------- checkout com resumo e cronômetro ---------- */
  var formulario = $("[data-compra]");
  var checkout = $("[data-checkout]");
  var cronometro = null;
  var DURACAO = 10 * 60; // segundos para concluir o pagamento

  function pararCronometro() { if (cronometro) { clearInterval(cronometro); cronometro = null; } }

  function iniciarCronometro() {
    var restante = DURACAO;
    var visor = $("[data-tempo]", checkout);
    var caixa = $(".cronometro", checkout);
    var pagar = $("[data-pagar]", checkout);
    var aviso = $("[data-tempo-esgotado]", checkout);
    aviso.hidden = true;
    caixa.classList.remove("critico");
    function mostrar() {
      var m = Math.floor(restante / 60), s = restante % 60;
      visor.textContent = (m < 10 ? "0" : "") + m + ":" + (s < 10 ? "0" : "") + s;
    }
    mostrar();
    pararCronometro();
    cronometro = setInterval(function () {
      restante--;
      mostrar();
      if (restante <= 60) caixa.classList.add("critico");
      if (restante <= 0) {
        pararCronometro();
        pagar.disabled = true;
        aviso.hidden = false;
      }
    }, 1000);
  }

  function atualizarFormaPagamento() {
    var forma = ($("input[name=forma]:checked", checkout) || {}).value;
    var titular = $("#titular");
    $$("[data-pagamento]", checkout).forEach(function (el) { el.hidden = el.dataset.pagamento !== forma; });
    titular.required = forma === "cartao";
    titular.disabled = forma !== "cartao";
    $("[data-pagar]", checkout).disabled = forma !== "cartao" || !$("[data-tempo-esgotado]", checkout).hidden;
  }

  function preencherResumo(dados) {
    $$("[data-resumo]", checkout).forEach(function (el) { el.textContent = dados[el.dataset.resumo]; });
  }

  if (formulario && checkout) {
    $("[data-abrir-checkout]", formulario).addEventListener("click", function () {
      // valida só os campos do formulário principal (o nome no cartão fica no checkout)
      var campos = $$("input, select", formulario).filter(function (el) { return !checkout.contains(el); });
      for (var i = 0; i < campos.length; i++) {
        if (!campos[i].checkValidity()) { campos[i].reportValidity(); return; }
      }
      var erro = $("[data-erro-cotacao]", checkout);
      var pagar = $("[data-pagar]", checkout);
      var params = new URLSearchParams({
        setor: seletorSetor.value, tipo: $("#tipo").value, quantidade: quantidade.value,
        socio: $("#socio").checked ? "1" : "0"
      });
      preencherResumo({ setor: "…", tipo: "…", quantidade: "…", preco_unitario_brl: "…", total_brl: "…" });
      erro.hidden = true;
      checkout.showModal();
      iniciarCronometro();
      atualizarFormaPagamento();
      fetch(formulario.dataset.cotacaoUrl + "?" + params.toString())
        .then(function (r) { return r.json().then(function (j) { return { ok: r.ok, dados: j }; }); })
        .then(function (res) {
          if (!res.ok) throw new Error(res.dados.erro || "Não foi possível calcular o pedido.");
          preencherResumo(res.dados);
        })
        .catch(function (e) {
          erro.textContent = e.message + " Volte e confira o pedido.";
          erro.hidden = false;
          pagar.disabled = true;
        });
    });
    $("[data-fechar-checkout]", checkout).addEventListener("click", function () { checkout.close(); });
    checkout.addEventListener("close", pararCronometro);
    $$("input[name=forma]", checkout).forEach(function (r) { r.addEventListener("change", atualizarFormaPagamento); });
    formulario.addEventListener("submit", function () {
      var pagar = $("[data-pagar]", checkout);
      pagar.textContent = "Processando pagamento…";
      setTimeout(function () { pagar.disabled = true; }, 0);
    });
  }

  /* ---------- ingresso ampliado (resultado) ---------- */
  var ampliado = $("[data-ingresso-ampliado]");
  if (ampliado) {
    $$("[data-abrir-ingresso]").forEach(function (botao) {
      botao.addEventListener("click", function () {
        var copia = botao.cloneNode(true);
        copia.removeAttribute("data-testid");
        copia.removeAttribute("data-abrir-ingresso");
        copia.setAttribute("tabindex", "-1");
        $$("[data-testid]", copia).forEach(function (el) { el.removeAttribute("data-testid"); });
        var conteudo = $("[data-ingresso-conteudo]", ampliado);
        conteudo.innerHTML = "";
        conteudo.appendChild(copia);
        ampliado.showModal();
      });
    });
    $("[data-fechar-ingresso]", ampliado).addEventListener("click", function () { ampliado.close(); });
  }
})();
