"""
Endpoints de TEMPLATES de geração de PDF.

  GET    /templates        -> qualquer usuário logado (paginado)
  GET    /templates/<id>   -> qualquer usuário logado
  POST   /templates        -> admin inclui (201)
  PUT    /templates/<id>   -> admin altera (200)
  DELETE /templates/<id>   -> admin remove (204)

Corpo: {"nome": "Modelo X", "nome_arquivo": "modelo_x.html", "conteudo": "<html>...</html>"}
  -> "conteudo" é opcional: se vier, o arquivo é gravado na pasta de templates (HTML + Jinja2);
     se não vier, o arquivo precisa já existir na pasta.
  -> variáveis do template: avaliacao.*, questoes, questoes_multipla_escolha, questoes_abertas
     (cada questão: numero, descricao, valor, tipo, opcoes[letra, descricao]).
"""
from flask import Blueprint, jsonify

from app.controllers.template_controller import TemplateController
from app.models.usuario import Usuario
from app.security.auth import roles_required
from app.utils.request import obter_json_obrigatorio, obter_paginacao

bp = Blueprint("templates", __name__)
controller = TemplateController()


@bp.get("/templates")
def listar():
    page, per_page = obter_paginacao()
    return jsonify(controller.listar(page, per_page)), 200


@bp.get("/templates/<int:template_id>")
def obter(template_id):
    return jsonify(controller.obter(template_id)), 200


@bp.post("/templates")
@roles_required(Usuario.TIPO_ADMIN)
def criar():
    dados = obter_json_obrigatorio("nome", "nome_arquivo")
    return jsonify(controller.criar(dados)), 201


@bp.put("/templates/<int:template_id>")
@roles_required(Usuario.TIPO_ADMIN)
def atualizar(template_id):
    dados = obter_json_obrigatorio("nome", "nome_arquivo")
    return jsonify(controller.atualizar(template_id, dados)), 200


@bp.delete("/templates/<int:template_id>")
@roles_required(Usuario.TIPO_ADMIN)
def remover(template_id):
    controller.remover(template_id)
    return "", 204
