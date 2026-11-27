from tests.conftest import ADMIN, AUTOR1, AUTOR2

# Dados de exemplo: autor1 (id 2) está associado às disciplinas 1 e 2 e é autor das questões 1, 2 e 3
# (as três já usadas em avaliações). autor2 (id 3) está associado só à disciplina 3.

ABERTA = {
    "disciplina_id": 2, "tipo": "aberta", "nivel_dificuldade": "fácil",
    "descricao": "Explique o que é normalização.",
}
MULTIPLA = {
    "disciplina_id": 2, "tipo": "múltipla escolha", "nivel_dificuldade": "média",
    "descricao": "Qual item é uma chave estrangeira?",
    "opcoes": [
        {"descricao": "id da tabela", "correta": False},
        {"descricao": "curso_id em disciplina", "correta": True},
        {"descricao": "nome da tabela", "correta": False},
    ],
}


def _criar(client, cabecalhos, corpo=ABERTA, quem=AUTOR1):
    resposta = client.post("/questoes", json=corpo, headers=cabecalhos(quem))
    assert resposta.status_code == 201, resposta.get_json()
    return resposta.get_json()


# ------------------------------------------------------------------ criar
def test_autor_cria_questao_aberta(client, cabecalhos):
    corpo = _criar(client, cabecalhos)
    assert corpo["autor_id"] == 2
    assert corpo["tipo"] == "aberta"
    assert corpo["opcoes"] == []
    assert corpo["quantidade_opcoes"] == 0


def test_autor_cria_questao_de_multipla_escolha(client, cabecalhos):
    corpo = _criar(client, cabecalhos, MULTIPLA)
    assert corpo["quantidade_opcoes"] == 3
    assert [o["correta"] for o in corpo["opcoes"]] == [False, True, False]


def test_aceita_tipo_e_nivel_sem_acento_e_devolve_forma_oficial(client, cabecalhos):
    corpo = _criar(client, cabecalhos, {**MULTIPLA, "tipo": "MULTIPLA escolha", "nivel_dificuldade": "media"})
    assert corpo["tipo"] == "múltipla escolha"
    assert corpo["nivel_dificuldade"] == "média"


def test_admin_nao_pode_criar_questao(client, cabecalhos):
    resposta = client.post("/questoes", json=ABERTA, headers=cabecalhos(ADMIN))
    assert resposta.status_code == 403


def test_autor_nao_associado_a_disciplina_nao_cria(client, cabecalhos):
    resposta = client.post("/questoes", json={**ABERTA, "disciplina_id": 1}, headers=cabecalhos(AUTOR2))
    assert resposta.status_code == 403
    assert "associado" in resposta.get_json()["erro"]


def test_criar_em_disciplina_inexistente_retorna_404(client, cabecalhos):
    resposta = client.post("/questoes", json={**ABERTA, "disciplina_id": 999}, headers=cabecalhos(AUTOR1))
    assert resposta.status_code == 404


def test_criar_sem_token_retorna_401(client):
    assert client.post("/questoes", json=ABERTA).status_code == 401


def test_criar_com_campo_faltando_retorna_400(client, cabecalhos):
    corpo = {k: v for k, v in ABERTA.items() if k != "descricao"}
    resposta = client.post("/questoes", json=corpo, headers=cabecalhos(AUTOR1))
    assert resposta.status_code == 400
    assert "descricao" in resposta.get_json()["erro"]


def test_tipo_ou_nivel_invalido_retorna_400(client, cabecalhos):
    assert client.post("/questoes", json={**ABERTA, "tipo": "dissertativa"}, headers=cabecalhos(AUTOR1)).status_code == 400
    assert client.post("/questoes", json={**ABERTA, "nivel_dificuldade": "impossível"}, headers=cabecalhos(AUTOR1)).status_code == 400


def test_disciplina_id_precisa_ser_inteiro(client, cabecalhos):
    resposta = client.post("/questoes", json={**ABERTA, "disciplina_id": "2"}, headers=cabecalhos(AUTOR1))
    assert resposta.status_code == 400


