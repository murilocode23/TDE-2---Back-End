from sqlalchemy import func, select

from app.extensions import db
from app.models.associacoes import usuario_curso
from app.models.avaliacao import Avaliacao
from app.models.curso import Curso
from app.models.disciplina import Disciplina
from app.repositories.base_repository import BaseRepository


class CursoRepository(BaseRepository):
    model = Curso

    @staticmethod
    def _contar(consulta):
        return db.session.scalar(consulta)

    def contar_disciplinas(self, curso_id):
        return self._contar(select(func.count()).select_from(Disciplina).where(Disciplina.curso_id == curso_id))

    def contar_avaliacoes(self, curso_id):
        return self._contar(select(func.count()).select_from(Avaliacao).where(Avaliacao.curso_id == curso_id))

    def contar_usuarios(self, curso_id):
        return self._contar(
            select(func.count()).select_from(usuario_curso).where(usuario_curso.c.curso_id == curso_id))
