"""
Regras de negócio dos USUÁRIOS (módulo do Allan).

- Só ADMIN cadastra usuário, lista usuários, remove e reseta a senha de outro.
- E-mail único no sistema.
- Só o PRÓPRIO usuário altera as suas informações (nome e e-mail) e redefine a sua
  senha (informando a senha anterior e a nova).
- Não se remove usuário que tenha questões ou avaliações criadas por ele.
"""
from flask import current_app

from app.errors import AcessoNegado, Conflito, NaoEncontrado, RegraDeNegocio, RequisicaoInvalida
from app.models.usuario import Usuario
from app.repositories.usuario_repository import UsuarioRepository
from app.security.passwords import hash_senha, verificar_senha
from app.utils.pagination import serializar_pagina
from app.utils.texto import normalizar_opcao


class UsuarioController:
    def __init__(self):
        self.usuarios = UsuarioRepository()

    # ------------------------------------------------------------ casos de uso
    def criar(self, dados):
        email = self._email(dados.get("email"))
        nome = self._texto(dados.get("nome"), "nome", 100)
        tipo = normalizar_opcao(dados.get("tipo"), Usuario.TIPOS)
        if tipo is None:
            raise RequisicaoInvalida(f"Campo 'tipo' inválido. Valores aceitos: {', '.join(Usuario.TIPOS)}.")
        senha = self._hash(dados.get("senha"), "senha")
        self._exigir_email_livre(email)

        usuario = self.usuarios.salvar(Usuario(email=email, nome=nome, tipo=tipo, senha=senha))
        return usuario.to_dict()

    def listar(self, page, per_page):
        return serializar_pagina(self.usuarios.listar_paginado(page, per_page))

    def obter(self, usuario_logado, usuario_id):
        if not usuario_logado.eh_admin() and usuario_logado.id != usuario_id:
            raise AcessoNegado("Você só pode consultar os seus próprios dados.")
        return self._buscar(usuario_id).to_dict()

    def atualizar(self, usuario_logado, usuario_id, dados):
        if usuario_logado.id != usuario_id:
            raise AcessoNegado("Apenas o próprio usuário pode alterar as suas informações.")
        proibidos = [c for c in ("tipo", "senha", "id") if c in dados]
        if proibidos:
            raise RequisicaoInvalida(
                f"Não é possível alterar {', '.join(proibidos)} por este endpoint "
                "(a senha tem endpoint próprio; o tipo não pode ser alterado).")
        if "nome" not in dados and "email" not in dados:
            raise RequisicaoInvalida("Informe ao menos um campo para alterar: nome ou email.")

        usuario = self._buscar(usuario_id)
        if "nome" in dados:
            usuario.nome = self._texto(dados["nome"], "nome", 100)
        if "email" in dados:
            email = self._email(dados["email"])
            self._exigir_email_livre(email, ignorar_id=usuario.id)
            usuario.email = email
        self.usuarios.salvar(usuario)
        return usuario.to_dict()

    def remover(self, usuario_logado, usuario_id):
        usuario = self._buscar(usuario_id)
        if usuario.id == usuario_logado.id:
            raise RegraDeNegocio("Um administrador não pode remover a si mesmo.")
        if self.usuarios.contar_questoes(usuario.id) or self.usuarios.contar_avaliacoes(usuario.id):
            raise Conflito("Não é possível remover: o usuário possui questões e/ou avaliações criadas por ele.")
        self.usuarios.remover(usuario)  # as associações com cursos/disciplinas saem junto

    def resetar_senha(self, usuario_id):
        senha_padrao = current_app.config.get("SENHA_PADRAO")
        if not senha_padrao:
            raise RegraDeNegocio("A senha padrão não está configurada (variável de ambiente SENHA_PADRAO).")
        usuario = self._buscar(usuario_id)
        usuario.senha = self._hash(senha_padrao, "SENHA_PADRAO")
        self.usuarios.salvar(usuario)
        return {"mensagem": "Senha resetada para a senha padrão."}

    def redefinir_senha(self, usuario_logado, dados):
        anterior = dados.get("senha_anterior")
        if not isinstance(anterior, str) or not verificar_senha(anterior, usuario_logado.senha):
            raise AcessoNegado("A senha anterior está incorreta.")
        nova = dados.get("senha_nova")
        if nova == anterior:
            raise RegraDeNegocio("A nova senha deve ser diferente da anterior.")
        usuario_logado.senha = self._hash(nova, "senha_nova")
        self.usuarios.salvar(usuario_logado)
        return {"mensagem": "Senha redefinida com sucesso."}

    # ------------------------------------------------------------ auxiliares
    def _buscar(self, usuario_id):
        usuario = self.usuarios.buscar_por_id(usuario_id)
        if usuario is None:
            raise NaoEncontrado("Usuário não encontrado")
        return usuario

    def _exigir_email_livre(self, email, ignorar_id=None):
        existente = self.usuarios.buscar_por_email(email)
        if existente is not None and existente.id != ignorar_id:
            raise Conflito("Já existe um usuário cadastrado com este e-mail.")

    @staticmethod
    def _texto(valor, campo, maximo):
        if not isinstance(valor, str) or not valor.strip():
            raise RequisicaoInvalida(f"O campo '{campo}' deve ser um texto não vazio.")
        if len(valor.strip()) > maximo:
            raise RequisicaoInvalida(f"O campo '{campo}' deve ter no máximo {maximo} caracteres.")
        return valor.strip()

    def _email(self, valor):
        email = self._texto(valor, "email", 255)
        local, _, dominio = email.partition("@")
        if not local or "." not in dominio or " " in email:
            raise RequisicaoInvalida("O campo 'email' não é um e-mail válido.")
        return email

    @staticmethod
    def _hash(senha, campo):
        if not isinstance(senha, str) or not senha:
            raise RequisicaoInvalida(f"O campo '{campo}' deve ser um texto não vazio.")
        try:
            return hash_senha(senha)
        except ValueError as erro:
            raise RequisicaoInvalida(str(erro))
