"""
Endpoints de ASSOCIAÇÃO do usuário a disciplinas e cursos.

  GET /usuarios/<id>/disciplinas   -> o próprio usuário ou admin (paginado)
  PUT /usuarios/<id>/disciplinas   -> admin; body {"disciplina_ids": [1, 2]} (substitui o conjunto)
  GET /usuarios/<id>/cursos        -> o próprio usuário ou admin (paginado)
  PUT /usuarios/<id>/cursos        -> admin; body {"curso_ids": [1, 2]} (substitui o conjunto)
"""
from flask import Blueprint, jsonify

from app.controllers.associacao_controller import AssociacaoController
from app.models.usuario import Usuario
from app.security.auth import roles_required, usuario_logado
from app.utils.request import obter_json_obrigatorio, obter_paginacao

bp = Blueprint("usuario_associacoes", __name__)
controller = AssociacaoController()


@bp.get("/usuarios/<int:usuario_id>/disciplinas")
def listar_disciplinas(usuario_id):
    page, per_page = obter_paginacao()
    return jsonify(controller.listar_disciplinas(usuario_logado(), usuario_id, page, per_page)), 200


@bp.put("/usuarios/<int:usuario_id>/disciplinas")
@roles_required(Usuario.TIPO_ADMIN)
def definir_disciplinas(usuario_id):
    dados = obter_json_obrigatorio("disciplina_ids")
    return jsonify(controller.definir_disciplinas(usuario_id, dados["disciplina_ids"])), 200


@bp.get("/usuarios/<int:usuario_id>/cursos")
def listar_cursos(usuario_id):
    page, per_page = obter_paginacao()
    return jsonify(controller.listar_cursos(usuario_logado(), usuario_id, page, per_page)), 200


@bp.put("/usuarios/<int:usuario_id>/cursos")
@roles_required(Usuario.TIPO_ADMIN)
def definir_cursos(usuario_id):
    dados = obter_json_obrigatorio("curso_ids")
    return jsonify(controller.definir_cursos(usuario_id, dados["curso_ids"])), 200
