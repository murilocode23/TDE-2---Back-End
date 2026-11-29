"""
Regras de negócio das DISCIPLINAS (módulo do Lucas).

- Só ADMIN cria, edita e remove (checado na camada de serviços).
- Só remove se não houver questões, avaliações e/ou usuários associados.
- Qualquer usuário logado consulta a listagem geral e a listagem por curso.
"""
from app.errors import Conflito, NaoEncontrado, RequisicaoInvalida
from app.models.disciplina import Disciplina
from app.repositories.curso_repository import CursoRepository
from app.repositories.disciplina_repository import DisciplinaRepository
from app.utils.pagination import serializar_pagina
from app.utils.texto import normalizar_opcao


class DisciplinaController:
    def __init__(self):
        self.disciplinas = DisciplinaRepository()
        self.cursos = CursoRepository()

    def listar(self, page, per_page):
        return serializar_pagina(self.disciplinas.listar_paginado(page, per_page))

    def listar_por_curso(self, curso_id, page, per_page):
        self._exigir_curso(curso_id)
        return serializar_pagina(self.disciplinas.listar_por_curso(curso_id, page, per_page))

    def obter(self, disciplina_id):
        return self._buscar(disciplina_id).to_dict()

    def criar(self, dados):
        campos = self._validar(dados)
        return self.disciplinas.salvar(Disciplina(**campos)).to_dict()

    def atualizar(self, disciplina_id, dados):
        disciplina = self._buscar(disciplina_id)
        campos = self._validar(dados)
        if campos["curso_id"] != disciplina.curso_id and self.disciplinas.contar_avaliacoes(disciplina.id):
            raise Conflito("Não é possível trocar o curso: a disciplina já possui avaliações.")
        for campo, valor in campos.items():
            setattr(disciplina, campo, valor)
        return self.disciplinas.salvar(disciplina).to_dict()

    def remover(self, disciplina_id):
        disciplina = self._buscar(disciplina_id)
        dependencias = []
        if self.disciplinas.contar_questoes(disciplina.id):
            dependencias.append("questões")
        if self.disciplinas.contar_avaliacoes(disciplina.id):
            dependencias.append("avaliações")
        if self.disciplinas.contar_usuarios(disciplina.id):
            dependencias.append("usuários")
        if dependencias:
            raise Conflito(f"Não é possível remover: a disciplina possui {', '.join(dependencias)} associados.")
        self.disciplinas.remover(disciplina)

    def _buscar(self, disciplina_id):
        disciplina = self.disciplinas.buscar_por_id(disciplina_id)
        if disciplina is None:
            raise NaoEncontrado("Disciplina não encontrada")
        return disciplina

    def _exigir_curso(self, curso_id):
        if self.cursos.buscar_por_id(curso_id) is None:
            raise NaoEncontrado("Curso não encontrado")

    @staticmethod
    def _texto(valor, campo, maximo=None):
        if not isinstance(valor, str) or not valor.strip():
            raise RequisicaoInvalida(f"O campo '{campo}' deve ser um texto não vazio.")
        if maximo and len(valor.strip()) > maximo:
            raise RequisicaoInvalida(f"O campo '{campo}' deve ter no máximo {maximo} caracteres.")
        return valor.strip()

    @staticmethod
    def _inteiro_positivo(valor, campo):
        if isinstance(valor, bool) or not isinstance(valor, int) or valor < 1:
            raise RequisicaoInvalida(f"O campo '{campo}' deve ser um número inteiro maior que zero.")
        return valor

    def _validar(self, dados):
        turno = normalizar_opcao(dados.get("turno"), Disciplina.TURNOS)
        if turno is None:
            raise RequisicaoInvalida(f"Campo 'turno' inválido. Valores aceitos: {', '.join(Disciplina.TURNOS)}.")
        curso_id = self._inteiro_positivo(dados.get("curso_id"), "curso_id")
        self._exigir_curso(curso_id)
        return {
            "nome": self._texto(dados.get("nome"), "nome", 100),
            "descricao": self._texto(dados.get("descricao"), "descricao"),
            "carga_horaria": self._inteiro_positivo(dados.get("carga_horaria"), "carga_horaria"),
            "turno": turno,
            "curso_id": curso_id,
        }
