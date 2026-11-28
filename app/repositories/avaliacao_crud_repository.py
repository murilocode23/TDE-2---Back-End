"""Acesso ao banco para o CRUD de avaliações e a associação com questões.
SQL puro via db.session, com os nomes de tabelas/colunas do schema.sql."""
from sqlalchemy import bindparam, text

from app.extensions import db


def _linhas(sql, params=None):
    return [dict(l._mapping) for l in db.session.execute(text(sql), params or {})]


def _avaliacao_dict(l):
    return {
        "id": l["id"],
        "curso_id": l["curso_id"],
        "disciplina_id": l["disciplina_id"],
        "semestre": l["semestre"],
        "docente": l["docente"],
        "data_avaliacao": str(l["data_avaliacao"]),
        "data_elaboracao": str(l["data_elaboracao"]),
        "tipo": l["tipo"],
        "valor_avaliacao": float(l["valor_avaliacao"]),
        "quantidade_questoes_multipla_escolha": l["quantidade_questoes_multipla_escolha"],
        "quantidade_questoes_abertas": l["quantidade_questoes_abertas"],
        "autor_id": l["autor_id"],
    }


def _commit():
    try:
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise


class AvaliacaoCrudRepository:

    # ---------------------------------------------------------- avaliação
    @staticmethod
    def salvar(d):
        sql = """INSERT INTO avaliacao (curso_id, disciplina_id, semestre, docente,
                     data_avaliacao, data_elaboracao, tipo, valor_avaliacao,
                     quantidade_questoes_multipla_escolha, quantidade_questoes_abertas,
                     autor_id)
                 VALUES (:curso_id, :disciplina_id, :semestre, :docente,
                     :data_avaliacao, :data_elaboracao, :tipo, :valor_avaliacao,
                     :quantidade_questoes_multipla_escolha, :quantidade_questoes_abertas,
                     :autor_id)"""
        try:
            if db.engine.dialect.name == "postgresql":
                novo_id = db.session.execute(text(sql + " RETURNING id"), d).scalar()
            else:   # SQLite / MySQL
                novo_id = db.session.execute(text(sql), d).lastrowid
            db.session.commit()
        except Exception:
            db.session.rollback()
            raise
        return novo_id

    @staticmethod
    def obter_por_id(id):
        linhas = _linhas("SELECT * FROM avaliacao WHERE id = :id", {"id": id})
        return _avaliacao_dict(linhas[0]) if linhas else None

    @staticmethod
    def atualizar(id, d):
        db.session.execute(text(
            """UPDATE avaliacao SET curso_id=:curso_id, disciplina_id=:disciplina_id,
                   semestre=:semestre, docente=:docente, data_avaliacao=:data_avaliacao,
                   data_elaboracao=:data_elaboracao, tipo=:tipo,
                   valor_avaliacao=:valor_avaliacao,
                   quantidade_questoes_multipla_escolha=:quantidade_questoes_multipla_escolha,
                   quantidade_questoes_abertas=:quantidade_questoes_abertas
               WHERE id=:id"""), {**d, "id": id})
        _commit()

    @staticmethod
    def remover(id):
        db.session.execute(text("DELETE FROM avaliacao_questao WHERE avaliacao_id = :id"), {"id": id})
        db.session.execute(text("DELETE FROM avaliacao WHERE id = :id"), {"id": id})
        _commit()

    # ------------------------------------------------- questões associadas
    @staticmethod
    def obter_questoes(avaliacao_id):
        linhas = _linhas(
            """SELECT aq.questao_id, q.tipo, aq.valor_questao
                 FROM avaliacao_questao aq
                 JOIN questao q ON q.id = aq.questao_id
                WHERE aq.avaliacao_id = :id
                ORDER BY aq.id""", {"id": avaliacao_id})
        return [{"questao_id": l["questao_id"], "tipo": l["tipo"],
                 "valor_questao": float(l["valor_questao"])} for l in linhas]

    @staticmethod
    def possui_questoes(avaliacao_id):
        return len(_linhas(
            "SELECT 1 FROM avaliacao_questao WHERE avaliacao_id = :id LIMIT 1",
            {"id": avaliacao_id})) > 0

    @staticmethod
    def substituir_questoes(avaliacao_id, itens):
        """itens: lista de (questao_id, valor_questao). Tudo na mesma transação."""
        db.session.execute(text("DELETE FROM avaliacao_questao WHERE avaliacao_id = :id"),
                           {"id": avaliacao_id})
        for questao_id, valor in itens:
            db.session.execute(text(
                "INSERT INTO avaliacao_questao (avaliacao_id, questao_id, valor_questao) "
                "VALUES (:a, :q, :v)"), {"a": avaliacao_id, "q": questao_id, "v": valor})
        _commit()

    @staticmethod
    def remover_questoes(avaliacao_id):
        db.session.execute(text("DELETE FROM avaliacao_questao WHERE avaliacao_id = :id"),
                           {"id": avaliacao_id})
        _commit()

    # ------------------------------ consultas auxiliares (outras tabelas)
    @staticmethod
    def curso_existe(curso_id):
        return len(_linhas("SELECT 1 FROM curso WHERE id = :id", {"id": curso_id})) > 0

    @staticmethod
    def obter_disciplina(disciplina_id):
        linhas = _linhas("SELECT id, curso_id FROM disciplina WHERE id = :id", {"id": disciplina_id})
        return linhas[0] if linhas else None

    @staticmethod
    def usuario_associado_a_disciplina(usuario_id, disciplina_id):
        return len(_linhas(
            "SELECT 1 FROM usuario_disciplina WHERE usuario_id = :u AND disciplina_id = :d",
            {"u": usuario_id, "d": disciplina_id})) > 0

    @staticmethod
    def obter_questoes_por_ids(ids):
        if not ids:
            return {}
        stmt = text("SELECT id, tipo, disciplina_id FROM questao WHERE id IN :ids") \
            .bindparams(bindparam("ids", expanding=True))
        linhas = [dict(l._mapping) for l in db.session.execute(stmt, {"ids": list(ids)})]
        return {l["id"]: l for l in linhas}
