from flask import Blueprint, jsonify, request

from app.controllers.avaliacao_crud_controller import AvaliacaoCrudController
from app.security.auth import usuario_logado

bp = Blueprint("avaliacoes_crud", __name__)
controller = AvaliacaoCrudController()


def _usuario():
    u = usuario_logado()
    return {"id": u.id, "tipo": u.tipo}


@bp.post("/avaliacoes")
def criar():
    avaliacao = controller.criar(request.get_json(silent=True), _usuario())
    return jsonify(avaliacao), 201


@bp.get("/avaliacoes/<int:avaliacao_id>")
def obter(avaliacao_id):
    return jsonify(controller.obter(avaliacao_id, _usuario())), 200


@bp.put("/avaliacoes/<int:avaliacao_id>")
def atualizar(avaliacao_id):
    avaliacao = controller.atualizar(avaliacao_id, request.get_json(silent=True), _usuario())
    return jsonify(avaliacao), 200


@bp.delete("/avaliacoes/<int:avaliacao_id>")
def remover(avaliacao_id):
    controller.remover(avaliacao_id, _usuario())
    return "", 204


@bp.put("/avaliacoes/<int:avaliacao_id>/questoes")
def associar_questoes(avaliacao_id):
    resposta = controller.associar_questoes(avaliacao_id, request.get_json(silent=True), _usuario())
    return jsonify(resposta), 200


@bp.delete("/avaliacoes/<int:avaliacao_id>/questoes")
def limpar_questoes(avaliacao_id):
    controller.limpar_questoes(avaliacao_id, _usuario())
    return "", 204
