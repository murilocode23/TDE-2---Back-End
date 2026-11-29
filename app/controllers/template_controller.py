"""
Regras de negócio dos TEMPLATES de geração de PDF (módulo da Açucena).

- Template = id, nome e nome do arquivo (HTML/Jinja2 dentro da pasta TEMPLATES_DIR).
- Só ADMIN inclui, altera e remove (checado na camada de serviços).
- Qualquer usuário logado lista/consulta (o autor escolhe o template ao gerar o PDF).
- O admin pode mandar o texto do template em "conteudo": o arquivo é gravado na pasta
  de templates. Sem "conteudo", o arquivo informado já precisa existir na pasta.
"""
import re
from pathlib import Path

from flask import current_app
from jinja2 import TemplateSyntaxError
from jinja2.sandbox import SandboxedEnvironment

from app.errors import NaoEncontrado, RegraDeNegocio, RequisicaoInvalida
from app.models.template import Template
from app.repositories.template_repository import TemplateRepository
from app.utils.pagination import serializar_pagina

NOME_ARQUIVO_VALIDO = re.compile(r"^[\w\-]+(\.[\w\-]+)*\.html$", re.UNICODE)
TAMANHO_MAXIMO_CONTEUDO = 200_000


def caminho_do_arquivo(nome_arquivo):
    """Resolve o arquivo SEMPRE dentro da pasta de templates (sem path traversal)."""
    pasta = Path(current_app.config["TEMPLATES_DIR"]).resolve()
    caminho = (pasta / nome_arquivo).resolve()
    if caminho.parent != pasta:
        raise RequisicaoInvalida("Nome de arquivo inválido.")
    return caminho


class TemplateController:
    def __init__(self):
        self.templates = TemplateRepository()

    def listar(self, page, per_page):
        return serializar_pagina(self.templates.listar_paginado(page, per_page))

    def obter(self, template_id):
        return self.buscar(template_id).to_dict()

    def criar(self, dados):
        nome, arquivo = self._validar(dados)
        return self.templates.salvar(Template(nome=nome, nome_arquivo=arquivo)).to_dict()

    def atualizar(self, template_id, dados):
        template = self.buscar(template_id)
        template.nome, template.nome_arquivo = self._validar(dados)
        return self.templates.salvar(template).to_dict()

    def remover(self, template_id):
        self.templates.remover(self.buscar(template_id))

    def buscar(self, template_id):
        template = self.templates.buscar_por_id(template_id)
        if template is None:
            raise NaoEncontrado("Template não encontrado")
        return template

    # ------------------------------------------------------------ auxiliares
    def _validar(self, dados):
        nome = dados.get("nome")
        if not isinstance(nome, str) or not nome.strip() or len(nome.strip()) > 100:
            raise RequisicaoInvalida("O campo 'nome' deve ser um texto de 1 a 100 caracteres.")

        arquivo = dados.get("nome_arquivo")
        if not isinstance(arquivo, str) or not NOME_ARQUIVO_VALIDO.match(arquivo) or len(arquivo) > 255:
            raise RequisicaoInvalida(
                "O campo 'nome_arquivo' deve ser apenas o nome de um arquivo .html (ex.: prova.html).")
        caminho = caminho_do_arquivo(arquivo)

        conteudo = dados.get("conteudo")
        if conteudo is not None:
            if not isinstance(conteudo, str) or not conteudo.strip() or len(conteudo) > TAMANHO_MAXIMO_CONTEUDO:
                raise RequisicaoInvalida("O campo 'conteudo' deve ser um texto HTML não vazio (até 200 mil caracteres).")
            try:
                SandboxedEnvironment().parse(conteudo)
            except TemplateSyntaxError as erro:
                raise RequisicaoInvalida(f"Template inválido (linha {erro.lineno}): {erro.message}")
            caminho.parent.mkdir(parents=True, exist_ok=True)
            caminho.write_text(conteudo, encoding="utf-8")
        elif not caminho.is_file():
            raise RegraDeNegocio(
                f"O arquivo '{arquivo}' não existe na pasta de templates. Envie o texto em 'conteudo' "
                "ou coloque o arquivo na pasta.")
        return nome.strip(), arquivo
