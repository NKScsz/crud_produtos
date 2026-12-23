import { useCallback, useEffect, useMemo, useState } from "react";
import {
  ArrowDown,
  ArrowUp,
  Boxes,
  Check,
  ChevronDown,
  CircleAlert,
  LayoutDashboard,
  LoaderCircle,
  Moon,
  Package,
  Pencil,
  Plus,
  Search,
  Sparkles,
  Sun,
  Trash2,
  X,
} from "lucide-react";

const money = new Intl.NumberFormat("pt-BR", {
  style: "currency",
  currency: "BRL",
});

const categoryColors = {
  Informática: "blue",
  Móveis: "purple",
  Periféricos: "orange",
  Papelaria: "green",
};

const demoMode = import.meta.env.VITE_DEMO_MODE === "true";
const demoStorageKey = "norte-produtos-demo-v1";
const demoCategories = ["Informática", "Móveis", "Periféricos", "Papelaria"];
const demoProducts = [
  { id: 1, nome: "Notebook 14", categoria: "Informática", preco: 2243.4, estoque: 3 },
  { id: 2, nome: "Cadeira ergonômica", categoria: "Móveis", preco: 789.9, estoque: 12 },
  { id: 3, nome: "Teclado mecânico", categoria: "Periféricos", preco: 359.9, estoque: 24 },
  { id: 4, nome: "Caderno A4", categoria: "Papelaria", preco: 18.5, estoque: 5 },
];
const profileStorageKey = "norte-profile-v1";
const themeStorageKey = "norte-theme-v1";
const defaultProfile = { name: "Administrador", role: "Gerente da loja" };
const emptyForm = { nome: "", categoria: "", preco: "", estoque: "" };

function getInitials(name) {
  return name
    .trim()
    .split(/\s+/)
    .slice(0, 2)
    .map((part) => part[0])
    .join("")
    .toLocaleUpperCase("pt-BR");
}

function readDemoProducts() {
  const saved = localStorage.getItem(demoStorageKey);
  if (saved === null) {
    localStorage.setItem(demoStorageKey, JSON.stringify(demoProducts));
    return demoProducts;
  }
  const products = JSON.parse(saved);
  if (!Array.isArray(products)) {
    throw new Error("Os dados salvos neste navegador estão inválidos.");
  }
  return products;
}

function requestDemo(path, options) {
  const method = options.method || "GET";
  const url = new URL(path, window.location.origin);
  if (url.pathname === "/api/categorias" && method === "GET") {
    return demoCategories;
  }

  if (url.pathname === "/api/produtos" && method === "GET") {
    const query = (url.searchParams.get("q") || "").trim().toLocaleLowerCase("pt-BR");
    return readDemoProducts().filter((product) =>
      product.nome.toLocaleLowerCase("pt-BR").includes(query),
    );
  }

  let products = readDemoProducts();
  if (url.pathname === "/api/produtos" && method === "POST") {
    const product = JSON.parse(options.body);
    const name = product.nome.trim();
    if (!name) throw new Error("Informe o nome do produto.");
    if (!demoCategories.includes(product.categoria)) throw new Error("Categoria inválida.");
    if (!Number.isFinite(product.preco) || product.preco < 0 ||
      !Number.isInteger(product.estoque) || product.estoque < 0) {
      throw new Error("Preço e estoque devem ser valores válidos e não negativos.");
    }
    if (products.some((item) => item.nome.toLocaleLowerCase("pt-BR") === name.toLocaleLowerCase("pt-BR"))) {
      throw new Error("Já existe um produto com esse nome.");
    }
    const created = {
      id: Math.max(0, ...products.map((item) => item.id)) + 1,
      ...product,
      nome: name,
    };
    products = [...products, created];
    localStorage.setItem(demoStorageKey, JSON.stringify(products));
    return created;
  }

  const match = url.pathname.match(/^\/api\/produtos\/(\d+)$/);
  if (match) {
    const id = Number(match[1]);
    const index = products.findIndex((product) => product.id === id);
    if (index < 0) throw new Error("Produto não encontrado.");
    if (method === "DELETE") {
      products = products.filter((product) => product.id !== id);
      localStorage.setItem(demoStorageKey, JSON.stringify(products));
      return null;
    }
    if (method === "PUT") {
      const product = JSON.parse(options.body);
      const name = product.nome.trim();
      if (!name) throw new Error("Informe o nome do produto.");
      if (!demoCategories.includes(product.categoria)) throw new Error("Categoria inválida.");
      if (!Number.isFinite(product.preco) || product.preco < 0 ||
        !Number.isInteger(product.estoque) || product.estoque < 0) {
        throw new Error("Preço e estoque devem ser valores válidos e não negativos.");
      }
      if (products.some((item) => item.id !== id && item.nome.toLocaleLowerCase("pt-BR") === name.toLocaleLowerCase("pt-BR"))) {
        throw new Error("Já existe um produto com esse nome.");
      }
      products[index] = { ...product, id, nome: name };
      localStorage.setItem(demoStorageKey, JSON.stringify(products));
      return products[index];
    }
  }

  throw new Error("Operação não suportada no modo de demonstração.");
}

