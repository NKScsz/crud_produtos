"""API REST do cadastro de produtos."""

import logging
import os
from contextlib import asynccontextmanager
from datetime import datetime, timezone

import banco
from fastapi import FastAPI, HTTPException, Query, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import ValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException

from schemas import (
    PaginaProdutos,
    ProdutoEntrada,
    ProdutoPatch,
    ProdutoSaida,
)

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_app):
    banco.iniciar()
    yield


app = FastAPI(title="API do CRUD de Produtos", version="1.0.0", lifespan=lifespan)

origins = [
    origin.strip()
    for origin in os.getenv(
        "CORS_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173",
    ).split(",")
    if origin.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
    allow_headers=["Content-Type"],
)


def _produto_publico(produto):
    def formatar_data(valor):
        data = datetime.fromisoformat(valor).replace(tzinfo=timezone.utc)
        return data.isoformat(timespec="seconds").replace("+00:00", "Z")

    return {
        "id": produto["id"],
        "nome": produto["nome"],
        "categoria": produto["categoria"],
        "preco": produto["preco"],
        "estoque": produto["estoque"],
        "createdAt": formatar_data(produto["created_at"]),
        "updatedAt": formatar_data(produto["updated_at"]),
    }


def _mensagem_validacao(erro):
    campos = {
        "nome": "nome",
        "categoria": "categoria",
        "preco": "preço",
        "estoque": "estoque",
        "body": "dados",
        "query": "filtro",
        "path": "identificador",
        "q": "busca",
        "min_preco": "preço mínimo",
        "max_preco": "preço máximo",
        "min_estoque": "estoque mínimo",
        "max_estoque": "estoque máximo",
        "ordenar_por": "ordenação",
        "ordem": "ordem",
        "limite": "limite",
        "deslocamento": "deslocamento",
    }
    mensagens = {
        "missing": "é obrigatório.",
        "string_too_short": "é muito curto.",
        "string_too_long": "excede o tamanho máximo.",
        "greater_than_equal": "está abaixo do mínimo permitido.",
        "int_parsing": "deve ser um número inteiro.",
        "float_parsing": "deve ser um número válido.",
        "string_pattern_mismatch": "não está entre as opções permitidas.",
        "finite_number": "deve ser finito.",
        "extra_forbidden": "contém um campo não reconhecido.",
    }
    partes = []
    for item in erro.errors():
        campo = campos.get(str(item["loc"][-1]), "dados")
        if item["type"] == "value_error":
            mensagem = str(item.get("ctx", {}).get("error", "Dados inválidos."))
        else:
            mensagem = mensagens.get(item["type"], "contém um valor inválido.")
        partes.append(f"O campo {campo} {mensagem}")
    return " ".join(dict.fromkeys(partes)) or "Dados inválidos."


@app.exception_handler(StarletteHTTPException)
async def tratar_http_error(_request: Request, erro: StarletteHTTPException):
    codigos = {
        400: "requisicao_invalida",
        404: "nao_encontrado",
        409: "conflito",
    }
    body = {
        "error": {
            "code": codigos.get(erro.status_code, "erro_http"),
            "message": str(erro.detail),
        }
    }
    return JSONResponse(
        status_code=erro.status_code,
        content=body,
        headers=erro.headers,
    )


@app.exception_handler(RequestValidationError)
async def tratar_erro_validacao(_request: Request, erro: RequestValidationError):
    return JSONResponse(
        status_code=400,
        content={
            "error": {
                "code": "requisicao_invalida",
                "message": _mensagem_validacao(erro),
            }
        },
    )


@app.exception_handler(Exception)
async def tratar_erro_interno(_request: Request, erro: Exception):
    logger.exception("Erro interno ao processar a requisição", exc_info=erro)
    return JSONResponse(
        status_code=500,
        content={
            "error": {
                "code": "erro_interno",
                "message": "Ocorreu um erro interno. Tente novamente.",
            }
        },
    )


def _traduzir_erro_banco(erro):
    if isinstance(erro, banco.NomeDuplicadoError):
        raise HTTPException(status_code=409, detail=str(erro)) from erro
    if isinstance(erro, ValueError):
        raise HTTPException(status_code=400, detail=str(erro)) from erro
    raise erro


def _validar_produto(dados):
    try:
        return ProdutoEntrada.model_validate(dados)
    except ValidationError as erro:
        raise HTTPException(
            status_code=400,
            detail=_mensagem_validacao(erro),
        ) from erro


