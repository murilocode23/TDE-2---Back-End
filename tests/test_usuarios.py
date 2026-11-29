from tests.conftest import ADMIN, AUTOR1, AUTOR2

NOVO = {"email": "novo@exemplo.com", "nome": "Novo Autor", "tipo": "autor", "senha": "abc123"}


def _login(client, email, senha):
    return client.post("/auth/login", json={"email": email, "senha": senha})


def test_admin_cria_usuario_e_ele_consegue_logar(client, cabecalhos):
    resposta = client.post("/usuarios", json=NOVO, headers=cabecalhos(ADMIN))
    assert resposta.status_code == 201
    corpo = resposta.get_json()
    assert corpo["email"] == "novo@exemplo.com" and corpo["tipo"] == "autor"
    assert "senha" not in corpo
    assert _login(client, "novo@exemplo.com", "abc123").status_code == 200


def test_autor_nao_cria_usuario(client, cabecalhos):
    assert client.post("/usuarios", json=NOVO, headers=cabecalhos(AUTOR1)).status_code == 403


def test_email_duplicado_retorna_409(client, cabecalhos):
    dados = {**NOVO, "email": "admin@exemplo.com"}
    assert client.post("/usuarios", json=dados, headers=cabecalhos(ADMIN)).status_code == 409


def test_criar_usuario_valida_campos(client, cabecalhos):
    h = cabecalhos(ADMIN)
    assert client.post("/usuarios", json={**NOVO, "tipo": "professor"}, headers=h).status_code == 400
    assert client.post("/usuarios", json={**NOVO, "email": "sem-arroba"}, headers=h).status_code == 400
    assert client.post("/usuarios", json={"email": "a@b.com"}, headers=h).status_code == 400


def test_admin_lista_usuarios_paginado_e_autor_nao(client, cabecalhos):
    corpo = client.get("/usuarios?per_page=2", headers=cabecalhos(ADMIN)).get_json()
    assert (corpo["total"], corpo["pages"], len(corpo["items"])) == (3, 2, 2)
    assert all("senha" not in u for u in corpo["items"])
    assert client.get("/usuarios", headers=cabecalhos(AUTOR1)).status_code == 403


def test_usuario_altera_somente_os_proprios_dados(client, cabecalhos):
    h = cabecalhos(AUTOR1)
    resposta = client.put("/usuarios/2", json={"nome": "Maria S.", "email": "maria@exemplo.com"}, headers=h)
    assert resposta.status_code == 200
    assert resposta.get_json()["nome"] == "Maria S."
    assert client.put("/usuarios/3", json={"nome": "X"}, headers=h).status_code == 403
    # nem o admin altera dados de outro usuário
    assert client.put("/usuarios/2", json={"nome": "X"}, headers=cabecalhos(ADMIN)).status_code == 403


def test_alterar_para_email_de_outro_retorna_409_e_tipo_nao_muda(client, cabecalhos):
    h = cabecalhos(AUTOR1)
    assert client.put("/usuarios/2", json={"email": "admin@exemplo.com"}, headers=h).status_code == 409
    assert client.put("/usuarios/2", json={"tipo": "admin"}, headers=h).status_code == 400
    assert client.put("/usuarios/2", json={}, headers=h).status_code == 400


def test_admin_remove_usuario_sem_questoes_nem_avaliacoes(client, cabecalhos):
    h = cabecalhos(ADMIN)
    novo = client.post("/usuarios", json=NOVO, headers=h).get_json()
    assert client.delete(f"/usuarios/{novo['id']}", headers=h).status_code == 204
    assert client.get(f"/usuarios/{novo['id']}", headers=h).status_code == 404


def test_remover_usuario_com_questoes_ou_avaliacoes_retorna_409(client, cabecalhos):
    assert client.delete("/usuarios/2", headers=cabecalhos(ADMIN)).status_code == 409


def test_remover_usuario_associado_a_disciplina_funciona(client, cabecalhos):
    # autor2 (id 3) não tem questões nem avaliações, mas tem curso e disciplina associados
    assert client.delete("/usuarios/3", headers=cabecalhos(ADMIN)).status_code == 204


def test_admin_nao_remove_a_si_mesmo_e_autor_nao_remove(client, cabecalhos):
    assert client.delete("/usuarios/1", headers=cabecalhos(ADMIN)).status_code == 422
    assert client.delete("/usuarios/3", headers=cabecalhos(AUTOR1)).status_code == 403
    assert client.delete("/usuarios/999", headers=cabecalhos(ADMIN)).status_code == 404


def test_admin_reseta_senha_para_a_padrao(client, cabecalhos):
    resposta = client.post("/usuarios/3/resetar-senha", headers=cabecalhos(ADMIN))
    assert resposta.status_code == 200
    assert _login(client, "autor2@exemplo.com", "213246").status_code == 401
    assert _login(client, "autor2@exemplo.com", "senha-padrao-123").status_code == 200


def test_autor_nao_reseta_senha_e_usuario_inexistente_retorna_404(client, cabecalhos):
    assert client.post("/usuarios/3/resetar-senha", headers=cabecalhos(AUTOR1)).status_code == 403
    assert client.post("/usuarios/999/resetar-senha", headers=cabecalhos(ADMIN)).status_code == 404


def test_reset_sem_senha_padrao_configurada_retorna_422(client, app, cabecalhos):
    app.config["SENHA_PADRAO"] = None
    assert client.post("/usuarios/3/resetar-senha", headers=cabecalhos(ADMIN)).status_code == 422


def test_usuario_redefine_a_propria_senha(client, cabecalhos):
    h = cabecalhos(AUTOR2)
    resposta = client.put("/usuarios/minha-senha", json={"senha_anterior": "213246", "senha_nova": "nova-senha"}, headers=h)
    assert resposta.status_code == 200
    assert _login(client, "autor2@exemplo.com", "213246").status_code == 401
    assert _login(client, "autor2@exemplo.com", "nova-senha").status_code == 200


def test_redefinir_senha_exige_senha_anterior_correta(client, cabecalhos):
    h = cabecalhos(AUTOR2)
    assert client.put("/usuarios/minha-senha", json={"senha_anterior": "errada", "senha_nova": "x1"}, headers=h).status_code == 403
    assert client.put("/usuarios/minha-senha", json={"senha_anterior": "213246", "senha_nova": "213246"}, headers=h).status_code == 422
    assert client.put("/usuarios/minha-senha", json={"senha_anterior": "213246"}, headers=h).status_code == 400
    assert _login(client, "autor2@exemplo.com", "213246").status_code == 200


def test_usuario_consulta_apenas_a_si_mesmo(client, cabecalhos):
    assert client.get("/usuarios/2", headers=cabecalhos(AUTOR1)).status_code == 200
    assert client.get("/usuarios/3", headers=cabecalhos(AUTOR1)).status_code == 403
    assert client.get("/usuarios/3", headers=cabecalhos(ADMIN)).status_code == 200


def test_endpoints_de_usuarios_exigem_token(client):
    assert client.get("/usuarios").status_code == 401
    assert client.post("/usuarios", json=NOVO).status_code == 401
