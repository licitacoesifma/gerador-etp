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

- **As 16 seções do ETP**, na sequência do ETP Digital / Compras.gov.br
  — modelo: ETP 81/2026, UASG 158128 (`origem/etp-modelo-158128-000081-2026.pdf`),
  campos em `origem/section-templates.json`.
- **Gerar o ETP a partir do DFD**: no bloco “📎 Documento de
  Formalização de Demanda (DFD)”, anexe o DFD em PDF, DOCX, TXT ou MD e
  clique em “Gerar ETP a partir do DFD”. Com o modo IA ativo (chave
  própria na barra lateral), a IA lê o DFD e preenche as 16 seções com o
  que estiver nele — o que não estiver no DFD vira `[PREENCHER: ...]`
  para você revisar, e campos já preenchidos não são sobrescritos. Sem
  chave de IA, o app só mostra o texto extraído do DFD.
- **Seções obrigatórias marcadas na hora de preencher**: as seções 2, 7,
  8, 9 e 15 (incisos I, IV, VI, VIII e XIII do art. 18, §1º) aparecem com
  ★ nas abas e, ao abrir a seção, com um aviso verde dizendo o inciso e
  quais campos são obrigatórios (marcados com *). Não há mais bloco de
  validação na página de geração — a validação completa aparece só na
  página “Exportar e salvar”, antes de baixar o documento. Regras do
  schema original: título 5–200, objeto 10–500, justificativa mín. 50
  caracteres, UASG com 6 dígitos, valores ≥ 0.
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
  aquela seção (capítulo 4.1), a base legal e o principal risco apontado
  pelo TCU. Fonte: *Licitações & Contratos: Orientações e Jurisprudência
  do TCU*, 5ª edição, Brasília: TCU, 2025, capítulo 4.1 (p. 223-289).
  As notas estão em `origem/notas-tcu.json`; o capítulo 4.1 extraído
  está em `origem/manual-tcu-etp-somente.md` e o manual completo, em
  `origem/manual-tcu-licitacoes-contratos-5ed.md` (referência local, não
  vai para o GitHub por ser um arquivo de 3,2 MB). **As notas são
  orientação para quem preenche e não entram no documento exportado.**
- **Visual institucional do IFMA**: tema com as cores do Manual de
  Identidade Visual do IFMA — verde #2F9E41 (Pantone 362 C), vermelho
  #CD191E (Pantone 187 C) e azul #2D2D87 —, tipografia Open Sans,
  cabeçalho verde com filete vermelho e o tripé Ensino, Pesquisa e
  Extensão. Os documentos exportados (PDF, DOCX e Markdown) também
  trazem o cabeçalho do IFMA.

## Notas do Manual do TCU — mapeamento das seções

A sequência das seções é a do ETP Digital / Compras.gov.br (ETP 81/2026,
UASG 158128). A nota de cada seção indica o inciso correspondente do
art. 18, §1º, da Lei 14.133/2021:

| Seção no gerador | Inciso da Lei 14.133/2021, art. 18, §1º | Manual do TCU |
|---|---|---|
| 1. Informações Básicas | — (IN Seges 58/2022, art. 9º) | 4.1 |
| 2. Descrição da necessidade | I (obrigatório) | 4.1.1 |
| 3. Área requisitante | I (IN Seges 58/2022, art. 8º) | 4.1.1 |
| 4. Descrição dos Requisitos da Contratação | III | 4.1.3 |
| 5. Levantamento de Mercado | V | 4.1.5 |
| 6. Descrição da solução como um todo | VII | 4.1.7 |
| 7. Estimativa das Quantidades a serem Contratadas | IV (obrigatório) | 4.1.4 |
| 8. Estimativa do Valor da Contratação | VI (obrigatório) | 4.1.6 |
| 9. Justificativa para o Parcelamento ou não da Solução | VIII (obrigatório) | 4.1.8 |
| 10. Contratações Correlatas e/ou Interdependentes | XI | 4.1.11 |
| 11. Alinhamento entre a Contratação e o Planejamento | II | 4.1.2 |
| 12. Benefícios a serem alcançados com a contratação | IX | 4.1.9 |
| 13. Providências a serem Adotadas | X | 4.1.10 |
| 14. Possíveis Impactos Ambientais | XII | 4.1.12 |
| 15. Declaração de Viabilidade | XIII (obrigatório) | 4.1.13 |
| 16. Responsáveis | — (IN Seges 58/2022, art. 8º) | 4.1 |

Com essa sequência, todos os elementos do art. 18, §1º, têm seção
própria — inclusive a previsão no PCA (seção 11) e as quantidades com
memória de cálculo (seção 7), que não existiam no formato anterior.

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
│   ├── section-templates.json   # 16 seções e campos, na sequência do ETP Digital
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
