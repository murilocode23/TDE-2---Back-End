"""Persistência das associações usuário <-> disciplina e usuário <-> curso."""
from sqlalchemy import select

from app.extensions import db
from app.models.associacoes import usuario_curso, usuario_disciplina
from app.models.curso import Curso
from app.models.disciplina import Disciplina
from app.utils.pagination import paginar


class AssociacaoRepository:
    # ---------- consultas ----------
    def usuario_associado_a_disciplina(self, usuario_id, disciplina_id):
        consulta = (
            select(usuario_disciplina.c.usuario_id)
            .where(
                usuario_disciplina.c.usuario_id == usuario_id,
                usuario_disciplina.c.disciplina_id == disciplina_id,
            )
            .limit(1)
        )
        return db.session.scalar(consulta) is not None

    def buscar_disciplinas_por_ids(self, ids):
        if not ids:
            return []
        return list(db.session.scalars(select(Disciplina).where(Disciplina.id.in_(ids))))

    def buscar_cursos_por_ids(self, ids):
        if not ids:
            return []
        return list(db.session.scalars(select(Curso).where(Curso.id.in_(ids))))

    def listar_disciplinas_do_usuario(self, usuario_id, page, per_page):
        consulta = (
            select(Disciplina)
            .join(usuario_disciplina, usuario_disciplina.c.disciplina_id == Disciplina.id)
            .where(usuario_disciplina.c.usuario_id == usuario_id)
            .order_by(Disciplina.id)
        )
        return paginar(consulta, page, per_page)

    def listar_cursos_do_usuario(self, usuario_id, page, per_page):
        consulta = (
            select(Curso)
            .join(usuario_curso, usuario_curso.c.curso_id == Curso.id)
            .where(usuario_curso.c.usuario_id == usuario_id)
            .order_by(Curso.id)
        )
        return paginar(consulta, page, per_page)

    # ---------- escrita (substitui o conjunto inteiro de associações) ----------
    def definir_disciplinas(self, usuario, disciplinas):
        self._salvar_relacao(usuario, "disciplinas", disciplinas)

    def definir_cursos(self, usuario, cursos):
        self._salvar_relacao(usuario, "cursos", cursos)

    @staticmethod
    def _salvar_relacao(usuario, nome_relacao, itens):
        try:
            setattr(usuario, nome_relacao, itens)
            db.session.commit()
        except Exception:
            db.session.rollback()
            raise
