# Gerador de ETP — IFMA (standalone, sem backend)
"""
Gerador de Estudo Técnico Preliminar (ETP) para o IFMA, conforme a
Lei 14.133/2021, art. 18, §1º.

STANDALONE: não precisa de backend NestJS, Postgres, Redis nem login.
Os dados vivem na sessão do navegador; salve em JSON para não perder.

Base fiel ao ETP Express (ver origem/CREDITS.md):
- 16 seções e campos: origem/section-templates.json, na sequência do
  ETP Digital / Compras.gov.br (modelo: origem/etp-modelo-158128-000081-2026.pdf,
  ETP 81/2026, UASG 158128).
- Regras de validação: origem/etpWizardSchema.ts (título 5–200, objeto
  10–500, justificativa mín. 50, UASG com 6 dígitos, valores >= 0).
- Seções mínimas obrigatórias (Lei 14.133/2021, art. 18, § 2º — incisos
  I, IV, VI, VIII e XIII): seções 2, 7, 8, 9 e 15 (isRequired=true).
- Prompts de IA (quando há chave OpenAI): origem/prompts/*.yaml
  (orquestrador, legal, anti-alucinação, clareza).

Modos de geração:
1. Modelo offline (sempre disponível): monta texto-base a partir do que
   você preencheu. NÃO inventa leis, valores, datas ou processos.
2. Melhoria por IA (opcional): usa a API do provedor escolhido na barra
   lateral — OpenAI, Google Gemini ou Anthropic Claude. Digite a sua chave
   na barra lateral (“Chave de IA — modo IA”, só nesta sessão) ou configure
   OPENAI_API_KEY / GEMINI_API_KEY / ANTHROPIC_API_KEY em
   .streamlit/secrets.toml ou na variável de ambiente.

AVISO: sistema assistivo. Não substitui análise jurídica nem a
responsabilidade administrativa. Verifique tudo antes do uso oficial.
Licença: MIT — Copyright (c) 2025 CONFENGE AVALIAÇÕES E INTELIGÊNCIA
ARTIFICIAL LTDA. (ver LICENSE).
"""

import json
import os
from datetime import date
from io import BytesIO
from pathlib import Path

import streamlit as st

# ---------------------------------------------------------------------------
# Constantes (de origem/etpWizardSchema.ts)
# ---------------------------------------------------------------------------
TITLE_MIN, TITLE_MAX = 5, 200
OBJETO_MIN, OBJETO_MAX = 10, 500
JUSTIFICATIVA_MIN, JUSTIFICATIVA_MAX = 50, 5000
UASG_LEN = 6

TEMPLATE_TYPES = {
    "Geral": "geral",
    "Obras e serviços de engenharia": "obras",
    "Tecnologia da Informação (TI)": "ti",
    "Serviços continuados": "servicos",
    "Materiais / bens": "materiais",
}

# Campos específicos por tipo de contratação (etpWizardSchema.ts,
# obrasDynamicFieldsSchema, tiDynamicFieldsSchema, servicosDynamicFieldsSchema,
# materiaisDynamicFieldsSchema). Todos opcionais.
DYNAMIC_FIELDS = {
    "obras": [
        ("artRrt", "ART / RRT", "text"),
        ("memorialDescritivo", "Memorial descritivo", "area"),
        ("cronogramaFisicoFinanceiro", "Cronograma físico-financeiro", "area"),
        ("bdiReferencia", "BDI de referência (%)", "number"),
        ("projetoBasico", "Projeto básico", "area"),
        ("projetoExecutivo", "Projeto executivo", "area"),
        ("licencasAmbientais", "Licenças ambientais", "area"),
        ("planilhaOrcamentaria", "Planilha orçamentária", "area"),
    ],
    "ti": [
        ("especificacoesTecnicas", "Especificações técnicas", "area"),
        ("nivelServico", "Nível de serviço", "area"),
        ("metodologiaTrabalho", "Metodologia de trabalho (ágil, cascata ou híbrida)", "text"),
        ("requisitosSeguranca", "Requisitos de segurança", "area"),
        ("slaMetricas", "SLA e métricas", "area"),
        ("arquiteturaTecnica", "Arquitetura técnica", "area"),
        ("integracaoSistemas", "Integração com sistemas", "area"),
        ("lgpdConformidade", "Conformidade com a LGPD", "area"),
    ],
    "servicos": [
        ("produtividade", "Produtividade", "area"),
        ("postosTrabalho", "Postos de trabalho (quantidade)", "number"),
        ("frequenciaServico", "Frequência do serviço", "text"),
        ("indicadoresDesempenho", "Indicadores de desempenho (um por linha)", "area"),
        ("materiaisEquipamentos", "Materiais e equipamentos", "area"),
        ("uniformesEpi", "Uniformes e EPI", "area"),
        ("convencaoColetiva", "Convenção coletiva", "text"),
        ("transicaoContratual", "Transição contratual", "area"),
    ],
    "materiais": [
        ("especificacoesTecnicas", "Especificações técnicas", "area"),
        ("garantiaMinima", "Garantia mínima", "text"),
        ("assistenciaTecnica", "Assistência técnica", "area"),
        ("catalogo", "Catálogo", "text"),
        ("amostraTeste", "Amostra / teste", "text"),
        ("laudosTecnicos", "Laudos técnicos", "area"),
        ("normasAplicaveis", "Normas aplicáveis", "area"),
        ("embalagensTransporte", "Embalagens e transporte", "area"),
        ("instalacaoTreinamento", "Instalação e treinamento", "area"),
    ],
}

FALLBACK_SECTIONS = [
    (1, "1. Informações Básicas"),
    (2, "2. Descrição da necessidade"),
    (3, "3. Área requisitante"),
    (4, "4. Descrição dos Requisitos da Contratação"),
    (5, "5. Levantamento de Mercado"),
    (6, "6. Descrição da solução como um todo"),
    (7, "7. Estimativa das Quantidades a serem Contratadas"),
    (8, "8. Estimativa do Valor da Contratação"),
    (9, "9. Justificativa para o Parcelamento ou não da Solução"),
    (10, "10. Contratações Correlatas e/ou Interdependentes"),
    (11, "11. Alinhamento entre a Contratação e o Planejamento"),
    (12, "12. Benefícios a serem alcançados com a contratação"),
    (13, "13. Providências a serem Adotadas"),
    (14, "14. Possíveis Impactos Ambientais"),
    (15, "15. Declaração de Viabilidade"),
    (16, "16. Responsáveis"),
]

DISCLAIMER = (
    "DISCLAIMER: este sistema é assistivo e não substitui análise jurídica "
    "especializada nem a responsabilidade administrativa. Verifique todas as "
    "informações antes de qualquer encaminhamento. O uso é por conta e risco "
    "do usuário. (Conforme o aviso do ETP Express original e o prompt legal "
    "em origem/prompts/legal.yaml.)"
)

st.set_page_config(page_title="Gerador de ETP — IFMA", page_icon="📄", layout="wide")


# ---------------------------------------------------------------------------
# Identidade visual IFMA — Manual de Identidade Visual do IFMA (2015)
# Cores primárias: verde #2F9E41 (Pantone 362 C), vermelho #CD191E
# (Pantone 187 C), preto e azul #2D2D87. Tipografia: Open Sans.
# Valores: Inovação, Integração, Diversidade e Identidade.
# Tripé: Ensino, Pesquisa e Extensão.
# ---------------------------------------------------------------------------
IFMA_GREEN = "#2F9E41"
IFMA_GREEN_DARK = "#1E6B2E"
IFMA_RED = "#CD191E"
IFMA_BLUE = "#2D2D87"
IFMA_GREEN_LIGHT = "#EAF5EC"


