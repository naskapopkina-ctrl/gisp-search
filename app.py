import os
import re
import gc
import io
import zipfile
import requests
import streamlit as st
import pandas as pd
from xml.sax.saxutils import escape as xml_escape

# Настраиваем широкую страницу
st.set_page_config(layout="wide", page_title="Реестр ГИСП · Умный поиск", page_icon="🔍")

# ==============================================================================
# ⚙️ ОСНОВНЫЕ НАСТРОЙКИ (МЕНЯЙ ЗДЕСЬ ПРИ СМЕНЕ ПОЧТЫ ИЛИ GOOGLE ДИСКА)
# ==============================================================================
CONTACT_EMAIL = "svch1073@yandex.ru"
GDRIVE_FILE_ID = "1xwZTu_dHEvLN4RlFzGZu8HxNAOPUCKOz"
LOCAL_FILE = "gisp_data.csv.gz"

# ==============================================================================
# 📖 СЛОВАРЬ НАРОДНЫХ НАЗВАНИЙ И СОКРАЩЕНИЙ ПРОИЗВОДИТЕЛЕЙ
# ==============================================================================
COMPANY_ALIASES = {
    "змт": "завод медицинских технологий|здравмедтех",
    "здравмедтех": "завод медицинских технологий|здравмедтех",
    "зравмедтех": "завод медицинских технологий|здравмедтех",
    "епз": "елатомский приборный завод",
    "еламед": "елатомский приборный завод",
    "елатомовский": "елатомский",
}

LEGAL_FORMS = {
    "ОБЩЕСТВО С ОГРАНИЧЕННОЙ ОТВЕТСТВЕННОСТЬЮ": "ООО",
    "ПУБЛИЧНОЕ АКЦИОНЕРНОЕ ОБЩЕСТВО": "ПАО",
    "ЗАКРЫТОЕ АКЦИОНЕРНОЕ ОБЩЕСТВО": "ЗАО",
    "НЕПУБЛИЧНОЕ АКЦИОНЕРНОЕ ОБЩЕСТВО": "НАО",
    "ОТКРЫТОЕ АКЦИОНЕРНОЕ ОБЩЕСТВО": "ОАО",
    "АКЦИОНЕРНОЕ ОБЩЕСТВО": "АО",
    "ИНДИВИДУАЛЬНЫЙ ПРЕДПРИНИМАТЕЛЬ": "ИП",
    "ФЕДЕРАЛЬНОЕ ГОСУДАРСТВЕННОЕ УНИТАРНОЕ ПРЕДПРИЯТИЕ": "ФГУП",
    "ФЕДЕРАЛЬНОЕ КАЗЕННОЕ ПРЕДПРИЯТИЕ": "ФКП",
    "НАУЧНО-ПРОИЗВОДСТВЕННОЕ ОБЪЕДИНЕНИЕ": "НПО",
    "НАУЧНО-ПРОИЗВОДСТВЕННОЕ ПРЕДПРИЯТИЕ": "НПП",
}

