"""
Endpoints do CRUD de avaliações e da associação com questões (Stephanie).
As permissões (dono da avaliação x admin) são conferidas no controller.
As listagens ficam em avaliacao_listagem_service.py (Murilo).

  POST   /avaliacoes                       -> cria avaliação (autor associado à disciplina, ou admin)
  GET    /avaliacoes/<id>                  -> detalhe da avaliação com suas questões (dono ou admin)
  PUT    /avaliacoes/<id>                  -> atualiza a avaliação (dono ou admin)
  DELETE /avaliacoes/<id>                  -> remove a avaliação (dono ou admin)
  PUT    /avaliacoes/<id>/questoes         -> define as questões da avaliação (substitui as anteriores)
  DELETE /avaliacoes/<id>/questoes         -> remove todas as questões associadas
"""
from flask import Blueprint, jsonify, request

from app.controllers.avaliacao_crud_controller import AvaliacaoCrudController
from app.security.auth import usuario_logado

bp = Blueprint("avaliacoes_crud", __name__)
controller = AvaliacaoCrudController()


def _usuario():
    """O controller trabalha com um dict simples: {"id": ..., "tipo": "admin" | "autor"}."""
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
