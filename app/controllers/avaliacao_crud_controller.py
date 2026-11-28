"""Regras de negócio do CRUD de avaliações e da associação com questões (Stephanie).
As listagens ficam em avaliacao_listagem_controller.py (Murilo).
A camada de endpoints/permissões está em app/services/avaliacao_crud_service.py.
Os erros vêm de app/errors.py e são convertidos em JSON pelo handler global."""
import unicodedata
from datetime import date
from decimal import Decimal, InvalidOperation

from app.errors import (AcessoNegado, Conflito, NaoEncontrado, RegraDeNegocio,
                        RequisicaoInvalida)
from app.repositories.avaliacao_crud_repository import AvaliacaoCrudRepository

TIPOS_AVALIACAO = [
    "AV1", "AV1-SEGUNDA-CHAMADA", "AV1-ADAPTADA", "AV1-ADAPTADA-SEGUNDA-CHAMADA",
    "AV2", "AV2-SEGUNDA-CHAMADA", "AV2-ADAPTADA", "AV2-ADAPTADA-SEGUNDA-CHAMADA",
    "FINAL", "FINAL-SEGUNDA-CHAMADA", "FINAL-ADAPTADA", "FINAL-ADAPTADA-SEGUNDA-CHAMADA",
]
TIPO_MC = "MULTIPLA_ESCOLHA"
TIPO_ABERTA = "ABERTA"

# O enunciado não diz que a soma dos valores das questões deve ser igual ao
# valor da avaliação. Confirmar com o professor; se não valer, deixar False.
EXIGIR_SOMA_IGUAL_AO_VALOR = True

CAMPOS_OBRIGATORIOS = ["curso_id", "disciplina_id", "semestre", "docente",
                       "data_avaliacao", "data_elaboracao", "tipo", "valor_avaliacao",
                       "quantidade_questoes_multipla_escolha", "quantidade_questoes_abertas"]


def _norm(texto):
    """'Múltipla escolha' / 'multipla-escolha' -> 'MULTIPLA_ESCOLHA'"""
    s = unicodedata.normalize("NFKD", str(texto)).encode("ascii", "ignore").decode()
    return s.upper().strip().replace(" ", "_").replace("-", "_")


