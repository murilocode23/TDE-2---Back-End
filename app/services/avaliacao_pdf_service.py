"""
Endpoint de geração do PDF da avaliação.

  GET /avaliacoes/<id>/pdf?template_id=<id>
      -> só o AUTOR da avaliação; devolve application/pdf (o template é escolhido na hora).
"""
from flask import Blueprint, Response, request

from app.controllers.avaliacao_pdf_controller import AvaliacaoPdfController
from app.security.auth import usuario_logado

bp = Blueprint("avaliacoes_pdf", __name__)
controller = AvaliacaoPdfController()


@bp.get("/avaliacoes/<int:avaliacao_id>/pdf")
def gerar_pdf(avaliacao_id):
    conteudo, nome_arquivo = controller.gerar(usuario_logado(), avaliacao_id, request.args.get("template_id"))
    return Response(
        conteudo,
        mimetype="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{nome_arquivo}"'},
    )
