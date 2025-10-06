# -*- coding: utf-8 -*-
import os
import pandas as pd
import numpy as np
import plotly.express as px
from datetime import date, datetime
import streamlit as st
from dateutil.relativedelta import relativedelta

import db

# ---------- SETUP DB ----------
db.init_db()

# ---------- PAGE CONFIG ----------
st.set_page_config(page_title="Finance App — Fluxo", page_icon="💸", layout="wide")
with open(os.path.join("assets","theme.css"), "r", encoding="utf-8") as f:
    st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)

# ---------- HELPERS ----------
KIND_OPTIONS = ["Receita","Despesa"]
PAYMENT_METHODS = ["Dinheiro","Débito","Crédito à vista","Crédito parcelado","PIX","Transferência"]

@st.cache_data(ttl=10)
def load_df():
    rows = db.fetchall("""
        SELECT e.id, e.date, e.kind, c.name AS category, sc.name AS subcategory,
               e.amount, e.payment_method, e.notes
        FROM entries e
        JOIN categories c ON c.id = e.category_id
        LEFT JOIN subcategories sc ON sc.id = e.subcategory_id
        ORDER BY e.date DESC, e.id DESC
    """)
    df = pd.DataFrame(rows) if rows else pd.DataFrame(columns=[
        "id","date","kind","category","subcategory","amount","payment_method","notes"
    ])
    if not df.empty:
        df["date"] = pd.to_datetime(df["date"]).dt.date
    return df

def get_categories(kind=None):
    if kind:
        rows = db.fetchall("SELECT id,name FROM categories WHERE kind=:k ORDER BY name", {"k":kind})
    else:
        rows = db.fetchall("SELECT id,name FROM categories ORDER BY name")
    return rows

def get_subcategories(category_id):
    rows = db.fetchall("SELECT id,name FROM subcategories WHERE category_id=:c ORDER BY name", {"c":category_id})
    return rows

def ensure_category(name, kind):
    found = db.fetchone("SELECT id FROM categories WHERE name=:n", {"n":name})
    if found: return found["id"]
    db.execute("INSERT INTO categories(name,kind) VALUES(:n,:k)", {"n":name,"k":kind})
    return db.fetchone("SELECT id FROM categories WHERE name=:n", {"n":name})["id"]

def ensure_subcategory(category_id, name):
    found = db.fetchone("SELECT id FROM subcategories WHERE category_id=:c AND name=:n", {"c":category_id,"n":name})
    if found: return found["id"]
    db.execute("INSERT INTO subcategories(category_id,name) VALUES(:c,:n)", {"c":category_id,"n":name})
    return db.fetchone("SELECT id FROM subcategories WHERE category_id=:c AND name=:n", {"c":category_id,"n":name})["id"]

def compute_card_fee(row, settings):
    if not settings["show_card_fees"]:
        return 0.0
    m = row.get("payment_method","")
    perc = 0.0
    if m == "Débito":
        perc = settings["fee_debito"]
    elif m == "Crédito à vista":
        perc = settings["fee_credito_vista"]
    elif m == "Crédito parcelado":
        perc = settings["fee_credito_parc"]
    elif m == "PIX":
        perc = settings["fee_pix"]
    elif m == "Transferência":
        perc = settings["fee_transf"]
    elif m == "Dinheiro":
        perc = settings["fee_dinheiro"]
    return (row["amount"] * (perc/100.0)) if row["kind"]=="Receita" else 0.0

def get_settings():
    s = db.fetchone("SELECT * FROM settings WHERE id=1")
    return s

def update_settings(values: dict):
    q = """UPDATE settings SET
            company_name=:company_name,
            show_card_fees=:show,
            fee_debito=:fd, fee_credito_vista=:fcv, fee_credito_parc=:fcp,
            fee_pix=:fpix, fee_transf=:ftr, fee_dinheiro=:fdin
           WHERE id=1"""
    db.execute(q, dict(company_name=values["company_name"],
                       show=int(values["show_card_fees"]),
                       fd=values["fee_debito"],
                       fcv=values["fee_credito_vista"],
                       fcp=values["fee_credito_parc"],
                       fpix=values["fee_pix"],
                       ftr=values["fee_transf"],
                       fdin=values["fee_dinheiro"]))

