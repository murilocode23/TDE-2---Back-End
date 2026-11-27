"""
Regras de negócio das ASSOCIAÇÕES usuário <-> disciplina(s) e usuário <-> curso(s)
(módulo do Felipe).

- Só ADMIN define as associações de um usuário.
- Consultar: o próprio usuário ou um admin.
- "Definir" SUBSTITUI o conjunto inteiro (mande a lista final; lista vazia remove tudo).
  É assim que se desfaz uma associação (necessário para poder remover disciplina/curso).
"""
from app.errors import AcessoNegado, NaoEncontrado, RequisicaoInvalida
from app.repositories.associacao_repository import AssociacaoRepository
from app.repositories.usuario_repository import UsuarioRepository
from app.utils.pagination import serializar_pagina


class AssociacaoController:
    def __init__(self):
        self.usuarios = UsuarioRepository()
        self.associacoes = AssociacaoRepository()

    # ------------------------------------------------------------ consultas
    def listar_disciplinas(self, usuario_logado, usuario_id, page, per_page):
        self._exigir_admin_ou_proprio(usuario_logado, usuario_id)
        self._buscar_usuario(usuario_id)
        return serializar_pagina(self.associacoes.listar_disciplinas_do_usuario(usuario_id, page, per_page))

    def listar_cursos(self, usuario_logado, usuario_id, page, per_page):
        self._exigir_admin_ou_proprio(usuario_logado, usuario_id)
        self._buscar_usuario(usuario_id)
        return serializar_pagina(self.associacoes.listar_cursos_do_usuario(usuario_id, page, per_page))

    # ------------------------------------------------------------ escrita
    def definir_disciplinas(self, usuario_id, ids_brutos):
        ids = self._validar_lista_de_ids(ids_brutos, "disciplina_ids")
        usuario = self._buscar_usuario(usuario_id)
        disciplinas = self.associacoes.buscar_disciplinas_por_ids(ids)
        self._exigir_todos_encontrados(ids, {d.id for d in disciplinas}, "Disciplinas")
        self.associacoes.definir_disciplinas(usuario, disciplinas)
        return {"usuario_id": usuario.id, "total_disciplinas": len(disciplinas)}

    def definir_cursos(self, usuario_id, ids_brutos):
        ids = self._validar_lista_de_ids(ids_brutos, "curso_ids")
        usuario = self._buscar_usuario(usuario_id)
        cursos = self.associacoes.buscar_cursos_por_ids(ids)
        self._exigir_todos_encontrados(ids, {c.id for c in cursos}, "Cursos")
        self.associacoes.definir_cursos(usuario, cursos)
        return {"usuario_id": usuario.id, "total_cursos": len(cursos)}

    # ------------------------------------------------------------ auxiliares
    def _buscar_usuario(self, usuario_id):
        usuario = self.usuarios.buscar_por_id(usuario_id)
        if usuario is None:
            raise NaoEncontrado("Usuário não encontrado")
        return usuario

    @staticmethod
    def _exigir_admin_ou_proprio(usuario_logado, usuario_id):
        if not usuario_logado.eh_admin() and usuario_logado.id != usuario_id:
            raise AcessoNegado("Você só pode consultar as suas próprias associações.")

    @staticmethod
    def _validar_lista_de_ids(valor, campo):
        if not isinstance(valor, list):
            raise RequisicaoInvalida(f"O campo '{campo}' deve ser uma lista de números inteiros.")
        if any(isinstance(i, bool) or not isinstance(i, int) for i in valor):
            raise RequisicaoInvalida(f"O campo '{campo}' deve conter apenas números inteiros.")
        return sorted(set(valor))  # remove repetidos

    @staticmethod
    def _exigir_todos_encontrados(ids_pedidos, ids_encontrados, rotulo):
        faltando = sorted(set(ids_pedidos) - ids_encontrados)
        if faltando:
            raise NaoEncontrado(f"{rotulo} não encontrados: {', '.join(str(i) for i in faltando)}")
