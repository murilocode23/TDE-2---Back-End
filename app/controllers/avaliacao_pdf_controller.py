"""
Geração do PDF de uma avaliação a partir de um TEMPLATE (módulo da Açucena).

- Só o AUTOR da avaliação gera o PDF.
- O template (cadastrado previamente) é escolhido no momento da geração.
- A avaliação precisa estar completa (todas as questões associadas).
- O arquivo do template é HTML com sintaxe Jinja2, renderizado em modo sandbox e com
  escape automático; depois é convertido em PDF. O gabarito (opção correta) NÃO vai para o PDF.
"""
from io import BytesIO

from jinja2.sandbox import SandboxedEnvironment
from xhtml2pdf import pisa

from app.controllers.template_controller import TemplateController, caminho_do_arquivo
from app.errors import AcessoNegado, NaoEncontrado, RegraDeNegocio, RequisicaoInvalida
from app.extensions import db
from app.models.avaliacao import Avaliacao

TIPO_MULTIPLA = "múltipla escolha"
LETRAS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"


def _data(valor):
    return valor.strftime("%d/%m/%Y") if valor else ""


def _numero(valor):
    return f"{valor:g}"


class AvaliacaoPdfController:
    def __init__(self):
        self.templates = TemplateController()

    def gerar(self, usuario, avaliacao_id, template_id_bruto):
        avaliacao = db.session.get(Avaliacao, avaliacao_id)
        if avaliacao is None:
            raise NaoEncontrado("Avaliação não encontrada")
        if avaliacao.autor_id != usuario.id:
            raise AcessoNegado("Apenas o autor da avaliação pode gerar o PDF.")

        try:
            template_id = int(template_id_bruto)
        except (TypeError, ValueError):
            raise RequisicaoInvalida("Informe o template na URL: ?template_id=<id>")
        template = self.templates.buscar(template_id)

        contexto = self._contexto(avaliacao)
        caminho = caminho_do_arquivo(template.nome_arquivo)
        if not caminho.is_file():
            raise RegraDeNegocio(f"O arquivo do template '{template.nome_arquivo}' não foi encontrado no servidor.")

        ambiente = SandboxedEnvironment(autoescape=True)
        html = ambiente.from_string(caminho.read_text(encoding="utf-8")).render(**contexto)

        saida = BytesIO()
        resultado = pisa.CreatePDF(html, dest=saida, encoding="utf-8")
        if resultado.err:
            raise RuntimeError("Falha ao converter o template em PDF")
        return saida.getvalue(), f"avaliacao_{avaliacao.id}.pdf"

    # ------------------------------------------------------------ auxiliares
    def _contexto(self, avaliacao):
        esperado = avaliacao.quantidade_questoes_multipla_escolha + avaliacao.quantidade_questoes_abertas
        if len(avaliacao.questoes) != esperado:
            raise RegraDeNegocio(
                "A avaliação ainda não está completa: associe as questões (PUT /avaliacoes/<id>/questoes) "
                "antes de gerar o PDF.")

        itens = [self._questao(aq) for aq in sorted(avaliacao.questoes, key=lambda a: a.id)]
        multipla = [q for q in itens if q["tipo"] == TIPO_MULTIPLA]
        abertas = [q for q in itens if q["tipo"] != TIPO_MULTIPLA]
        for numero, questao in enumerate(multipla + abertas, start=1):
            questao["numero"] = numero

        return {
            "avaliacao": {
                "id": avaliacao.id,
                "curso": avaliacao.curso.nome,
                "disciplina": avaliacao.disciplina.nome,
                "semestre": avaliacao.semestre,
                "docente": avaliacao.docente,
                "data_avaliacao": _data(avaliacao.data_avaliacao),
                "data_elaboracao": _data(avaliacao.data_elaboracao),
                "tipo": avaliacao.tipo,
                "valor": _numero(avaliacao.valor_avaliacao),
                "autor": avaliacao.autor.nome,
            },
            "questoes": multipla + abertas,
            "questoes_multipla_escolha": multipla,
            "questoes_abertas": abertas,
        }

    @staticmethod
    def _questao(associacao):
        questao = associacao.questao
        return {
            "id": questao.id,
            "tipo": questao.tipo,
            "nivel_dificuldade": questao.nivel_dificuldade,
            "descricao": questao.descricao,
            "valor": _numero(associacao.valor_questao),
            "opcoes": [{"letra": LETRAS[i], "descricao": o.descricao} for i, o in enumerate(questao.opcoes)],
        }
