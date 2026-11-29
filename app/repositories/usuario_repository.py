from sqlalchemy import func, select

from app.extensions import db
from app.models.avaliacao import Avaliacao
from app.models.questao import Questao
from app.models.usuario import Usuario
from app.repositories.base_repository import BaseRepository


class UsuarioRepository(BaseRepository):
    model = Usuario

    def buscar_por_email(self, email):
        return db.session.scalar(select(Usuario).where(Usuario.email == email))

    def contar_questoes(self, usuario_id):
        return db.session.scalar(select(func.count()).select_from(Questao).where(Questao.autor_id == usuario_id))

    def contar_avaliacoes(self, usuario_id):
        return db.session.scalar(select(func.count()).select_from(Avaliacao).where(Avaliacao.autor_id == usuario_id))
