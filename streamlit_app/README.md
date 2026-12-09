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

## Chave de IA (opcional) — modo IA

Na barra lateral do app, em “🔑 Chave de IA — modo IA”, escolha o provedor
— **OpenAI** (`gpt-4o-mini`, `gpt-4o`), **Google Gemini**
(`gemini-2.5-flash`, `gemini-2.5-pro`, `gemini-2.0-flash`) ou **Anthropic
Claude** (`claude-sonnet-4-5`, `claude-haiku-4-5`, `claude-opus-4-1`) —,
cole a sua chave, escolha o modelo e clique em “Ativar modo IA”. Há um
botão “Testar chave” e um “Remover minha chave”. A chave fica só naquela
sessão — não é salva em arquivo nem vai para o GitHub.

Onde pegar cada chave: OpenAI em platform.openai.com/api-keys, Gemini no
Google AI Studio (aistudio.google.com), Claude no Anthropic Console
(console.anthropic.com).

Sem chave, o app funciona 100% com o modelo offline (texto-base por
modelo). Para ativar o botão “Melhorar com IA” sem digitar toda vez, crie
`.streamlit/secrets.toml` (não versionado) com uma das chaves:

```toml
OPENAI_API_KEY = "sk-..."
GEMINI_API_KEY = "AIza..."
ANTHROPIC_API_KEY = "sk-ant-..."
```

Ou exporte a variável de ambiente correspondente.

## Estrutura

- `app.py` — app completo: 16 seções, validação, modelo offline,
  melhoria por IA, exportação PDF/DOCX/JSON/Markdown, salvar/carregar.
- Os dados das seções vêm de `../origem/section-templates.json`
  (o mesmo arquivo do ETP Express original).
