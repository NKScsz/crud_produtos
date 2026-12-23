# CRUD de Produtos

Aplicacao de cadastro, consulta, edicao e exclusao de produtos. O frontend usa React e Vite; a API usa FastAPI; os dados ficam em SQLite.

## Executar React + API

Abra dois terminais na pasta do projeto.

Terminal 1 — API:

```powershell
python -m pip install -r crud/requirements.txt
python -m uvicorn api:app --app-dir crud --reload
```

Terminal 2 — frontend:

```powershell
cd frontend
npm install
npm run dev
```

Abra `http://localhost:5173`. A documentacao interativa da API fica em `http://localhost:8000/docs`.

## Publicar no GitHub Pages

O workflow `.github/workflows/deploy-pages.yml` publica automaticamente o frontend quando ha alteracoes em `frontend/`. No GitHub, habilite Pages em **Settings → Pages → Build and deployment → GitHub Actions**.

Como o GitHub Pages hospeda apenas arquivos estaticos, a versao publicada usa dados de demonstracao salvos no navegador e nao compartilha dados com o SQLite local. Para usar um banco compartilhado, a API FastAPI precisa ser hospedada separadamente.

O perfil e o tema claro/escuro tambem ficam salvos localmente no navegador.

## Alternativa Streamlit

```powershell
cd crud
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Abra `http://localhost:8501`.
