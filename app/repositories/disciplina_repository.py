from sqlalchemy import func, select

from app.extensions import db
from app.models.associacoes import usuario_disciplina
from app.models.avaliacao import Avaliacao
from app.models.disciplina import Disciplina
from app.models.questao import Questao
from app.repositories.base_repository import BaseRepository


class DisciplinaRepository(BaseRepository):
    model = Disciplina

    def listar_por_curso(self, curso_id, page, per_page):
        return self.listar_paginado(page, per_page, [Disciplina.curso_id == curso_id])

    @staticmethod
    def _contar(consulta):
        return db.session.scalar(consulta)

    def contar_questoes(self, disciplina_id):
        return self._contar(select(func.count()).select_from(Questao).where(Questao.disciplina_id == disciplina_id))

    def contar_avaliacoes(self, disciplina_id):
        return self._contar(
            select(func.count()).select_from(Avaliacao).where(Avaliacao.disciplina_id == disciplina_id))

    def contar_usuarios(self, disciplina_id):
        return self._contar(
            select(func.count()).select_from(usuario_disciplina)
            .where(usuario_disciplina.c.disciplina_id == disciplina_id))
