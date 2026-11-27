"""
Regras de negócio das QUESTÕES (módulo do Felipe).

Regras do enunciado aplicadas aqui:
- só usuário do tipo AUTOR cadastra questão (checado na camada de serviços);
- só quem está ASSOCIADO à disciplina cria questão para ela;
- só o AUTOR da questão ou um ADMIN altera ou apaga;
- só apaga se a questão NÃO foi usada em nenhuma avaliação;
- listagem por disciplina: só usuário associado à disciplina.
"""
from app.errors import AcessoNegado, Conflito, NaoEncontrado, RegraDeNegocio, RequisicaoInvalida
from app.models.questao import OpcaoQuestao, Questao
from app.repositories.associacao_repository import AssociacaoRepository
from app.repositories.disciplina_repository import DisciplinaRepository
from app.repositories.questao_repository import QuestaoRepository
from app.utils.pagination import serializar_pagina
from app.utils.texto import normalizar_opcao

TIPO_ABERTA, TIPO_MULTIPLA = Questao.TIPOS
MINIMO_OPCOES = 2


class QuestaoController:
    def __init__(self):
        self.questoes = QuestaoRepository()
        self.disciplinas = DisciplinaRepository()
        self.associacoes = AssociacaoRepository()

    # ------------------------------------------------------------ casos de uso
    def criar(self, autor, dados):
        disciplina_id = self._inteiro(dados.get("disciplina_id"), "disciplina_id")
        self._exigir_disciplina(disciplina_id)
        if not self.associacoes.usuario_associado_a_disciplina(autor.id, disciplina_id):
            raise AcessoNegado("Você precisa estar associado à disciplina para elaborar questões para ela.")

        campos = self._validar_campos(dados)
        questao = Questao(
            descricao=campos["descricao"],
            tipo=campos["tipo"],
            nivel_dificuldade=campos["nivel_dificuldade"],
            disciplina_id=disciplina_id,
            autor_id=autor.id,
        )
        questao.opcoes = campos["opcoes"]
        self.questoes.salvar(questao)
        return self.serializar(questao)

    def atualizar(self, usuario_logado, questao_id, dados):
        questao = self._buscar(questao_id)
        self._exigir_autor_ou_admin(usuario_logado, questao, "alterar")

        if "disciplina_id" in dados and dados["disciplina_id"] != questao.disciplina_id:
            raise RegraDeNegocio("A disciplina de uma questão não pode ser alterada. Crie uma nova questão.")

        campos = self._validar_campos(dados)
        questao.descricao = campos["descricao"]
        questao.tipo = campos["tipo"]
        questao.nivel_dificuldade = campos["nivel_dificuldade"]
        questao.opcoes = campos["opcoes"]  # substitui as opções antigas
        self.questoes.salvar(questao)
        return self.serializar(questao)

    def remover(self, usuario_logado, questao_id):
        questao = self._buscar(questao_id)
        self._exigir_autor_ou_admin(usuario_logado, questao, "remover")
        if self.questoes.esta_em_uso(questao.id):
            raise Conflito("Não é possível remover: a questão já foi utilizada em uma ou mais avaliações.")
        self.questoes.remover(questao)

    def listar_por_disciplina(self, usuario_logado, disciplina_id, page, per_page):
        self._exigir_disciplina(disciplina_id)
        if not self.associacoes.usuario_associado_a_disciplina(usuario_logado.id, disciplina_id):
            raise AcessoNegado("Apenas usuários associados à disciplina podem listar as suas questões.")
        pagina = self.questoes.listar_por_disciplina(disciplina_id, page, per_page)
        return serializar_pagina(pagina, self.serializar)

    # ------------------------------------------------------------ serialização
    @staticmethod
    def serializar(questao):
        dados = questao.to_dict()
        dados["quantidade_opcoes"] = len(dados["opcoes"])
        return dados

    # ------------------------------------------------------------ auxiliares
    def _buscar(self, questao_id):
        questao = self.questoes.buscar_por_id(questao_id)
        if questao is None:
            raise NaoEncontrado("Questão não encontrada")
        return questao

    def _exigir_disciplina(self, disciplina_id):
        if self.disciplinas.buscar_por_id(disciplina_id) is None:
            raise NaoEncontrado("Disciplina não encontrada")

    @staticmethod
    def _exigir_autor_ou_admin(usuario, questao, acao):
        if not (usuario.eh_admin() or questao.autor_id == usuario.id):
            raise AcessoNegado(f"Apenas o autor da questão ou um administrador pode {acao} a questão.")

    @staticmethod
    def _inteiro(valor, campo):
        if isinstance(valor, bool) or not isinstance(valor, int):
            raise RequisicaoInvalida(f"O campo '{campo}' deve ser um número inteiro.")
        return valor

    def _validar_campos(self, dados):
        descricao = dados.get("descricao")
        if not isinstance(descricao, str) or not descricao.strip():
            raise RequisicaoInvalida("O campo 'descricao' deve ser um texto não vazio.")

        tipo = normalizar_opcao(dados.get("tipo"), Questao.TIPOS)
        if tipo is None:
            raise RequisicaoInvalida(f"Campo 'tipo' inválido. Valores aceitos: {', '.join(Questao.TIPOS)}.")

        nivel = normalizar_opcao(dados.get("nivel_dificuldade"), Questao.NIVEIS_DIFICULDADE)
        if nivel is None:
            raise RequisicaoInvalida(
                f"Campo 'nivel_dificuldade' inválido. Valores aceitos: {', '.join(Questao.NIVEIS_DIFICULDADE)}."
            )

        return {
            "descricao": descricao.strip(),
            "tipo": tipo,
            "nivel_dificuldade": nivel,
            "opcoes": self._montar_opcoes(tipo, dados.get("opcoes")),
        }

    @staticmethod
    def _montar_opcoes(tipo, bruto):
        if tipo == TIPO_ABERTA:
            if bruto:
                raise RegraDeNegocio("Questões abertas não possuem opções de marcação.")
            return []

        if not isinstance(bruto, list):
            raise RequisicaoInvalida(
                "Questões de múltipla escolha exigem o campo 'opcoes': lista de {\"descricao\": \"...\", \"correta\": true/false}."
            )

        opcoes = []
        for posicao, item in enumerate(bruto, start=1):
            valida = (
                isinstance(item, dict)
                and isinstance(item.get("descricao"), str)
                and item["descricao"].strip()
                and isinstance(item.get("correta"), bool)
            )
            if not valida:
                raise RequisicaoInvalida(f"A opção {posicao} deve ter 'descricao' (texto) e 'correta' (true/false).")
            opcoes.append(OpcaoQuestao(descricao=item["descricao"].strip(), correta=item["correta"]))

        if len(opcoes) < MINIMO_OPCOES:
            raise RegraDeNegocio(f"Questões de múltipla escolha precisam de pelo menos {MINIMO_OPCOES} opções.")
        if sum(1 for opcao in opcoes if opcao.correta) != 1:
            raise RegraDeNegocio("Questões de múltipla escolha precisam ter exatamente uma opção correta.")
        return opcoes
