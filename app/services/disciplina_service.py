"""
Endpoints de DISCIPLINAS (a listagem por curso está em GET /cursos/<id>/disciplinas).

  GET    /disciplinas        -> qualquer usuário logado (paginado)
  GET    /disciplinas/<id>   -> qualquer usuário logado
  POST   /disciplinas        -> admin cria (201)
  PUT    /disciplinas/<id>   -> admin edita (200)
  DELETE /disciplinas/<id>   -> admin remove, se não houver questões/avaliações/usuários (204)

Corpo: {"nome": "...", "descricao": "...", "carga_horaria": 80, "turno": "Vespertino" | "Noturno", "curso_id": 1}
"""
from flask import Blueprint, jsonify

from app.controllers.disciplina_controller import DisciplinaController
from app.models.usuario import Usuario
from app.security.auth import roles_required
from app.utils.request import obter_json_obrigatorio, obter_paginacao

bp = Blueprint("disciplinas", __name__)
controller = DisciplinaController()
CAMPOS = ("nome", "descricao", "carga_horaria", "turno", "curso_id")


@bp.get("/disciplinas")
def listar():
    page, per_page = obter_paginacao()
    return jsonify(controller.listar(page, per_page)), 200


@bp.get("/disciplinas/<int:disciplina_id>")
def obter(disciplina_id):
    return jsonify(controller.obter(disciplina_id)), 200


@bp.post("/disciplinas")
@roles_required(Usuario.TIPO_ADMIN)
def criar():
    dados = obter_json_obrigatorio(*CAMPOS)
    return jsonify(controller.criar(dados)), 201


@bp.put("/disciplinas/<int:disciplina_id>")
@roles_required(Usuario.TIPO_ADMIN)
def atualizar(disciplina_id):
    dados = obter_json_obrigatorio(*CAMPOS)
    return jsonify(controller.atualizar(disciplina_id, dados)), 200


@bp.delete("/disciplinas/<int:disciplina_id>")
@roles_required(Usuario.TIPO_ADMIN)
def remover(disciplina_id):
    controller.remover(disciplina_id)
    return "", 204
