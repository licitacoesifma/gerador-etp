# Créditos e origem

## De onde veio

Este projeto é um **recorte derivado** do **ETP Express**, um sistema de
elaboração assistida de Estudos Técnicos Preliminares (ETP) conforme a
Lei 14.133/2021.

- **Projeto original:** ETP Express
- **Titular do copyright:** CONFENGE AVALIAÇÕES E INTELIGÊNCIA ARTIFICIAL LTDA.
- **Licença original:** MIT License — Copyright (c) 2025 CONFENGE
  AVALIAÇÕES E INTELIGÊNCIA ARTIFICIAL LTDA. (ver `LICENSE` na raiz e
  `origem/LICENSE`)
- **Repositório original:** https://github.com/tjsasakifln/etp-express

## O que foi aproveitado (pasta `origem/`)

Cópias fiéis, sem alteração, do projeto original:

| Arquivo em `origem/` | Origem no ETP Express |
|---|---|
| `LICENSE` | `LICENSE` |
| `section-templates.json` | `frontend/public/data/section-templates.json` — as 13 seções do ETP e seus campos no original. **Atenção:** este arquivo foi reestruturado em 09/12/2026 para as 16 seções do ETP Digital / Compras.gov.br (modelo ETP 81/2026, UASG 158128, em `origem/etp-modelo-158128-000081-2026.pdf`) — já não é cópia fiel do original. |
| `etp-modelo-158128-000081-2026.pdf` | Estudo Técnico Preliminar 81/2026 (UASG 158128), gerado pelo ETP Digital / Compras.gov.br — modelo da sequência de 16 seções adotada aqui. Arquivo de referência local, não vai para o GitHub (o envio em lote só aceita texto). |
| `manual-tcu-etp-somente.md` | Capítulo 4.1, Estudo Técnico Preliminar, do Manual do TCU abaixo — fonte das notas explicativas de cada seção (`notas-tcu.json`). |
| `manual-tcu-licitacoes-contratos-5ed.md` | *Licitações & Contratos: Orientações e Jurisprudência do TCU*, 5ª edição, Brasília: TCU, 2025, 1.017 p. Manual completo, referência local (não vai para o GitHub por ser um arquivo de 3,2 MB). |
| `manual-identidade-ifma.pdf` | Manual de Identidade Visual do IFMA (2015) — fonte do tema do app: cores verde #2F9E41, vermelho #CD191E e azul #2D2D87, tipografia Open Sans. Arquivo de referência local, não vai para o GitHub. |
| `etpWizardSchema.ts` | `frontend/src/schemas/etpWizardSchema.ts` — regras de validação do assistente (tamanhos mínimos/máximos, UASG com 6 dígitos etc.) |
| `prompts/orchestrator.yaml` | `backend/prompts/orchestrator.yaml` — prompt-base do orquestrador |
| `prompts/legal.yaml` | `backend/prompts/legal.yaml` — conformidade legal (Lei 14.133/2021, IN SEGES/ME 40/2020) |
| `prompts/anti-hallucination.yaml` | `backend/prompts/anti-hallucination.yaml` — regras contra invenção de fatos |
| `prompts/clareza.yaml` | `backend/prompts/clareza.yaml` — clareza e legibilidade |
| `prompts/fundamentacao.yaml` | `backend/prompts/fundamentacao.yaml` — fundamentação |
| `prompts/simplificacao.yaml` | `backend/prompts/simplificacao.yaml` — simplificação de linguagem |
| `prompts/prompt-template.schema.json` | `backend/prompts/prompt-template.schema.json` |

Também foram lidos como referência (sem copiar o código):
`frontend/src/pages/CreateETPPage.tsx` e `ETPEditor.tsx` (fluxo do
assistente e do editor), `backend/src/modules/etps`, `sections`,
`orchestrator` e `templates` (endpoints e regras do backend).

## O que é novo aqui

O aplicativo em `streamlit_app/` foi **escrito do zero** para o IFMA:
um gerador de ETP standalone em Streamlit, sem o backend NestJS, sem
Postgres e sem Redis do projeto original. Ele usa os templates e as
regras acima, gera texto-base por modelo offline e, opcionalmente,
melhora o texto com a API da OpenAI se houver chave configurada.

## Licença deste recorte

MIT License, nos mesmos termos do original. O aviso de copyright da
CONFENGE deve ser mantido em todas as cópias ou partes substanciais,
conforme a licença MIT. As modificações e o app Streamlit novo são
distribuídos sob a mesma licença MIT.
