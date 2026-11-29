"""
Endpoints de USUÁRIOS.

  POST /usuarios                      -> admin cadastra (201)
  GET  /usuarios                      -> admin lista todos (paginado)
  GET  /usuarios/<id>                 -> o próprio usuário ou admin
  PUT  /usuarios/<id>                 -> só o próprio usuário altera {"nome", "email"} (200)
  DELETE /usuarios/<id>               -> admin remove outro usuário sem questões/avaliações (204)
  POST /usuarios/<id>/resetar-senha   -> admin volta a senha para a padrão (200)
  PUT  /usuarios/minha-senha          -> o próprio usuário: {"senha_anterior", "senha_nova"} (200)
"""
from flask import Blueprint, jsonify

from app.controllers.usuario_controller import UsuarioController
from app.models.usuario import Usuario
from app.security.auth import roles_required, usuario_logado
from app.utils.request import obter_json_obrigatorio, obter_paginacao

bp = Blueprint("usuarios", __name__)
controller = UsuarioController()


@bp.post("/usuarios")
@roles_required(Usuario.TIPO_ADMIN)
def criar():
    dados = obter_json_obrigatorio("email", "nome", "tipo", "senha")
    return jsonify(controller.criar(dados)), 201


@bp.get("/usuarios")
@roles_required(Usuario.TIPO_ADMIN)
def listar():
    page, per_page = obter_paginacao()
    return jsonify(controller.listar(page, per_page)), 200


@bp.put("/usuarios/minha-senha")
def redefinir_senha():
    dados = obter_json_obrigatorio("senha_anterior", "senha_nova")
    return jsonify(controller.redefinir_senha(usuario_logado(), dados)), 200


@bp.get("/usuarios/<int:usuario_id>")
def obter(usuario_id):
    return jsonify(controller.obter(usuario_logado(), usuario_id)), 200


@bp.put("/usuarios/<int:usuario_id>")
def atualizar(usuario_id):
    dados = obter_json_obrigatorio()
    return jsonify(controller.atualizar(usuario_logado(), usuario_id, dados)), 200


@bp.delete("/usuarios/<int:usuario_id>")
@roles_required(Usuario.TIPO_ADMIN)
def remover(usuario_id):
    controller.remover(usuario_logado(), usuario_id)
    return "", 204


@bp.post("/usuarios/<int:usuario_id>/resetar-senha")
@roles_required(Usuario.TIPO_ADMIN)
def resetar_senha(usuario_id):
    return jsonify(controller.resetar_senha(usuario_id)), 200
