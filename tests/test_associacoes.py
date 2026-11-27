from tests.conftest import ADMIN, AUTOR1, AUTOR2

# Dados de exemplo: autor1 (id 2): disciplinas 1 e 2, curso 1. autor2 (id 3): disciplina 3, cursos 1 e 2.


def _ids(corpo):
    return [item["id"] for item in corpo["items"]]


# ------------------------------------------------------------------ disciplinas
def test_admin_define_as_disciplinas_de_um_usuario(client, cabecalhos):
    resposta = client.put("/usuarios/3/disciplinas", json={"disciplina_ids": [1, 3]}, headers=cabecalhos(ADMIN))
    assert resposta.status_code == 200
    assert resposta.get_json() == {"usuario_id": 3, "total_disciplinas": 2}
    corpo = client.get("/usuarios/3/disciplinas", headers=cabecalhos(ADMIN)).get_json()
    assert _ids(corpo) == [1, 3]


def test_definir_substitui_o_conjunto_inteiro(client, cabecalhos):
    client.put("/usuarios/3/disciplinas", json={"disciplina_ids": [1]}, headers=cabecalhos(ADMIN))
    corpo = client.get("/usuarios/3/disciplinas", headers=cabecalhos(ADMIN)).get_json()
    assert _ids(corpo) == [1]  # a disciplina 3 (do exemplo) saiu


def test_lista_vazia_remove_todas_as_associacoes(client, cabecalhos):
    client.put("/usuarios/3/disciplinas", json={"disciplina_ids": []}, headers=cabecalhos(ADMIN))
    assert client.get("/usuarios/3/disciplinas", headers=cabecalhos(ADMIN)).get_json()["total"] == 0


def test_ids_repetidos_sao_ignorados(client, cabecalhos):
    resposta = client.put("/usuarios/3/disciplinas", json={"disciplina_ids": [1, 1, 2]}, headers=cabecalhos(ADMIN))
    assert resposta.get_json()["total_disciplinas"] == 2


def test_autor_nao_pode_definir_associacoes(client, cabecalhos):
    resposta = client.put("/usuarios/2/disciplinas", json={"disciplina_ids": [1]}, headers=cabecalhos(AUTOR1))
    assert resposta.status_code == 403


def test_disciplina_inexistente_retorna_404_e_nao_altera_nada(client, cabecalhos):
    resposta = client.put("/usuarios/3/disciplinas", json={"disciplina_ids": [1, 999]}, headers=cabecalhos(ADMIN))
    assert resposta.status_code == 404
    assert "999" in resposta.get_json()["erro"]
    assert _ids(client.get("/usuarios/3/disciplinas", headers=cabecalhos(ADMIN)).get_json()) == [3]


def test_usuario_inexistente_retorna_404(client, cabecalhos):
    assert client.put("/usuarios/999/disciplinas", json={"disciplina_ids": [1]}, headers=cabecalhos(ADMIN)).status_code == 404
    assert client.get("/usuarios/999/disciplinas", headers=cabecalhos(ADMIN)).status_code == 404


def test_corpo_invalido_retorna_400(client, cabecalhos):
    h = cabecalhos(ADMIN)
    assert client.put("/usuarios/3/disciplinas", json={}, headers=h).status_code == 400
    assert client.put("/usuarios/3/disciplinas", json={"disciplina_ids": "1"}, headers=h).status_code == 400
    assert client.put("/usuarios/3/disciplinas", json={"disciplina_ids": ["1"]}, headers=h).status_code == 400
    assert client.put("/usuarios/3/disciplinas", json={"disciplina_ids": [True]}, headers=h).status_code == 400


def test_usuario_consulta_as_proprias_disciplinas(client, cabecalhos):
    resposta = client.get("/usuarios/2/disciplinas", headers=cabecalhos(AUTOR1))
    assert resposta.status_code == 200
    assert _ids(resposta.get_json()) == [1, 2]


def test_usuario_nao_consulta_associacoes_de_outro(client, cabecalhos):
    assert client.get("/usuarios/3/disciplinas", headers=cabecalhos(AUTOR1)).status_code == 403
    assert client.get("/usuarios/3/cursos", headers=cabecalhos(AUTOR1)).status_code == 403


def test_listagem_de_disciplinas_do_usuario_e_paginada(client, cabecalhos):
    corpo = client.get("/usuarios/2/disciplinas?per_page=1", headers=cabecalhos(ADMIN)).get_json()
    assert (len(corpo["items"]), corpo["total"], corpo["pages"]) == (1, 2, 2)


def test_associacoes_exigem_token(client):
    assert client.get("/usuarios/2/disciplinas").status_code == 401
    assert client.put("/usuarios/2/disciplinas", json={"disciplina_ids": []}).status_code == 401


def test_associar_libera_a_criacao_de_questoes_e_desassociar_bloqueia(client, cabecalhos):
    questao = {"disciplina_id": 1, "tipo": "aberta", "nivel_dificuldade": "fácil", "descricao": "Pergunta"}
    assert client.post("/questoes", json=questao, headers=cabecalhos(AUTOR2)).status_code == 403

    client.put("/usuarios/3/disciplinas", json={"disciplina_ids": [1, 3]}, headers=cabecalhos(ADMIN))
    assert client.post("/questoes", json=questao, headers=cabecalhos(AUTOR2)).status_code == 201

    client.put("/usuarios/3/disciplinas", json={"disciplina_ids": [3]}, headers=cabecalhos(ADMIN))
    assert client.post("/questoes", json=questao, headers=cabecalhos(AUTOR2)).status_code == 403


# ------------------------------------------------------------------ cursos
def test_usuario_consulta_os_proprios_cursos(client, cabecalhos):
    corpo = client.get("/usuarios/3/cursos", headers=cabecalhos(AUTOR2)).get_json()
    assert _ids(corpo) == [1, 2]


def test_admin_define_os_cursos_de_um_usuario(client, cabecalhos):
    resposta = client.put("/usuarios/3/cursos", json={"curso_ids": [3]}, headers=cabecalhos(ADMIN))
    assert resposta.get_json() == {"usuario_id": 3, "total_cursos": 1}
    assert _ids(client.get("/usuarios/3/cursos", headers=cabecalhos(ADMIN)).get_json()) == [3]


def test_curso_inexistente_retorna_404(client, cabecalhos):
    resposta = client.put("/usuarios/3/cursos", json={"curso_ids": [999]}, headers=cabecalhos(ADMIN))
    assert resposta.status_code == 404


def test_autor_nao_define_cursos(client, cabecalhos):
    assert client.put("/usuarios/2/cursos", json={"curso_ids": [1]}, headers=cabecalhos(AUTOR1)).status_code == 403


def test_corpo_de_cursos_exige_curso_ids(client, cabecalhos):
    assert client.put("/usuarios/3/cursos", json={"disciplina_ids": [1]}, headers=cabecalhos(ADMIN)).status_code == 400


def test_listagem_de_cursos_do_usuario_e_paginada(client, cabecalhos):
    corpo = client.get("/usuarios/3/cursos?per_page=1&page=2", headers=cabecalhos(ADMIN)).get_json()
    assert (len(corpo["items"]), corpo["total"], corpo["pages"]) == (1, 2, 2)