@app.get("/api/categorias")
def listar_categorias():
    return banco.CATEGORIAS


@app.get("/api/produtos", response_model=PaginaProdutos)
def listar_produtos(
    q: str = Query(default="", max_length=200),
    categoria: str | None = None,
    min_preco: float | None = Query(default=None, ge=0, allow_inf_nan=False),
    max_preco: float | None = Query(default=None, ge=0, allow_inf_nan=False),
    min_estoque: int | None = Query(default=None, ge=0),
    max_estoque: int | None = Query(default=None, ge=0),
    ordenar_por: str = Query(
        default="nome",
        pattern="^(nome|categoria|preco|estoque|createdAt|updatedAt)$",
    ),
    ordem: str = Query(default="asc", pattern="^(asc|desc)$"),
    limite: int = Query(default=10, ge=1, le=100),
    deslocamento: int = Query(default=0, ge=0),
):
    if categoria is not None and categoria not in banco.CATEGORIAS:
        raise HTTPException(status_code=400, detail="Categoria inválida.")
    if min_preco is not None and max_preco is not None and min_preco > max_preco:
        raise HTTPException(
            status_code=400,
            detail="O preço mínimo não pode ser maior que o preço máximo.",
        )
    if (
        min_estoque is not None
        and max_estoque is not None
        and min_estoque > max_estoque
    ):
        raise HTTPException(
            status_code=400,
            detail="O estoque mínimo não pode ser maior que o máximo.",
        )

    items, total = banco.listar_paginado(
        busca=q,
        categoria=categoria,
        min_preco=min_preco,
        max_preco=max_preco,
        min_estoque=min_estoque,
        max_estoque=max_estoque,
        ordenar_por=ordenar_por,
        ordem=ordem,
        limite=limite,
        deslocamento=deslocamento,
    )
    return {
        "items": [_produto_publico(item) for item in items],
        "total": total,
        "limite": limite,
        "deslocamento": deslocamento,
        "resumo": banco.resumo(),
    }


@app.get("/api/produtos/{produto_id}", response_model=ProdutoSaida)
def buscar_produto(produto_id: int):
    produto = banco.obter(produto_id)
    if produto is None:
        raise HTTPException(status_code=404, detail="Produto não encontrado.")
    return _produto_publico(produto)


@app.post("/api/produtos", status_code=201, response_model=ProdutoSaida)
def criar_produto(produto: ProdutoEntrada):
    try:
        produto_id = banco.criar(**produto.model_dump())
    except (banco.NomeDuplicadoError, ValueError) as erro:
        _traduzir_erro_banco(erro)
    return _produto_publico(banco.obter(produto_id))


@app.put("/api/produtos/{produto_id}", response_model=ProdutoSaida)
def substituir_produto(produto_id: int, produto: ProdutoEntrada):
    if banco.obter(produto_id) is None:
        raise HTTPException(status_code=404, detail="Produto não encontrado.")
    try:
        atualizado = banco.atualizar(produto_id, **produto.model_dump())
    except (banco.NomeDuplicadoError, ValueError) as erro:
        _traduzir_erro_banco(erro)
    if not atualizado:
        raise HTTPException(status_code=404, detail="Produto não encontrado.")
    return _produto_publico(banco.obter(produto_id))


@app.patch("/api/produtos/{produto_id}", response_model=ProdutoSaida)
def atualizar_produto_parcial(produto_id: int, alteracoes: ProdutoPatch):
    atual = banco.obter(produto_id)
    if atual is None:
        raise HTTPException(status_code=404, detail="Produto não encontrado.")
    valores = {
        campo: atual[campo]
        for campo in ("nome", "categoria", "preco", "estoque")
    }
    valores.update(alteracoes.model_dump(exclude_unset=True))
    produto = _validar_produto(valores)
    try:
        atualizado = banco.atualizar(produto_id, **produto.model_dump())
    except (banco.NomeDuplicadoError, ValueError) as erro:
        _traduzir_erro_banco(erro)
    if not atualizado:
        raise HTTPException(status_code=404, detail="Produto não encontrado.")
    return _produto_publico(banco.obter(produto_id))


@app.delete("/api/produtos/{produto_id}", status_code=204)
def excluir_produto(produto_id: int):
    if not banco.excluir(produto_id):
        raise HTTPException(status_code=404, detail="Produto não encontrado.")
    return Response(status_code=204)