def inject_ifma_style():
    """Tipografia Open Sans e cores IFMA em botões, abas e barra lateral."""
    st.markdown(
        "<style>"
        "@import url('https://fonts.googleapis.com/css2?family=Open+Sans:wght@400;600;700;800&display=swap');"
        "html, body, [class*='css'] {font-family: 'Open Sans', sans-serif;}"
        ".block-container {padding-top: 1.2rem; max-width: 1100px;}"
        "h1, h2, h3 {font-family: 'Open Sans', sans-serif; color: #1A1A1A;}"
        "div.stButton > button[kind='primary'] {background-color: #2F9E41; border-color: #2F9E41; font-weight: 700;}"
        "div.stButton > button[kind='primary']:hover {background-color: #248031; border-color: #248031;}"
        "div.stDownloadButton > button {background-color: #2F9E41; border-color: #2F9E41; color: #FFFFFF; font-weight: 700;}"
        "div.stDownloadButton > button:hover {background-color: #248031; border-color: #248031; color: #FFFFFF;}"
        ".stTabs [data-baseweb='tab'] {font-size: 0.85rem; padding: 0.4rem 0.6rem; font-family: 'Open Sans', sans-serif;}"
        ".stTabs [data-baseweb='tab'][aria-selected='true'] {color: #1E6B2E; border-bottom-color: #2F9E41;}"
        "[data-testid='stSidebar'] {background-color: #F7FAF7;}"
        "[data-testid='stSidebar'] h1 {color: #1E6B2E;}"
        "</style>",
        unsafe_allow_html=True,
    )


def ifma_header(title: str, subtitle: str):
    """Cabeçalho institucional: faixa verde, wordmark IFMA e filete vermelho."""
    st.markdown(
        f"<div style='background-color: {IFMA_GREEN}; border-radius: 8px; padding: 18px 22px 14px 22px; margin-bottom: 4px;'>"
        f"<div style='color: #FFFFFF; font-size: 12px; font-weight: 700; letter-spacing: 2px;'>"
        "INSTITUTO FEDERAL DO MARANHÃO</div>"
        f"<div style='color: #FFFFFF; font-size: 26px; font-weight: 800; line-height: 1.2; margin-top: 4px;'>{title}</div>"
        f"<div style='color: #DFF2E3; font-size: 14px; margin-top: 4px;'>{subtitle}</div>"
        "</div>"
        f"<div style='height: 4px; background-color: {IFMA_RED}; border-radius: 0 0 8px 8px; margin-bottom: 16px;'></div>",
        unsafe_allow_html=True,
    )


# ---------------------------------------------------------------------------
# Carregamento das 16 seções (origem/section-templates.json)
# ---------------------------------------------------------------------------
@st.cache_data
def load_section_templates():
    path = Path(__file__).resolve().parent.parent / "origem" / "section-templates.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return sorted(data, key=lambda s: s.get("number", 99))
    except Exception:
        return [
            {"number": n, "title": t, "description": "", "isRequired": n in (2, 7, 8, 9, 15), "fields": []}
            for n, t in FALLBACK_SECTIONS
        ]


SECTIONS = load_section_templates()
MANDATORY_NUMBERS = [s["number"] for s in SECTIONS if s.get("isRequired")]


# ---------------------------------------------------------------------------
# Notas explicativas do Manual do TCU (origem/notas-tcu.json)
# Uma nota por seção, com a base legal e o item do manual. As notas são
# orientação para quem preenche — NÃO entram no documento exportado.
# ---------------------------------------------------------------------------
@st.cache_data
def load_tcu_notes():
    path = Path(__file__).resolve().parent.parent / "origem" / "notas-tcu.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        notes = {n["secao"]: n for n in data.get("notas", [])}
        return notes, data.get("itens_sem_aba_propria", []), data.get("fonte", "")
    except Exception:
        return {}, [], ""


TCU_NOTES, TCU_MISSING_ITEMS, TCU_SOURCE = load_tcu_notes()


def tcu_note_box(section_number: int):
    """Mostra a nota explicativa do Manual do TCU da seção, se houver."""
    note = TCU_NOTES.get(section_number)
    if not note:
        return
    st.info(
        f"📘 **Nota do Manual do TCU — {note.get('manual', '')}**\n\n"
        f"{note.get('nota', '')}\n\n"
        f"⚠️ *Risco apontado pelo TCU: {note.get('risco', '')}*"
    )
    st.caption(
        f"Base legal: {note.get('lei', '')} · Fonte: {note.get('manual', '')} — "
        "nota de orientação, não entra no documento exportado."
    )


def new_etp() -> dict:
    return {
        "title": "",
        "orgao": "Instituto Federal do Maranhão — IFMA",
        "uasg": "",
        "unidade": "",
        "responsavel_nome": "",
        "responsavel_matricula": "",
        "data": date.today().isoformat(),
        "objeto": "",
        "template_type": "Geral",
        "dynamic": {},
        "sections": {},  # {numero: {campo: valor}}
        "generated_by_model": [],  # seções preenchidas pelo modelo offline
    }


if "etp" not in st.session_state:
    st.session_state["etp"] = new_etp()


def sec_value(number: int, field: str, default=""):
    return st.session_state["etp"]["sections"].get(str(number), {}).get(field, default)


def set_sec_value(number: int, field: str, value):
    st.session_state["etp"]["sections"].setdefault(str(number), {})[field] = value


def brl(value) -> str:
    try:
        return f"R$ {float(value):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    except (TypeError, ValueError):
        return "não informado"


# ---------------------------------------------------------------------------
# Validação (regras de origem/etpWizardSchema.ts)
# ---------------------------------------------------------------------------
def validate(etp: dict) -> list:
    errors = []
    title = (etp.get("title") or "").strip()
    if len(title) < TITLE_MIN:
        errors.append(f"Título: mínimo de {TITLE_MIN} caracteres.")
    if len(title) > TITLE_MAX:
        errors.append(f"Título: máximo de {TITLE_MAX} caracteres.")
    objeto = (etp.get("objeto") or "").strip()
    if len(objeto) < OBJETO_MIN:
        errors.append(f"Objeto: mínimo de {OBJETO_MIN} caracteres.")
    if len(objeto) > OBJETO_MAX:
        errors.append(f"Objeto: máximo de {OBJETO_MAX} caracteres.")
    uasg = (etp.get("uasg") or "").strip()
    if uasg and (not uasg.isdigit() or len(uasg) != UASG_LEN):
        errors.append("UASG: deve conter exatamente 6 dígitos numéricos.")
    just = (sec_value(2, "justification") or "").strip()
    if just and len(just) < JUSTIFICATIVA_MIN:
        errors.append(f"Seção 2 — Justificativa: mínimo de {JUSTIFICATIVA_MIN} caracteres.")
    if just and len(just) > JUSTIFICATIVA_MAX:
        errors.append(f"Seção 2 — Justificativa: máximo de {JUSTIFICATIVA_MAX} caracteres.")
    valor = sec_value(8, "estimated_value")
    if valor not in ("", None):
        try:
            if float(valor) < 0:
                errors.append("Seção 8 — Valor estimado: deve ser maior ou igual a 0.")
        except (TypeError, ValueError):
            errors.append("Seção 8 — Valor estimado: informe um número.")
    for section in SECTIONS:
        if not section.get("isRequired"):
            continue
        for field in section.get("fields", []):
            if field.get("required"):
                val = sec_value(section["number"], field["name"])
                if val is None or str(val).strip() in ("", "0", "0.0"):
                    errors.append(
                        f"Seção {section['number']} ({section['title']}) — "
                        f"campo obrigatório vazio: {field.get('label', field['name'])}."
                    )
    return errors


