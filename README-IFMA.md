# Gerador de ETP — IFMA

Gerador de **Estudo Técnico Preliminar (ETP)** conforme a Lei 14.133/2021,
art. 18, §1º, feito para o IFMA a partir de um recorte do **ETP Express**.

> ⚠️ **Sistema assistivo.** Não substitui análise jurídica especializada
> nem a responsabilidade administrativa. Verifique todas as informações
> antes de qualquer encaminhamento. O uso é por conta e risco do usuário.

Licença: **MIT** — Copyright (c) 2025 CONFENGE AVALIAÇÕES E INTELIGÊNCIA
ARTIFICIAL LTDA. Ver `LICENSE` e `origem/CREDITS.md` (o aviso de copyright
deve ser mantido em qualquer cópia).

## O que este gerador faz

- **As 13 seções do ETP** (art. 18, §1º), com os mesmos campos do ETP
  Express original (`origem/section-templates.json`).
- **Validação das seções mínimas obrigatórias: I, IV, VI, VIII e XIII**,
  com as regras do schema original (título 5–200, objeto 10–500,
  justificativa mín. 50 caracteres, UASG com 6 dígitos, valores ≥ 0).
- **Identificação**: órgão (padrão: IFMA), UASG, unidade demandante,
  responsável técnico, data e objeto.
- **Tipo de contratação** (Geral, Obras, TI, Serviços, Materiais) com
  campos específicos de cada tipo.
- **Geração por modelo offline**: monta um texto-base a partir do que
  você preencheu. Funciona **sem chave de API e sem internet**. Não
  inventa leis, valores, datas ou processos — o que falta aparece como
  `[PREENCHER: ...]` para você revisar.
- **Melhoria por IA (opcional)**: na barra lateral, em “🔑 Chave de IA
  — modo IA”, escolha o provedor — OpenAI (gpt-4o-mini, gpt-4o), Google
  Gemini (gemini-2.5-flash, gemini-2.5-pro, gemini-2.0-flash) ou Anthropic
  Claude (claude-sonnet-4-5, claude-haiku-4-5, claude-opus-4-1) —, cole a
  sua chave, escolha o modelo e clique em “Ativar modo IA” — há também um
  botão “Testar chave”. A chave fica só naquela sessão, não é salva em
  arquivo nem vai para o GitHub; para deixar a IA sempre ativa, configure
  `OPENAI_API_KEY`, `GEMINI_API_KEY` ou `ANTHROPIC_API_KEY` nos Secrets do
  Streamlit Cloud. Sem chave, o botão “Melhorar com IA” avisa e o modelo
  offline continua funcionando.
- **Exportação**: PDF, DOCX (Word), JSON e Markdown.
- **Salvar / carregar**: baixe o ETP em JSON e carregue depois para
  continuar — o app não tem banco de dados.
- **Notas explicativas do Manual do TCU em cada seção**: ao abrir uma
  aba, aparece uma caixa azul com o que o Manual do TCU diz sobre
  aquela seção (item 4.1.x), a base legal e o principal risco apontado
  pelo TCU. As notas estão em `origem/notas-tcu.json` e o manual
  completo, em `origem/manual-tcu-etp-somente.md`. **As notas são
  orientação para quem preenche e não entram no documento exportado.**

## Notas do Manual do TCU — mapeamento das seções

A ordem das seções neste gerador é a do modelo original do ETP Express,
e não a ordem dos incisos do art. 18, §1º, da Lei 14.133/2021. A nota de
cada seção indica o inciso correspondente, para não confundir a
numeração:

| Seção no gerador | Inciso da Lei 14.133/2021, art. 18, §1º | Manual do TCU |
|---|---|---|
| 1. Necessidade da Contratação | I (obrigatório) | 4.1.1 |
| 2. Objetivos da Contratação | sem inciso próprio (desdobra I e IX) | 4.1 e 4.1.9 |
| 3. Descrição da Solução | VII | 4.1.7 |
| 4. Requisitos da Contratação | III | 4.1.3 |
| 5. Levantamento de Mercado | V | 4.1.5 |
| 6. Estimativa de Preços | VI (obrigatório) | 4.1.6 |
| 7. Justificativa para o Parcelamento | VIII (obrigatório) | 4.1.8 |
| 8. Adequação Orçamentária | sem inciso próprio no §1º (art. 18, caput, e art. 72, IV) | 4.1.2 e 4.1.6 |
| 9. Resultados Pretendidos | IX | 4.1.9 |
| 10. Providências a serem Adotadas | X | 4.1.10 |
| 11. Possíveis Impactos Ambientais | XII | 4.1.12 |
| 12. Declaração de Viabilidade | XIII (obrigatório) | 4.1.13 |
| 13. Contratações Correlatas | XI | 4.1.11 |