async function request(path, options = {}) {
  if (demoMode) return requestDemo(path, options);
  const response = await fetch(path, {
    ...options,
    headers: {
      ...(options.body ? { "Content-Type": "application/json" } : {}),
      ...options.headers,
    },
  });
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    throw new Error(body.detail || "Não foi possível concluir a operação.");
  }
  return response.status === 204 ? null : response.json();
}

function App() {
  const [theme, setTheme] = useState(() =>
    localStorage.getItem(themeStorageKey) === "dark" ? "dark" : "light",
  );
  const [profile, setProfile] = useState(() => {
    const saved = localStorage.getItem(profileStorageKey);
    return saved ? { ...defaultProfile, ...JSON.parse(saved) } : defaultProfile;
  });
  const [profileForm, setProfileForm] = useState(profile);
  const [profileError, setProfileError] = useState("");
  const [profileOpen, setProfileOpen] = useState(false);
  const [activeNav, setActiveNav] = useState(() =>
    window.location.hash === "#produtos" ? "products" : "overview",
  );
  const [products, setProducts] = useState([]);
  const [categories, setCategories] = useState([]);
  const [search, setSearch] = useState("");
  const [categoryFilter, setCategoryFilter] = useState("Todas as categorias");
  const [sortAscending, setSortAscending] = useState(true);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [modal, setModal] = useState(null);
  const [form, setForm] = useState(emptyForm);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    localStorage.setItem(themeStorageKey, theme);
  }, [theme]);

  useEffect(() => {
    const updateActiveNav = () =>
      setActiveNav(window.location.hash === "#produtos" ? "products" : "overview");
    window.addEventListener("hashchange", updateActiveNav);
    return () => window.removeEventListener("hashchange", updateActiveNav);
  }, []);

  const loadProducts = useCallback(async () => {
    try {
      setError("");
      const [items, groups] = await Promise.all([
        request("/api/produtos"),
        request("/api/categorias"),
      ]);
      setProducts(items);
      setCategories(groups);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadProducts();
  }, [loadProducts]);

  useEffect(() => {
    if (!notice) return undefined;
    const timeout = window.setTimeout(() => setNotice(""), 3200);
    return () => window.clearTimeout(timeout);
  }, [notice]);

  const filteredProducts = useMemo(() => {
    const query = search.trim().toLocaleLowerCase("pt-BR");
    return products
      .filter((product) => product.nome.toLocaleLowerCase("pt-BR").includes(query))
      .filter(
        (product) =>
          categoryFilter === "Todas as categorias" ||
          product.categoria === categoryFilter,
      )
      .sort((a, b) =>
        sortAscending
          ? a.nome.localeCompare(b.nome, "pt-BR")
          : b.nome.localeCompare(a.nome, "pt-BR"),
      );
  }, [products, search, categoryFilter, sortAscending]);

  const stockCount = products.reduce((sum, product) => sum + product.estoque, 0);
  const totalValue = products.reduce(
    (sum, product) => sum + product.preco * product.estoque,
    0,
  );
  const lowStock = products.filter((product) => product.estoque <= 5).length;

  function openCreate() {
    setForm({ ...emptyForm, categoria: categories[0] || "" });
    setModal({ mode: "create" });
  }

  function openEdit(product) {
    setForm({
      nome: product.nome,
      categoria: product.categoria,
      preco: String(product.preco),
      estoque: String(product.estoque),
    });
    setModal({ mode: "edit", product });
  }

  async function saveProduct(event) {
    event.preventDefault();
    setSaving(true);
    try {
      const payload = {
        nome: form.nome.trim(),
        categoria: form.categoria,
        preco: Number(form.preco),
        estoque: Number(form.estoque),
      };
      if (modal.mode === "edit") {
        await request(`/api/produtos/${modal.product.id}`, {
          method: "PUT",
          body: JSON.stringify(payload),
        });
        setNotice("Produto atualizado com sucesso.");
      } else {
        await request("/api/produtos", {
          method: "POST",
          body: JSON.stringify(payload),
        });
        setNotice("Produto cadastrado com sucesso.");
      }
      setModal(null);
      await loadProducts();
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  }

  async function deleteProduct(product) {
    if (!window.confirm(`Excluir "${product.nome}"? Esta ação não pode ser desfeita.`)) {
      return;
    }
    try {
      await request(`/api/produtos/${product.id}`, { method: "DELETE" });
      setNotice("Produto excluído.");
      await loadProducts();
    } catch (err) {
      setError(err.message);
    }
  }

  function openProfile() {
    setProfileForm(profile);
    setProfileError("");
    setProfileOpen(true);
  }

  function saveProfile(event) {
    event.preventDefault();
    const updated = {
      name: profileForm.name.trim(),
      role: profileForm.role.trim(),
    };
    if (!updated.name || !updated.role) {
      setProfileError("Informe um nome e um cargo válidos.");
      return;
    }
    try {
      localStorage.setItem(profileStorageKey, JSON.stringify(updated));
      setProfile(updated);
      setProfileOpen(false);
      setNotice("Perfil atualizado.");
    } catch (err) {
      setProfileError(`Não foi possível salvar o perfil: ${err.message}`);
    }
  }

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <a className="brand" href="#" aria-label="Estoque">
          <span className="brand-mark"><Boxes size={21} strokeWidth={2.2} /></span>
          <span className="brand-name">norte<span>.</span></span>
        </a>
        <div className="side-label">MENU PRINCIPAL</div>
        <nav className="side-nav">
          <a className={`nav-item ${activeNav === "overview" ? "active" : ""}`} href="#visao-geral" onClick={() => setActiveNav("overview")}>
            <LayoutDashboard size={18} /> <span>Visão geral</span>
          </a>
          <a className={`nav-item ${activeNav === "products" ? "active" : ""}`} href="#produtos" onClick={() => setActiveNav("products")}>
            <Package size={18} /> <span>Produtos</span>
            <span className="nav-count">{products.length}</span>
          </a>
        </nav>
        <div className="sidebar-bottom">
          <div className="sidebar-help-icon"><Sparkles size={16} /></div>
          <p>Seu estoque,<br />sempre em ordem.</p>
          <span>Gerencie seus produtos em um só lugar.</span>
        </div>
        <button className="profile" type="button" onClick={openProfile} aria-label="Configurar perfil" title="Configurar perfil">
          <div className="avatar">{getInitials(profile.name)}</div>
          <div className="profile-info"><strong>{profile.name}</strong><span>{profile.role}</span></div>
          <ChevronDown size={16} className="profile-chevron" />
        </button>
      </aside>

      <main className="main-content">
        <header className="topbar">
          <div className="breadcrumb">Painel <span>/</span> <strong>Produtos</strong></div>
          <div className="topbar-right">
            <span className="status-dot" />{demoMode ? " Demonstração · dados neste navegador" : " Sistema operacional"}
            <button className="theme-toggle" type="button" onClick={() => setTheme(theme === "dark" ? "light" : "dark")} aria-label={theme === "dark" ? "Ativar tema claro" : "Ativar tema escuro"} title={theme === "dark" ? "Tema claro" : "Tema escuro"}>
              {theme === "dark" ? <Sun size={17} /> : <Moon size={17} />}
            </button>
            <button className="top-avatar" type="button" onClick={openProfile} aria-label="Configurar perfil">{getInitials(profile.name)}</button>
          </div>
        </header>

        <div className="page-content">
          <div className="page-heading">
            <div>
              <div className="eyebrow">{new Intl.DateTimeFormat("pt-BR", { weekday: "long", day: "2-digit", month: "long" }).format(new Date())}</div>
              <h1>Produtos <span className="heading-count">{products.length}</span></h1>
              <p>Acompanhe e gerencie os produtos do seu estoque.</p>
            </div>
            <button className="primary-button" onClick={openCreate}>
              <Plus size={18} strokeWidth={2.4} /> Novo produto
            </button>
          </div>

          <section className="stats-grid" id="visao-geral" aria-label="Resumo do estoque">
            <article className="stat-card">
              <div className="stat-top"><span>Total de produtos</span><span className="stat-icon icon-blue"><Package size={18} /></span></div>
              <div className="stat-value">{products.length}</div>
              <div className="stat-foot"><span className="trend neutral"><Boxes size={13} /> Catálogo ativo</span><span>itens cadastrados</span></div>
            </article>
            <article className="stat-card">
              <div className="stat-top"><span>Unidades em estoque</span><span className="stat-icon icon-green"><Boxes size={18} /></span></div>
              <div className="stat-value">{stockCount.toLocaleString("pt-BR")}</div>
              <div className="stat-foot"><span className="trend positive"><ArrowUp size={13} /> Disponíveis</span><span>unidades no total</span></div>
            </article>
            <article className="stat-card">
              <div className="stat-top"><span>Valor em estoque</span><span className="stat-icon icon-purple"><Sparkles size={18} /></span></div>
              <div className="stat-value">{money.format(totalValue)}</div>
              <div className="stat-foot"><span className="trend neutral">Valor estimado</span><span>preço × quantidade</span></div>
            </article>
            <article className="stat-card">
              <div className="stat-top"><span>Estoque baixo</span><span className="stat-icon icon-orange"><CircleAlert size={18} /></span></div>
              <div className="stat-value">{lowStock}</div>
              <div className="stat-foot"><span className={lowStock ? "trend warning" : "trend positive"}>{lowStock ? <ArrowDown size={13} /> : <Check size={13} />}{lowStock ? " Atenção necessária" : " Tudo certo"}</span><span>5 unidades ou menos</span></div>
            </article>
          </section>

          <section className="table-card" id="produtos">
            <div className="table-heading">
              <div><h2>Todos os produtos</h2><p>Consulte, edite e organize os itens cadastrados.</p></div>
              <button className="outline-button" onClick={loadProducts} title="Atualizar lista"><LoaderCircle size={16} className={loading ? "spin" : ""} /> Atualizar</button>
            </div>
            <div className="toolbar">
              <label className="search-box">
                <Search size={17} />
                <input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Buscar produto pelo nome..." />
                {search && <button className="clear-search" onClick={() => setSearch("")} aria-label="Limpar busca"><X size={15} /></button>}
              </label>
              <label className="filter-select">
                <select value={categoryFilter} onChange={(event) => setCategoryFilter(event.target.value)}>
                  <option>Todas as categorias</option>
                  {categories.map((category) => <option key={category}>{category}</option>)}
                </select>
                <ChevronDown size={15} />
              </label>
              <span className="results-count">{filteredProducts.length} {filteredProducts.length === 1 ? "produto" : "produtos"}</span>
            </div>

            {error && <div className="error-banner"><CircleAlert size={17} /><span>{error}</span><button onClick={() => setError("")} aria-label="Fechar erro"><X size={16} /></button></div>}

            <div className="table-wrap">
              <table>
                <thead><tr>
                  <th><button className="sort-button" onClick={() => setSortAscending(!sortAscending)}>PRODUTO {sortAscending ? <ArrowDown size={13} /> : <ArrowUp size={13} />}</button></th>
                  <th>CATEGORIA</th><th>PREÇO</th><th>ESTOQUE</th><th>STATUS</th><th className="actions-heading">AÇÕES</th>
                </tr></thead>
                <tbody>
                  {loading ? (
                    <tr><td colSpan="6" className="empty-row"><LoaderCircle size={22} className="spin" />Carregando produtos...</td></tr>
                  ) : filteredProducts.length === 0 ? (
                    <tr><td colSpan="6" className="empty-row"><Package size={24} /><strong>{products.length ? "Nenhum produto encontrado" : "Seu catálogo está vazio"}</strong><span>{products.length ? "Tente mudar a busca ou o filtro." : "Cadastre seu primeiro produto para começar."}</span>{!products.length && <button className="primary-button small" onClick={openCreate}><Plus size={16} /> Cadastrar produto</button>}</td></tr>
                  ) : filteredProducts.map((product) => {
                    const isLow = product.estoque <= 5;
                    return <tr key={product.id}>
                      <td><div className="product-cell"><div className={`product-icon ${categoryColors[product.categoria] || "blue"}`}><Package size={17} /></div><div className="product-name"><strong>{product.nome}</strong><span>SKU-{String(product.id).padStart(4, "0")}</span></div></div></td>
                      <td><span className={`category-pill ${categoryColors[product.categoria] || "blue"}`}><span />{product.categoria}</span></td>
                      <td className="price-cell">{money.format(product.preco)}</td>
                      <td><span className={`stock-number ${isLow ? "low" : ""}`}>{product.estoque}<span> un.</span></span></td>
                      <td><span className={`status-pill ${isLow ? "status-low" : "status-ok"}`}><span />{isLow ? "Estoque baixo" : "Disponível"}</span></td>
                      <td><div className="row-actions"><button title="Editar produto" aria-label={`Editar ${product.nome}`} onClick={() => openEdit(product)}><Pencil size={16} /></button><button className="delete-action" title="Excluir produto" aria-label={`Excluir ${product.nome}`} onClick={() => deleteProduct(product)}><Trash2 size={16} /></button></div></td>
                    </tr>;
                  })}
                </tbody>
              </table>
            </div>
            <div className="table-footer"><span>Exibindo <strong>{filteredProducts.length}</strong> de <strong>{products.length}</strong> produtos</span><span>Dados atualizados agora</span></div>
          </section>
          <footer className="page-footer"><span>© 2026 Norte Estoque</span><span>Feito para manter tudo em movimento <span className="footer-heart">♥</span></span></footer>
        </div>
      </main>

      {notice && <div className="toast"><span><Check size={16} /></span>{notice}<button onClick={() => setNotice("")} aria-label="Fechar"><X size={15} /></button></div>}

      {modal && <div className="modal-backdrop" onMouseDown={(event) => { if (event.target === event.currentTarget) setModal(null); }}>
        <section className="modal" role="dialog" aria-modal="true" aria-labelledby="modal-title">
          <div className="modal-heading"><div><div className="modal-icon"><Package size={20} /></div><div><h2 id="modal-title">{modal.mode === "edit" ? "Editar produto" : "Novo produto"}</h2><p>{modal.mode === "edit" ? "Atualize as informações do produto." : "Preencha os dados para adicionar ao catálogo."}</p></div></div><button onClick={() => setModal(null)} aria-label="Fechar"><X size={19} /></button></div>
          <form onSubmit={saveProduct}>
            <label className="form-field">Nome do produto<input autoFocus required maxLength="200" value={form.nome} onChange={(event) => setForm({ ...form, nome: event.target.value })} placeholder="Ex.: Teclado mecânico" /></label>
            <label className="form-field">Categoria<select required value={form.categoria} onChange={(event) => setForm({ ...form, categoria: event.target.value })}><option value="" disabled>Selecione uma categoria</option>{categories.map((category) => <option key={category}>{category}</option>)}</select></label>
            <div className="form-row">
              <label className="form-field">Preço (R$)<input required type="number" min="0" step="0.01" value={form.preco} onChange={(event) => setForm({ ...form, preco: event.target.value })} placeholder="0,00" /></label>
              <label className="form-field">Estoque (un.)<input required type="number" min="0" step="1" value={form.estoque} onChange={(event) => setForm({ ...form, estoque: event.target.value })} placeholder="0" /></label>
            </div>
            <div className="modal-actions"><button type="button" className="outline-button" onClick={() => setModal(null)}>Cancelar</button><button className="primary-button" disabled={saving}>{saving ? <LoaderCircle size={17} className="spin" /> : <Check size={17} />}{modal.mode === "edit" ? "Salvar alterações" : "Cadastrar produto"}</button></div>
          </form>
        </section>
      </div>}

      {profileOpen && <div className="modal-backdrop" onMouseDown={(event) => { if (event.target === event.currentTarget) setProfileOpen(false); }}>
        <section className="modal profile-modal" role="dialog" aria-modal="true" aria-labelledby="profile-title">
          <div className="modal-heading"><div><div className="modal-icon"><Pencil size={19} /></div><div><h2 id="profile-title">Configurar perfil</h2><p>Personalize como seu perfil aparece no painel.</p></div></div><button type="button" onClick={() => setProfileOpen(false)} aria-label="Fechar"><X size={19} /></button></div>
          <form onSubmit={saveProfile}>
            <label className="form-field">Nome<input autoFocus required maxLength="60" value={profileForm.name} onChange={(event) => setProfileForm({ ...profileForm, name: event.target.value })} placeholder="Seu nome" /></label>
            <label className="form-field">Cargo<input required maxLength="60" value={profileForm.role} onChange={(event) => setProfileForm({ ...profileForm, role: event.target.value })} placeholder="Ex.: Gerente da loja" /></label>
            {profileError && <p className="form-error" role="alert">{profileError}</p>}
            <div className="modal-actions"><button type="button" className="outline-button" onClick={() => setProfileOpen(false)}>Cancelar</button><button className="primary-button"><Check size={17} /> Salvar perfil</button></div>
          </form>
        </section>
      </div>}
    </div>
  );
}

export default App;