def mandatory_progress(etp: dict) -> tuple:
    """Retorna (preenchidos, total) dos campos obrigatórios das seções mínimas."""
    total, done = 0, 0
    for section in SECTIONS:
        if not section.get("isRequired"):
            continue
        for field in section.get("fields", []):
            if field.get("required"):
                total += 1
                val = sec_value(section["number"], field["name"])
                if val is not None and str(val).strip() not in ("", "0", "0.0"):
                    done += 1
    return done, total


# ---------------------------------------------------------------------------
# Geração por modelo offline (sem IA, sem chave)
# Regra anti-alucinação (origem/prompts/anti-hallucination.yaml): nunca
# inventar leis, valores, datas, processos ou órgãos. O que não foi
# informado aparece como [PREENCHER: ...] para revisão humana.
# ---------------------------------------------------------------------------
def model_text(number: int, etp: dict) -> dict:
    orgao = (etp.get("orgao") or "[PREENCHER: órgão/entidade]").strip() or "[PREENCHER: órgão/entidade]"
    objeto = (etp.get("objeto") or "[PREENCHER: objeto da contratação]").strip() or "[PREENCHER: objeto da contratação]"
    unidade = (etp.get("unidade") or "a unidade demandante").strip() or "a unidade demandante"
    valor = sec_value(8, "estimated_value")
    texts = {
        1: {"numero_processo": "[PREENCHER: número do processo SUAP da contratação.]"},
        2: {
            "description": (
                f"A presente contratação destina-se a atender à necessidade de {unidade} "
                f"do(a) {orgao}, consistente em: {objeto}. A ausência da contratação "
                f"comprometeria a continuidade das atividades administrativas e/ou "
                f"acadêmicas apoiadas por {unidade}."
            ),
            "justification": (
                f"A contratação justifica-se pelo interesse público na manutenção e na "
                f"melhoria dos serviços prestados pelo(a) {orgao}. [PREENCHER: descreva "
                f"a demanda concreta, com dados e análises — por exemplo, quantidades, "
                f"histórico de consumo ou de contratações anteriores — e os benefícios "
                f"esperados e os riscos de não contratar.]"
            ),
        },
        3: {"area_requisitante": f"{unidade} — área requisitante da contratação. [PREENCHER: identifique a área e a demanda que originou a contratação, com base no Documento de Formalização de Demanda.]"},
        4: {
            "functional_requirements": f"[PREENCHER: requisitos funcionais — o que a solução precisa fazer para atender {unidade}.]",
            "technical_requirements": f"[PREENCHER: requisitos técnicos objetivos e mensuráveis, sem direcionamento a marca ou fornecedor específico, conforme a IN SEGES/ME nº 40/2020.]",
            "legal_requirements": "Observância à Lei 14.133/2021 e às normas aplicáveis ao objeto. [PREENCHER: normas específicas do objeto, se houver.]",
        },
        5: {"market_analysis": "[PREENCHER: levantamento das soluções disponíveis no mercado, com fornecedores, modelos de contratação e preços de referência — sem inventar valores.]"},
        6: {"solution": f"Solução pretendida: {objeto}. [PREENCHER: descreva a solução como um todo, suas características essenciais e por que ela atende à necessidade.]"},
        7: {
            "quantities": "[PREENCHER: itens, quantidades e unidades a serem contratadas, com a relação entre a demanda prevista e os quantitativos.]",
            "calculation_memory": "[PREENCHER: memória de cálculo das quantidades e documentos que lhes dão suporte, considerando interdependências com outras contratações.]",
        },
        8: {
            "estimated_value": valor,
            "methodology": "Estimativa elaborada com base em pesquisa de preços conforme o art. 23 da Lei 14.133/2021. [PREENCHER: metodologia — ex.: mediana de preços do PNCP, contratações similares, orçamentos de fornecedores — e as fontes consultadas.]",
            "market_research": "[PREENCHER: resultados da pesquisa de mercado que sustentam o valor estimado. Não inclua valores sem fonte.]",
        },
        9: {"parceling": "[PREENCHER: justificar o parcelamento ou a não divisão da solução, considerando a viabilidade técnica e econômica e o art. 40, §2º, da Lei 14.133/2021.]"},
        10: {
            "related_contracts": "[PREENCHER: liste contratações correlatas ou interdependentes, se houver; caso não haja, registre expressamente.]",
            "analysis": "[PREENCHER: análise das relações de dependência ou de complementaridade com as contratações listadas e dos riscos de contratar isoladamente.]",
        },
        11: {
            "pca_item": "[PREENCHER: item/número da contratação no Plano de Contratações Anual.]",
            "alignment": "[PREENCHER: demonstre o alinhamento da contratação com o PCA, o PEI e o PLS, e a existência dos recursos orçamentários necessários.]",
        },
        12: {"expected_results": f"Com a contratação, espera-se: a execução de {objeto} com a qualidade requerida, a continuidade dos serviços de {unidade} e a economicidade na aplicação dos recursos públicos."},
        13: {"actions": "[PREENCHER: providências a serem adotadas antes da contratação — ex.: designação de fiscais, capacitação, adequação de espaço, cronograma.]"},
        14: {"environmental_impact": "[PREENCHER: possíveis impactos ambientais e medidas mitigadoras; se não houver impacto relevante, registre essa avaliação.]"},
        15: {"viability": "Diante do exposto, declara-se a viabilidade da contratação, condicionada à confirmação da disponibilidade orçamentária e à validação jurídica deste estudo. [PREENCHER: ajuste a conclusão após revisar todas as seções.]"},
        16: {"responsaveis": "[PREENCHER: responsáveis pela elaboração do ETP — nome, matrícula e cargo/área — da área requisitante, da área técnica e da equipe de planejamento, quando houver.]"},
    }
    return texts.get(number, {})


def fill_section_with_model(number: int):
    etp = st.session_state["etp"]
    generated = model_text(number, etp)
    for field_name, text in generated.items():
        current = sec_value(number, field_name)
        if current is None or str(current).strip() in ("", "0", "0.0"):
            set_sec_value(number, field_name, text)
    if number not in etp["generated_by_model"]:
        etp["generated_by_model"].append(number)


def fill_all_with_model():
    for section in SECTIONS:
        fill_section_with_model(section["number"])


# ---------------------------------------------------------------------------
# Melhoria por IA (opcional — OpenAI, Google Gemini ou Anthropic Claude)
# Prompts de origem/prompts/: orquestrador + legal + anti-alucinação + clareza.
# A chave é digitada pelo usuário na barra lateral (só nesta sessão) ou
# vem de st.secrets / variável de ambiente. Nada é salvo em arquivo.
# ---------------------------------------------------------------------------
AI_PROVIDERS = {
    "openai": {
        "label": "OpenAI (ChatGPT)",
        "models": ["gpt-4o-mini", "gpt-4o"],
        "key_prefix": "sk-",
        "key_help": "Chave da OpenAI, começa com sk-. Pegue em platform.openai.com/api-keys",
        "env_key": "OPENAI_API_KEY",
        "env_model": "OPENAI_MODEL",
    },
    "gemini": {
        "label": "Google Gemini",
        "models": ["gemini-2.5-flash", "gemini-2.5-pro", "gemini-2.0-flash"],
        "key_prefix": "",
        "key_help": "Chave do Google AI Studio (aistudio.google.com), geralmente começa com AIza",
        "env_key": "GEMINI_API_KEY",
        "env_model": "GEMINI_MODEL",
    },
    "claude": {
        "label": "Anthropic Claude",
        "models": ["claude-sonnet-4-5", "claude-haiku-4-5", "claude-opus-4-1"],
        "key_prefix": "sk-ant-",
        "key_help": "Chave da Anthropic Console (console.anthropic.com), começa com sk-ant-",
        "env_key": "ANTHROPIC_API_KEY",
        "env_model": "ANTHROPIC_MODEL",
    },
}


def ai_provider() -> str:
    return st.session_state.get("ai_provider", "openai")


