import streamlit as st

import banco

st.set_page_config(page_title="Cadastro de produtos", layout="wide")
banco.iniciar()
st.title("Cadastro de produtos")

if "aviso" in st.session_state:
    st.success(st.session_state.pop("aviso"))


def concluir(mensagem):
    st.session_state["aviso"] = mensagem
    st.rerun()


aba_lista, aba_novo, aba_editar = st.tabs(["Consultar", "Novo", "Editar / Excluir"])

with aba_lista:  # READ
    busca = st.text_input("Buscar pelo nome")
    st.dataframe(
        banco.listar(busca),
        hide_index=True,
        column_config={"preco": st.column_config.NumberColumn("preco", format="R$ %.2f")},
    )

with aba_novo:  # CREATE
    with st.form("novo", clear_on_submit=False):
        nome = st.text_input("Nome")
        categoria = st.selectbox("Categoria", banco.CATEGORIAS)
        preco = st.number_input("Preço (R$)", min_value=0.0, step=1.0)
        estoque = st.number_input("Estoque", min_value=0, step=1)
        if st.form_submit_button("Cadastrar"):
            try:
                banco.criar(nome, categoria, preco, estoque)
            except ValueError as e:
                st.error(e)
            else:
                concluir("Produto cadastrado.")

with aba_editar:  # UPDATE e DELETE
    produtos = {p["id"]: p for p in banco.listar()}
    if not produtos:
        st.info("Nenhum produto cadastrado.")
    else:
        id_ = st.selectbox("Produto", list(produtos), format_func=lambda i: produtos[i]["nome"])
        p = produtos[id_]
        # o id na chave faz os campos recarregarem ao trocar de produto
        with st.form(f"editar_{id_}"):
            nome = st.text_input("Nome", p["nome"], key=f"nome_{id_}")
            categoria = st.selectbox(
                "Categoria", banco.CATEGORIAS, banco.CATEGORIAS.index(p["categoria"]), key=f"cat_{id_}"
            )
            preco = st.number_input("Preço (R$)", 0.0, value=p["preco"], step=1.0, key=f"preco_{id_}")
            estoque = st.number_input("Estoque", 0, value=p["estoque"], step=1, key=f"est_{id_}")
            if st.form_submit_button("Salvar alterações"):
                try:
                    banco.atualizar(id_, nome, categoria, preco, estoque)
                except ValueError as e:
                    st.error(e)
                else:
                    concluir("Produto atualizado.")

        confirmar = st.checkbox("Confirmo que quero excluir", key=f"conf_{id_}")
        if st.button("Excluir produto", disabled=not confirmar):
            banco.excluir(id_)
            concluir("Produto excluído.")
