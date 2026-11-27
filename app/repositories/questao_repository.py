from sqlalchemy import select

from app.extensions import db
from app.models.avaliacao import AvaliacaoQuestao
from app.models.questao import Questao
from app.repositories.base_repository import BaseRepository


class QuestaoRepository(BaseRepository):
    model = Questao

    def listar_por_disciplina(self, disciplina_id, page, per_page):
        return self.listar_paginado(page, per_page, [Questao.disciplina_id == disciplina_id])

    def esta_em_uso(self, questao_id):
        """True se a questão já faz parte de alguma avaliação."""
        consulta = select(AvaliacaoQuestao.id).where(AvaliacaoQuestao.questao_id == questao_id).limit(1)
        return db.session.scalar(consulta) is not None
