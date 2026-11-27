"""
Endpoints de QUESTÕES.

  POST   /questoes                          -> autor associado à disciplina cria (201)
  PUT    /questoes/<id>                     -> autor da questão ou admin altera (200)
  DELETE /questoes/<id>                     -> autor da questão ou admin remove, se não usada em avaliação (204)
  GET    /disciplinas/<id>/questoes         -> usuário associado à disciplina lista (paginado)

Corpo para criar/alterar (JSON):
  {"disciplina_id": 2, "tipo": "múltipla escolha", "nivel_dificuldade": "média",
   "descricao": "...", "opcoes": [{"descricao": "A", "correta": false}, {"descricao": "B", "correta": true}]}
  -> "opcoes" só para múltipla escolha. Na alteração, "disciplina_id" é opcional e não pode mudar.
"""
from flask import Blueprint, jsonify

from app.controllers.questao_controller import QuestaoController
from app.models.usuario import Usuario
from app.security.auth import roles_required, usuario_logado
from app.utils.request import obter_json_obrigatorio, obter_paginacao

bp = Blueprint("questoes", __name__)
controller = QuestaoController()


@bp.post("/questoes")
@roles_required(Usuario.TIPO_AUTOR)
def criar():
    dados = obter_json_obrigatorio("disciplina_id", "tipo", "nivel_dificuldade", "descricao")
    return jsonify(controller.criar(usuario_logado(), dados)), 201


@bp.put("/questoes/<int:questao_id>")
def atualizar(questao_id):
    dados = obter_json_obrigatorio("tipo", "nivel_dificuldade", "descricao")
    return jsonify(controller.atualizar(usuario_logado(), questao_id, dados)), 200


@bp.delete("/questoes/<int:questao_id>")
def remover(questao_id):
    controller.remover(usuario_logado(), questao_id)
    return "", 204


@bp.get("/disciplinas/<int:disciplina_id>/questoes")
def listar_por_disciplina(disciplina_id):
    page, per_page = obter_paginacao()
    return jsonify(controller.listar_por_disciplina(usuario_logado(), disciplina_id, page, per_page)), 200