# ---------- SIDEBAR ----------
s = get_settings()
st.sidebar.header("⚙️ Configurações")
company = st.sidebar.text_input("Nome da empresa", value=s["company_name"] or "Minha Empresa")
show_fees = st.sidebar.checkbox("Considerar taxas por forma de pagamento", value=bool(s["show_card_fees"]))
cols = st.sidebar.columns(2)
with cols[0]:
    fee_debito = st.number_input("Taxa Débito (%)", 0.0, 100.0, float(s["fee_debito"] or 0.0), step=0.05)
    fee_credito_vista = st.number_input("Taxa Crédito à vista (%)", 0.0, 100.0, float(s["fee_credito_vista"] or 0.0), step=0.05)
    fee_credito_parc = st.number_input("Taxa Crédito parcelado (%)", 0.0, 100.0, float(s["fee_credito_parc"] or 0.0), step=0.05)
with cols[1]:
    fee_pix = st.number_input("Taxa PIX (%)", 0.0, 100.0, float(s["fee_pix"] or 0.0), step=0.05)
    fee_transf = st.number_input("Taxa Transferência (%)", 0.0, 100.0, float(s["fee_transf"] or 0.0), step=0.05)
    fee_dinheiro = st.number_input("Taxa Dinheiro (%)", 0.0, 100.0, float(s["fee_dinheiro"] or 0.0), step=0.05)

if st.sidebar.button("Salvar configurações"):
    update_settings(dict(company_name=company, show_card_fees=show_fees,
                         fee_debito=fee_debito, fee_credito_vista=fee_credito_vista,
                         fee_credito_parc=fee_credito_parc, fee_pix=fee_pix,
                         fee_transf=fee_transf, fee_dinheiro=fee_dinheiro))
    st.sidebar.success("Configurações salvas.")
    st.cache_data.clear()

# ---------- HEADER ----------
st.title(f"💸 {company} — Fluxo Financeiro")
st.caption("Lançamentos rápidos • Relatórios por categoria/subcategoria • Lucro líquido")

# ---------- ENTRY FORM ----------
st.subheader("🧾 Novo lançamento")
with st.form("entry_form", clear_on_submit=True):
    c1, c2, c3, c4 = st.columns([1,1,1,1])
    with c1:
        dt = st.date_input("Data", value=date.today())
        kind = st.selectbox("Tipo", KIND_OPTIONS, index=0)
    with c2:
        cat_kind = kind
        cats = get_categories(cat_kind)
        cat_names = [c["name"] for c in cats]
        cat = st.selectbox("Categoria", ["(nova)"] + cat_names)
        if cat == "(nova)":
            cat_new = st.text_input("Nova categoria")
        else:
            cat_new = ""
    with c3:
        if cat == "(nova)" and cat_new.strip():
            cat_id_preview = None
            subs = []
        else:
            cat_id_preview = next((c["id"] for c in cats if c["name"]==cat), None)
            subs = get_subcategories(cat_id_preview) if cat_id_preview else []
        sub_names = [s["name"] for s in subs]
        sub = st.selectbox("Subcategoria", ["(nova)"] + sub_names)
        if sub == "(nova)":
            sub_new = st.text_input("Nova subcategoria")
        else:
            sub_new = ""
    with c4:
        amount = st.number_input("Valor (R$)", min_value=0.0, value=0.0, step=1.0, format="%.2f")
        pm = st.selectbox("Forma de pagamento", PAYMENT_METHODS)
        notes = st.text_input("Observações", "")

    submitted = st.form_submit_button("Adicionar")
    if submitted:
        # ensure category & subcategory
        if cat=="(nova)":
            if not cat_new.strip():
                st.error("Informe o nome da nova categoria."); st.stop()
            cat_id = ensure_category(cat_new.strip(), kind)
        else:
            cat_id = next((c["id"] for c in cats if c["name"]==cat), None)

        if sub=="(nova)" and sub_new.strip():
            sub_id = ensure_subcategory(cat_id, sub_new.strip())
        else:
            sub_id = next((s["id"] for s in subs if s["name"]==sub), None)

        db.execute("""INSERT INTO entries(date,kind,category_id,subcategory_id,amount,payment_method,notes)
                      VALUES(:date,:kind,:cat,:sub,:amount,:pm,:notes)""",
                   dict(date=str(dt), kind=kind, cat=cat_id, sub=sub_id, amount=amount, pm=pm, notes=notes))
        st.success("Lançamento adicionado.")
        st.cache_data.clear()

