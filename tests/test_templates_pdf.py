import pytest

from tests.conftest import ADMIN, AUTOR1, AUTOR2

HTML_VALIDO = "<html><body><h1>{{ avaliacao.disciplina }}</h1>{% for q in questoes %}<p>{{ q.descricao }}</p>{% endfor %}</body></html>"


def _novo(arquivo="novo_modelo.html", **extra):
    return {"nome": "Modelo novo", "nome_arquivo": arquivo, "conteudo": HTML_VALIDO, **extra}


# --------------------------------------------------------------- templates
def test_qualquer_usuario_lista_templates_paginado(client, cabecalhos):
    corpo = client.get("/templates?per_page=1", headers=cabecalhos(AUTOR1)).get_json()
    assert (corpo["total"], corpo["pages"], len(corpo["items"])) == (2, 2, 1)
    assert set(corpo["items"][0]) == {"id", "nome", "nome_arquivo"}


def test_admin_inclui_template_com_conteudo(client, cabecalhos, pasta_templates):
    resposta = client.post("/templates", json=_novo(), headers=cabecalhos(ADMIN))
    assert resposta.status_code == 201
    assert resposta.get_json()["nome_arquivo"] == "novo_modelo.html"
    assert (pasta_templates / "novo_modelo.html").read_text(encoding="utf-8") == HTML_VALIDO


def test_admin_inclui_template_de_arquivo_ja_existente(client, cabecalhos, pasta_templates):
    dados = {"nome": "Reuso", "nome_arquivo": "modelo_avaliacao.html"}
    assert client.post("/templates", json=dados, headers=cabecalhos(ADMIN)).status_code == 201


def test_template_com_arquivo_inexistente_retorna_422(client, cabecalhos, pasta_templates):
    dados = {"nome": "X", "nome_arquivo": "nao_existe.html"}
    assert client.post("/templates", json=dados, headers=cabecalhos(ADMIN)).status_code == 422


@pytest.mark.parametrize("arquivo", ["../fora.html", "sub/dir.html", "..\\fora.html", "modelo.docx", "/etc/passwd", "a.html/../b.html"])
def test_nome_de_arquivo_perigoso_ou_invalido_retorna_400(client, cabecalhos, pasta_templates, arquivo):
    resposta = client.post("/templates", json=_novo(arquivo), headers=cabecalhos(ADMIN))
    assert resposta.status_code == 400
    assert not list(pasta_templates.parent.glob("fora.html"))


def test_conteudo_com_sintaxe_invalida_retorna_400(client, cabecalhos, pasta_templates):
    dados = _novo(conteudo="{% for x in %}")
    assert client.post("/templates", json=dados, headers=cabecalhos(ADMIN)).status_code == 400
    assert not (pasta_templates / "novo_modelo.html").exists()


def test_somente_admin_inclui_altera_e_remove_template(client, cabecalhos, pasta_templates):
    h = cabecalhos(AUTOR1)
    assert client.post("/templates", json=_novo(), headers=h).status_code == 403
    assert client.put("/templates/1", json=_novo(), headers=h).status_code == 403
    assert client.delete("/templates/1", headers=h).status_code == 403


def test_admin_altera_e_remove_template(client, cabecalhos, pasta_templates):
    h = cabecalhos(ADMIN)
    alterado = client.put("/templates/1", json={"nome": "Renomeado", "nome_arquivo": "modelo_academico.html"}, headers=h)
    assert alterado.status_code == 200
    assert alterado.get_json() == {"id": 1, "nome": "Renomeado", "nome_arquivo": "modelo_academico.html"}
    assert client.delete("/templates/1", headers=h).status_code == 204
    assert client.get("/templates/1", headers=h).status_code == 404
    assert client.put("/templates/999", json=_novo(), headers=h).status_code == 404
    assert client.delete("/templates/999", headers=h).status_code == 404


def test_templates_exigem_autenticacao(client):
    assert client.get("/templates").status_code == 401


# --------------------------------------------------------------------- PDF
@pytest.mark.parametrize("template_id", [1, 2])
def test_autor_gera_pdf_da_propria_avaliacao(client, cabecalhos, template_id):
    resposta = client.get(f"/avaliacoes/1/pdf?template_id={template_id}", headers=cabecalhos(AUTOR1))
    assert resposta.status_code == 200
    assert resposta.mimetype == "application/pdf"
    assert resposta.data.startswith(b"%PDF")
    assert "avaliacao_1.pdf" in resposta.headers["Content-Disposition"]


def test_pdf_usa_o_template_cadastrado_pelo_admin(client, cabecalhos, pasta_templates):
    criado = client.post("/templates", json=_novo(), headers=cabecalhos(ADMIN)).get_json()
    resposta = client.get(f"/avaliacoes/1/pdf?template_id={criado['id']}", headers=cabecalhos(AUTOR1))
    assert resposta.status_code == 200 and resposta.data.startswith(b"%PDF")


def test_pdf_nao_vaza_o_gabarito(app, client, cabecalhos, pasta_templates):
    # um template que tentasse imprimir 'correta' não encontra o dado
    html = "<html><body>{% for q in questoes %}{% for o in q.opcoes %}[{{ o.correta }}]{% endfor %}{% endfor %}</body></html>"
    criado = client.post("/templates", json=_novo(conteudo=html), headers=cabecalhos(ADMIN)).get_json()
    from app.controllers.avaliacao_pdf_controller import AvaliacaoPdfController
    from app.models.avaliacao import Avaliacao
    from app.extensions import db
    with app.app_context():
        contexto = AvaliacaoPdfController()._contexto(db.session.get(Avaliacao, 1))
    assert all("correta" not in o for q in contexto["questoes"] for o in q["opcoes"])
    assert client.get(f"/avaliacoes/1/pdf?template_id={criado['id']}", headers=cabecalhos(AUTOR1)).status_code == 200


def test_somente_o_autor_gera_o_pdf(client, cabecalhos):
    assert client.get("/avaliacoes/1/pdf?template_id=1", headers=cabecalhos(AUTOR2)).status_code == 403
    assert client.get("/avaliacoes/1/pdf?template_id=1", headers=cabecalhos(ADMIN)).status_code == 403


def test_pdf_valida_avaliacao_e_template(client, cabecalhos):
    h = cabecalhos(AUTOR1)
    assert client.get("/avaliacoes/999/pdf?template_id=1", headers=h).status_code == 404
    assert client.get("/avaliacoes/1/pdf?template_id=999", headers=h).status_code == 404
    assert client.get("/avaliacoes/1/pdf", headers=h).status_code == 400
    assert client.get("/avaliacoes/1/pdf?template_id=abc", headers=h).status_code == 400


def test_pdf_de_avaliacao_incompleta_retorna_422(client, cabecalhos):
    h = cabecalhos(AUTOR1)
    client.delete("/avaliacoes/1/questoes", headers=h)
    assert client.get("/avaliacoes/1/pdf?template_id=1", headers=h).status_code == 422


def test_pdf_com_arquivo_de_template_sumido_retorna_422(client, cabecalhos, pasta_templates):
    (pasta_templates / "modelo_avaliacao.html").unlink()
    assert client.get("/avaliacoes/1/pdf?template_id=1", headers=cabecalhos(AUTOR1)).status_code == 422


def test_pdf_exige_autenticacao(client):
    assert client.get("/avaliacoes/1/pdf?template_id=1").status_code == 401