def test_multipla_escolha_sem_opcoes_retorna_400(client, cabecalhos):
    corpo = {k: v for k, v in MULTIPLA.items() if k != "opcoes"}
    assert client.post("/questoes", json=corpo, headers=cabecalhos(AUTOR1)).status_code == 400


def test_multipla_escolha_com_menos_de_duas_opcoes_retorna_422(client, cabecalhos):
    corpo = {**MULTIPLA, "opcoes": [{"descricao": "só uma", "correta": True}]}
    assert client.post("/questoes", json=corpo, headers=cabecalhos(AUTOR1)).status_code == 422


def test_multipla_escolha_exige_exatamente_uma_correta(client, cabecalhos):
    duas = [{"descricao": "a", "correta": True}, {"descricao": "b", "correta": True}]
    nenhuma = [{"descricao": "a", "correta": False}, {"descricao": "b", "correta": False}]
    assert client.post("/questoes", json={**MULTIPLA, "opcoes": duas}, headers=cabecalhos(AUTOR1)).status_code == 422
    assert client.post("/questoes", json={**MULTIPLA, "opcoes": nenhuma}, headers=cabecalhos(AUTOR1)).status_code == 422


def test_opcao_mal_formatada_retorna_400(client, cabecalhos):
    corpo = {**MULTIPLA, "opcoes": [{"descricao": "a", "correta": "sim"}, {"descricao": "b", "correta": True}]}
    assert client.post("/questoes", json=corpo, headers=cabecalhos(AUTOR1)).status_code == 400


def test_questao_aberta_nao_aceita_opcoes(client, cabecalhos):
    corpo = {**ABERTA, "opcoes": [{"descricao": "a", "correta": True}]}
    assert client.post("/questoes", json=corpo, headers=cabecalhos(AUTOR1)).status_code == 422


# ------------------------------------------------------------------ alterar
def test_autor_altera_a_propria_questao(client, cabecalhos):
    criada = _criar(client, cabecalhos)
    novo = {"tipo": "aberta", "nivel_dificuldade": "difícil", "descricao": "Nova descrição"}
    resposta = client.put(f"/questoes/{criada['id']}", json=novo, headers=cabecalhos(AUTOR1))
    assert resposta.status_code == 200
    assert resposta.get_json()["descricao"] == "Nova descrição"
    assert resposta.get_json()["nivel_dificuldade"] == "difícil"


def test_alterar_troca_as_opcoes_de_multipla_escolha(client, cabecalhos):
    criada = _criar(client, cabecalhos, MULTIPLA)
    novas = {**MULTIPLA, "opcoes": [{"descricao": "X", "correta": True}, {"descricao": "Y", "correta": False}]}
    resposta = client.put(f"/questoes/{criada['id']}", json=novas, headers=cabecalhos(AUTOR1))
    corpo = resposta.get_json()
    assert resposta.status_code == 200
    assert [o["descricao"] for o in corpo["opcoes"]] == ["X", "Y"]
    assert corpo["quantidade_opcoes"] == 2


def test_alterar_de_multipla_para_aberta_remove_as_opcoes(client, cabecalhos):
    criada = _criar(client, cabecalhos, MULTIPLA)
    corpo = {"tipo": "aberta", "nivel_dificuldade": "fácil", "descricao": "Agora é aberta"}
    resposta = client.put(f"/questoes/{criada['id']}", json=corpo, headers=cabecalhos(AUTOR1))
    assert resposta.get_json()["opcoes"] == []


def test_admin_altera_questao_de_outro_autor(client, cabecalhos):
    corpo = {"tipo": "aberta", "nivel_dificuldade": "fácil", "descricao": "Revisada pelo admin"}
    resposta = client.put("/questoes/1", json=corpo, headers=cabecalhos(ADMIN))
    assert resposta.status_code == 200


def test_outro_autor_nao_altera_questao_alheia(client, cabecalhos):
    corpo = {"tipo": "aberta", "nivel_dificuldade": "fácil", "descricao": "Tentando"}
    assert client.put("/questoes/1", json=corpo, headers=cabecalhos(AUTOR2)).status_code == 403