# ---------- DATA ----------
df = load_df()

# ---------- FILTERS ----------
st.subheader("🔎 Filtros")
f1, f2, f3, f4 = st.columns([1,1,1,1])
with f1:
    period = st.date_input("Período", value=(date.today().replace(day=1), date.today()))
with f2:
    kind_f = st.multiselect("Tipos", KIND_OPTIONS, default=KIND_OPTIONS)
with f3:
    cats_all = sorted(df["category"].dropna().unique().tolist()) if not df.empty else []
    cats_sel = st.multiselect("Categorias", cats_all, default=cats_all[:5])
with f4:
    pm_sel = st.multiselect("Forma de pagamento", PAYMENT_METHODS, default=[])

def apply_filters(df):
    if df.empty: return df
    start, end = period if isinstance(period, tuple) else (period, period)
    m = (df["date"] >= start) & (df["date"] <= end)
    m &= df["kind"].isin(kind_f)
    if cats_sel: m &= df["category"].isin(cats_sel)
    if pm_sel: m &= df["payment_method"].isin(pm_sel)
    return df[m].copy()

dfv = apply_filters(df)

# ---------- FEES ----------
settings = get_settings()
if not dfv.empty:
    dfv["fee"] = dfv.apply(lambda r: compute_card_fee(r, settings), axis=1)
else:
    dfv["fee"] = []

# ---------- KPIs ----------
colA, colB, colC, colD = st.columns(4)
def money(x): return "R$ {:,.2f}".format(float(x)).replace(",", "X").replace(".", ",").replace("X", ".")

receitas_bruto = dfv.loc[dfv["kind"]=="Receita", "amount"].sum()
taxas = dfv.loc[dfv["kind"]=="Receita", "fee"].sum()
despesas = dfv.loc[dfv["kind"]=="Despesa", "amount"].sum()
liquido = receitas_bruto - taxas - despesas

for c, title, value in [(colA,"Receitas (Bruto)",receitas_bruto),
                        (colB,"Taxas",taxas),
                        (colC,"Despesas",despesas),
                        (colD,"Lucro Líquido",liquido)]:
    with c:
        st.markdown(f"""<div class="kpi"><h3>{title}</h3><div class="value">{money(value)}</div></div>""", unsafe_allow_html=True)

st.divider()

# ---------- CHARTS ----------
if not dfv.empty:
    # Série mensal (yyyy-mm)
    dm = dfv.copy()
    dm["month"] = pd.to_datetime(dm["date"]).dt.to_period("M").astype(str)
    g_receita = dm[dm["kind"]=="Receita"].groupby("month", as_index=False).agg(bruto=("amount","sum"),
                                                                               taxas=("fee","sum"))
    g_receita["liquido"] = g_receita["bruto"] - g_receita["taxas"]
    fig = px.bar(g_receita, x="month", y=["bruto","taxas","liquido"],
                 barmode="group", title="Bruto x Taxas x Líquido (Mensal)")
    st.plotly_chart(fig, use_container_width=True)

    c1, c2 = st.columns(2)
    with c1:
        # Por categoria
        gcat = dm.groupby(["kind","category"], as_index=False)["amount"].sum()
        fig2 = px.bar(gcat, x="category", y="amount", color="kind", title="Total por Categoria")
        st.plotly_chart(fig2, use_container_width=True)
    with c2:
        # Por subcategoria (top 12)
        gsub = dm.groupby(["kind","subcategory"], as_index=False)["amount"].sum().sort_values("amount", ascending=False).head(12)
        fig3 = px.bar(gsub, x="subcategory", y="amount", color="kind", title="Top Subcategorias")
        st.plotly_chart(fig3, use_container_width=True)

# ---------- TABLE & EXPORT ----------
st.subheader("📄 Lançamentos")
st.dataframe(dfv, use_container_width=True, hide_index=True)
csv = dfv.to_csv(index=False).encode("utf-8")
st.download_button("Exportar CSV", data=csv, file_name="lancamentos_filtrados.csv", mime="text/csv")