def ai_keys() -> dict:
    keys = st.session_state.get("ai_api_keys")
    if not isinstance(keys, dict):
        keys = {}
        # Compatibilidade: chave OpenAI antiga, digitada na versão anterior.
        old = (st.session_state.get("openai_api_key") or "").strip()
        if old:
            keys["openai"] = old
        st.session_state["ai_api_keys"] = keys
    return keys


def ai_key(provider: str = None) -> str:
    """Prioridade da chave do provedor: 1) digitada pelo usuário na barra
    lateral (só nesta sessão), 2) st.secrets, 3) variável de ambiente."""
    provider = provider or ai_provider()
    user_key = (ai_keys().get(provider) or "").strip()
    if user_key:
        return user_key
    cfg = AI_PROVIDERS[provider]
    try:
        key = st.secrets.get(cfg["env_key"], "")
    except Exception:
        key = ""
    return key or os.environ.get(cfg["env_key"], "")


def ai_key_source(provider: str = None) -> str:
    provider = provider or ai_provider()
    if (ai_keys().get(provider) or "").strip():
        return "usuario"
    cfg = AI_PROVIDERS[provider]
    try:
        if st.secrets.get(cfg["env_key"], ""):
            return "secrets"
    except Exception:
        pass
    if os.environ.get(cfg["env_key"], ""):
        return "ambiente"
    return ""


def ai_model(provider: str = None) -> str:
    provider = provider or ai_provider()
    model = st.session_state.get("ai_model", "")
    if model in AI_PROVIDERS[provider]["models"]:
        return model
    return AI_PROVIDERS[provider]["models"][0]


# Compatibilidade com o código anterior (só OpenAI).
def openai_key() -> str:
    return ai_key("openai")


def openai_key_source() -> str:
    return ai_key_source("openai")


def openai_model() -> str:
    return ai_model("openai")


def test_ai_key(provider: str, key: str) -> tuple:
    """Testa a chave com uma chamada leve de listagem de modelos."""
    import requests

    label = AI_PROVIDERS[provider]["label"]
    try:
        if provider == "openai":
            resp = requests.get(
                "https://api.openai.com/v1/models",
                headers={"Authorization": f"Bearer {key}"},
                timeout=15,
            )
        elif provider == "gemini":
            resp = requests.get(
                "https://generativelanguage.googleapis.com/v1beta/models",
                params={"key": key, "pageSize": 1},
                timeout=15,
            )
        else:  # claude
            resp = requests.get(
                "https://api.anthropic.com/v1/models",
                headers={"x-api-key": key, "anthropic-version": "2023-06-01"},
                timeout=15,
            )
    except Exception as exc:
        return False, f"Não consegui falar com {label}: {exc}"
    if resp.status_code == 200:
        return True, "Chave válida. Modo IA ativado."
    if resp.status_code in (401, 403):
        return False, f"Chave inválida (HTTP {resp.status_code}). Confira se copiou a chave completa do {label}."
    return False, f"{label} respondeu HTTP {resp.status_code}: {resp.text[:200]}"


def test_openai_key(key: str) -> tuple:
    return test_ai_key("openai", key)


AI_SYSTEM_PROMPT = (
    "Você é um assistente especializado em elaboração de Estudos Técnicos "
    "Preliminares (ETP) conforme a Lei 14.133/2021 e a IN SEGES/ME nº 40/2020. "
    "Melhore o texto abaixo mantendo os fatos informados: seja objetivo e claro, "
    "use linguagem formal mas acessível, frases curtas e voz ativa. "
    "NUNCA invente números de leis ou normas, artigos, valores monetários, "
    "datas, prazos, números de processo, nomes de pessoas ou órgãos. "
    "Se faltar informação, mantenha o marcador [PREENCHER: ...] em vez de "
    "inventar. Ao final, acrescente: '⚠️ Este conteúdo requer validação "
    "jurídica antes do uso oficial.' Responda apenas com o texto melhorado."
)


def ai_chat(system_prompt: str, user_text: str, max_tokens: int = 4000, temperature: float = 0.3) -> tuple:
    """Chama o provedor de IA escolhido na barra lateral. Retorna (ok, texto_ou_erro)."""
    import requests

    provider = ai_provider()
    cfg = AI_PROVIDERS[provider]
    key = ai_key(provider)
    if not key:
        return False, f"Sem chave do {cfg['label']}. Digite a sua chave na barra lateral e clique em “Ativar modo IA”."
    model = ai_model(provider)
    if ai_key_source(provider) != "usuario":
        try:
            model = st.secrets.get(cfg["env_model"], model)
        except Exception:
            pass
    try:
        if provider == "openai":
            resp = requests.post(
                "https://api.openai.com/v1/chat/completions",
                headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
                json={
                    "model": model,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_text},
                    ],
                    "temperature": temperature,
                },
                timeout=120,
            )
            if resp.status_code != 200:
                return False, f"{cfg['label']} respondeu HTTP {resp.status_code}: {resp.text[:300]}"
            return True, resp.json()["choices"][0]["message"]["content"].strip()
        if provider == "gemini":
            resp = requests.post(
                f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                params={"key": key},
                headers={"Content-Type": "application/json"},
                json={
                    "system_instruction": {"parts": [{"text": system_prompt}]},
                    "contents": [{"parts": [{"text": user_text}]}],
                    "generationConfig": {"temperature": temperature},
                },
                timeout=120,
            )
            if resp.status_code != 200:
                return False, f"{cfg['label']} respondeu HTTP {resp.status_code}: {resp.text[:300]}"
            return True, resp.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
        # claude
        resp = requests.post(
            "https://api.anthropic.com/v1/messages",
            headers={
                "x-api-key": key,
                "anthropic-version": "2023-06-01",
                "Content-Type": "application/json",
            },
            json={
                "model": model,
                "max_tokens": max_tokens,
                "system": system_prompt,
                "messages": [{"role": "user", "content": user_text}],
                "temperature": temperature,
            },
            timeout=120,
        )
        if resp.status_code != 200:
            return False, f"{cfg['label']} respondeu HTTP {resp.status_code}: {resp.text[:300]}"
        return True, resp.json()["content"][0]["text"].strip()
    except (KeyError, IndexError, ValueError):
        return False, f"Resposta inesperada do {cfg['label']}."
    except Exception as exc:
        return False, f"Falha ao chamar {cfg['label']}: {exc}"


def improve_with_ai(text: str, section_title: str) -> tuple:
    """Retorna (ok, texto_ou_erro), no provedor escolhido na barra lateral."""
    return ai_chat(AI_SYSTEM_PROMPT, f"Seção: {section_title}\n\nTexto:\n{text}")


