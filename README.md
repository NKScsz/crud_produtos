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

## Alternativa Streamlit

```powershell
cd crud
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Abra `http://localhost:8501`.
