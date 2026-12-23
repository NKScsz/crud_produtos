from fastapi import FastAPI, HTTPException, Query, Response
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

import banco

app = FastAPI(title="API do CRUD de Produtos")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class ProdutoEntrada(BaseModel):
    nome: str = Field(min_length=1, max_length=200)
    categoria: str
    preco: float = Field(ge=0)
    estoque: int = Field(ge=0)


@app.on_event("startup")
def iniciar_banco():
    banco.iniciar()


@app.get("/api/categorias")
def listar_categorias():
    return banco.CATEGORIAS


@app.get("/api/produtos")
def listar_produtos(q: str = Query(default="")):
    return banco.listar(q)


@app.post("/api/produtos", status_code=201)
def criar_produto(produto: ProdutoEntrada):
    try:
        banco.criar(**produto.model_dump())
    except ValueError as erro:
        raise HTTPException(status_code=400, detail=str(erro)) from erro
    return next(
        item
        for item in banco.listar()
        if item["nome"].casefold() == produto.nome.strip().casefold()
    )


@app.put("/api/produtos/{produto_id}")
def atualizar_produto(produto_id: int, produto: ProdutoEntrada):
    if not any(item["id"] == produto_id for item in banco.listar()):
        raise HTTPException(status_code=404, detail="Produto não encontrado.")
    try:
        banco.atualizar(produto_id, **produto.model_dump())
    except ValueError as erro:
        raise HTTPException(status_code=400, detail=str(erro)) from erro
    return next(item for item in banco.listar() if item["id"] == produto_id)


@app.delete("/api/produtos/{produto_id}", status_code=204)
def excluir_produto(produto_id: int):
    if not any(item["id"] == produto_id for item in banco.listar()):
        raise HTTPException(status_code=404, detail="Produto não encontrado.")
    banco.excluir(produto_id)
    return Response(status_code=204)