# ---------------------------------------------------------------------------
# DFD — Documento de Formalização de Demanda
# O usuário anexa o DFD (PDF, DOCX, TXT ou MD) e a IA preenche o ETP
# a partir dele. Nada é inventado: o que não estiver no DFD vira
# [PREENCHER: ...] para revisão humana.
# ---------------------------------------------------------------------------
DFD_SYSTEM_PROMPT = (
    "Você é um especialista em elaboração de Estudos Técnicos Preliminares (ETP) "
    "conforme a Lei 14.133/2021, art. 18, § 1º, e a IN Seges/ME 58/2022. "
    "A partir do Documento de Formalização de Demanda (DFD) abaixo, preencha as "
    "seções do ETP indicadas. Use SOMENTE informações presentes no DFD: nunca "
    "invente leis, valores, datas, quantidades, processos, nomes ou órgãos. "
    "O que não estiver no DFD, escreva exatamente '[PREENCHER: ...]' com uma "
    "descrição curta do que falta. Responda SOMENTE com um objeto JSON, sem "
    "nenhum texto fora dele, no formato: "
    "{\"identificacao\": {\"titulo\": \"...\", \"objeto\": \"...\", \"unidade\": \"...\", "
    "\"numero_processo\": \"...\"}, \"secoes\": {\"2\": {\"description\": \"...\", "
    "\"justification\": \"...\"}, \"3\": {\"area_requisitante\": \"...\"}, "
    "\"4\": {\"functional_requirements\": \"...\", \"technical_requirements\": \"...\", "
    "\"legal_requirements\": \"...\"}, \"5\": {\"market_analysis\": \"...\"}, "
    "\"6\": {\"solution\": \"...\"}, \"7\": {\"quantities\": \"...\", "
    "\"calculation_memory\": \"...\"}, \"8\": {\"estimated_value\": 0, "
    "\"methodology\": \"...\", \"market_research\": \"...\"}, "
    "\"9\": {\"parceling\": \"...\"}, \"10\": {\"related_contracts\": \"...\", "
    "\"analysis\": \"...\"}, \"11\": {\"pca_item\": \"...\", \"alignment\": \"...\"}, "
    "\"12\": {\"expected_results\": \"...\"}, \"13\": {\"actions\": \"...\"}, "
    "\"14\": {\"environmental_impact\": \"...\"}, \"15\": {\"viability\": \"...\"}, "
    "\"16\": {\"responsaveis\": \"...\"}}}. "
    "Inclua apenas as seções e os campos para os quais o DFD trouxer alguma "
    "informação. Para estimated_value, use apenas um número (sem R$, sem texto); "
    "se o DFD não trouxer valor, omita esse campo."
)


def extract_dfd_text(uploaded_file) -> tuple:
    """Extrai o texto do DFD anexado. Retorna (ok, texto_ou_erro)."""
    name = (uploaded_file.name or "").lower()
    try:
        if name.endswith(".pdf"):
            from pypdf import PdfReader

            reader = PdfReader(uploaded_file)
            parts = [(page.extract_text() or "") for page in reader.pages]
            text = "\n".join(parts).strip()
        elif name.endswith(".docx"):
            from docx import Document

            doc = Document(uploaded_file)
            text = "\n".join(p.text for p in doc.paragraphs).strip()
        elif name.endswith((".txt", ".md")):
            raw = uploaded_file.read()
            text = raw.decode("utf-8", errors="replace").strip()
        else:
            return False, "Formato não suportado. Anexe o DFD em PDF, DOCX, TXT ou MD."
    except Exception as exc:
        return False, f"Não consegui ler o arquivo: {exc}"
    if not text:
        return False, "Não encontrei texto legível no arquivo. Se for um PDF digitalizado (imagem), converta para texto antes de anexar."
    return True, text


def ai_fill_from_dfd(dfd_text: str) -> tuple:
    """Pede à IA para preencher o ETP a partir do DFD. Retorna (ok, dados_ou_erro)."""
    ok, result = ai_chat(DFD_SYSTEM_PROMPT, f"DFD:\n\n{dfd_text[:12000]}", max_tokens=8000, temperature=0.2)
    if not ok:
        return False, result
    cleaned = result.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.strip("`").strip()
        if cleaned.lower().startswith("json"):
            cleaned = cleaned[4:].strip()
    try:
        data = json.loads(cleaned)
    except ValueError:
        start = cleaned.find("{")
        end = cleaned.rfind("}")
        if start < 0 or end <= start:
            return False, "A IA não devolveu um JSON válido. Tente novamente."
        try:
            data = json.loads(cleaned[start:end + 1])
        except ValueError:
            return False, "A IA não devolveu um JSON válido. Tente novamente."
    if not isinstance(data, dict):
        return False, "A IA não devolveu um JSON válido. Tente novamente."
    return True, data


def apply_dfd_data(data: dict) -> int:
    """Aplica os dados devolvidos pela IA ao ETP em edição. Retorna nº de campos preenchidos."""
    etp = st.session_state["etp"]
    filled = 0
    ident = data.get("identificacao") or {}
    for key in ("title", "objeto", "unidade", "numero_processo"):
        value = ident.get(key)
        if isinstance(value, str) and value.strip():
            if key == "numero_processo":
                set_sec_value(1, "numero_processo", value.strip())
            else:
                etp[key] = value.strip()
            filled += 1
    sections = data.get("secoes") or {}
    valid_fields = {
        str(s["number"]): {f["name"] for f in s.get("fields", [])}
        for s in SECTIONS
    }
    for number, fields in sections.items():
        if str(number) not in valid_fields or not isinstance(fields, dict):
            continue
        for field_name, value in fields.items():
            if field_name not in valid_fields[str(number)]:
                continue
            if isinstance(value, (int, float)):
                value = str(value)
            if not isinstance(value, str) or not value.strip():
                continue
            current = sec_value(int(number), field_name)
            if current is None or str(current).strip() in ("", "0", "0.0"):
                set_sec_value(int(number), field_name, value.strip())
                filled += 1
    if filled:
        etp.setdefault("generated_by_model", [])
        if "dfd" not in etp["generated_by_model"]:
            etp["generated_by_model"].append("dfd")
    return filled


# ---------------------------------------------------------------------------
# Documento final (Markdown / DOCX / PDF / JSON)
# ---------------------------------------------------------------------------
def build_markdown(etp: dict) -> str:
    lines = []
    lines.append("**INSTITUTO FEDERAL DO MARANHÃO — IFMA**")
    lines.append("")
    lines.append(f"# Estudo Técnico Preliminar — {etp.get('title') or '(sem título)'}")
    lines.append("")
    lines.append(f"**Órgão/Entidade:** {etp.get('orgao') or '—'}")
    lines.append(f"**UASG:** {etp.get('uasg') or '—'}")
    lines.append(f"**Unidade demandante:** {etp.get('unidade') or '—'}")
    lines.append(f"**Responsável técnico:** {etp.get('responsavel_nome') or '—'}"
                 + (f" (matrícula {etp.get('responsavel_matricula')})" if etp.get("responsavel_matricula") else ""))
    lines.append(f"**Data de elaboração:** {etp.get('data') or '—'}")
    lines.append(f"**Tipo de contratação:** {etp.get('template_type') or 'Geral'}")
    lines.append("")
    lines.append(f"**Objeto:** {etp.get('objeto') or '—'}")
    lines.append("")
    lines.append("---")
    lines.append("")
    for section in SECTIONS:
        number = section["number"]
        lines.append(f"## {section['title']}")
        lines.append("")
        fields = section.get("fields", [])
        if not fields:
            lines.append("_(Seção sem campos no template original.)_")
            lines.append("")
            continue
        for field in fields:
            val = sec_value(number, field["name"])
            label = field.get("label", field["name"])
            if field.get("type") == "number":
                text = brl(val) if val not in ("", None) else "—"
            else:
                text = str(val).strip() if val is not None else ""
                text = text if text else "—"
            lines.append(f"**{label}:** {text}")
            lines.append("")
    dynamic = etp.get("dynamic") or {}
    filled_dynamic = {k: v for k, v in dynamic.items() if v not in ("", None, 0)}
    if filled_dynamic:
        lines.append("## Campos específicos do tipo de contratação")
        lines.append("")
        for key, value in filled_dynamic.items():
            lines.append(f"- **{key}:** {value}")
        lines.append("")
    lines.append("---")
    lines.append("")
    lines.append(f"> {DISCLAIMER}")
    lines.append("")
    lines.append("_Base legal: Lei 14.133/2021, art. 18, §1º; IN SEGES/ME nº 40/2020. "
                 "Gerado pelo Gerador de ETP — IFMA (recorte do ETP Express, licença MIT)._")
    return "\n".join(lines)


