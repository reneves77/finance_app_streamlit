# Finance App — Entradas & Saídas (Streamlit + SQLite)

Um app rápido e simples para controlar **entradas** e **saídas** da sua empresa,
com **categorias**, **subcategorias**, **relatórios por categoria**, e **lucro líquido**.
Identidade visual moderna e colorida.

## Como rodar
1. Instale dependências:
   ```bash
   pip install -r requirements.txt
   ```
2. Rode o app:
   ```bash
   streamlit run app.py
   ```
3. O banco (`data/finance.db`) é criado automaticamente.

## Recursos
- Lançamentos rápidos (Data, Tipo: Receita/Despesa, Categoria, Subcategoria, Valor, Forma de pagamento, Observações).
- Cadastro de **Categorias/Subcategorias** (com relação 1:N).
- Relatórios:
  - **Resumo**: Bruto Receitas, Despesas, Taxas (opcional), **Lucro Líquido**.
  - **Por Mês**: série mensal.
  - **Por Categoria/Subcategoria**: totais e gráficos.
- Filtros por período, categoria e forma de pagamento.
- Exportação CSV.
- Tema visual com cores fortes e cartões de KPI.

## Estrutura
- `app.py` — interface Streamlit.
- `db.py` — acesso SQLite e operações CRUD.
- `data/` — banco local.
- `assets/theme.css` — estilos visuais.

## Observação sobre taxas de cartão
Se quiser controlar **taxas de cartão**, ative nas configurações do app
e informe a % por forma de pagamento (Débito, Crédito à vista, Crédito parcelado, PIX, etc.).
