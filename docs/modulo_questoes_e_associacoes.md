# Módulo: Questões e Associações (Felipe)

Arquivos deste módulo (nada em arquivo de outra pessoa, exceto `questao_repository.py`, que já era deste módulo):

```
app/services/questao_service.py              # endpoints de questões
app/services/usuario_associacao_service.py   # endpoints de associação usuário↔disciplina/curso
app/controllers/questao_controller.py        # regras de negócio das questões
app/controllers/associacao_controller.py     # regras de negócio das associações
app/repositories/questao_repository.py       # (já existia) + listar_por_disciplina e esta_em_uso
app/repositories/associacao_repository.py    # persistência das associações
app/utils/texto.py                           # aceita "multipla escolha"/"FACIL" (sem acento)
tests/test_questoes.py, tests/test_associacoes.py
```

## Endpoints

Todos exigem `Authorization: Bearer <token>`. Erros vêm como `{"erro": "mensagem"}`.

| Método | Rota | Quem pode | Resposta |
|---|---|---|---|
| POST | `/questoes` | só **autor** associado à disciplina | 201 + questão |
| PUT | `/questoes/<id>` | **autor da questão** ou admin | 200 + questão |
| DELETE | `/questoes/<id>` | **autor da questão** ou admin, e só se a questão **não foi usada em avaliação** | 204 |
| GET | `/disciplinas/<id>/questoes` | usuário **associado** à disciplina (paginado) | 200 |
| GET | `/usuarios/<id>/disciplinas` | o próprio usuário ou admin (paginado) | 200 |
| PUT | `/usuarios/<id>/disciplinas` | admin | 200 `{"usuario_id", "total_disciplinas"}` |
| GET | `/usuarios/<id>/cursos` | o próprio usuário ou admin (paginado) | 200 |
| PUT | `/usuarios/<id>/cursos` | admin | 200 `{"usuario_id", "total_cursos"}` |

### Corpo de uma questão (POST e PUT)

```json
{
  "disciplina_id": 2,
  "tipo": "múltipla escolha",
  "nivel_dificuldade": "média",
  "descricao": "Qual item é uma chave estrangeira?",
  "opcoes": [
    {"descricao": "id da tabela", "correta": false},
    {"descricao": "curso_id em disciplina", "correta": true}
  ]
}
```

- `tipo`: `aberta` ou `múltipla escolha`. `nivel_dificuldade`: `fácil`, `média` ou `difícil`.
- Acento e maiúscula não importam (`"multipla escolha"`, `"FACIL"` funcionam). A resposta devolve a forma oficial.
- `opcoes` só para múltipla escolha: **mínimo 2** opções e **exatamente 1** correta. A resposta traz também `quantidade_opcoes`.
- Questão **aberta** não aceita `opcoes` (422).
- No PUT, `disciplina_id` é opcional e **não pode mudar** (422). As opções enviadas **substituem** as antigas.

### Associações: PUT substitui o conjunto inteiro

`{"disciplina_ids": [1, 3]}` deixa o usuário associado **somente** às disciplinas 1 e 3. Lista vazia remove tudo.
É assim que se desfaz uma associação (e libera remover uma disciplina/curso). Ids repetidos são ignorados;
se algum id não existir, retorna 404 e **não altera nada**.

## Decisões que tomei (confirmar com o grupo/professor)

1. **Quem associa usuário a disciplina/curso:** o enunciado não diz. Deixei **só admin**.
2. **Listagem de questões por disciplina:** o enunciado diz "usuário logado que esteja associado à disciplina".
   Seguindo ao pé da letra, **admin não associado recebe 403** (há um teste documentando isso).
   Para liberar o admin, é uma linha em `QuestaoController.listar_por_disciplina`.
3. **Disciplina de uma questão não muda** depois de criada (evita inconsistência com avaliações já montadas).
4. **Mínimo de 2 opções** em múltipla escolha (o enunciado não fixa o número).

## Testando no PowerShell (com a API rodando)

```powershell
$r = Invoke-RestMethod -Method Post -Uri http://127.0.0.1:5000/auth/login -ContentType "application/json" -Body '{"email":"autor1@exemplo.com","senha":"654321"}'
$ha = @{ Authorization = "Bearer $($r.access_token)" }

# criar questão (sem acento no PowerShell para evitar problema de codificação)
$corpo = '{"disciplina_id":2,"tipo":"multipla escolha","nivel_dificuldade":"media","descricao":"Qual item e uma chave estrangeira?","opcoes":[{"descricao":"id","correta":false},{"descricao":"curso_id","correta":true}]}'
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:5000/questoes -Headers $ha -ContentType "application/json" -Body $corpo | ConvertTo-Json -Depth 5

# listar as questões da disciplina 2
Invoke-RestMethod -Uri "http://127.0.0.1:5000/disciplinas/2/questoes" -Headers $ha | ConvertTo-Json -Depth 6

# como admin: associar o usuário 3 às disciplinas 1 e 3
$a = Invoke-RestMethod -Method Post -Uri http://127.0.0.1:5000/auth/login -ContentType "application/json" -Body '{"email":"admin@exemplo.com","senha":"123456"}'
$hadm = @{ Authorization = "Bearer $($a.access_token)" }
Invoke-RestMethod -Method Put -Uri http://127.0.0.1:5000/usuarios/3/disciplinas -Headers $hadm -ContentType "application/json" -Body '{"disciplina_ids":[1,3]}'
```