def build_docx(etp: dict) -> bytes:
    from docx import Document
    from docx.shared import Pt, RGBColor

    doc = Document()
    style = doc.styles["Normal"]
    style.font.size = Pt(11)
    header = doc.add_paragraph()
    run = header.add_run("INSTITUTO FEDERAL DO MARANHÃO — IFMA")
    run.bold = True
    run.font.size = Pt(10)
    run.font.color.rgb = RGBColor(0x1E, 0x6B, 0x2E)
    doc.add_heading(f"Estudo Técnico Preliminar — {etp.get('title') or '(sem título)'}", level=1)
    table = doc.add_table(rows=0, cols=2)
    table.style = "Table Grid"
    for label, value in [
        ("Órgão/Entidade", etp.get("orgao") or "—"),
        ("UASG", etp.get("uasg") or "—"),
        ("Unidade demandante", etp.get("unidade") or "—"),
        ("Responsável técnico", etp.get("responsavel_nome") or "—"),
        ("Data de elaboração", etp.get("data") or "—"),
        ("Tipo de contratação", etp.get("template_type") or "Geral"),
        ("Objeto", etp.get("objeto") or "—"),
    ]:
        row = table.add_row().cells
        row[0].text = label
        row[1].text = str(value)
    for section in SECTIONS:
        number = section["number"]
        heading = doc.add_heading(section["title"], level=2)
        for run in heading.runs:
            run.font.color.rgb = RGBColor(0x1E, 0x6B, 0x2E)
        for field in section.get("fields", []):
            val = sec_value(number, field["name"])
            label = field.get("label", field["name"])
            if field.get("type") == "number":
                text = brl(val) if val not in ("", None) else "—"
            else:
                text = str(val).strip() if val is not None else ""
                text = text if text else "—"
            p = doc.add_paragraph()
            run = p.add_run(f"{label}: ")
            run.bold = True
            p.add_run(text)
    dynamic = etp.get("dynamic") or {}
    filled_dynamic = {k: v for k, v in dynamic.items() if v not in ("", None, 0)}
    if filled_dynamic:
        doc.add_heading("Campos específicos do tipo de contratação", level=2)
        for key, value in filled_dynamic.items():
            doc.add_paragraph(f"{key}: {value}", style="List Bullet")
    doc.add_heading("Aviso", level=2)
    doc.add_paragraph(DISCLAIMER)
    buffer = BytesIO()
    doc.save(buffer)
    return buffer.getvalue()


def _pdf_text(text: str) -> str:
    """fpdf2 com fontes padrão só aceita latin-1: troca o que não cabe."""
    return (
        str(text)
        .replace("—", "-")
        .replace("–", "-")
        .replace("“", '"').replace("”", '"')
        .replace("‘", "'").replace("’", "'")
        .replace("⚠️", "ATENCAO:")
        .replace("•", "-")
        .encode("latin-1", "replace")
        .decode("latin-1")
    )


