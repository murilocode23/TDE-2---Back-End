"""
Regras de negócio dos CURSOS (módulo do Lucas).

- Só ADMIN cria, edita e remove (checado na camada de serviços).
- Só remove se não houver disciplinas, avaliações e/ou usuários associados.
- Qualquer usuário logado consulta a listagem.
"""
from app.errors import Conflito, NaoEncontrado, RequisicaoInvalida
from app.models.curso import Curso
from app.repositories.curso_repository import CursoRepository
from app.utils.pagination import serializar_pagina
from app.utils.texto import normalizar_opcao


class CursoController:
    def __init__(self):
        self.cursos = CursoRepository()

    def listar(self, page, per_page):
        return serializar_pagina(self.cursos.listar_paginado(page, per_page))

    def obter(self, curso_id):
        return self._buscar(curso_id).to_dict()

    def criar(self, dados):
        campos = self._validar(dados)
        return self.cursos.salvar(Curso(**campos)).to_dict()

    def atualizar(self, curso_id, dados):
        curso = self._buscar(curso_id)
        for campo, valor in self._validar(dados).items():
            setattr(curso, campo, valor)
        return self.cursos.salvar(curso).to_dict()

    def remover(self, curso_id):
        curso = self._buscar(curso_id)
        dependencias = []
        if self.cursos.contar_disciplinas(curso.id):
            dependencias.append("disciplinas")
        if self.cursos.contar_avaliacoes(curso.id):
            dependencias.append("avaliações")
        if self.cursos.contar_usuarios(curso.id):
            dependencias.append("usuários")
        if dependencias:
            raise Conflito(f"Não é possível remover: o curso possui {', '.join(dependencias)} associados.")
        self.cursos.remover(curso)

    def _buscar(self, curso_id):
        curso = self.cursos.buscar_por_id(curso_id)
        if curso is None:
            raise NaoEncontrado("Curso não encontrado")
        return curso

    @staticmethod
    def _texto(valor, campo, maximo):
        if not isinstance(valor, str) or not valor.strip():
            raise RequisicaoInvalida(f"O campo '{campo}' deve ser um texto não vazio.")
        if len(valor.strip()) > maximo:
            raise RequisicaoInvalida(f"O campo '{campo}' deve ter no máximo {maximo} caracteres.")
        return valor.strip()

    def _validar(self, dados):
        formato = normalizar_opcao(dados.get("formato_aula"), Curso.FORMATOS_AULA)
        if formato is None:
            raise RequisicaoInvalida(
                f"Campo 'formato_aula' inválido. Valores aceitos: {', '.join(Curso.FORMATOS_AULA)}.")
        return {
            "nome": self._texto(dados.get("nome"), "nome", 100),
            "descricao": self._texto(dados.get("descricao"), "descricao", 400),
            "formato_aula": formato,
        }
