# CRUD de Produtos

Aplicacao de cadastro de produtos com React, FastAPI e SQLite. A API valida entradas, pagina resultados, permite filtros e ordenacao e retorna erros em um formato consistente em portugues. O banco existente e migrado automaticamente para incluir `created_at` e `updated_at`.

## Estrutura

```text
.
├── .github/
│   └── workflows/deploy-pages.yml
├── .env.example
├── .gitignore
├── crud/
│   ├── api.py
│   ├── banco.py
│   ├── schemas.py
│   ├── requirements.txt
│   └── app.py
├── frontend/
│   ├── index.html
│   ├── package.json
│   ├── package-lock.json
│   ├── vite.config.js
│   └── src/
│       ├── App.jsx
│       ├── main.jsx
│       └── style.css
├── tests/
│   ├── conftest.py
│   ├── test_api.py
│   └── test_migrations.py
├── requirements-dev.txt
└── README.md
```

## Executar localmente

Requer Python 3.10+ e Node.js 20+.

1. Instale o backend e as dependencias de teste:

   ```powershell
   python -m pip install -r requirements-dev.txt
   Copy-Item .env.example .env
   ```

2. Em um terminal, inicie a API:

   ```powershell
   python -m uvicorn api:app --app-dir crud --reload
   ```

3. Em outro terminal, inicie o frontend:

   ```powershell
   cd frontend
   npm install
   npm run dev
   ```

Abra `http://localhost:5173`. A documentacao interativa da API fica em `http://localhost:8000/docs`.

## Variaveis de ambiente

Copie `.env.example` para `.env` e ajuste conforme necessario:

| Variavel | Descricao | Padrao |
| --- | --- | --- |
| `DATABASE_PATH` | Caminho do arquivo SQLite (relativo a raiz do projeto ou absoluto). | `crud/produtos.db` |
| `CORS_ORIGINS` | Origens web permitidas, separadas por virgula. | `http://localhost:5173,http://127.0.0.1:5173` |

O arquivo `.env` nao deve ser versionado.

## API

Os campos do produto sao `nome` (obrigatorio, unico, ate 200 caracteres), `categoria` (obrigatoria, valor permitido), `preco` (numero nao negativo) e `estoque` (inteiro nao negativo). `createdAt` e `updatedAt` sao gerenciados pelo servidor. A exclusao e fisica; nao ha requisito de retencao/auditoria que justifique soft delete neste catalogo.

| Metodo | Rota | Resultado |
| --- | --- | --- |
| `POST` | `/api/produtos` | Cria produto (`201`). |
| `GET` | `/api/produtos` | Lista com paginacao, filtros e ordenacao (`200`). |
| `GET` | `/api/produtos/{id}` | Busca por ID (`200` ou `404`). |
| `PUT` | `/api/produtos/{id}` | Substitui todos os campos (`200`). |
| `PATCH` | `/api/produtos/{id}` | Atualiza apenas os campos enviados (`200`). |
| `DELETE` | `/api/produtos/{id}` | Exclui produto (`204` ou `404`). |

Parametros de listagem: `limite` (1–100), `deslocamento`, `q`, `categoria`, `min_preco`, `max_preco`, `min_estoque`, `max_estoque`, `ordenar_por` (`nome`, `categoria`, `preco`, `estoque`, `createdAt`, `updatedAt`) e `ordem` (`asc` ou `desc`). A resposta inclui `items`, `total`, `limite`, `deslocamento` e um resumo geral do estoque.

```powershell
$body = '{"nome":"Mouse sem fio","categoria":"Perif\u00e9ricos","preco":89.9,"estoque":12}'
curl.exe -X POST http://localhost:8000/api/produtos -H "Content-Type: application/json" -d $body

curl.exe "http://localhost:8000/api/produtos?limite=10&deslocamento=0&categoria=Perif%C3%A9ricos&ordenar_por=preco&ordem=desc"

$patch = '{"estoque":8}'
curl.exe -X PATCH http://localhost:8000/api/produtos/1 -H "Content-Type: application/json" -d $patch

curl.exe -X DELETE http://localhost:8000/api/produtos/1
```

Erros usam o formato `{"error":{"code":"...","message":"..."}}`: `400` entrada invalida, `404` recurso inexistente, `409` nome duplicado e `500` falha interna sem detalhes sensiveis.

## Testes

```powershell
python -m pytest -q
```

Os testes usam um banco SQLite temporario e incluem CRUD, filtros, ordenacao, paginacao, validacao, conflitos, erros e migracao de banco legado.

## GitHub Pages

O workflow `.github/workflows/deploy-pages.yml` publica automaticamente o frontend. O Pages hospeda apenas arquivos estaticos, entao a versao publicada usa dados de demonstracao, perfil e tema salvos no navegador; nao compartilha dados com o SQLite local. Para um banco compartilhado, hospede a API separadamente.