def build_pdf(etp: dict) -> bytes:
    from fpdf import FPDF

    class EtpPdf(FPDF):
        def footer(self):
            self.set_y(-15)
            self.set_font("Helvetica", "I", 8)
            self.cell(0, 10, _pdf_text(f"Página {self.page_no()}/{{nb}} — Gerador de ETP — IFMA (assistivo)"), align="C")

    pdf = EtpPdf()
    pdf.alias_nb_pages()
    pdf.set_auto_page_break(auto=True, margin=20)
    pdf.add_page()
    # Faixa institucional IFMA: verde com texto branco e filete vermelho.
    pdf.set_fill_color(47, 158, 65)
    pdf.rect(10, 10, 190, 12, style="F")
    pdf.set_xy(12, 10)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 10)
    pdf.cell(0, 12, _pdf_text("INSTITUTO FEDERAL DO MARANHAO - IFMA"), new_x="LMARGIN", new_y="NEXT")
    pdf.set_fill_color(205, 25, 30)
    pdf.rect(10, 22, 190, 1.5, style="F")
    pdf.set_text_color(0, 0, 0)
    pdf.ln(6)
    pdf.set_font("Helvetica", "B", 16)
    pdf.multi_cell(0, 8, _pdf_text(f"Estudo Técnico Preliminar — {etp.get('title') or '(sem título)'}"), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(4)
    pdf.set_font("Helvetica", "", 11)
    for label, value in [
        ("Órgão/Entidade", etp.get("orgao") or "—"),
        ("UASG", etp.get("uasg") or "—"),
        ("Unidade demandante", etp.get("unidade") or "—"),
        ("Responsável técnico", etp.get("responsavel_nome") or "—"),
        ("Data de elaboração", etp.get("data") or "—"),
        ("Tipo de contratação", etp.get("template_type") or "Geral"),
        ("Objeto", etp.get("objeto") or "—"),
    ]:
        pdf.multi_cell(0, 6, _pdf_text(f"{label}: {value}"), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(2)
    for section in SECTIONS:
        number = section["number"]
        pdf.set_font("Helvetica", "B", 13)
        pdf.set_text_color(30, 107, 46)
        pdf.multi_cell(0, 7, _pdf_text(section["title"]), new_x="LMARGIN", new_y="NEXT")
        pdf.set_text_color(0, 0, 0)
        pdf.set_font("Helvetica", "", 11)
        for field in section.get("fields", []):
            val = sec_value(number, field["name"])
            label = field.get("label", field["name"])
            if field.get("type") == "number":
                text = brl(val) if val not in ("", None) else "—"
            else:
                text = str(val).strip() if val is not None else ""
                text = text if text else "—"
            pdf.multi_cell(0, 6, _pdf_text(f"{label}: {text}"), new_x="LMARGIN", new_y="NEXT")
        pdf.ln(2)
    pdf.set_font("Helvetica", "I", 9)
    pdf.multi_cell(0, 5, _pdf_text(DISCLAIMER), new_x="LMARGIN", new_y="NEXT")
    return bytes(pdf.output())


def etp_to_json(etp: dict) -> str:
    return json.dumps(etp, ensure_ascii=False, indent=2)


def etp_from_json(raw: str) -> tuple:
    try:
        data = json.loads(raw)
    except ValueError as exc:
        return False, f"JSON inválido: {exc}"
    if not isinstance(data, dict) or "sections" not in data:
        return False, "JSON inválido: não parece um ETP salvo por este gerador."
    merged = new_etp()
    merged.update(data)
    return True, merged


# ---------------------------------------------------------------------------
# Interface
# ---------------------------------------------------------------------------
# Inciso da Lei 14.133/2021, art. 18, § 1º, de cada seção obrigatória (§ 2º).
MANDATORY_INCISOS = {2: "I", 7: "IV", 8: "VI", 9: "VIII", 15: "XIII"}


def render_section_tab(section: dict):
    etp = st.session_state["etp"]
    number = section["number"]
    st.markdown(f"### {section['title']}")
    if section.get("isRequired"):
        inciso = MANDATORY_INCISOS.get(number, "")
        required_fields = [f.get("label", f["name"]) for f in section.get("fields", []) if f.get("required")]
        st.success(
            f"⭐ **Seção obrigatória** — Lei 14.133/2021, art. 18, § 2º (inciso {inciso}). "
            "Esta seção deve constar do ETP."
            + (f" Campos obrigatórios: {', '.join(required_fields)}." if required_fields else "")
        )
    if section.get("description"):
        st.caption(section["description"])
    if section.get("helpText"):
        st.info(section["helpText"])
    tcu_note_box(number)
    if number in etp.get("generated_by_model", []):
        st.caption("✏️ Parte desta seção foi preenchida pelo modelo offline — revise antes de usar.")
    for field in section.get("fields", []):
        key = f"s{number}_{field['name']}"
        label = field.get("label", field["name"])
        if field.get("required"):
            label += " *"
        help_text = field.get("helpText", "")
        placeholder = field.get("placeholder", "")
        ftype = field.get("type", "text")
        current = sec_value(number, field["name"])
        if ftype == "number":
            value = st.number_input(label, value=float(current or 0), min_value=0.0, step=0.01, format="%.2f", help=help_text, key=key)
            set_sec_value(number, field["name"], value if value else "")
        elif ftype == "richtext":
            value = st.text_area(label, value=str(current or ""), help=help_text, placeholder=placeholder, key=key, height=120)
            set_sec_value(number, field["name"], value)
        else:
            value = st.text_input(label, value=str(current or ""), help=help_text, placeholder=placeholder, key=key)
            set_sec_value(number, field["name"], value)

    col1, col2 = st.columns(2)
    if col1.button("Gerar texto-base por modelo (offline)", key=f"model_{number}", use_container_width=True):
        fill_section_with_model(number)
        st.rerun()
    if col2.button("Melhorar esta seção com IA", key=f"ai_{number}", use_container_width=True):
        if not openai_key() and not ai_key():
            st.error("Sem chave de IA. Escolha o provedor na barra lateral, em “🔑 Chave de IA — modo IA”, digite a sua chave e clique em “Ativar modo IA”. O modelo offline continua disponível.")
        else:
            texts = []
            for field in section.get("fields", []):
                val = sec_value(number, field["name"])
                if val not in ("", None):
                    texts.append(f"{field.get('label', field['name'])}: {val}")
            if not texts:
                st.warning("Preencha ao menos um campo desta seção (ou gere o texto-base) antes de melhorar com IA.")
            else:
                with st.spinner("Melhorando com IA..."):
                    ok, result = improve_with_ai("\n".join(texts), section["title"])
                if ok:
                    first_field = section["fields"][0]["name"] if section.get("fields") else None
                    if first_field:
                        set_sec_value(number, first_field, result)
                    st.success("Seção melhorada com IA. Revise o resultado.")
                    st.rerun()
                else:
                    st.error(result)


def page_gerador():
    etp = st.session_state["etp"]
    inject_ifma_style()
    ifma_header("Gerador de ETP", "Estudo Técnico Preliminar — Lei 14.133/2021, art. 18, §1º")
    st.caption("⚠️ Sistema assistivo — não substitui análise jurídica nem a responsabilidade administrativa.")

    # Identificação (etpWizardSchema.ts: steps 1 e 2)
    with st.expander("Identificação e objeto", expanded=True):
        etp["title"] = st.text_input("Título do ETP * (5 a 200 caracteres)", value=etp.get("title", ""), placeholder="ETP — Contratação de ...")
        etp["orgao"] = st.text_input("Órgão/Entidade", value=etp.get("orgao", ""))
        col1, col2 = st.columns(2)
        etp["uasg"] = col1.text_input("UASG (6 dígitos)", value=etp.get("uasg", ""), placeholder="158128", max_chars=6)
        etp["unidade"] = col2.text_input("Unidade demandante", value=etp.get("unidade", ""), placeholder="Reitoria / Campus ...")
        col3, col4 = st.columns(2)
        etp["responsavel_nome"] = col3.text_input("Responsável técnico (nome)", value=etp.get("responsavel_nome", ""))
        etp["responsavel_matricula"] = col4.text_input("Responsável técnico (matrícula)", value=etp.get("responsavel_matricula", ""))
        etp["data"] = st.date_input("Data de elaboração", value=date.fromisoformat(etp.get("data"))) .isoformat() if etp.get("data") else date.today().isoformat()
        etp["objeto"] = st.text_area("Objeto da contratação * (10 a 500 caracteres)", value=etp.get("objeto", ""), placeholder="Contratação de empresa especializada em ...", height=100)
        etp["template_type"] = st.selectbox("Tipo de contratação", list(TEMPLATE_TYPES.keys()), index=list(TEMPLATE_TYPES.keys()).index(etp.get("template_type", "Geral")))

    # DFD — Documento de Formalização de Demanda: a IA preenche o ETP a partir dele.
    with st.expander("📎 Documento de Formalização de Demanda (DFD) — gerar o ETP com IA", expanded=False):
        st.caption(
            "Anexe o DFD (PDF, DOCX, TXT ou MD) e clique em “Gerar ETP a partir do DFD”. "
            "A IA lê o documento e preenche as seções com o que estiver nele — o que não "
            "estiver no DFD vira [PREENCHER: ...] para você revisar. Campos já preenchidos "
            "não são sobrescritos."
        )
        dfd_file = st.file_uploader("Anexar o DFD", type=["pdf", "docx", "txt", "md"], key="dfd_upload")
        if dfd_file is not None:
            if st.session_state.get("dfd_filename") != dfd_file.name:
                ok, result = extract_dfd_text(dfd_file)
                if ok:
                    st.session_state["dfd_text"] = result
                    st.session_state["dfd_filename"] = dfd_file.name
                    st.session_state.pop("dfd_filled", None)
                else:
                    st.error(result)
                    st.session_state["dfd_text"] = ""
                    st.session_state["dfd_filename"] = dfd_file.name
            dfd_text = st.session_state.get("dfd_text", "")
            if dfd_text:
                st.caption(f"📄 {st.session_state.get('dfd_filename', '')} — {len(dfd_text)} caracteres extraídos.")
                with st.expander("Ver o texto extraído do DFD"):
                    st.text_area("Texto do DFD", value=dfd_text[:8000], height=200, key="dfd_preview", disabled=True)
                if not ai_key():
                    st.warning(
                        "Para gerar o ETP a partir do DFD é preciso ativar o modo IA: escolha o provedor "
                        "na barra lateral, digite a sua chave e clique em “Ativar modo IA”."
                    )
                col_dfd1, col_dfd2 = st.columns(2)
                if col_dfd1.button("✨ Gerar ETP a partir do DFD", type="primary", use_container_width=True, key="dfd_generate"):
                    if not ai_key():
                        st.error("Sem chave de IA. Ative o modo IA na barra lateral primeiro.")
                    else:
                        with st.spinner("A IA está lendo o DFD e preenchendo o ETP..."):
                            ok, result = ai_fill_from_dfd(dfd_text)
                        if ok:
                            filled = apply_dfd_data(result)
                            st.session_state["dfd_filled"] = filled
                            if filled:
                                st.success(f"ETP preenchido a partir do DFD: {filled} campo(s). Revise cada seção — o que não estava no DFD ficou como [PREENCHER: ...].")
                            else:
                                st.warning("A IA não encontrou no DFD informações para preencher os campos do ETP.")
                            st.rerun()
                        else:
                            st.error(result)
                if col_dfd2.button("🗑️ Remover o DFD", use_container_width=True, key="dfd_remove"):
                    st.session_state["dfd_text"] = ""
                    st.session_state["dfd_filename"] = ""
                    st.session_state.pop("dfd_filled", None)
                    st.rerun()
        elif st.session_state.get("dfd_filename"):
            st.caption(f"DFD anterior: {st.session_state.get('dfd_filename')} (anexe novamente para gerar de novo).")

    # Campos específicos do tipo (etpWizardSchema.ts: dynamicFields)
    dyn_key = TEMPLATE_TYPES.get(etp.get("template_type", "Geral"), "geral")
    if dyn_key in DYNAMIC_FIELDS:
        with st.expander("Campos específicos do tipo de contratação (opcional)"):
            for name, label, ftype in DYNAMIC_FIELDS[dyn_key]:
                current = etp["dynamic"].get(name, "")
                if ftype == "number":
                    etp["dynamic"][name] = st.number_input(label, value=float(current or 0), min_value=0.0, key=f"dyn_{name}")
                elif ftype == "area":
                    etp["dynamic"][name] = st.text_area(label, value=str(current or ""), key=f"dyn_{name}")
                else:
                    etp["dynamic"][name] = st.text_input(label, value=str(current or ""), key=f"dyn_{name}")

    # 16 seções
    st.subheader("As 16 seções do ETP")
    st.caption("⭐ = seção obrigatória (Lei 14.133/2021, art. 18, § 2º). Clique na seção para ver o que é obrigatório nela.")
    if st.button("Gerar texto-base de TODAS as seções por modelo (offline)", type="primary", use_container_width=True):
        fill_all_with_model()
        st.success("Texto-base gerado por modelo. Revise cada seção — os trechos com [PREENCHER: ...] precisam de você.")
        st.rerun()
    tabs = st.tabs([
        f"{s['number']}. {'★ ' if s.get('isRequired') else ''}{s['title'].split('. ', 1)[-1][:24]}"
        for s in SECTIONS
    ])
    for tab, section in zip(tabs, SECTIONS):
        with tab:
            render_section_tab(section)


def page_exportar():
    etp = st.session_state["etp"]
    inject_ifma_style()
    ifma_header("Exportar e salvar", "Confira as pendências, pré-visualize e baixe o documento")
    errors = validate(etp)
    if errors:
        st.warning("O ETP ainda tem pendências (abaixo). Você pode exportar como **rascunho**, mas revise antes do uso oficial.")
        for err in errors:
            st.error(f"• {err}")
    else:
        st.success("✅ ETP válido e pronto para exportar.")
    st.subheader("Pré-visualização (Markdown)")
    st.text_area("Documento", value=build_markdown(etp), height=400, key="preview_md")

    st.subheader("Exportar documento")
    col1, col2, col3, col4 = st.columns(4)
    col1.download_button("⬇️ Markdown (.md)", data=build_markdown(etp), file_name="etp.md", mime="text/markdown", use_container_width=True)
    col2.download_button("⬇️ JSON (.json)", data=etp_to_json(etp), file_name="etp.json", mime="application/json", use_container_width=True)
    try:
        docx_bytes = build_docx(etp)
        col3.download_button("⬇️ Word (.docx)", data=docx_bytes, file_name="etp.docx", mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document", use_container_width=True)
    except Exception as exc:
        col3.error(f"DOCX indisponível: {exc}")
    try:
        pdf_bytes = build_pdf(etp)
        col4.download_button("⬇️ PDF (.pdf)", data=pdf_bytes, file_name="etp.pdf", mime="application/pdf", use_container_width=True)
    except Exception as exc:
        col4.error(f"PDF indisponível: {exc}")

    st.subheader("Salvar / carregar")
    st.caption("O app não tem banco de dados: baixe o JSON para guardar o ETP e carregue-o depois para continuar.")
    uploaded = st.file_uploader("Carregar ETP salvo (.json)", type=["json"])
    if uploaded is not None and st.button("Carregar este arquivo"):
        ok, result = etp_from_json(uploaded.getvalue().decode("utf-8"))
        if ok:
            st.session_state["etp"] = result
            st.success("ETP carregado.")
            st.rerun()
        else:
            st.error(result)


def main():
    inject_ifma_style()
    with st.sidebar:
        st.markdown(
            f"<div style='border-left: 4px solid {IFMA_GREEN}; padding-left: 10px; margin-bottom: 4px;'>"
            f"<div style='color: {IFMA_GREEN_DARK}; font-size: 22px; font-weight: 800; line-height: 1.1;'>IFMA</div>"
            "<div style='color: #555555; font-size: 11px; font-weight: 700; letter-spacing: 1px;'>"
            "INSTITUTO FEDERAL DO MARANHÃO</div>"
            "<div style='color: #555555; font-size: 12px; margin-top: 4px;'>Gerador de ETP</div>"
            "</div>"
            f"<div style='height: 3px; background-color: {IFMA_RED}; border-radius: 2px; margin: 8px 0;'></div>",
            unsafe_allow_html=True,
        )
        st.caption("Lei 14.133/2021, art. 18, §1º · Ensino, Pesquisa e Extensão")
        page = st.radio("Navegação", ["Gerar ETP", "Exportar e salvar"], index=0)
        st.divider()

        # --- Chave de IA (modo IA): OpenAI, Gemini ou Claude ---
        st.subheader("🔑 Chave de IA — modo IA")
        if "ai_provider" not in st.session_state:
            st.session_state["ai_provider"] = "openai"
        if "ai_api_keys" not in st.session_state:
            st.session_state["ai_api_keys"] = {}
        if "ai_model" not in st.session_state:
            st.session_state["ai_model"] = "gpt-4o-mini"
        provider = st.selectbox(
            "Provedor de IA",
            list(AI_PROVIDERS.keys()),
            format_func=lambda p: AI_PROVIDERS[p]["label"],
            index=list(AI_PROVIDERS.keys()).index(st.session_state.get("ai_provider", "openai")),
            key="ai_provider_select",
        )
        st.session_state["ai_provider"] = provider
        cfg = AI_PROVIDERS[provider]
        source = ai_key_source(provider)
        if source == "usuario":
            st.success(f"✅ Modo IA ativado com a sua chave ({cfg['label']}).")
        elif source:
            st.success(f"✅ Modo IA ativado (chave dos Secrets, origem: {source}).")
        else:
            st.info("Modo IA desligado. Funciona só com o modelo offline.")
        models = cfg["models"]
        current_model = ai_model(provider)
        st.session_state["ai_model"] = st.selectbox(
            "Modelo",
            models,
            index=models.index(current_model),
            help="Escolha o modelo desse provedor. O primeiro da lista é o recomendado (mais barato / rápido).",
        )
        typed_key = st.text_input(
            f"Sua chave — {cfg['label']}",
            value=ai_keys().get(provider, ""),
            type="password",
            placeholder="sk-... / sk-ant-... / AIza...",
            help=f"{cfg['key_help']}. Ela fica só nesta sessão, no seu navegador — não é salva em arquivo, não vai para o GitHub e some ao fechar a aba.",
            key=f"ai_key_input_{provider}",
        )
        col_key1, col_key2 = st.columns(2)
        if col_key1.button("Ativar modo IA", use_container_width=True):
            key = (typed_key or "").strip()
            prefix = cfg["key_prefix"]
            if prefix and not key.startswith(prefix):
                st.error(f"Chave inválida: a chave do {cfg['label']} deve começar com {prefix}.")
            elif not key:
                st.error("Digite a chave primeiro.")
            else:
                ai_keys()[provider] = key
                st.success("Chave salva nesta sessão. Modo IA ativado.")
                st.rerun()
        if col_key2.button("Testar chave", use_container_width=True):
            key = (typed_key or "").strip() or ai_key(provider)
            if not key:
                st.warning("Digite a chave primeiro.")
            else:
                with st.spinner("Testando..."):
                    ok, msg = test_ai_key(provider, key)
                (st.success if ok else st.error)(msg)
        if ai_keys().get(provider):
            if st.button("Remover minha chave", use_container_width=True):
                ai_keys().pop(provider, None)
                st.success("Chave removida desta sessão. Modo IA desligado.")
                st.rerun()
        st.caption("🔒 A chave digitada aqui não é gravada em nenhum arquivo nem enviada ao GitHub. Para deixar a IA sempre ativa no Streamlit Cloud, use Advanced settings → Secrets com OPENAI_API_KEY, GEMINI_API_KEY ou ANTHROPIC_API_KEY.")
        st.divider()
        st.caption("⭐ = seção obrigatória (Lei 14.133/2021, art. 18, § 2º).")
        st.divider()
        if st.button("🗑️ Novo ETP (limpar tudo)", use_container_width=True):
            st.session_state["etp"] = new_etp()
            st.rerun()
        st.caption("Recorte do ETP Express (MIT — © 2025 CONFENGE). Ver origem/CREDITS.md.")
        st.caption("Sistema assistivo — não substitui análise jurídica.")
    if page == "Gerar ETP":
        page_gerador()
    else:
        page_exportar()


if __name__ == "__main__":
    main()
