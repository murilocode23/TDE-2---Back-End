"""
Endpoints de CURSOS.

  GET    /cursos                    -> qualquer usuário logado (paginado)
  GET    /cursos/<id>               -> qualquer usuário logado
  GET    /cursos/<id>/disciplinas   -> qualquer usuário logado (paginado)
  POST   /cursos                    -> admin cria (201)
  PUT    /cursos/<id>               -> admin edita (200)
  DELETE /cursos/<id>               -> admin remove, se não houver disciplinas/avaliações/usuários (204)

Corpo: {"nome": "...", "descricao": "...", "formato_aula": "presencial" | "EAD" | "semi-presencial"}
"""
from flask import Blueprint, jsonify

from app.controllers.curso_controller import CursoController
from app.controllers.disciplina_controller import DisciplinaController
from app.models.usuario import Usuario
from app.security.auth import roles_required
from app.utils.request import obter_json_obrigatorio, obter_paginacao

bp = Blueprint("cursos", __name__)
controller = CursoController()
disciplinas = DisciplinaController()


@bp.get("/cursos")
def listar():
    page, per_page = obter_paginacao()
    return jsonify(controller.listar(page, per_page)), 200


@bp.get("/cursos/<int:curso_id>")
def obter(curso_id):
    return jsonify(controller.obter(curso_id)), 200


@bp.get("/cursos/<int:curso_id>/disciplinas")
def listar_disciplinas_do_curso(curso_id):
    page, per_page = obter_paginacao()
    return jsonify(disciplinas.listar_por_curso(curso_id, page, per_page)), 200


@bp.post("/cursos")
@roles_required(Usuario.TIPO_ADMIN)
def criar():
    dados = obter_json_obrigatorio("nome", "descricao", "formato_aula")
    return jsonify(controller.criar(dados)), 201


@bp.put("/cursos/<int:curso_id>")
@roles_required(Usuario.TIPO_ADMIN)
def atualizar(curso_id):
    dados = obter_json_obrigatorio("nome", "descricao", "formato_aula")
    return jsonify(controller.atualizar(curso_id, dados)), 200


@bp.delete("/cursos/<int:curso_id>")
@roles_required(Usuario.TIPO_ADMIN)
def remover(curso_id):
    controller.remover(curso_id)
    return "", 204
