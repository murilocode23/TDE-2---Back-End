import copy

from tests.conftest import ADMIN, AUTOR1, AUTOR2

# disciplina 2 (curso 1): questão 1 = aberta, questão 2 = múltipla escolha. autor1 está associado a ela.
NOVA = {
    "curso_id": 1, "disciplina_id": 2, "semestre": "2026.2", "docente": "Carlos Oliveira",
    "data_avaliacao": "2026-12-10", "data_elaboracao": "2026-11-20", "tipo": "AV2",
    "valor_avaliacao": 10, "quantidade_questoes_multipla_escolha": 1, "quantidade_questoes_abertas": 1,
}
COMPOSICAO = {"multipla_escolha": [{"questao_id": 2, "valor_questao": 6}], "abertas": [{"questao_id": 1, "valor_questao": 4}]}


def _criar(client, headers, **alteracoes):
    return client.post("/avaliacoes", json={**NOVA, **alteracoes}, headers=headers)


def test_autor_associado_cria_avaliacao(client, cabecalhos):
    resposta = _criar(client, cabecalhos(AUTOR1))
    corpo = resposta.get_json()
    assert resposta.status_code == 201
    assert corpo["autor_id"] == 2 and corpo["tipo"] == "AV2" and corpo["id"] > 2


def test_admin_cria_avaliacao_em_qualquer_disciplina(client, cabecalhos):
    assert _criar(client, cabecalhos(ADMIN)).status_code == 201


def test_autor_nao_associado_a_disciplina_nao_cria(client, cabecalhos):
    assert _criar(client, cabecalhos(AUTOR2)).status_code == 403


def test_criar_valida_campos(client, cabecalhos):
    h = cabecalhos(AUTOR1)
    assert _criar(client, h, tipo="AV9").status_code == 400
    assert _criar(client, h, data_avaliacao="10/12/2026").status_code == 400
    assert _criar(client, h, valor_avaliacao=0).status_code == 400
    assert _criar(client, h, quantidade_questoes_multipla_escolha=0, quantidade_questoes_abertas=0).status_code == 400
    assert _criar(client, h, curso_id=999).status_code == 404
    assert _criar(client, h, disciplina_id=999).status_code == 404
    assert _criar(client, h, curso_id=2).status_code == 422   # disciplina 2 não é do curso 2
    sem_docente = {k: v for k, v in NOVA.items() if k != "docente"}
    assert client.post("/avaliacoes", json=sem_docente, headers=h).status_code == 400


def test_so_dono_ou_admin_consulta_avaliacao(client, cabecalhos):
    corpo = client.get("/avaliacoes/1", headers=cabecalhos(AUTOR1)).get_json()
    assert corpo["id"] == 1 and len(corpo["questoes"]) == 2
    assert client.get("/avaliacoes/1", headers=cabecalhos(ADMIN)).status_code == 200
    assert client.get("/avaliacoes/1", headers=cabecalhos(AUTOR2)).status_code == 403
    assert client.get("/avaliacoes/999", headers=cabecalhos(ADMIN)).status_code == 404


def test_dono_atualiza_avaliacao(client, cabecalhos):
    h = cabecalhos(AUTOR1)
    id_ = _criar(client, h).get_json()["id"]
    resposta = client.put(f"/avaliacoes/{id_}", json={**NOVA, "docente": "Outro Docente", "tipo": "FINAL"}, headers=h)
    assert resposta.status_code == 200
    assert resposta.get_json()["docente"] == "Outro Docente" and resposta.get_json()["tipo"] == "FINAL"


def test_outro_autor_nao_atualiza_nem_remove_mas_admin_sim(client, cabecalhos):
    assert client.put("/avaliacoes/1", json=NOVA, headers=cabecalhos(AUTOR2)).status_code == 403
    assert client.delete("/avaliacoes/1", headers=cabecalhos(AUTOR2)).status_code == 403
    assert client.put("/avaliacoes/1", json={**NOVA, "valor_avaliacao": 10}, headers=cabecalhos(ADMIN)).status_code == 200
    assert client.delete("/avaliacoes/1", headers=cabecalhos(ADMIN)).status_code == 204


def test_nao_altera_composicao_com_questoes_associadas(client, cabecalhos):
    h = cabecalhos(AUTOR1)
    resposta = client.put("/avaliacoes/1", json={**NOVA, "valor_avaliacao": 20}, headers=h)
    assert resposta.status_code == 409
    # campos que não afetam a composição podem mudar
    assert client.put("/avaliacoes/1", json={**NOVA, "semestre": "2027.1"}, headers=h).status_code == 200