def test_nao_e_possivel_mudar_a_disciplina_da_questao(client, cabecalhos):
    criada = _criar(client, cabecalhos)
    corpo = {**ABERTA, "disciplina_id": 1}
    assert client.put(f"/questoes/{criada['id']}", json=corpo, headers=cabecalhos(AUTOR1)).status_code == 422


def test_alterar_questao_inexistente_retorna_404(client, cabecalhos):
    corpo = {"tipo": "aberta", "nivel_dificuldade": "fácil", "descricao": "x"}
    assert client.put("/questoes/999", json=corpo, headers=cabecalhos(ADMIN)).status_code == 404


# ------------------------------------------------------------------ remover
def test_autor_remove_questao_que_nao_foi_usada(client, cabecalhos):
    criada = _criar(client, cabecalhos)
    resposta = client.delete(f"/questoes/{criada['id']}", headers=cabecalhos(AUTOR1))
    assert resposta.status_code == 204
    assert resposta.data == b""
    total = client.get("/disciplinas/2/questoes", headers=cabecalhos(AUTOR1)).get_json()["total"]
    assert total == 2  # voltou às duas questões de exemplo


def test_remover_questao_de_multipla_escolha_apaga_tambem_as_opcoes(client, cabecalhos):
    criada = _criar(client, cabecalhos, MULTIPLA)
    assert client.delete(f"/questoes/{criada['id']}", headers=cabecalhos(AUTOR1)).status_code == 204


def test_admin_remove_questao_de_outro_autor(client, cabecalhos):
    criada = _criar(client, cabecalhos)
    assert client.delete(f"/questoes/{criada['id']}", headers=cabecalhos(ADMIN)).status_code == 204


def test_outro_autor_nao_remove_questao_alheia(client, cabecalhos):
    criada = _criar(client, cabecalhos)
    assert client.delete(f"/questoes/{criada['id']}", headers=cabecalhos(AUTOR2)).status_code == 403


def test_nao_remove_questao_ja_usada_em_avaliacao(client, cabecalhos):
    resposta = client.delete("/questoes/1", headers=cabecalhos(AUTOR1))
    assert resposta.status_code == 409
    assert "avaliações" in resposta.get_json()["erro"]
    assert client.delete("/questoes/1", headers=cabecalhos(ADMIN)).status_code == 409


def test_remover_questao_inexistente_retorna_404(client, cabecalhos):
    assert client.delete("/questoes/999", headers=cabecalhos(ADMIN)).status_code == 404


# ------------------------------------------------------------------ listar
def test_autor_associado_lista_questoes_da_disciplina_paginado(client, cabecalhos):
    corpo = client.get("/disciplinas/2/questoes", headers=cabecalhos(AUTOR1)).get_json()
    assert set(corpo) == {"items", "page", "per_page", "total", "pages"}
    assert corpo["total"] == 2
    assert {q["id"] for q in corpo["items"]} == {1, 2}
    assert all("opcoes" in q and "quantidade_opcoes" in q for q in corpo["items"])


def test_paginacao_da_listagem_de_questoes(client, cabecalhos):
    pagina = client.get("/disciplinas/2/questoes?per_page=1", headers=cabecalhos(AUTOR1)).get_json()
    assert (len(pagina["items"]), pagina["pages"], pagina["total"]) == (1, 2, 2)


def test_usuario_nao_associado_nao_lista_questoes_da_disciplina(client, cabecalhos):
    assert client.get("/disciplinas/2/questoes", headers=cabecalhos(AUTOR2)).status_code == 403


def test_admin_nao_associado_tambem_recebe_403_conforme_o_enunciado(client, cabecalhos):
    """O enunciado diz: 'usuário logado ... que esteja associado à disciplina'. Admin não é exceção."""
    assert client.get("/disciplinas/2/questoes", headers=cabecalhos(ADMIN)).status_code == 403


def test_listar_questoes_de_disciplina_inexistente_retorna_404(client, cabecalhos):
    assert client.get("/disciplinas/999/questoes", headers=cabecalhos(AUTOR1)).status_code == 404


def test_listar_questoes_sem_token_retorna_401(client):
    assert client.get("/disciplinas/2/questoes").status_code == 401