# ==============================================================================
# 🎨 СОВРЕМЕННЫЙ СПОКОЙНЫЙ ДИЗАЙН: ПОДСВЕТКА ГЛАВНОГО БЛОКА + ПРОЗРАЧНОЕ СТЕКЛО
# ==============================================================================
st.markdown(
    """
    <style>
    .stApp {
        background-color: #EEF3FA;
        background-image:
            radial-gradient(ellipse 64% 38% at 50% 36%, rgba(147, 197, 253, 0.56) 0%, rgba(191, 219, 254, 0.30) 46%, transparent 78%),
            radial-gradient(ellipse 46% 28% at 62% 33%, rgba(196, 181, 253, 0.28) 0%, transparent 70%),
            radial-gradient(at 10% 10%, rgba(210, 228, 252, 0.55) 0px, transparent 50%),
            radial-gradient(at 90% 88%, rgba(204, 238, 232, 0.34) 0px, transparent 55%);
        background-attachment: fixed;
        font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
    }

    .stApp input, .stApp button {
        font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif !important;
    }

    header[data-testid="stHeader"] {
        background-color: transparent !important;
    }

    .block-container {
        padding-top: 2.6rem !important;
        padding-bottom: 2.8rem !important;
        max-width: 1400px;
    }

    .gisp-title {
        font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
        font-size: 1.65rem;
        font-weight: 600;
        color: #1E293B;
        margin: 0;
        padding: 4px 0;
        line-height: 1.25;
        letter-spacing: -0.02em;
    }
    .gisp-title-sub {
        font-weight: 400;
        color: #64748B;
    }

    .gisp-status-bar {
        display: flex;
        flex-wrap: wrap;
        gap: 8px;
        align-items: center;
        margin-top: 10px;
        margin-bottom: 18px;
    }
    .gisp-pill {
        display: inline-flex;
        align-items: center;
        gap: 7px;
        padding: 5px 14px;
        border-radius: 999px;
        font-size: 0.82rem;
        font-weight: 500;
        background: rgba(255, 255, 255, 0.42);
        backdrop-filter: blur(12px);
        -webkit-backdrop-filter: blur(12px);
        border: 1px solid rgba(255, 255, 255, 0.72);
        box-shadow: 0 2px 8px rgba(15, 23, 42, 0.02);
        color: #334155;
    }
    .gisp-pill-green {
        background: rgba(236, 253, 245, 0.56);
        border-color: rgba(167, 243, 208, 0.75);
        color: #065F46;
    }
    .status-dot {
        display: inline-block;
        width: 7px;
        height: 7px;
        border-radius: 50%;
        background-color: #10B981;
    }

    /* Все стеклянные кнопки */
    div[data-testid="stLinkButton"] a,
    div[data-testid="stPopover"] button,
    div[data-testid="stButton"] button,
    div[data-testid="stDownloadButton"] button {
        border-radius: 999px !important;
        background: rgba(255, 255, 255, 0.46) !important;
        backdrop-filter: blur(14px) !important;
        -webkit-backdrop-filter: blur(14px) !important;
        border: 1px solid rgba(255, 255, 255, 0.78) !important;
        box-shadow: 0 2px 10px rgba(15, 23, 42, 0.03) !important;
        color: #1E293B !important;
        font-weight: 500 !important;
        font-size: 0.9rem !important;
        transition: all 0.2s ease !important;
    }
    div[data-testid="stDownloadButton"] button {
        height: 40px !important;
        min-height: 40px !important;
        padding-top: 0 !important;
        padding-bottom: 0 !important;
    }
    div[data-testid="stLinkButton"] a p,
    div[data-testid="stPopover"] button p,
    div[data-testid="stButton"] button p,
    div[data-testid="stDownloadButton"] button p {
        color: #1E293B !important;
        font-weight: 500 !important;
    }
    div[data-testid="stLinkButton"] a:hover,
    div[data-testid="stPopover"] button:hover,
    div[data-testid="stButton"] button:hover,
    div[data-testid="stDownloadButton"] button:hover {
        background: rgba(255, 255, 255, 0.88) !important;
        transform: translateY(-1px);
        box-shadow: 0 6px 18px rgba(15, 23, 42, 0.06) !important;
        border-color: #FFFFFF !important;
    }

    /* НИЖНЯЯ СТРОКА ПОД ТАБЛИЦЕЙ: строго в одну линию, слева Excel, справа 3 ровных круга 40x40px */
    div[data-testid="stHorizontalBlock"]:has(div[data-testid="stDownloadButton"]),
    div[data-testid="stHorizontalBlock"]:has(.bottom-bar-marker) {
        display: flex !important;
        flex-wrap: nowrap !important;
        align-items: center !important;
        gap: 8px !important;
    }
    div[data-testid="stHorizontalBlock"]:has(div[data-testid="stDownloadButton"]) > div[data-testid="stColumn"]:nth-child(1),
    div[data-testid="stHorizontalBlock"]:has(.bottom-bar-marker) > div[data-testid="stColumn"]:nth-child(1) {
        flex: 0 0 auto !important;
        width: auto !important;
        min-width: 0 !important;
    }
    div[data-testid="stHorizontalBlock"]:has(div[data-testid="stDownloadButton"]) > div[data-testid="stColumn"]:nth-child(2),
    div[data-testid="stHorizontalBlock"]:has(.bottom-bar-marker) > div[data-testid="stColumn"]:nth-child(2) {
        flex: 1 1 0% !important;
        width: auto !important;
        min-width: 0 !important;
    }
    div[data-testid="stHorizontalBlock"]:has(div[data-testid="stDownloadButton"]) > div[data-testid="stColumn"]:nth-child(n+3),
    div[data-testid="stHorizontalBlock"]:has(.bottom-bar-marker) > div[data-testid="stColumn"]:nth-child(n+3) {
        flex: 0 0 40px !important;
        width: 40px !important;
        min-width: 40px !important;
        max-width: 40px !important;
    }
    @media (max-width: 460px) {
        div[data-testid="stHorizontalBlock"]:has(div[data-testid="stDownloadButton"]),
        div[data-testid="stHorizontalBlock"]:has(.bottom-bar-marker) {
            flex-wrap: wrap !important;
        }
    }

    /* Сами 3 круглые кнопки 40x40px */
    div[data-testid="stHorizontalBlock"]:has(div[data-testid="stDownloadButton"]) div[data-testid="stPopover"] button,
    div[data-testid="stHorizontalBlock"]:has(div[data-testid="stDownloadButton"]) div[data-testid="stButton"] button,
    div[data-testid="stHorizontalBlock"]:has(.bottom-bar-marker) div[data-testid="stPopover"] button,
    div[data-testid="stHorizontalBlock"]:has(.bottom-bar-marker) div[data-testid="stButton"] button {
        width: 40px !important;
        min-width: 40px !important;
        max-width: 40px !important;
        height: 40px !important;
        min-height: 40px !important;
        padding: 0 !important;
        gap: 0 !important;
        display: inline-flex !important;
        align-items: center !important;
        justify-content: center !important;
        background: rgba(255, 255, 255, 0.46) !important;
        border: 1px solid rgba(255, 255, 255, 0.78) !important;
        box-shadow: 0 2px 10px rgba(15, 23, 42, 0.03) !important;
    }

    /* Центруем обёртку самого значка (ТОЛЬКО то, что относится к stMarkdownContainer) */
    div[data-testid="stHorizontalBlock"]:has(div[data-testid="stDownloadButton"]) div[data-testid="stPopover"] button :has(> [data-testid="stMarkdownContainer"]),
    div[data-testid="stHorizontalBlock"]:has(div[data-testid="stDownloadButton"]) div[data-testid="stButton"] button :has(> [data-testid="stMarkdownContainer"]),
    div[data-testid="stHorizontalBlock"]:has(div[data-testid="stDownloadButton"]) [data-testid="stPopover"] [data-testid="stMarkdownContainer"],
    div[data-testid="stHorizontalBlock"]:has(div[data-testid="stDownloadButton"]) [data-testid="stButton"] [data-testid="stMarkdownContainer"],
    div[data-testid="stHorizontalBlock"]:has(div[data-testid="stDownloadButton"]) [data-testid="stPopover"] [data-testid="stMarkdownContainer"] p,
    div[data-testid="stHorizontalBlock"]:has(div[data-testid="stDownloadButton"]) [data-testid="stButton"] [data-testid="stMarkdownContainer"] p,
    div[data-testid="stHorizontalBlock"]:has(.bottom-bar-marker) div[data-testid="stPopover"] button :has(> [data-testid="stMarkdownContainer"]),
    div[data-testid="stHorizontalBlock"]:has(.bottom-bar-marker) div[data-testid="stButton"] button :has(> [data-testid="stMarkdownContainer"]),
    div[data-testid="stHorizontalBlock"]:has(.bottom-bar-marker) [data-testid="stPopover"] [data-testid="stMarkdownContainer"],
    div[data-testid="stHorizontalBlock"]:has(.bottom-bar-marker) [data-testid="stButton"] [data-testid="stMarkdownContainer"],
    div[data-testid="stHorizontalBlock"]:has(.bottom-bar-marker) [data-testid="stPopover"] [data-testid="stMarkdownContainer"] p,
    div[data-testid="stHorizontalBlock"]:has(.bottom-bar-marker) [data-testid="stButton"] [data-testid="stMarkdownContainer"] p {
        margin: 0 !important;
        padding: 0 !important;
        gap: 0 !important;
        width: auto !important;
        display: flex !important;
        align-items: center !important;
        justify-content: center !important;
        line-height: 1 !important;
    }

    /* Аккуратный размер и цвет ТОЛЬКО нашего значка внутри stMarkdownContainer */
    div[data-testid="stHorizontalBlock"]:has(div[data-testid="stDownloadButton"]) [data-testid="stPopover"] [data-testid="stMarkdownContainer"] [data-testid="stIconMaterial"],
    div[data-testid="stHorizontalBlock"]:has(div[data-testid="stDownloadButton"]) [data-testid="stButton"] [data-testid="stMarkdownContainer"] [data-testid="stIconMaterial"],
    div[data-testid="stHorizontalBlock"]:has(.bottom-bar-marker) [data-testid="stPopover"] [data-testid="stMarkdownContainer"] [data-testid="stIconMaterial"],
    div[data-testid="stHorizontalBlock"]:has(.bottom-bar-marker) [data-testid="stButton"] [data-testid="stMarkdownContainer"] [data-testid="stIconMaterial"] {
        font-size: 16px !important;
        width: 16px !important;
        height: 16px !important;
        line-height: 16px !important;
        display: inline-flex !important;
        align-items: center !important;
        justify-content: center !important;
        color: #475569 !important;
        margin: 0 !important;
        transition: color 0.2s ease !important;
    }
    div[data-testid="stHorizontalBlock"]:has(div[data-testid="stDownloadButton"]) [data-testid="stPopover"] button:hover [data-testid="stMarkdownContainer"] [data-testid="stIconMaterial"],
    div[data-testid="stHorizontalBlock"]:has(div[data-testid="stDownloadButton"]) [data-testid="stButton"] button:hover [data-testid="stMarkdownContainer"] [data-testid="stIconMaterial"],
    div[data-testid="stHorizontalBlock"]:has(.bottom-bar-marker) [data-testid="stPopover"] button:hover [data-testid="stMarkdownContainer"] [data-testid="stIconMaterial"],
    div[data-testid="stHorizontalBlock"]:has(.bottom-bar-marker) [data-testid="stButton"] button:hover [data-testid="stMarkdownContainer"] [data-testid="stIconMaterial"] {
        color: #1E293B !important;
    }

    /* УДАЛЯЕМ НАЧИСТО стрелочку ⌄ и её обёртку в st.popover (правило в самом конце, чтобы никто его не перебил!) */
    div[data-testid="stHorizontalBlock"]:has(div[data-testid="stDownloadButton"]) [data-testid="stPopover"] button svg,
    div[data-testid="stHorizontalBlock"]:has(div[data-testid="stDownloadButton"]) [data-testid="stPopover"] button [data-testid="stIconMaterial"]:not([data-testid="stMarkdownContainer"] *),
    div[data-testid="stHorizontalBlock"]:has(div[data-testid="stDownloadButton"]) [data-testid="stPopover"] button :not([data-testid="stMarkdownContainer"]):not([data-testid="stMarkdownContainer"] *):not(:has([data-testid="stMarkdownContainer"])),
    div[data-testid="stHorizontalBlock"]:has(.bottom-bar-marker) [data-testid="stPopover"] button svg,
    div[data-testid="stHorizontalBlock"]:has(.bottom-bar-marker) [data-testid="stPopover"] button [data-testid="stIconMaterial"]:not([data-testid="stMarkdownContainer"] *),
    div[data-testid="stHorizontalBlock"]:has(.bottom-bar-marker) [data-testid="stPopover"] button :not([data-testid="stMarkdownContainer"]):not([data-testid="stMarkdownContainer"] *):not(:has([data-testid="stMarkdownContainer"])) {
        display: none !important;
        width: 0 !important;
        margin: 0 !important;
        padding: 0 !important;
    }

    /* ГЛАВНЫЙ БЛОК С ПОИСКОМ */
    div[data-testid="stForm"] {
        background: rgba(255, 255, 255, 0.84) !important;
        backdrop-filter: blur(24px) !important;
        -webkit-backdrop-filter: blur(24px) !important;
        border: 1px solid rgba(255, 255, 255, 0.98) !important;
        border-radius: 26px !important;
        padding: 1.65rem 1.85rem !important;
        box-shadow:
            0 18px 48px -8px rgba(59, 110, 175, 0.16),
            0 0 64px 10px rgba(147, 197, 253, 0.36),
            inset 0 1px 0 rgba(255, 255, 255, 1) !important;
    }

    div[data-testid="stTextInput"] label p {
        font-size: 0.96rem !important;
        font-weight: 500 !important;
        color: #334155 !important;
        margin-bottom: 4px !important;
    }

    div[data-baseweb="input"] {
        background-color: #FFFFFF !important;
        border: 1px solid rgba(148, 163, 184, 0.36) !important;
        border-radius: 16px !important;
        min-height: 45px !important;
        box-shadow: 0 2px 6px rgba(15, 23, 42, 0.02), inset 0 1px 2px rgba(15, 23, 42, 0.02) !important;
        transition: all 0.2s ease !important;
        overflow: hidden;
    }
    div[data-baseweb="base-input"],
    div[data-baseweb="input"] > div {
        background-color: transparent !important;
        border: none !important;
    }
    div[data-baseweb="input"] input {
        background-color: transparent !important;
        color: #0F172A !important;
        font-size: 0.98rem !important;
        font-weight: 400 !important;
    }
    div[data-baseweb="input"] input::placeholder {
        color: #94A3B8 !important;
        font-size: 0.92rem !important;
    }
    div[data-baseweb="input"]:focus-within {
        background-color: #FFFFFF !important;
        border-color: #4A78A8 !important;
        box-shadow: 0 0 0 3px rgba(74, 120, 168, 0.16) !important;
    }

    /* Главная кнопка "Найти" */
    div[data-testid="stFormSubmitButton"] button,
    button[kind="primaryFormSubmit"] {
        border-radius: 999px !important;
        min-height: 45px !important;
        background: linear-gradient(135deg, #254E70 0%, #3A6EA5 100%) !important;
        border: none !important;
        color: #FFFFFF !important;
        box-shadow: 0 6px 18px rgba(37, 78, 112, 0.24) !important;
        transition: all 0.2s ease !important;
    }
    div[data-testid="stFormSubmitButton"] button p,
    button[kind="primaryFormSubmit"] p {
        color: #FFFFFF !important;
        font-size: 1rem !important;
        font-weight: 600 !important;
        letter-spacing: 0.01em !important;
    }
    div[data-testid="stFormSubmitButton"] button:hover,
    button[kind="primaryFormSubmit"]:hover {
        background: linear-gradient(135deg, #1E415E 0%, #316092 100%) !important;
        transform: translateY(-1px);
        box-shadow: 0 8px 24px rgba(37, 78, 112, 0.32) !important;
    }

    /* Нижние карточки-подсказки */
    .tip-card {
        background: rgba(255, 255, 255, 0.42);
        backdrop-filter: blur(14px);
        -webkit-backdrop-filter: blur(14px);
        border: 1px solid rgba(255, 255, 255, 0.75);
        border-radius: 20px;
        padding: 1.15rem 1.3rem;
        height: 100%;
        box-shadow: 0 6px 20px rgba(15, 23, 42, 0.03);
        transition: transform 0.2s ease, box-shadow 0.2s ease, background 0.2s ease;
    }
    .tip-card:hover {
        background: rgba(255, 255, 255, 0.72);
        transform: translateY(-2px);
        box-shadow: 0 10px 26px rgba(15, 23, 42, 0.06);
    }
    .tip-title {
        font-weight: 600;
        font-size: 0.96rem;
        color: #1E293B;
        margin-bottom: 6px;
    }
    .tip-text {
        font-size: 0.87rem;
        color: #475569;
        line-height: 1.5;
    }

    /* Таблица результатов */
    div[data-testid="stDataFrame"] {
        border-radius: 18px !important;
        overflow: hidden !important;
        border: 1px solid rgba(255, 255, 255, 0.92) !important;
        box-shadow: 0 10px 30px rgba(15, 23, 42, 0.05) !important;
        background: rgba(255, 255, 255, 0.92) !important;
    }
    div[data-testid="stDataFrame"] [data-testid="stElementToolbar"],
    div[data-testid="stElementContainer"]:has([data-testid="stDataFrame"]) [data-testid="stElementToolbar"] {
        display: none !important;
    }

    /* Верхний ряд над таблицей */
    .results-header {
        display: flex;
        flex-wrap: wrap;
        justify-content: space-between;
        align-items: center;
        gap: 10px;
        margin-top: 1rem;
        margin-bottom: 0.65rem;
    }
    .results-count {
        font-size: 1.12rem;
        font-weight: 600;
        color: #1E293B;
    }
    .legend-group {
        display: inline-flex;
        gap: 14px;
        font-size: 0.82rem;
        color: #475569;
        align-items: center;
        background: rgba(255, 255, 255, 0.45);
        backdrop-filter: blur(10px);
        -webkit-backdrop-filter: blur(10px);
        padding: 5px 13px;
        border-radius: 999px;
        border: 1px solid rgba(255, 255, 255, 0.75);
    }
    .dot-red {
        display: inline-block;
        width: 10px;
        height: 10px;
        border-radius: 3px;
        background-color: #FCA5A5;
        border: 1px solid #EF4444;
        margin-right: 5px;
    }
    .dot-yellow {
        display: inline-block;
        width: 10px;
        height: 10px;
        border-radius: 3px;
        background-color: #FDE047;
        border: 1px solid #EAB308;
        margin-right: 5px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

def download_from_gdrive():
    url = f"https://drive.usercontent.google.com/download?id={GDRIVE_FILE_ID}&export=download&confirm=t"
    response = requests.get(url, stream=True, timeout=60)
    if response.status_code == 200:
        with open(LOCAL_FILE, "wb") as f:
            for chunk in response.iter_content(chunk_size=1024 * 1024):
                if chunk:
                    f.write(chunk)
        return True
    return False

def shorten_company_name(name):
    if not isinstance(name, str):
        return name
    res = name
    for full_form, short_form in LEGAL_FORMS.items():
        res = re.sub(re.escape(full_form), short_form, res, flags=re.IGNORECASE)
    return res

def df_to_xlsx_bytes(df_export):
    buf = io.BytesIO()
    cols = list(df_export.columns)
    rows_xml = []

    header_cells = "".join(
        f'<c t="inlineStr"><is><t>{xml_escape(str(c))}</t></is></c>' for c in cols
    )
    rows_xml.append(f'<row r="1">{header_cells}</row>')

    for r_idx, row in enumerate(df_export.itertuples(index=False), start=2):
        cells = []
        for val in row:
            if pd.isna(val) or str(val) in ("None", "nan", "<NA>"):
                cells.append('<c t="inlineStr"><is><t></t></is></c>')
            else:
                clean_str = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f]', '', str(val))
                cells.append(f'<c t="inlineStr"><is><t>{xml_escape(clean_str)}</t></is></c>')
        rows_xml.append(f'<row r="{r_idx}">{"".join(cells)}</row>')

    sheet_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        f'<sheetData>{"".join(rows_xml)}</sheetData>'
        '</worksheet>'
    )

    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(
            "[Content_Types].xml",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
            '<Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
            '</Types>'
        )
        zf.writestr(
            "_rels/.rels",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>'
            '</Relationships>'
        )
        zf.writestr(
            "xl/workbook.xml",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
            'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
            '<sheets><sheet name="Реестр ГИСП" sheetId="1" r:id="rId1"/></sheets>'
            '</workbook>'
        )
        zf.writestr(
            "xl/_rels/workbook.xml.rels",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/>'
            '</Relationships>'
        )
        zf.writestr("xl/worksheets/sheet1.xml", sheet_xml)

    return buf.getvalue()

@st.cache_resource(ttl=14400)
def load_data():
    with st.spinner("Загружаю актуальную базу данных с Google Диска..."):
        download_from_gdrive()

    preview = pd.read_csv(LOCAL_FILE, sep=";", compression="gzip", nrows=5, dtype=str)
    export_info = str(preview.columns[0]) if "Время выгрузки" in str(preview.columns[0]) else "База актуальна"
    
    header_vals = list(preview.columns)
    skip_lines = 1
    
    if 'ИНН' not in header_vals:
        for i in range(len(preview)):
            if 'ИНН' in preview.iloc[i].values:
                header_vals = list(preview.iloc[i].values)
                skip_lines = i + 2
                break

    new_cols = []
    for idx, col in enumerate(header_vals):
        if pd.isna(col) or not str(col).strip():
            new_cols.append(f"Колонка_{idx}")
        elif str(col).strip() in new_cols:
            new_cols.append(f"{str(col).strip()}_{idx}")
        else:
            new_cols.append(str(col).strip())

    dtype_dict = {}
    for col in new_cols:
        if col.startswith(('Наимено', 'Предприя', 'ИНН', 'ОГРН', 'Реестров', 'Первичн', 'Срок действ', 'ОКПД', 'ТН ВЭД', 'Изготовл')):
            dtype_dict[col] = str
        else:
            dtype_dict[col] = "category"

    df = pd.read_csv(
        LOCAL_FILE,
        sep=";",
        compression="gzip",
        skiprows=skip_lines,
        names=new_cols,
        dtype=dtype_dict,
        low_memory=False
    )

    comp_cols = [c for c in df.columns if str(c).startswith('Предприя')]
    if comp_cols:
        c_col = comp_cols[0]
        unique_names = df[c_col].dropna().unique()
        name_map = {name: shorten_company_name(name) for name in unique_names}
        df[c_col] = df[c_col].map(name_map)

    gc.collect()
    return df, export_info

def get_stem_pattern(word):
    word = word.lower().strip()
    if len(word) > 4:
        word = re.sub(
            r'(ами|ями|ого|его|ому|ему|ыми|ими|ая|яя|ое|ее|ые|ие|ой|ей|ый|ий|ую|юю|ых|их|ом|ем|ам|ям|ах|ях|ов|ев|ью|ья|ье|ьи|ия|ии|а|я|о|е|ы|и|у|ю|ь|й)$',
            '', word
        )
    escaped = re.escape(word)
    return re.sub(r'[её]', '[её]', escaped)

def find_col(df, prefix):
    cols = [col for col in df.columns if str(col).startswith(prefix)]
    return cols[0] if cols else None

def reset_visible_cols(cols_list):
    for c in cols_list:
        st.session_state[f"vis_col_{c}"] = True

def clear_inner_search():
    st.session_state["inner_table_search"] = ""

def toggle_expand():
    st.session_state["table_expanded"] = not st.session_state.get("table_expanded", False)

# ==============================================================================
# 🔝 КОМПАКТНАЯ ВЕРХНЯЯ ПАНЕЛЬ НАВИГАЦИИ
# ==============================================================================
h_title, h_cat, h_help, h_upd = st.columns([4.4, 1.5, 1.1, 1.3], gap="small", vertical_alignment="center")

with h_title:
    st.markdown(
        '<h1 class="gisp-title">Реестр ГИСП <span class="gisp-title-sub">· Умный поиск</span></h1>',
        unsafe_allow_html=True,
    )

with h_cat:
    st.link_button("Каталог ГИСП ↗", "https://gisp.gov.ru/goods/#/", width="stretch")

with h_help:
    with st.popover("Справка", width="stretch"):
        st.markdown("#### Как открыть характеристики товара")
        st.markdown(
            "1. Скопируйте **Реестровый номер** из найденной строки (`Ctrl + C`).\n"
            "2. Откройте **[Каталог продукции ГИСП ↗](https://gisp.gov.ru/goods/#/)**.\n"
            "3. В правой колонке найдите поле **«Реестровая запись (ПП РФ № 719)»**, вставьте номер и откройте карточку товара."
        )
        st.divider()
        st.markdown("#### Советы по поиску")
        st.markdown(
            "* **Кнопки под таблицей справа:** выбор столбцов, поиск внутри выведенной таблицы и разворот на весь экран.\n"
            "* **Без окончаний:** вводите `простынь однораз` — поиск найдет все падежи и числа.\n"
            "* **Слова-исключения:** впишите ненужные слова через пробел (например `гель ложка`).\n"
            "* **Сокращения заводов:** можно искать по `ЕПЗ`, `ЗМТ`, `Здравмедтех`."
        )
        st.divider()
        st.markdown(
            f"**Возникла ошибка или есть предложения?**  \n"
            f"Нажмите *«Обновить»* справа вверху или напишите на почту: **[{CONTACT_EMAIL}](mailto:{CONTACT_EMAIL})**"
        )

with h_upd:
    if st.button("Обновить", width="stretch", help="Загрузить самую свежую базу с Google Диска"):
        st.cache_resource.clear()
        st.session_state.pop("last_query_key", None)
        st.session_state.pop("last_display_df", None)
        st.session_state["table_expanded"] = False
        st.rerun()

try:
    df, export_info = load_data()
    clean_export_info = export_info.replace("Время выгрузки:", "").strip()

    st.markdown(
        f'<div class="gisp-status-bar">'
        f'<span class="gisp-pill gisp-pill-green"><span class="status-dot"></span>База активна</span>'
        f'<span class="gisp-pill">Записей: <b>{len(df):,}</b></span>'
        f'<span class="gisp-pill">Выгрузка ГИСП: <b>{clean_export_info}</b></span>'
        f'<span class="gisp-pill">Автообновление: будни в 10:00</span>'
        f'</div>'.replace(",", " "),
        unsafe_allow_html=True,
    )

    prod_col = find_col(df, 'Наимено')
    comp_col = find_col(df, 'Предприя')
    inn_col = find_col(df, 'ИНН')
    ogrn_col = find_col(df, 'ОГРН')
    reg_col = find_col(df, 'Реестров')
    old_reg_col = find_col(df, 'Первичн')
    exp_col = find_col(df, 'Срок действ')
    okpd_col = find_col(df, 'ОКПД')
    tnved_col = find_col(df, 'ТН ВЭД')
    gost_col = find_col(df, 'Изготовл')

    with st.form("search_form"):
        r1_c1, r1_c2, r1_c3 = st.columns([2.2, 1.3, 1.5], gap="medium")
        with r1_c1:
            prod_query = st.text_input("Название товара", placeholder="Например: пробирка вакуумная или контейнер 60 мл")
        with r1_c2:
            exclude_query = st.text_input("Слова-исключения", placeholder="Например: ложка гель")
        with r1_c3:
            comp_query = st.text_input("Производитель", placeholder="Например: Аспласт, ЕПЗ или ЗМТ")

        r2_c1, r2_c2, r2_c3, r2_c4 = st.columns([1.2, 1.2, 1.5, 1.1], gap="medium", vertical_alignment="bottom")
        with r2_c1:
            inn_query = st.text_input("ИНН", placeholder="Например: 7701314910")
        with r2_c2:
            reg_query = st.text_input("Реестровый номер", placeholder="Например: 10084557")
        with r2_c3:
            okpd_gost_query = st.text_input("ОКПД2 / ТУ / ГОСТ", placeholder="Например: 32.50 или ГОСТ")
        with r2_c4:
            submitted = st.form_submit_button("Найти", type="primary", width="stretch")

    has_query = bool(prod_query or exclude_query or comp_query or inn_query or reg_query or okpd_gost_query)

    if has_query:
        is_expanded = st.session_state.get("table_expanded", False)
        if is_expanded:
            st.markdown(
                """
                <style>
                div[data-testid="stForm"], .gisp-status-bar { display: none !important; }
                .block-container { max-width: 98vw !important; padding-top: 1rem !important; padding-bottom: 1.5rem !important; }
                </style>
                """,
                unsafe_allow_html=True,
            )

        current_query_key = (prod_query, exclude_query, comp_query, inn_query, reg_query, okpd_gost_query)

        if current_query_key != st.session_state.get("last_query_key"):
            status_box = st.empty()
            status_box.info("Идет поиск по базе ГИСП, пожалуйста подождите...")

            filtered_df = df

            if prod_query and prod_col:
                pos_words = [w for w in prod_query.split() if w.strip() and not w.startswith('-')]
                neg_words = [w[1:] for w in prod_query.split() if w.startswith('-') and len(w) > 1]
                for w in pos_words:
                    pat = get_stem_pattern(w)
                    filtered_df = filtered_df[filtered_df[prod_col].str.contains(pat, case=False, na=False)]
                for nw in neg_words:
                    neg_pat = get_stem_pattern(nw)
                    filtered_df = filtered_df[~filtered_df[prod_col].str.contains(neg_pat, case=False, na=False)]

            if exclude_query and prod_col:
                excl_words = [w.strip().lstrip('-') for w in re.split(r'[\s,]+', exclude_query) if w.strip().lstrip('-')]
                for ew in excl_words:
                    neg_pat = get_stem_pattern(ew)
                    filtered_df = filtered_df[~filtered_df[prod_col].str.contains(neg_pat, case=False, na=False)]

            if comp_query and comp_col:
                q_clean = comp_query.lower().strip()
                if q_clean in COMPANY_ALIASES:
                    filtered_df = filtered_df[filtered_df[comp_col].str.contains(COMPANY_ALIASES[q_clean], case=False, na=False)]
                else:
                    words = [w.strip().strip('"\'«»') for w in comp_query.split() if w.strip()]
                    for w in words:
                        if w.startswith('-') and len(w) > 1:
                            neg_pat = get_stem_pattern(w[1:])
                            filtered_df = filtered_df[~filtered_df[comp_col].str.contains(neg_pat, case=False, na=False)]
                        else:
                            w_low = w.lower()
                            pat = COMPANY_ALIASES[w_low] if w_low in COMPANY_ALIASES else get_stem_pattern(w)
                            filtered_df = filtered_df[filtered_df[comp_col].str.contains(pat, case=False, na=False)]

            if inn_query and inn_col:
                filtered_df = filtered_df[filtered_df[inn_col].str.contains(re.escape(inn_query.strip()), case=False, na=False)]

            if reg_query and reg_col:
                q = re.escape(reg_query.strip())
                if old_reg_col:
                    mask = (
                        filtered_df[reg_col].str.contains(q, case=False, na=False) | 
                        filtered_df[old_reg_col].str.contains(q, case=False, na=False)
                    )
                    filtered_df = filtered_df[mask]
                else:
                    filtered_df = filtered_df[filtered_df[reg_col].str.contains(q, case=False, na=False)]

            if okpd_gost_query:
                for w in okpd_gost_query.split():
                    q_part = re.escape(w.strip())
                    if not q_part:
                        continue
                    mask = pd.Series(False, index=filtered_df.index)
                    for col_candidate in [okpd_col, gost_col, tnved_col, prod_col]:
                        if col_candidate and col_candidate in filtered_df.columns:
                            mask = mask | filtered_df[col_candidate].astype(str).str.contains(q_part, case=False, na=False)
                    filtered_df = filtered_df[mask]

            total_found = len(filtered_df)
            display_df = (filtered_df.head(500) if total_found > 500 else filtered_df).copy()

            for c in display_df.select_dtypes(include=['category']).columns:
                display_df[c] = display_df[c].astype(object)
                
            if exp_col and exp_col in display_df.columns:
                display_df[exp_col] = display_df[exp_col].str.replace(" 00:00:00", "", regex=False)

            priority_cols = [c for c in [prod_col, reg_col, comp_col, inn_col, exp_col, okpd_col, tnved_col, gost_col, ogrn_col] if c and c in display_df.columns]
            other_cols = [c for c in display_df.columns if c not in priority_cols]
            display_df = display_df[priority_cols + other_cols]

            st.session_state["last_query_key"] = current_query_key
            st.session_state["last_total_found"] = total_found
            st.session_state["last_display_df"] = display_df
            st.session_state["inner_table_search"] = ""
            status_box.empty()
        else:
            total_found = st.session_state["last_total_found"]
            display_df = st.session_state["last_display_df"]

        # 1. Мгновенный поиск только внутри уже выведенной таблицы
        work_df = display_df
        inner_query = st.session_state.get("inner_table_search", "").strip()
        if inner_query and len(work_df) > 0:
            for w in inner_query.split():
                if not w.strip():
                    continue
                pat = get_stem_pattern(w)
                row_match = pd.Series(False, index=work_df.index)
                for c in work_df.columns:
                    row_match = row_match | work_df[c].astype(str).str.contains(pat, case=False, na=False)
                work_df = work_df[row_match]

        exp_series = work_df[exp_col] if (exp_col and exp_col in work_df.columns) else None

        # 2. Фильтр видимых столбцов
        all_cols = list(work_df.columns)
        visible_cols = [c for c in all_cols if st.session_state.get(f"vis_col_{c}", True)]
        if not visible_cols:
            visible_cols = all_cols[:1]
        view_df = work_df[visible_cols]

        col_config = {}
        for col in view_df.columns:
            if col == prod_col:
                col_config[col] = st.column_config.TextColumn(col, width=950 if is_expanded else 750)
            elif col == comp_col:
                col_config[col] = st.column_config.TextColumn(col, width=250)
            elif col in [reg_col, inn_col, exp_col, okpd_col, tnved_col, ogrn_col]:
                col_config[col] = st.column_config.TextColumn(col, width=115)
            else:
                is_empty_or_false = (
                    view_df[col].isna() | 
                    view_df[col].astype(str).str.strip().isin(['nan', 'None', '', 'FALSE', 'False', 'Нет'])
                )
                if len(view_df) > 0 and is_empty_or_false.mean() > 0.7:
                    col_config[col] = st.column_config.Column(col, width="small")

        def highlight_expiring(df_to_style):
            styles = pd.DataFrame("", index=df_to_style.index, columns=df_to_style.columns)
            if exp_series is not None and len(df_to_style) > 0:
                today = pd.Timestamp.now().normalize()
                exp_dates = pd.to_datetime(exp_series.loc[df_to_style.index], errors='coerce')
                days_left = (exp_dates - today).dt.days
                
                yellow_mask = (days_left > 183) & (days_left <= 365)
                red_mask = days_left <= 183
                
                styles.loc[yellow_mask, :] = "background-color: #FEF9C3; color: #1E293B;"
                styles.loc[red_mask, :] = "background-color: #FEE2E2; color: #1E293B;"
            return styles

        styled_df = view_df.style.apply(highlight_expiring, axis=None)

        if inner_query:
            count_text = f"Найдено записей: {total_found} · в таблице отфильтровано: {len(view_df)}"
        elif total_found > 500:
            count_text = f"Найдено записей: {total_found} (показаны первые 500 — уточните запрос)"
        else:
            count_text = f"Найдено записей: {total_found}"

        st.markdown(
            f'<div class="results-header">'
            f'<div class="results-count">{count_text}</div>'
            f'<div class="legend-group">'
            f'<span><span class="dot-red"></span>Осталось ≤ 6 мес.</span>'
            f'<span><span class="dot-yellow"></span>Осталось ≤ 1 года</span>'
            f'</div>'
            f'</div>',
            unsafe_allow_html=True,
        )

        df_kwargs = dict(width="stretch", column_config=col_config, hide_index=True)
        if is_expanded:
            df_kwargs["height"] = 600
        st.dataframe(styled_df, **df_kwargs)

       /* Нижний ряд: строго одна строка (nowrap), Excel слева, три круглые кнопки 40x40 справа */
    div[data-testid="stHorizontalBlock"]:has(div[data-testid="stDownloadButton"]),
    div[data-testid="stHorizontalBlock"]:has(.bottom-bar-marker) {
        flex-wrap: nowrap !important;
        align-items: center !important;
        gap: 8px !important;
    }
    div[data-testid="stHorizontalBlock"]:has(div[data-testid="stDownloadButton"]) > div[data-testid="stColumn"]:nth-child(1),
    div[data-testid="stHorizontalBlock"]:has(.bottom-bar-marker) > div[data-testid="stColumn"]:nth-child(1) {
        flex: 0 0 auto !important;
        width: auto !important;
        min-width: 0 !important;
    }
    div[data-testid="stHorizontalBlock"]:has(div[data-testid="stDownloadButton"]) > div[data-testid="stColumn"]:nth-child(2),
    div[data-testid="stHorizontalBlock"]:has(.bottom-bar-marker) > div[data-testid="stColumn"]:nth-child(2) {
        flex: 1 1 0% !important;
        width: auto !important;
        min-width: 4px !important;
    }
    div[data-testid="stHorizontalBlock"]:has(div[data-testid="stDownloadButton"]) > div[data-testid="stColumn"]:nth-child(n+3),
    div[data-testid="stHorizontalBlock"]:has(.bottom-bar-marker) > div[data-testid="stColumn"]:nth-child(n+3) {
        flex: 0 0 40px !important;
        width: 40px !important;
        min-width: 40px !important;
        max-width: 40px !important;
        display: flex !important;
        justify-content: flex-end !important;
    }

    /* Круглая форма 40x40px в точности в стиле кнопки "Скачать таблицу..." */
    div[data-testid="stHorizontalBlock"]:has(div[data-testid="stDownloadButton"]) div[data-testid="stPopover"] button,
    div[data-testid="stHorizontalBlock"]:has(div[data-testid="stDownloadButton"]) div[data-testid="stButton"] button,
    div[data-testid="stHorizontalBlock"]:has(.bottom-bar-marker) div[data-testid="stPopover"] button,
    div[data-testid="stHorizontalBlock"]:has(.bottom-bar-marker) div[data-testid="stButton"] button {
        width: 40px !important;
        min-width: 40px !important;
        max-width: 40px !important;
        height: 40px !important;
        min-height: 40px !important;
        padding: 0 !important;
        gap: 0 !important;
        display: inline-flex !important;
        align-items: center !important;
        justify-content: center !important;
        background: rgba(255, 255, 255, 0.46) !important;
        border: 1px solid rgba(255, 255, 255, 0.78) !important;
        box-shadow: 0 2px 10px rgba(15, 23, 42, 0.03) !important;
    }

    /* Полностью прячем саму стрелочку ⌄ и её обёртки внутри кнопки popover */
    div[data-testid="stHorizontalBlock"]:has(div[data-testid="stDownloadButton"]) div[data-testid="stPopover"] button svg,
    div[data-testid="stHorizontalBlock"]:has(div[data-testid="stDownloadButton"]) div[data-testid="stPopover"] button [data-testid="stIconMaterial"]:not([data-testid="stMarkdownContainer"] *),
    div[data-testid="stHorizontalBlock"]:has(div[data-testid="stDownloadButton"]) div[data-testid="stPopover"] button span:not([data-testid="stMarkdownContainer"] *):not(:has([data-testid="stMarkdownContainer"])),
    div[data-testid="stHorizontalBlock"]:has(div[data-testid="stDownloadButton"]) div[data-testid="stPopover"] button div:not([data-testid="stMarkdownContainer"]):not([data-testid="stMarkdownContainer"] *):not(:has([data-testid="stMarkdownContainer"])),
    div[data-testid="stHorizontalBlock"]:has(.bottom-bar-marker) div[data-testid="stPopover"] button svg,
    div[data-testid="stHorizontalBlock"]:has(.bottom-bar-marker) div[data-testid="stPopover"] button [data-testid="stIconMaterial"]:not([data-testid="stMarkdownContainer"] *),
    div[data-testid="stHorizontalBlock"]:has(.bottom-bar-marker) div[data-testid="stPopover"] button span:not([data-testid="stMarkdownContainer"] *):not(:has([data-testid="stMarkdownContainer"])),
    div[data-testid="stHorizontalBlock"]:has(.bottom-bar-marker) div[data-testid="stPopover"] button div:not([data-testid="stMarkdownContainer"]):not([data-testid="stMarkdownContainer"] *):not(:has([data-testid="stMarkdownContainer"])) {
        display: none !important;
        width: 0 !important;
        height: 0 !important;
        margin: 0 !important;
        padding: 0 !important;
    }

    /* Обнуляем ВСЕ внутренние отступы и gap, чтобы иконка стояла идеально по центру */
    div[data-testid="stHorizontalBlock"]:has(div[data-testid="stDownloadButton"]) div[data-testid="stPopover"] button *,
    div[data-testid="stHorizontalBlock"]:has(div[data-testid="stDownloadButton"]) div[data-testid="stButton"] button *,
    div[data-testid="stHorizontalBlock"]:has(.bottom-bar-marker) div[data-testid="stPopover"] button *,
    div[data-testid="stHorizontalBlock"]:has(.bottom-bar-marker) div[data-testid="stButton"] button * {
        margin: 0 !important;
        padding: 0 !important;
        gap: 0 !important;
    }

    div[data-testid="stHorizontalBlock"]:has(div[data-testid="stDownloadButton"]) div[data-testid="stPopover"] button > :has([data-testid="stMarkdownContainer"]),
    div[data-testid="stHorizontalBlock"]:has(div[data-testid="stDownloadButton"]) div[data-testid="stButton"] button > :has([data-testid="stMarkdownContainer"]),
    div[data-testid="stHorizontalBlock"]:has(div[data-testid="stDownloadButton"]) [data-testid="stPopover"] [data-testid="stMarkdownContainer"],
    div[data-testid="stHorizontalBlock"]:has(div[data-testid="stDownloadButton"]) [data-testid="stButton"] [data-testid="stMarkdownContainer"],
    div[data-testid="stHorizontalBlock"]:has(div[data-testid="stDownloadButton"]) [data-testid="stPopover"] [data-testid="stMarkdownContainer"] p,
    div[data-testid="stHorizontalBlock"]:has(div[data-testid="stDownloadButton"]) [data-testid="stButton"] [data-testid="stMarkdownContainer"] p,
    div[data-testid="stHorizontalBlock"]:has(.bottom-bar-marker) div[data-testid="stPopover"] button > :has([data-testid="stMarkdownContainer"]),
    div[data-testid="stHorizontalBlock"]:has(.bottom-bar-marker) div[data-testid="stButton"] button > :has([data-testid="stMarkdownContainer"]),
    div[data-testid="stHorizontalBlock"]:has(.bottom-bar-marker) [data-testid="stPopover"] [data-testid="stMarkdownContainer"],
    div[data-testid="stHorizontalBlock"]:has(.bottom-bar-marker) [data-testid="stButton"] [data-testid="stMarkdownContainer"],
    div[data-testid="stHorizontalBlock"]:has(.bottom-bar-marker) [data-testid="stPopover"] [data-testid="stMarkdownContainer"] p,
    div[data-testid="stHorizontalBlock"]:has(.bottom-bar-marker) [data-testid="stButton"] [data-testid="stMarkdownContainer"] p {
        display: flex !important;
        align-items: center !important;
        justify-content: center !important;
        line-height: 1 !important;
        width: auto !important;
    }

    /* Аккуратный размер 16px и спокойный графитовый цвет */
    div[data-testid="stHorizontalBlock"]:has(div[data-testid="stDownloadButton"]) [data-testid="stPopover"] button [data-testid="stIconMaterial"],
    div[data-testid="stHorizontalBlock"]:has(div[data-testid="stDownloadButton"]) [data-testid="stButton"] button [data-testid="stIconMaterial"],
    div[data-testid="stHorizontalBlock"]:has(.bottom-bar-marker) [data-testid="stPopover"] button [data-testid="stIconMaterial"],
    div[data-testid="stHorizontalBlock"]:has(.bottom-bar-marker) [data-testid="stButton"] button [data-testid="stIconMaterial"] {
        font-size: 16px !important;
        width: 16px !important;
        height: 16px !important;
        line-height: 16px !important;
        display: inline-flex !important;
        align-items: center !important;
        justify-content: center !important;
        color: #475569 !important;
        transition: color 0.2s ease !important;
    }
    div[data-testid="stHorizontalBlock"]:has(div[data-testid="stDownloadButton"]) [data-testid="stPopover"] button:hover [data-testid="stIconMaterial"],
    div[data-testid="stHorizontalBlock"]:has(div[data-testid="stDownloadButton"]) [data-testid="stButton"] button:hover [data-testid="stIconMaterial"],
    div[data-testid="stHorizontalBlock"]:has(.bottom-bar-marker) [data-testid="stPopover"] button:hover [data-testid="stIconMaterial"],
    div[data-testid="stHorizontalBlock"]:has(.bottom-bar-marker) [data-testid="stButton"] button:hover [data-testid="stIconMaterial"] {
        color: #1E293B !important;
    }

except Exception as e:
    st.error(f"Ошибка загрузки базы: {e}. Пожалуйста, напишите на почту {CONTACT_EMAIL}")
