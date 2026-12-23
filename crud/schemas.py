"""Schemas de entrada e saída da API de produtos."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

import banco


class ProdutoEntrada(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    nome: str = Field(min_length=1, max_length=200)
    categoria: str
    preco: float = Field(ge=0, allow_inf_nan=False)
    estoque: int = Field(ge=0)

    @field_validator("categoria")
    @classmethod
    def validar_categoria(cls, categoria):
        if categoria not in banco.CATEGORIAS:
            raise ValueError("Categoria inválida.")
        return categoria


class ProdutoPatch(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    nome: str | None = Field(default=None, min_length=1, max_length=200)
    categoria: str | None = None
    preco: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    estoque: int | None = Field(default=None, ge=0)

    @field_validator("categoria")
    @classmethod
    def validar_categoria(cls, categoria):
        if categoria is not None and categoria not in banco.CATEGORIAS:
            raise ValueError("Categoria inválida.")
        return categoria

    @model_validator(mode="after")
    def validar_alteracoes(self):
        if not self.model_fields_set:
            raise ValueError("Informe ao menos um campo para atualizar.")
        if any(getattr(self, field) is None for field in self.model_fields_set):
            raise ValueError("Campos enviados não podem ser nulos.")
        return self


class ProdutoSaida(BaseModel):
    id: int
    nome: str
    categoria: str
    preco: float
    estoque: int
    createdAt: datetime
    updatedAt: datetime


class ResumoProdutos(BaseModel):
    produtos: int
    unidades: int
    valor_estoque: float
    estoque_baixo: int


class PaginaProdutos(BaseModel):
    items: list[ProdutoSaida]
    total: int
    limite: int
    deslocamento: int
    resumo: ResumoProdutos