class AvaliacaoCrudController:
    """`usuario` é um dict com ao menos {"id": int, "tipo": "admin" | "autor"}."""

    def __init__(self):
        self.repo = AvaliacaoCrudRepository()

    # ------------------------------------------------------------ CRUD
    def criar(self, dados, usuario):
        campos = self._validar(dados)
        if not self._eh_admin(usuario) and \
                not self.repo.usuario_associado_a_disciplina(usuario["id"], campos["disciplina_id"]):
            raise AcessoNegado("Você não está associado a esta disciplina")
        novo_id = self.repo.salvar({**campos, "autor_id": usuario["id"]})
        return self.repo.obter_por_id(novo_id)

    def obter(self, id, usuario):
        avaliacao = self._buscar(id)
        self._checar_dono_ou_admin(avaliacao, usuario)
        return {**avaliacao, "questoes": self.repo.obter_questoes(id)}

    def atualizar(self, id, dados, usuario):
        avaliacao = self._buscar(id)
        self._checar_dono_ou_admin(avaliacao, usuario)
        campos = self._validar(dados)

        # Com questões já associadas, mudar quantidades/valor/disciplina quebraria a composição
        if self.repo.possui_questoes(id):
            mudou = (campos["quantidade_questoes_multipla_escolha"] != avaliacao["quantidade_questoes_multipla_escolha"]
                     or campos["quantidade_questoes_abertas"] != avaliacao["quantidade_questoes_abertas"]
                     or campos["valor_avaliacao"] != avaliacao["valor_avaliacao"]
                     or campos["disciplina_id"] != avaliacao["disciplina_id"])
            if mudou:
                raise Conflito(
                    "A avaliação já possui questões associadas. Remova a associação "
                    "(DELETE /avaliacoes/<id>/questoes) antes de alterar quantidades, "
                    "valor ou disciplina")

        self.repo.atualizar(id, campos)
        return self.repo.obter_por_id(id)

    def remover(self, id, usuario):
        avaliacao = self._buscar(id)
        self._checar_dono_ou_admin(avaliacao, usuario)
        self.repo.remover(id)

    # ------------------------------------------- associação com questões
    def associar_questoes(self, id, dados, usuario):
        """Corpo: {"multipla_escolha":[{"questao_id":1,"valor_questao":2.0}], "abertas":[...]}
        Substitui toda a composição da avaliação."""
        avaliacao = self._buscar(id)
        self._checar_dono_ou_admin(avaliacao, usuario)

        if not isinstance(dados, dict):
            raise RequisicaoInvalida("O corpo da requisição deve ser um JSON válido")
        multipla = dados.get("multipla_escolha", [])
        abertas = dados.get("abertas", [])
        if not isinstance(multipla, list) or not isinstance(abertas, list):
            raise RequisicaoInvalida("'multipla_escolha' e 'abertas' devem ser listas")

        # 1) quantidade informada na avaliação
        if len(multipla) != avaliacao["quantidade_questoes_multipla_escolha"]:
            raise RegraDeNegocio(
                f"A avaliação exige {avaliacao['quantidade_questoes_multipla_escolha']} questão(ões) de múltipla "
                f"escolha; foram informadas {len(multipla)}")
        if len(abertas) != avaliacao["quantidade_questoes_abertas"]:
            raise RegraDeNegocio(
                f"A avaliação exige {avaliacao['quantidade_questoes_abertas']} questão(ões) aberta(s); "
                f"foram informadas {len(abertas)}")

        # 2) formato de cada item e valor de cada questão
        itens = []   # (questao_id, valor, tipo_esperado)
        for lista, tipo in ((multipla, TIPO_MC), (abertas, TIPO_ABERTA)):
            for item in lista:
                if not isinstance(item, dict) or "questao_id" not in item or "valor_questao" not in item:
                    raise RequisicaoInvalida("Cada item deve ter 'questao_id' e 'valor_questao'")
                questao_id = self._inteiro(item["questao_id"], "questao_id", 1)
                itens.append((questao_id, self._decimal(item["valor_questao"], "valor_questao"), tipo))

        ids = [i[0] for i in itens]
        if len(ids) != len(set(ids)):
            raise RegraDeNegocio("Há questões repetidas na composição da avaliação")

        # 3) questões existem, são da disciplina da avaliação e do tipo correto
        questoes = self.repo.obter_questoes_por_ids(ids)
        for questao_id, _, tipo in itens:
            if questao_id not in questoes:
                raise NaoEncontrado(f"Questão com id {questao_id} não encontrada")
            q = questoes[questao_id]
            if q["disciplina_id"] != avaliacao["disciplina_id"]:
                raise RegraDeNegocio(f"A questão {questao_id} não pertence à disciplina da avaliação")
            if _norm(q["tipo"]) != tipo:
                raise RegraDeNegocio(
                    f"A questão {questao_id} é do tipo {q['tipo']}, mas foi enviada na lista "
                    f"de {'múltipla escolha' if tipo == TIPO_MC else 'abertas'}")

        # 4) soma dos valores = valor da avaliação
        if EXIGIR_SOMA_IGUAL_AO_VALOR:
            soma = sum((i[1] for i in itens), Decimal("0"))
            if soma != Decimal(str(avaliacao["valor_avaliacao"])):
                raise RegraDeNegocio(
                    f"A soma dos valores das questões ({soma}) deve ser igual ao valor da "
                    f"avaliação ({avaliacao['valor_avaliacao']})")

        self.repo.substituir_questoes(id, [(qid, float(valor)) for qid, valor, _ in itens])
        return {**avaliacao, "questoes": self.repo.obter_questoes(id)}

    def limpar_questoes(self, id, usuario):
        avaliacao = self._buscar(id)
        self._checar_dono_ou_admin(avaliacao, usuario)
        self.repo.remover_questoes(id)

    # --------------------------------------------------------- auxiliares
    def _eh_admin(self, usuario):
        return str(usuario["tipo"]).lower() == "admin"

    def _buscar(self, id):
        avaliacao = self.repo.obter_por_id(id)
        if avaliacao is None:
            raise NaoEncontrado(f"Avaliação com id {id} não encontrada")
        return avaliacao

    def _checar_dono_ou_admin(self, avaliacao, usuario):
        if not self._eh_admin(usuario) and avaliacao["autor_id"] != usuario["id"]:
            raise AcessoNegado("Apenas o autor da avaliação ou um admin pode realizar esta operação")

    def _inteiro(self, valor, campo, minimo=0):
        if isinstance(valor, bool) or not isinstance(valor, int) or valor < minimo:
            raise RequisicaoInvalida(f"'{campo}' deve ser um inteiro maior ou igual a {minimo}")
        return valor

    def _decimal(self, valor, campo):
        try:
            numero = Decimal(str(valor))
        except InvalidOperation:
            raise RequisicaoInvalida(f"'{campo}' deve ser numérico")
        if not numero.is_finite() or numero <= 0:
            raise RequisicaoInvalida(f"'{campo}' deve ser um número maior que zero")
        return numero

    def _data(self, valor, campo):
        try:
            return date.fromisoformat(valor).isoformat()
        except (ValueError, TypeError):
            raise RequisicaoInvalida(f"'{campo}' deve estar no formato AAAA-MM-DD")

    def _validar(self, dados):
        if not isinstance(dados, dict):
            raise RequisicaoInvalida("O corpo da requisição deve ser um JSON válido")
        faltando = [c for c in CAMPOS_OBRIGATORIOS if c not in dados or dados[c] in (None, "")]
        if faltando:
            raise RequisicaoInvalida("Faltando campos obrigatórios: " + ", ".join(faltando))
        if dados["tipo"] not in TIPOS_AVALIACAO:
            raise RequisicaoInvalida("'tipo' inválido. Valores aceitos: " + ", ".join(TIPOS_AVALIACAO))

        curso_id = self._inteiro(dados["curso_id"], "curso_id", 1)
        disciplina_id = self._inteiro(dados["disciplina_id"], "disciplina_id", 1)
        qtd_mc = self._inteiro(dados["quantidade_questoes_multipla_escolha"], "quantidade_questoes_multipla_escolha")
        qtd_ab = self._inteiro(dados["quantidade_questoes_abertas"], "quantidade_questoes_abertas")
        if qtd_mc + qtd_ab == 0:
            raise RequisicaoInvalida("A avaliação precisa ter ao menos uma questão")

        if not self.repo.curso_existe(curso_id):
            raise NaoEncontrado(f"Curso com id {curso_id} não encontrado")
        disciplina = self.repo.obter_disciplina(disciplina_id)
        if disciplina is None:
            raise NaoEncontrado(f"Disciplina com id {disciplina_id} não encontrada")
        if disciplina["curso_id"] != curso_id:
            raise RegraDeNegocio("A disciplina informada não pertence ao curso informado")

        return {
            "curso_id": curso_id,
            "disciplina_id": disciplina_id,
            "semestre": str(dados["semestre"]),
            "docente": str(dados["docente"]),
            "data_avaliacao": self._data(dados["data_avaliacao"], "data_avaliacao"),
            "data_elaboracao": self._data(dados["data_elaboracao"], "data_elaboracao"),
            "tipo": dados["tipo"],
            "valor_avaliacao": float(self._decimal(dados["valor_avaliacao"], "valor_avaliacao")),
            "quantidade_questoes_multipla_escolha": qtd_mc,
            "quantidade_questoes_abertas": qtd_ab,
        }
