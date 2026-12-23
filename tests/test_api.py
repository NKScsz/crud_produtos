def payload(**updates):
    product = {
        "nome": "Teclado",
        "categoria": "Periféricos",
        "preco": 149.9,
        "estoque": 12,
    }
    return {**product, **updates}


def test_crud_completo_e_timestamps(client):
    created_response = client.post("/api/produtos", json=payload())
    assert created_response.status_code == 201
    created = created_response.json()
    assert created["nome"] == "Teclado"
    assert created["createdAt"].endswith("Z")
    assert created["updatedAt"].endswith("Z")

    detail_response = client.get(f"/api/produtos/{created['id']}")
    assert detail_response.status_code == 200
    assert detail_response.json()["id"] == created["id"]

    replaced = client.put(
        f"/api/produtos/{created['id']}",
        json=payload(nome="Teclado atualizado", estoque=8),
    )
    assert replaced.status_code == 200
    assert replaced.json()["nome"] == "Teclado atualizado"
    assert replaced.json()["createdAt"] == created["createdAt"]

    patched = client.patch(
        f"/api/produtos/{created['id']}",
        json={"estoque": 4},
    )
    assert patched.status_code == 200
    assert patched.json()["estoque"] == 4
    assert patched.json()["nome"] == "Teclado atualizado"

    deleted = client.delete(f"/api/produtos/{created['id']}")
    assert deleted.status_code == 204
    assert client.get(f"/api/produtos/{created['id']}").status_code == 404


def test_listagem_paginada_ordenada_filtrada_e_resumo(client):
    client.post("/api/produtos", json=payload(nome="Mouse", preco=50, estoque=2))
    client.post("/api/produtos", json=payload(nome="Monitor", preco=500, estoque=9))
    client.post("/api/produtos", json=payload(nome="SSD", preco=300, estoque=4))

    response = client.get(
        "/api/produtos",
        params={
            "categoria": "Periféricos",
            "min_preco": 100,
            "ordenar_por": "preco",
            "ordem": "desc",
            "limite": 1,
            "deslocamento": 1,
        },
    )
    assert response.status_code == 200
    result = response.json()
    assert result["total"] == 2
    assert result["limite"] == 1
    assert result["items"][0]["nome"] == "SSD"
    assert result["resumo"]["produtos"] == 3
    assert result["resumo"]["estoque_baixo"] == 2


def test_validacao_e_conflito_sao_informados_em_portugues(client):
    invalid = client.post("/api/produtos", json=payload(categoria="Desconhecida"))
    assert invalid.status_code == 400
    assert invalid.json()["error"]["code"] == "requisicao_invalida"
    assert "Categoria inválida" in invalid.json()["error"]["message"]

    client.post("/api/produtos", json=payload())
    duplicate = client.post("/api/produtos", json=payload(nome="teclado"))
    assert duplicate.status_code == 409
    assert duplicate.json()["error"]["code"] == "conflito"


def test_retorna_400_para_filtros_invalidos_e_patch_vazio(client):
    invalid_filter = client.get(
        "/api/produtos",
        params={"min_preco": 20, "max_preco": 10},
    )
    assert invalid_filter.status_code == 400
    assert "mínimo" in invalid_filter.json()["error"]["message"]

    non_finite_filter = client.get(
        "/api/produtos",
        params={"min_preco": "NaN"},
    )
    assert non_finite_filter.status_code == 400
    assert "finito" in non_finite_filter.json()["error"]["message"]

    created = client.post("/api/produtos", json=payload()).json()
    empty_patch = client.patch(f"/api/produtos/{created['id']}", json={})
    assert empty_patch.status_code == 400
    assert "ao menos um campo" in empty_patch.json()["error"]["message"]


def test_busca_trata_curingas_como_texto_e_ordenacao_nao_aceita_sql(client):
    client.post("/api/produtos", json=payload(nome="Mouse 100%"))
    client.post("/api/produtos", json=payload(nome="Mouse comum"))

    literal_search = client.get("/api/produtos", params={"q": "%"})
    assert literal_search.status_code == 200
    assert [item["nome"] for item in literal_search.json()["items"]] == ["Mouse 100%"]

    injection_search = client.get(
        "/api/produtos",
        params={"q": "' OR 1=1 --"},
    )
    assert injection_search.status_code == 200
    assert injection_search.json()["items"] == []

    invalid_sort = client.get(
        "/api/produtos",
        params={"ordenar_por": "nome; DROP TABLE produtos"},
    )
    assert invalid_sort.status_code == 400
    assert client.get("/api/produtos").status_code == 200


def test_rotas_inexistentes_retornam_404(client):
    assert client.get("/api/produtos/999").status_code == 404
    assert client.put("/api/produtos/999", json=payload()).status_code == 404
    assert client.patch("/api/produtos/999", json={"estoque": 2}).status_code == 404
    assert client.delete("/api/produtos/999").status_code == 404
    unknown_route = client.get("/api/nao-existe")
    assert unknown_route.status_code == 404
    assert unknown_route.json()["error"]["code"] == "nao_encontrado"


def test_erro_interno_nao_expoe_detalhes(client, monkeypatch):
    def falhar(**_kwargs):
        raise RuntimeError("detalhe interno")

    monkeypatch.setattr("api.banco.listar_paginado", falhar)
    response = client.get("/api/produtos")
    assert response.status_code == 500
    assert response.json()["error"]["message"] == (
        "Ocorreu um erro interno. Tente novamente."
    )
    assert "detalhe interno" not in response.text