**Atenção — dois elementos da Lei não têm aba própria neste gerador:**
II, previsão da contratação no PCA (Manual do TCU, 4.1.2), e IV,
estimativas das quantidades com memória de cálculo (Manual do TCU,
4.1.4, elemento obrigatório). O app avisa isso num quadro no topo da
página de geração. Até que sejam criadas abas próprias, registre a
previsão no PCA na Identificação ou na Seção I, e as quantidades com
memória de cálculo no campo Metodologia da Seção VI.

## O que ficou de fora de propósito

Este é só o gerador. Não inclui (eram do ETP Express completo):

- Login/cadastro e controle de acesso (não há usuários aqui)
- Contratos e fiscalização, Edital, Termo de Referência
- Pesquisa de Preços (PNCP/Compras.gov.br)
- RAG com pgvector, chat com IA e orquestração multiagente completa
- Backend NestJS, Postgres e Redis

Se um dia precisar disso, o projeto completo está no ETP Express original
(ver `origem/CREDITS.md`).

## Como rodar — só GitHub + Streamlit Cloud, sem servidor backend

### 1. Criar o repositório no GitHub

1. Em https://github.com/new, crie um repositório **vazio** (sem README,
   sem .gitignore, sem licença — já estão aqui), por exemplo
   `etp-express-ifma-gerador`.

### 2. Enviar o código

```bash
cd etp-express-ifma-gerador
git remote add origin https://github.com/SEU-USUARIO/etp-express-ifma-gerador.git
git branch -M main
git push -u origin main
```

> ⚠️ Confira com `git status` que nenhum arquivo com segredo aparece.
> O `.gitignore` já cobre `.streamlit/secrets.toml`, `.env` e `.venv/`.

### 3. Deploy no Streamlit Cloud

1. Em https://share.streamlit.io → **New app** → repositório
   `etp-express-ifma-gerador`, branch `main`, **Main file path:**
   `streamlit_app/app.py`.
2. **Sem chave OpenAI, já funciona**: o modelo offline não precisa de
   segredo nenhum.
3. Se quiser a melhoria por IA, em **Advanced settings → Secrets**:
   ```toml
   OPENAI_API_KEY = "sk-..."
   ```
4. **Deploy.** Pronto — não há backend para subir, o app é só o Streamlit.

### 4. Rodar localmente (opcional)

```bash
cd streamlit_app
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

Abra http://localhost:8501

Para a IA local, crie `streamlit_app/.streamlit/secrets.toml` com a
chave (arquivo ignorado pelo git) ou exporte `OPENAI_API_KEY`.

## Estrutura

```
etp-express-ifma-gerador/
├── LICENSE                  # MIT original (CONFENGE, 2025)
├── README-IFMA.md           # este arquivo
├── .gitignore
├── .github/workflows/smoke.yml
├── origem/                  # recorte fiel do ETP Express
│   ├── LICENSE
│   ├── section-templates.json   # 13 seções e campos
│   ├── etpWizardSchema.ts       # regras de validação
│   ├── prompts/                 # prompts YAML do orquestrador
│   └── CREDITS.md               # atribuição à CONFENGE
└── streamlit_app/
    ├── app.py               # o gerador (standalone)
    ├── requirements.txt     # streamlit, requests, python-docx, fpdf2
    ├── .streamlit/config.toml
    └── README.md
```

## O que o Kristiano precisa para rodar

- [ ] Conta no GitHub + nome do repositório
- [ ] Conta no Streamlit Cloud (login com GitHub)
- [ ] (Opcional, só para a IA) chave da OpenAI — sem ela, o gerador
      funciona normalmente com o modelo offline
