from tests.conftest import ADMIN, AUTOR1

CURSO = {"nome": "Sistemas de Informação", "descricao": "Curso de SI", "formato_aula": "EAD"}
DISCIPLINA = {"nome": "Redes", "descricao": "Redes de computadores", "carga_horaria": 60,
              "turno": "Noturno", "curso_id": 1}


# ------------------------------------------------------------------ cursos
def test_qualquer_usuario_lista_cursos_paginado(client, cabecalhos):
    corpo = client.get("/cursos?per_page=2", headers=cabecalhos(AUTOR1)).get_json()
    assert (corpo["total"], corpo["pages"], len(corpo["items"])) == (3, 2, 2)


def test_admin_cria_edita_e_remove_curso(client, cabecalhos):
    h = cabecalhos(ADMIN)
    criado = client.post("/cursos", json=CURSO, headers=h)
    assert criado.status_code == 201
    curso_id = criado.get_json()["id"]
    editado = client.put(f"/cursos/{curso_id}", json={**CURSO, "nome": "SI Editado", "formato_aula": "presencial"}, headers=h)
    assert editado.status_code == 200 and editado.get_json()["nome"] == "SI Editado"
    assert client.delete(f"/cursos/{curso_id}", headers=h).status_code == 204
    assert client.get(f"/cursos/{curso_id}", headers=h).status_code == 404


def test_autor_nao_cria_edita_nem_remove_curso(client, cabecalhos):
    h = cabecalhos(AUTOR1)
    assert client.post("/cursos", json=CURSO, headers=h).status_code == 403
    assert client.put("/cursos/1", json=CURSO, headers=h).status_code == 403
    assert client.delete("/cursos/1", headers=h).status_code == 403


def test_curso_valida_formato_de_aula(client, cabecalhos):
    h = cabecalhos(ADMIN)
    assert client.post("/cursos", json={**CURSO, "formato_aula": "hibrido"}, headers=h).status_code == 400
    assert client.post("/cursos", json={"nome": "X"}, headers=h).status_code == 400
    assert client.post("/cursos", json={**CURSO, "formato_aula": "semi-presencial"}, headers=h).status_code == 201


def test_curso_com_disciplinas_avaliacoes_ou_usuarios_nao_e_removido(client, cabecalhos):
    h = cabecalhos(ADMIN)
    assert client.delete("/cursos/1", headers=h).status_code == 409   # disciplinas, avaliações, usuários
    assert client.delete("/cursos/2", headers=h).status_code == 409   # disciplina + usuário
    assert client.delete("/cursos/999", headers=h).status_code == 404


def test_curso_com_apenas_usuario_associado_nao_e_removido(client, cabecalhos):
    h = cabecalhos(ADMIN)
    curso_id = client.post("/cursos", json=CURSO, headers=h).get_json()["id"]
    client.put("/usuarios/2/cursos", json={"curso_ids": [1, curso_id]}, headers=h)
    assert client.delete(f"/cursos/{curso_id}", headers=h).status_code == 409
    client.put("/usuarios/2/cursos", json={"curso_ids": [1]}, headers=h)
    assert client.delete(f"/cursos/{curso_id}", headers=h).status_code == 204


def test_cursos_exigem_autenticacao(client):
    assert client.get("/cursos").status_code == 401


# ------------------------------------------------------------- disciplinas
def test_qualquer_usuario_lista_disciplinas_e_por_curso(client, cabecalhos):
    h = cabecalhos(AUTOR1)
    assert client.get("/disciplinas", headers=h).get_json()["total"] == 3
    por_curso = client.get("/cursos/1/disciplinas", headers=h).get_json()
    assert por_curso["total"] == 2 and {d["curso_id"] for d in por_curso["items"]} == {1}
    assert client.get("/cursos/3/disciplinas", headers=h).get_json()["items"] == []
    assert client.get("/cursos/999/disciplinas", headers=h).status_code == 404


def test_admin_cria_edita_e_remove_disciplina(client, cabecalhos):
    h = cabecalhos(ADMIN)
    criada = client.post("/disciplinas", json=DISCIPLINA, headers=h)
    assert criada.status_code == 201
    disc_id = criada.get_json()["id"]
    editada = client.put(f"/disciplinas/{disc_id}", json={**DISCIPLINA, "turno": "vespertino", "carga_horaria": 40}, headers=h)
    assert editada.status_code == 200
    assert editada.get_json()["turno"] == "Vespertino" and editada.get_json()["carga_horaria"] == 40
    assert client.delete(f"/disciplinas/{disc_id}", headers=h).status_code == 204
    assert client.get(f"/disciplinas/{disc_id}", headers=h).status_code == 404


def test_autor_nao_altera_disciplinas(client, cabecalhos):
    h = cabecalhos(AUTOR1)
    assert client.post("/disciplinas", json=DISCIPLINA, headers=h).status_code == 403
    assert client.put("/disciplinas/1", json=DISCIPLINA, headers=h).status_code == 403
    assert client.delete("/disciplinas/1", headers=h).status_code == 403


def test_disciplina_valida_campos(client, cabecalhos):
    h = cabecalhos(ADMIN)
    assert client.post("/disciplinas", json={**DISCIPLINA, "turno": "Manhã"}, headers=h).status_code == 400
    assert client.post("/disciplinas", json={**DISCIPLINA, "carga_horaria": 0}, headers=h).status_code == 400
    assert client.post("/disciplinas", json={**DISCIPLINA, "carga_horaria": "60"}, headers=h).status_code == 400
    assert client.post("/disciplinas", json={**DISCIPLINA, "curso_id": 999}, headers=h).status_code == 404
    assert client.post("/disciplinas", json={"nome": "X"}, headers=h).status_code == 400


def test_disciplina_com_questoes_avaliacoes_ou_usuarios_nao_e_removida(client, cabecalhos):
    h = cabecalhos(ADMIN)
    assert client.delete("/disciplinas/1", headers=h).status_code == 409
    assert client.delete("/disciplinas/2", headers=h).status_code == 409
    assert client.delete("/disciplinas/3", headers=h).status_code == 409   # só usuário associado
    assert client.delete("/disciplinas/999", headers=h).status_code == 404


def test_nao_troca_curso_de_disciplina_com_avaliacoes(client, cabecalhos):
    h = cabecalhos(ADMIN)
    assert client.put("/disciplinas/1", json={**DISCIPLINA, "curso_id": 2}, headers=h).status_code == 409
    # disciplina 3 não tem avaliações: pode mudar de curso
    assert client.put("/disciplinas/3", json={**DISCIPLINA, "curso_id": 1}, headers=h).status_code == 200
