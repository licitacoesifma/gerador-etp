# Gerador de ETP — IFMA (Streamlit, standalone)

Gerador de Estudo Técnico Preliminar conforme a Lei 14.133/2021,
art. 18, §1º. **Não precisa de backend, banco de dados, Redis nem login.**

## Rodar localmente

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

Abra http://localhost:8501

## Chave OpenAI (opcional) — modo IA

Na barra lateral do app, em “🔑 Chave da OpenAI — modo IA”, cole a sua
chave (começa com `sk-`), escolha o modelo (`gpt-4o-mini` ou `gpt-4o`) e
clique em “Ativar modo IA”. Há um botão “Testar chave” e um “Remover minha
chave”. A chave fica só naquela sessão — não é salva em arquivo nem vai
para o GitHub.

Sem chave, o app funciona 100% com o modelo offline (texto-base por
modelo). Para ativar o botão “Melhorar com IA” sem digitar toda vez, crie
`.streamlit/secrets.toml` (não versionado) com:

```toml
OPENAI_API_KEY = "sk-..."
# OPENAI_MODEL = "gpt-4o-mini"
```

Ou exporte `OPENAI_API_KEY` no ambiente.

## Estrutura

- `app.py` — app completo: 13 seções, validação, modelo offline,
  melhoria por IA, exportação PDF/DOCX/JSON/Markdown, salvar/carregar.
- Os dados das seções vêm de `../origem/section-templates.json`
  (o mesmo arquivo do ETP Express original).