def test_dono_remove_avaliacao_e_suas_associacoes(client, cabecalhos):
    h = cabecalhos(AUTOR1)
    assert client.delete("/avaliacoes/1", headers=h).status_code == 204
    assert client.get("/avaliacoes/1", headers=h).status_code == 404
    assert client.delete("/avaliacoes/1", headers=h).status_code == 404


def test_associa_questoes_a_avaliacao(client, cabecalhos):
    h = cabecalhos(AUTOR1)
    id_ = _criar(client, h).get_json()["id"]
    resposta = client.put(f"/avaliacoes/{id_}/questoes", json=COMPOSICAO, headers=h)
    assert resposta.status_code == 200
    assert {(q["questao_id"], q["valor_questao"]) for q in resposta.get_json()["questoes"]} == {(2, 6.0), (1, 4.0)}
    # reenviar substitui a composição anterior
    assert client.put(f"/avaliacoes/{id_}/questoes", json=COMPOSICAO, headers=h).status_code == 200
    assert len(client.get(f"/avaliacoes/{id_}", headers=h).get_json()["questoes"]) == 2


def test_quantidade_de_questoes_deve_bater_com_a_avaliacao(client, cabecalhos):
    h = cabecalhos(AUTOR1)
    id_ = _criar(client, h).get_json()["id"]
    sem_abertas = {"multipla_escolha": COMPOSICAO["multipla_escolha"], "abertas": []}
    assert client.put(f"/avaliacoes/{id_}/questoes", json=sem_abertas, headers=h).status_code == 422


def test_associacao_valida_tipo_disciplina_e_repeticao(client, cabecalhos):
    h = cabecalhos(AUTOR1)
    id_ = _criar(client, h).get_json()["id"]
    url = f"/avaliacoes/{id_}/questoes"
    trocada = {"multipla_escolha": [{"questao_id": 1, "valor_questao": 6}], "abertas": [{"questao_id": 2, "valor_questao": 4}]}
    assert client.put(url, json=trocada, headers=h).status_code == 422          # tipos trocados
    outra_disc = {"multipla_escolha": [{"questao_id": 3, "valor_questao": 6}], "abertas": [{"questao_id": 1, "valor_questao": 4}]}
    assert client.put(url, json=outra_disc, headers=h).status_code == 422       # questão de outra disciplina
    inexistente = copy.deepcopy(COMPOSICAO)
    inexistente["abertas"][0]["questao_id"] = 999
    assert client.put(url, json=inexistente, headers=h).status_code == 404
    sem_valor = {"multipla_escolha": [{"questao_id": 2}], "abertas": [{"questao_id": 1, "valor_questao": 4}]}
    assert client.put(url, json=sem_valor, headers=h).status_code == 400
    assert client.put(url, json=[], headers=h).status_code == 400


def test_so_dono_ou_admin_associa_e_limpa_questoes(client, cabecalhos):
    assert client.put("/avaliacoes/1/questoes", json=COMPOSICAO, headers=cabecalhos(AUTOR2)).status_code == 403
    assert client.delete("/avaliacoes/1/questoes", headers=cabecalhos(AUTOR2)).status_code == 403
    assert client.delete("/avaliacoes/1/questoes", headers=cabecalhos(AUTOR1)).status_code == 204
    assert client.get("/avaliacoes/1", headers=cabecalhos(AUTOR1)).get_json()["questoes"] == []


def test_crud_exige_autenticacao(client):
    assert client.post("/avaliacoes", json=NOVA).status_code == 401
    assert client.get("/avaliacoes/1").status_code == 401
    assert client.put("/avaliacoes/1/questoes", json=COMPOSICAO).status_code == 401


def test_soma_dos_valores_deve_ser_igual_ao_valor_da_avaliacao(client, cabecalhos):
    h = cabecalhos(AUTOR1)
    id_ = _criar(client, h).get_json()["id"]
    composicao = {"multipla_escolha": [{"questao_id": 2, "valor_questao": 1}], "abertas": [{"questao_id": 1, "valor_questao": 1}]}
    assert client.put(f"/avaliacoes/{id_}/questoes", json=composicao, headers=h).status_code == 422
