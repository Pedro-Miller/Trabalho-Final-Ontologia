#!/usr/bin/env python3
"""Gera o relatório final revisado em DOCX:
report/Relatorio_Auditoria_User_Stories_UFO.docx

Lê os dados reais diretamente de:
  - data/results/metrics.json
  - data/results/results_raw.json
  - data/restricoes.json
  - data/restricoes_full.json
  - report/figures/fig1_tokens.png
  - report/figures/fig2_status_by_category.png
"""

import json
from pathlib import Path

from docx import Document
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Cm, Inches, Pt, RGBColor

REPO_ROOT = Path(__file__).resolve().parent.parent
METRICS_PATH = REPO_ROOT / "data" / "results" / "metrics.json"
RESTRICOES_PATH = REPO_ROOT / "data" / "restricoes.json"
RESTRICOES_FULL_PATH = REPO_ROOT / "data" / "restricoes_full.json"
FIG1_PATH = REPO_ROOT / "report" / "figures" / "fig1_tokens.png"
FIG2_PATH = REPO_ROOT / "report" / "figures" / "fig2_status_by_category.png"
OUT_DOCX = REPO_ROOT / "report" / "Relatorio_Auditoria_User_Stories_UFO.docx"

NAVY = RGBColor(0x1B, 0x36, 0x5D)
NAVY_HEX = "1B365D"
SLATE_HEX = "4A7BB5"
ALT_ROW_HEX = "F4F6F9"
CALLOUT_BG_HEX = "EEF2F7"
CODE_BG_HEX = "F3F4F6"
BORDER_HEX = "CBD5E1"
TEXT_DARK = RGBColor(0x1F, 0x29, 0x37)
TEXT_MUTED = RGBColor(0x4B, 0x55, 0x63)


def fmt_pt_int(n: int) -> str:
    return f"{n:,}".replace(",", ".")


def fmt_pt_float(x: float, decimals: int = 1) -> str:
    return f"{x:.{decimals}f}".replace(".", ",")


def set_cell_shading(cell, fill_hex: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    tc_pr.append(shd)


def set_cell_margins(cell, top=80, bottom=80, left=110, right=110) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    tc_mar = OxmlElement("w:tcMar")
    for side, val in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        node = OxmlElement(f"w:{side}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tc_mar.append(node)
    tc_pr.append(tc_mar)


def set_table_borders(table, color=BORDER_HEX, sz="4") -> None:
    tbl_pr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'  <w:top w:val="single" w:sz="6" w:space="0" w:color="{NAVY_HEX}"/>'
        f'  <w:bottom w:val="single" w:sz="6" w:space="0" w:color="{NAVY_HEX}"/>'
        f'  <w:insideH w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'  <w:left w:val="none"/>'
        f'  <w:right w:val="none"/>'
        f'  <w:insideV w:val="none"/>'
        f'</w:tblBorders>'
    )
    tbl_pr.append(borders)


def add_page_number_field(paragraph) -> None:
    run = paragraph.add_run()
    run.font.name = "Calibri"
    run.font.size = Pt(9)
    run.font.color.rgb = TEXT_MUTED

    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = " PAGE "
    fld_sep = OxmlElement("w:fldChar")
    fld_sep.set(qn("w:fldCharType"), "separate")
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")

    run._r.append(fld_begin)
    run._r.append(instr)
    run._r.append(fld_sep)
    run._r.append(fld_end)


def set_paragraph_bottom_border(paragraph, color=NAVY_HEX, sz="12") -> None:
    p_pr = paragraph._p.get_or_add_pPr()
    p_bdr = parse_xml(
        f'<w:pBdr {nsdecls("w")}>'
        f'  <w:bottom w:val="single" w:sz="{sz}" w:space="4" w:color="{color}"/>'
        f'</w:pBdr>'
    )
    p_pr.append(p_bdr)


def set_table_row_cant_split(row) -> None:
    tr_pr = row._tr.get_or_add_trPr()
    tr_pr.append(OxmlElement("w:cantSplit"))


def set_table_header(row) -> None:
    tr_pr = row._tr.get_or_add_trPr()
    tr_pr.append(OxmlElement("w:tblHeader"))


def add_styled_heading(doc: Document, text: str, level: int = 1):
    p = doc.add_paragraph()
    p.paragraph_format.keep_with_next = True
    if level == 1:
        p.paragraph_format.space_before = Pt(14)
        p.paragraph_format.space_after = Pt(5)
        run = p.add_run(text)
        run.font.name = "Calibri"
        run.font.size = Pt(14)
        run.font.bold = True
        run.font.color.rgb = NAVY
        set_paragraph_bottom_border(p, color=BORDER_HEX, sz="6")
    elif level == 2:
        p.paragraph_format.space_before = Pt(10)
        p.paragraph_format.space_after = Pt(3)
        run = p.add_run(text)
        run.font.name = "Calibri"
        run.font.size = Pt(11.5)
        run.font.bold = True
        run.font.color.rgb = NAVY
    else:
        p.paragraph_format.space_before = Pt(8)
        p.paragraph_format.space_after = Pt(2)
        run = p.add_run(text)
        run.font.name = "Calibri"
        run.font.size = Pt(10.5)
        run.font.bold = True
        run.font.color.rgb = TEXT_DARK
    return p


def add_body(doc: Document, text: str, space_after: float = 5.0, italic: bool = False, bold_prefix: str = None, align=WD_ALIGN_PARAGRAPH.JUSTIFY):
    p = doc.add_paragraph()
    p.alignment = align
    p.paragraph_format.line_spacing = 1.15
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(space_after)
    if bold_prefix:
        rb = p.add_run(bold_prefix)
        rb.font.name = "Calibri"
        rb.font.size = Pt(10.5)
        rb.font.bold = True
        rb.font.color.rgb = TEXT_DARK
    r = p.add_run(text)
    r.font.name = "Calibri"
    r.font.size = Pt(10.5)
    r.font.italic = italic
    r.font.color.rgb = TEXT_DARK
    return p


def add_bullet(doc: Document, bold_prefix: str, text: str, space_after: float = 2.5):
    p = doc.add_paragraph(style="List Bullet")
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.line_spacing = 1.12
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(space_after)
    if bold_prefix:
        rb = p.add_run(bold_prefix)
        rb.font.name = "Calibri"
        rb.font.size = Pt(10.0)
        rb.font.bold = True
        rb.font.color.rgb = TEXT_DARK
    r = p.add_run(text)
    r.font.name = "Calibri"
    r.font.size = Pt(10.0)
    r.font.color.rgb = TEXT_DARK
    return p


def add_callout(doc: Document, title: str, text: str, accent_hex: str = SLATE_HEX):
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    cell = tbl.cell(0, 0)
    cell.width = Cm(16.0)
    set_cell_shading(cell, CALLOUT_BG_HEX)
    set_cell_margins(cell, top=100, bottom=100, left=160, right=140)
    tc_pr = cell._tc.get_or_add_tcPr()
    borders = parse_xml(
        f'<w:tcBorders {nsdecls("w")}>'
        f'  <w:left w:val="single" w:sz="18" w:space="0" w:color="{accent_hex}"/>'
        f'  <w:top w:val="none"/><w:right w:val="none"/><w:bottom w:val="none"/>'
        f'</w:tcBorders>'
    )
    tc_pr.append(borders)
    set_table_row_cant_split(tbl.rows[0])

    p = cell.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.line_spacing = 1.12
    p.paragraph_format.space_after = Pt(0)
    rt = p.add_run(title + " ")
    rt.font.name = "Calibri"
    rt.font.size = Pt(9.5)
    rt.font.bold = True
    rt.font.color.rgb = NAVY
    rb = p.add_run(text)
    rb.font.name = "Calibri"
    rb.font.size = Pt(9.5)
    rb.font.color.rgb = TEXT_DARK

    spacer = doc.add_paragraph()
    spacer.paragraph_format.space_before = Pt(0)
    spacer.paragraph_format.space_after = Pt(4)


def add_code_box(doc: Document, code_text: str):
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    cell = tbl.cell(0, 0)
    cell.width = Cm(16.0)
    set_cell_shading(cell, CODE_BG_HEX)
    set_cell_margins(cell, top=100, bottom=100, left=140, right=140)
    tc_pr = cell._tc.get_or_add_tcPr()
    borders = parse_xml(
        f'<w:tcBorders {nsdecls("w")}>'
        f'  <w:left w:val="single" w:sz="6" w:space="0" w:color="{BORDER_HEX}"/>'
        f'  <w:top w:val="single" w:sz="6" w:space="0" w:color="{BORDER_HEX}"/>'
        f'  <w:right w:val="single" w:sz="6" w:space="0" w:color="{BORDER_HEX}"/>'
        f'  <w:bottom w:val="single" w:sz="6" w:space="0" w:color="{BORDER_HEX}"/>'
        f'</w:tcBorders>'
    )
    tc_pr.append(borders)
    set_table_row_cant_split(tbl.rows[0])

    p = cell.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.line_spacing = 1.05
    p.paragraph_format.space_after = Pt(0)
    r = p.add_run(code_text)
    r.font.name = "Consolas"
    r.font.size = Pt(8.5)
    r.font.color.rgb = TEXT_DARK

    spacer = doc.add_paragraph()
    spacer.paragraph_format.space_before = Pt(0)
    spacer.paragraph_format.space_after = Pt(4)


def add_table_caption(doc: Document, text: str):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.space_before = Pt(7)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    r.font.name = "Calibri"
    r.font.size = Pt(9.5)
    r.font.bold = True
    r.font.color.rgb = NAVY
    return p


def add_styled_table(doc: Document, headers: list, rows: list, col_widths_cm: list = None, col_aligns: list = None, font_size: float = 9.0):
    tbl = doc.add_table(rows=1 + len(rows), cols=len(headers))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    set_table_borders(tbl)

    # Cabeçalho
    hdr_row = tbl.rows[0]
    set_table_header(hdr_row)
    set_table_row_cant_split(hdr_row)
    for j, htext in enumerate(headers):
        cell = hdr_row.cells[j]
        if col_widths_cm:
            cell.width = Cm(col_widths_cm[j])
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        set_cell_shading(cell, NAVY_HEX)
        set_cell_margins(cell, top=80, bottom=80, left=95, right=95)
        p = cell.paragraphs[0]
        p.alignment = col_aligns[j] if col_aligns else WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.05
        r = p.add_run(htext)
        r.font.name = "Calibri"
        r.font.size = Pt(font_size)
        r.font.bold = True
        r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)

    # Linhas de dados
    for i, rdata in enumerate(rows):
        row = tbl.rows[i + 1]
        set_table_row_cant_split(row)
        bg = ALT_ROW_HEX if i % 2 == 1 else "FFFFFF"
        for j, val in enumerate(rdata):
            cell = row.cells[j]
            if col_widths_cm:
                cell.width = Cm(col_widths_cm[j])
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            if bg != "FFFFFF":
                set_cell_shading(cell, bg)
            set_cell_margins(cell, top=65, bottom=65, left=95, right=95)
            p = cell.paragraphs[0]
            p.alignment = col_aligns[j] if col_aligns else WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.08
            r = p.add_run(str(val))
            r.font.name = "Calibri"
            r.font.size = Pt(font_size)
            r.font.color.rgb = TEXT_DARK

    # Ajusta explicitamente tblGrid para renderização fiel no Word/LibreOffice
    if col_widths_cm:
        tbl_grid = tbl._tbl.tblGrid
        if tbl_grid is not None:
            for j, grid_col in enumerate(tbl_grid.findall(qn("w:gridCol"))):
                grid_col.set(qn("w:w"), str(int(col_widths_cm[j] * 567)))

    spacer = doc.add_paragraph()
    spacer.paragraph_format.space_before = Pt(0)
    spacer.paragraph_format.space_after = Pt(4)
    return tbl


def add_figure(doc: Document, img_path: Path, caption: str, width_inches: float = 5.6):
    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.space_before = Pt(6)
    p_img.paragraph_format.space_after = Pt(3)
    p_img.paragraph_format.keep_with_next = True
    run = p_img.add_run()
    run.add_picture(str(img_path), width=Inches(width_inches))

    p_cap = doc.add_paragraph()
    p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cap.paragraph_format.space_before = Pt(0)
    p_cap.paragraph_format.space_after = Pt(7)
    r = p_cap.add_run(caption)
    r.font.name = "Calibri"
    r.font.size = Pt(9.2)
    r.font.italic = True
    r.font.color.rgb = TEXT_MUTED


def add_qa_block(doc: Document, label: str, question: str, answer: str):
    p_q = doc.add_paragraph()
    p_q.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_q.paragraph_format.space_before = Pt(5)
    p_q.paragraph_format.space_after = Pt(2)
    p_q.paragraph_format.line_spacing = 1.12
    p_q.paragraph_format.keep_with_next = True
    rq_lbl = p_q.add_run(f"{label} ")
    rq_lbl.font.name = "Calibri"
    rq_lbl.font.size = Pt(9.8)
    rq_lbl.font.bold = True
    rq_lbl.font.color.rgb = NAVY
    rq_txt = p_q.add_run(question)
    rq_txt.font.name = "Calibri"
    rq_txt.font.size = Pt(9.8)
    rq_txt.font.italic = True
    rq_txt.font.color.rgb = TEXT_DARK

    p_a = doc.add_paragraph()
    p_a.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_a.paragraph_format.left_indent = Cm(0.4)
    p_a.paragraph_format.space_before = Pt(0)
    p_a.paragraph_format.space_after = Pt(4)
    p_a.paragraph_format.line_spacing = 1.12
    ra_lbl = p_a.add_run("Resposta. ")
    ra_lbl.font.name = "Calibri"
    ra_lbl.font.size = Pt(9.6)
    ra_lbl.font.bold = True
    ra_lbl.font.color.rgb = TEXT_DARK
    ra_txt = p_a.add_run(answer)
    ra_txt.font.name = "Calibri"
    ra_txt.font.size = Pt(9.6)
    ra_txt.font.color.rgb = TEXT_DARK


def build_document() -> None:
    metrics = json.loads(METRICS_PATH.read_text(encoding="utf-8"))
    restricoes = json.loads(RESTRICOES_PATH.read_text(encoding="utf-8"))
    restricoes_full = json.loads(RESTRICOES_FULL_PATH.read_text(encoding="utf-8"))

    b = metrics["conditions"]["baseline"]
    a = metrics["conditions"]["augmented"]
    bt = b["tokens"]
    at = a["tokens"]
    tok_ratio = metrics["token_comparison"]["total_ratio_augmented_vs_baseline"]
    n_full_rels = len(restricoes_full)
    n_rules = len(restricoes)

    doc = Document()

    # Configuração de página: A4, margens de 2,5 cm
    section = doc.sections[0]
    section.page_width = Cm(21.0)
    section.page_height = Cm(29.7)
    section.top_margin = Cm(2.3)
    section.bottom_margin = Cm(2.3)
    section.left_margin = Cm(2.5)
    section.right_margin = Cm(2.5)
    section.different_first_page_header_footer = True

    # Estilo normal
    normal = doc.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(10.5)
    normal.font.color.rgb = TEXT_DARK

    # Cabeçalho / rodapé nas páginas internas
    hdr = section.header.paragraphs[0]
    hdr.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    rh = hdr.add_run("Auditoria de User Stories com Apoio de Ontologias Fundamentadas em UFO — UFRJ / IC (2026.2)")
    rh.font.name = "Calibri"
    rh.font.size = Pt(8.5)
    rh.font.color.rgb = TEXT_MUTED

    ftr = section.footer.paragraphs[0]
    ftr.alignment = WD_ALIGN_PARAGRAPH.CENTER
    rf = ftr.add_run("Página ")
    rf.font.name = "Calibri"
    rf.font.size = Pt(9)
    rf.font.color.rgb = TEXT_MUTED
    add_page_number_field(ftr)

    # ===== CAPA / CABEÇALHO INSTITUCIONAL =====
    p_inst = doc.add_paragraph()
    p_inst.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_inst.paragraph_format.space_before = Pt(0)
    p_inst.paragraph_format.space_after = Pt(2)
    ri = p_inst.add_run("UNIVERSIDADE FEDERAL DO RIO DE JANEIRO (UFRJ)\nINSTITUTO DE COMPUTAÇÃO")
    ri.font.name = "Calibri"
    ri.font.size = Pt(10)
    ri.font.bold = True
    ri.font.color.rgb = NAVY

    p_disc = doc.add_paragraph()
    p_disc.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_disc.paragraph_format.space_before = Pt(0)
    p_disc.paragraph_format.space_after = Pt(14)
    rd = p_disc.add_run(
        "Tópicos Especiais em Engenharia de Dados II (Engenharia de Ontologias)\n"
        "Prof.ª Maria Luiza Machado Campos  ·  Período 2026.2"
    )
    rd.font.name = "Calibri"
    rd.font.size = Pt(9.5)
    rd.font.color.rgb = TEXT_MUTED

    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_title.paragraph_format.space_before = Pt(6)
    p_title.paragraph_format.space_after = Pt(8)
    set_paragraph_bottom_border(p_title, color=NAVY_HEX, sz="12")
    rt = p_title.add_run("Auditoria de User Stories com Apoio de Ontologias Fundamentadas em UFO")
    rt.font.name = "Calibri"
    rt.font.size = Pt(18)
    rt.font.bold = True
    rt.font.color.rgb = NAVY

    p_auth = doc.add_paragraph()
    p_auth.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_auth.paragraph_format.space_before = Pt(8)
    p_auth.paragraph_format.space_after = Pt(14)
    ra = p_auth.add_run(
        "Pedro Hable Miller (DRE: 122067883)  ·  Giulia Tafuri (DRE: 122030496)\n"
        "Dezembro de 2026  ·  Versão revisada (DOCX)"
    )
    ra.font.name = "Calibri"
    ra.font.size = Pt(10)
    ra.font.color.rgb = TEXT_DARK

    # ===== RESUMO =====
    add_styled_heading(doc, "Resumo", level=2)
    add_body(
        doc,
        "Este trabalho investiga se compromissos ontológicos explícitos podem capacitar uma LLM "
        "na auditoria de user stories de Engenharia de Requisitos. Reutilizou-se a ontologia ReqON "
        "do catálogo oficial OntoUML/UFO, curaram-se e extraíram-se 12 restrições (cardinalidades, "
        "disjunções e invariantes estruturais UFO) e injetaram-se essas restrições no contexto de "
        "um modelo Gemini em dois cenários: baseline (sem ontologia) e augmented (com restrições). "
        "Sobre um dataset sintético de referência com 15 histórias balanceadas em quatro categorias, "
        "mediu-se acurácia de status, taxa de identificação de restrição, acerto estrito (status + "
        "restrição), acurácia de tipo_erro e entidade_faltante, e custo em tokens. O cenário augmented "
        "alcançou 100,0% de acurácia de status (15/15), 100,0% de identificação de restrição (11/11), "
        "100,0% de acerto estrito (15/15) e 93,3% em tipo_erro e entidade_faltante (14/15), contra "
        "46,7% de status (7/15), 26,7% de acerto estrito (4/15) e 0,0% de identificação de restrição "
        "(0/11, por design do prompt baseline) no cenário baseline, a um custo de 3,28× mais tokens "
        "(25.418 contra 7.755). Uma auditoria interativa complementar mostrou que o augmented também "
        "explica violações, propõe reparos e encadeia restrições: ao satisfazer R1 formalmente com "
        "um ator fictício, o modelo identificou espontaneamente violação colateral de R7d. Por fim, "
        "esta versão revisada documenta inconsistências encontradas em auditoria técnica do código "
        "e apresenta melhorias implementadas no pipeline (extração orientada ao JSON, validação de "
        "schema, refinamento ontológico de R7d, remoção de prompt leakage e dataset estendido).",
        space_after=8.0,
    )

    # ===== 1. INTRODUÇÃO =====
    add_styled_heading(doc, "1 Introdução", level=1)
    add_body(
        doc,
        "Modelos conceituais bem fundamentados codificam axiomas que não são triviais para uma LLM "
        "sem contexto. Em Engenharia de Requisitos, user stories frequentemente violam restrições de "
        "cardinalidade, disjunção ou estrutura ontológica que um modelo formal captura explicitamente. "
        "A pergunta deste trabalho é se a injeção desses axiomas no prompt de uma LLM aumenta sua "
        "capacidade de auditar user stories, tanto em detecção quanto em rastreabilidade (identificar "
        "qual restrição foi violada)."
    )
    add_body(
        doc,
        "O trabalho não constrói uma ontologia do zero. Reutiliza o ReqON [1], oficialmente publicado "
        "no OntoUML/UFO Catalog [3], e concentra o esforço na camada de extração de restrições, na "
        "construção de prompts, na avaliação comparativa e numa auditoria interativa complementar."
    )
    add_body(
        doc,
        "Trabalhos recentes exploram a integração entre LLMs e modelagem ontológica. Coutinho, "
        "Almeida e Guizzardi [5] propõem um assistente LLM integrado ao Tonto [6], injetando textos "
        "de orientação baseados em UFO no contexto dos prompts. Santos et al. [4] investigam o que "
        "compromissos ontológicos permitem (e não permitem) que agentes baseados em LLM façam. "
        "Este trabalho se alinha a essa linha e investiga a aplicação ao problema específico de "
        "auditoria de requisitos."
    )
    add_body(
        doc,
        "A motivação vem de dois lados. Do lado da Engenharia de Requisitos, histórias de usuário "
        "escritas em linguagem natural frequentemente omitem participantes obrigatórios, tratam "
        "cardinalidades como opcionais ou classificam uma entidade em duas classes mutuamente "
        "exclusivas. Do lado da Engenharia de Ontologias, modelos como o ReqON já formalizam essas "
        "restrições, mas o esforço de consultá-los programaticamente é alto para uso cotidiano. "
        "Este trabalho investiga se a injeção das restrições em linguagem natural, no prompt de uma "
        "LLM, resolve esse problema a um custo computacional aceitável."
    )

    add_styled_heading(doc, "1.1 Alinhamento e Evolução frente à Proposta Original", level=2)
    add_body(
        doc,
        "Em relação à proposta inicial submetida na disciplina (que previa escrever um modelo do zero "
        "em TONTO, exportá-lo em OWL/gUFO e analisá-lo via rdflib), houve uma evolução metodológica "
        "deliberada para atender à diretriz de reutilizar uma ontologia consolidada do OntoUML/UFO "
        "Catalog: optou-se pelo modelo ReqON [1] e pela leitura direta da serialização oficial "
        "ontology.json. A Tabela 1 resume o atendimento às questões de competência (QC1–QC4) da "
        "proposta original."
    )

    add_table_caption(doc, "Tabela 1: Mapeamento das questões de competência da proposta original.")
    add_styled_table(
        doc,
        ["Questão", "Enunciado na proposta", "Status", "Evidência / Observação"],
        [
            [
                "QC1",
                "Extrair automaticamente do OWL as regras de multiplicidade?",
                "Parcial",
                "Extrai automaticamente 41 relações canônicas e GeneralizationSets de ontology.json (não usa OWL/gUFO nem rdflib); R1–R6 têm textos curados com cardinalidades/metadados lidos do JSON.",
            ],
            [
                "QC2",
                "Identificar omissão de entidade obrigatória ditada pela ontologia?",
                "Atendida",
                "No cenário augmented, 4/4 (100,0%) na categoria omissão (R1, R2, R5, R6), contra 0/4 (0,0%) no baseline.",
            ],
            [
                "QC3",
                "Identificar contradição de multiplicidade da modelagem?",
                "Atendida",
                "No cenário augmented, 2/2 (100,0%) nos casos de cardinalidade máxima (US-09/R4 e US-11/R6), contra 0/2 no baseline.",
            ],
            [
                "QC4",
                "Diferença de consumo de tokens e precisão (alucinação) com vs. sem ontologia?",
                "Parcial",
                "Mede tokens (3,28×), acurácia de status (100,0% vs. 46,7%), acerto estrito (100,0% vs. 26,7%), tipo_erro e entidade_faltante. Não quantifica alucinação livre nas justificativas.",
            ],
        ],
        col_widths_cm=[1.5, 5.2, 2.0, 7.3],
        col_aligns=[WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT],
        font_size=8.6,
    )

    # ===== 2. ONTOLOGIA REUTILIZADA: REQON =====
    add_styled_heading(doc, "2 Ontologia Reutilizada: ReqON", level=1)
    add_styled_heading(doc, "2.1 Fonte e pacote canônico", level=2)
    add_body(
        doc,
        "Reutilizou-se o modelo ReqON (Requirements Engineering Ontology) do catálogo oficial "
        "OntoUML/UFO, abrangendo o pacote /ReqON e seus subpacotes (/ReqON/UFO-C, /ReqON/UFO-A, "
        "/ReqON/UFO-B, /ReqON/RSRO e /ReqON/GORO). O modelo é fundamentado em UFO [2, 7] e voltado "
        "à Engenharia de Requisitos; foi publicado em [1] e está disponível no catálogo [3]. Os "
        "arquivos foram obtidos do repositório oficial em 14/12/2026 e salvos em "
        "data/ontologia/duarte2018reqon/ (ontology.json, ontology.ttl e metadata.yaml)."
    )

    add_callout(
        doc,
        "Nota técnica sobre o arquivo ontology.ttl e anomalias do catálogo:",
        "Embora ontology.ttl esteja armazenado no repositório, nenhum script o consome: ele "
        "serializa o metamodelo ontouml: (4.795 ocorrências, incluindo coordenadas gráficas de "
        "diagrama como Point e Path), não axiomas OWL/gUFO (0 ocorrências de gufo: ou "
        "owl:disjointWith). Além disso, ontology.json apresenta duplicações herdadas do modelo "
        "original — ex.: as generalizações Information Item → Artifact e Requirement Artifact → "
        "Information Item ocorrem duas vezes, e há classes homônimas entre /ReqON e /ReqON/RSRO "
        "ou /ReqON/GORO — além de pequenos erros tipográficos (FUnctional Requirement, Porgram Copy "
        "Execution, materalization of). O script extract_constraints.py agora deduplica pares de "
        "generalização e inclui /ReqON/RSRO e /ReqON/GORO para evitar relações truncadas.",
    )

    add_styled_heading(doc, "2.2 Recuperação de estereótipos", level=2)
    add_body(
        doc,
        "O serializador JSON do catálogo grava stereotype: null em todas as 57 classes do ReqON "
        "presentes em ontology.json. Os estereótipos UFO das 16 classes-âncora foram recuperados "
        "da especificação textual e das figuras do artigo de referência (Seções 4.4, 5 e 6 de [1]) "
        "e armazenados em data/estereotipos_reqon.json, tendo todos os 16 IDs validados "
        "programaticamente contra ontology.json. Exemplos: Requirement («kind», subtipo de Goal); "
        "Functional Requirement e Non-functional Requirement («subkind» de Requirement); Requirements "
        "Engineer e Requirements Stakeholder («role» de Stakeholder); Artifact («kind»), com "
        "partições {disjoint, complete} entre Simple Artifact e Composite Artifact e {disjoint, "
        "incomplete} entre Information Item, Software Item e Document."
    )

    add_styled_heading(doc, "2.3 Peculiaridades estruturais relevantes para a auditoria", level=2)
    add_bullet(doc, "Relação derivada em R2: ", "got from (H1.daX6GAqACBBSb) está marcada com isDerived: true em ontology.json (derivada via Stakeholder Intention / inheres in / propositional content of).")
    add_bullet(doc, "Cardinalidade simétrica em R5: ", "interested in (WgDdaX6GAqACBBTD) possui cardinalidade 1..* em ambas as pontas (Requirements Stakeholder [1..*] -- Requirement Artifact [1..*]). Na versão revisada de extract_constraints.py, ambas as direções estão explicitadas.")
    add_bullet(doc, "Relação R6 vs. Composite Artifact: ", "A relação sem nome m9btaX6GAqACBBQd (aggregationKind: SHARED) exige 1..* Requirement Artifacts por Requirement Document, enquanto o supertipo Composite Artifact possui relação componentOf (b26NaX6GAqACBBMs) com 2..* Artifacts. Um Requirement Document com apenas 1 Requirement Artifact exigiria outro Artifact para satisfazer ambas simultaneamente.")

    # ===== 3. PIPELINE DE AUDITORIA =====
    add_styled_heading(doc, "3 Pipeline de Auditoria", level=1)
    add_body(
        doc,
        "O pipeline completo organiza-se em cinco etapas principais — extração de restrições, "
        "construção de prompts, montagem do dataset, execução automática e avaliação formal — "
        "complementadas pela análise qualitativa, geração de figuras, geração deste relatório em "
        "DOCX e auditoria interativa."
    )

    add_styled_heading(doc, "3.1 Extração de restrições", level=2)
    add_body(
        doc,
        f"O script scripts/extract_constraints.py percorre ontology.json (incluindo /ReqON, "
        f"/ReqON/UFO-C, /ReqON/UFO-A, /ReqON/UFO-B, /ReqON/RSRO e /ReqON/GORO), valida os 16 IDs "
        f"de data/estereotipos_reqon.json e gera dois artefatos de restrições. O arquivo "
        f"data/restricoes_full.json é extraído de forma totalmente automática e contém "
        f"{n_full_rels} relações canônicas do ReqON — todas com exatamente duas pontas válidas "
        f"(corrigindo o truncamento anterior da relação intends to operationalize quando /ReqON/GORO "
        f"era excluído). Já data/restricoes.json reúne as {n_rules} regras do experimento (Apêndice A): "
        f"R1, R2, R4, R5 e R6 são curadas com IDs de relação selecionados manualmente, mas têm "
        f"cardinalidades, aggregationKind, isDerived e expressão formal lidos dinamicamente de "
        f"ontology.json; R3 e R8 são extraídas dos GeneralizationSets (com deduplicação e sem o "
        f"qualificador duplicado que ocorria em R8 na versão anterior); e R7a–R7e são meta-regras "
        f"estruturais do metamodelo OntoUML/UFO, especificadas manualmente."
    )

    add_styled_heading(doc, "3.2 Prompts: baseline e augmented", level=2)
    add_body(
        doc,
        "Há dois prompts em prompts/. O prompt baseline.txt instrui o modelo a auditar a história "
        "com base em boas práticas gerais de Engenharia de Requisitos, sem ontologia formal; nesse "
        "cenário, restricao_violada é sempre null porque o modelo não conhece os códigos R1 a R8. "
        "O prompt augmented.txt injeta o bloco de 12 restrições em linguagem natural, gerado por "
        "scripts/build_restrictions_block.py (agora importado diretamente por run_audit.py e "
        "chat_audit.py, evitando duplicação). A saída esperada é JSON estrito contendo status, "
        "tipo_erro, restricao_violada, entidade_faltante e justificativa."
    )
    add_body(
        doc,
        "Após a auditoria técnica do repositório, os prompts foram refinados para execuções futuras "
        "(preservando os resultados de 15/12/2026 inalterados): (i) removeu-se a frase contraditória "
        "em baseline.txt que misturava 'seja conservador' com 'marque valido apenas se claramente "
        "completa'; (ii) substituiu-se o exemplo few-shot RQ-09a/RQ-09b em augmented.txt por "
        "RQ-X1/RQ-X2 para eliminar prompt leakage sobre US-09; e (iii) alinhou-se a definição de "
        "R7d entre omissão implícita e contradição explícita.",
        italic=True,
    )

    add_styled_heading(doc, "3.3 Dataset", level=2)
    add_body(
        doc,
        "O dataset de referência data/user_stories.json contém 15 histórias sintéticas balanceadas "
        "em quatro categorias (Tabela 2), cada uma com ground truth explícito. Cabe esclarecer "
        "transparentemente que essas entradas funcionam como vinhetas controladas sobre instâncias "
        "do ReqON (13 casos ABox: US-01 a US-12 e US-15) e afirmações de metamodelo/TBox (2 casos: "
        "US-13 e US-14), não como user stories ágeis livres de um domínio de aplicação. Em US-10, "
        "Requirement Artifact herda diretamente de Information Item e Simple Artifact, e Requirement "
        "Document herda diretamente de Document e Composite Artifact — violando simultaneamente "
        "R3 e R8; o campo ground_truth.restricoes_aceitas aceita ambos como acerto."
    )

    add_table_caption(doc, "Tabela 2: Composição do dataset de referência (data/user_stories.json).")
    add_styled_table(
        doc,
        ["Categoria", "N", "IDs", "Nível", "Descrição"],
        [
            ["valida", "4", "US-01 a US-04", "ABox", "Atendem todas as restrições do ReqON."],
            ["omissao", "4", "US-05 a US-08", "ABox", "Falta entidade ou vínculo obrigatório (R1, R2, R5, R6)."],
            ["contradicao", "4", "US-09 a US-12", "ABox", "Contradições de cardinalidade máxima (R4, R6) e disjunção (R3, R8)."],
            ["estrutural_ufo", "3", "US-13 a US-15", "TBox / ABox", "Violações de invariantes UFO (R7a e R7c em TBox; R7d em ABox)."],
        ],
        col_widths_cm=[3.0, 1.0, 3.0, 2.4, 6.6],
        col_aligns=[WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT],
        font_size=9.0,
    )

    add_body(
        doc,
        "Como R7b e R7e não possuíam casos de teste no benchmark de 15 histórias, criou-se o arquivo "
        "complementar data/user_stories_extended.json (19 histórias, preservando user_stories.json "
        "intacto para reprodutibilidade). Ele adiciona US-16 (violação de R7b), US-17 (violação "
        "explícita de R7e/R3), US-18 (direção inversa 1..* de R5) e US-19 (história válida "
        "parafraseada em português natural para testar falsos positivos), além de refinar a redação "
        "de US-15 conforme a revisão ontológica de R7d."
    )

    add_styled_heading(doc, "3.4 Execução", level=2)
    add_body(
        doc,
        "O script scripts/run_audit.py executa as 15 histórias nas duas condições (baseline e "
        "augmented), totalizando 30 chamadas ao modelo gemini-3.5-flash-lite via API do Google AI "
        "Studio (endpoint HTTPS):"
    )
    add_code_box(doc, "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent")
    add_body(
        doc,
        "Configuração: temperature=0.0, responseMimeType=application/json, retry com backoff "
        "exponencial [2, 5, 10, 20] s para HTTP 503/429/500 e erros de rede (1 tentativa inicial + "
        "até 4 retries, máximo de 5 tentativas), intervalo de 4,5 s entre chamadas (omitido após a "
        "última) e resume automático via data/results/results_raw.json. Na versão endurecida do "
        "script, a chave da API é enviada pelo cabeçalho HTTP x-goog-api-key (em vez de query "
        "string), respostas passam por validação formal de schema JSON (chaves e enums) e falhas "
        "de leitura em results_raw.json interrompem a execução em vez de sobrescrever o histórico. "
        "Na execução de referência (15/12/2026), todas as 30 chamadas retornaram parse_ok=True e "
        "zero erros; dois intervalos anômalos entre timestamps (16,4 s e 11,7 s em US-02) são "
        "compatíveis com os dois retries de HTTP 503 registrados."
    )

    add_styled_heading(doc, "3.5 Avaliação", level=2)
    add_body(
        doc,
        "O script scripts/evaluate.py faz join de results_raw.json com user_stories.json por "
        "story_id e grava data/results/metrics.json com cinco métricas: (i) status_accuracy "
        "(percentual de acerto do campo status); (ii) restriction_identification_rate (entre as 11 "
        "violações, percentual em que o modelo apontou a restrição esperada ou uma das aceitas em "
        "restricoes_aceitas — sendo 0% por design no baseline, pois o prompt exige null); "
        "(iii) strict_accuracy (acerto conjunto de status e restricao_violada em todas as 15 "
        "histórias, incluindo null nas 4 histórias válidas); (iv) tipo_erro_accuracy; e "
        "(v) entidade_faltante_accuracy, além da matriz de confusão 2×2 completa e do custo em tokens."
    )

    # ===== 4. RESULTADOS =====
    add_styled_heading(doc, "4 Resultados", level=1)

    add_styled_heading(doc, "4.1 Custo em tokens", level=2)
    add_body(
        doc,
        f"A Tabela 3 detalha o consumo de tokens (entrada, saída e total) por condição. O cenário "
        f"augmented consome {fmt_pt_float(tok_ratio, 2)}× mais tokens totais que o baseline "
        f"(3,59× considerando apenas os tokens de entrada/prompt). A Figura 1 ilustra visualmente "
        f"essa comparação."
    )

    add_table_caption(doc, "Tabela 3: Custo em tokens por condição (15 chamadas por condição).")
    add_styled_table(
        doc,
        ["Condição", "Entrada (prompt)", "Saída (resposta)", "Total", "Média/chamada", "Razão"],
        [
            [
                "Baseline",
                fmt_pt_int(bt["prompt_total"]),
                fmt_pt_int(bt["candidates_total"]),
                fmt_pt_int(bt["total"]),
                fmt_pt_float(bt["mean_per_call"], 1),
                "1,00×",
            ],
            [
                "Augmented",
                fmt_pt_int(at["prompt_total"]),
                fmt_pt_int(at["candidates_total"]),
                fmt_pt_int(at["total"]),
                fmt_pt_float(at["mean_per_call"], 1),
                f"{fmt_pt_float(tok_ratio, 2)}×",
            ],
        ],
        col_widths_cm=[2.8, 3.0, 3.0, 2.3, 2.9, 2.0],
        col_aligns=[
            WD_ALIGN_PARAGRAPH.LEFT,
            WD_ALIGN_PARAGRAPH.RIGHT,
            WD_ALIGN_PARAGRAPH.RIGHT,
            WD_ALIGN_PARAGRAPH.RIGHT,
            WD_ALIGN_PARAGRAPH.RIGHT,
            WD_ALIGN_PARAGRAPH.RIGHT,
        ],
    )

    if FIG1_PATH.exists():
        add_figure(
            doc,
            FIG1_PATH,
            "Figura 1: Custo em tokens por condição (15 chamadas cada), detalhando entrada (prompt) e saída (resposta).",
            width_inches=5.4,
        )

    add_styled_heading(doc, "4.2 Desempenho global", level=2)
    add_body(
        doc,
        "A Tabela 4 consolida todas as cinco métricas globais calculadas por scripts/evaluate.py. "
        "Nota-se que o acerto estrito do baseline é 4/15 (26,7%, correspondente às 4 histórias "
        "válidas em que status=valido e restricao_violada=null coincidem com o ground truth), e "
        "não 0/15 como constava na versão preliminar do README. No augmented, a única divergência "
        "em campos secundários ocorreu em US-15 (tipo_erro e entidade_faltante)."
    )

    add_table_caption(doc, "Tabela 4: Desempenho global nas duas condições.")
    add_styled_table(
        doc,
        ["Métrica", "Baseline", "Augmented"],
        [
            ["Acurácia de status (N=15)", "7/15 (46,7%)", "15/15 (100,0%)"],
            ["Identificação de restrição (11 violações)", "0/11 (0,0% — por design)", "11/11 (100,0%)"],
            ["Acerto estrito: status + restrição (N=15)", "4/15 (26,7%)", "15/15 (100,0%)"],
            ["Acurácia de tipo_erro (N=15)", "7/15 (46,7%)", "14/15 (93,3%)"],
            ["Acurácia de entidade_faltante (N=15)", "11/15 (73,3%)", "14/15 (93,3%)"],
        ],
        col_widths_cm=[7.4, 4.5, 4.1],
        col_aligns=[WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.CENTER],
    )

    add_styled_heading(doc, "4.3 Desempenho por categoria", level=2)
    add_body(
        doc,
        "As Tabelas 5 e 6 apresentam, respectivamente, a acurácia de status e a taxa de "
        "identificação de restrição por categoria. A Figura 2 exibe a comparação visual da acurácia "
        "de status."
    )

    add_table_caption(doc, "Tabela 5: Acurácia de status por categoria.")
    add_styled_table(
        doc,
        ["Categoria", "N", "Baseline", "Augmented"],
        [
            ["valida", "4", "4/4 (100,0%)", "4/4 (100,0%)"],
            ["omissao", "4", "0/4 (0,0%)", "4/4 (100,0%)"],
            ["contradicao", "4", "1/4 (25,0%)", "4/4 (100,0%)"],
            ["estrutural_ufo", "3", "2/3 (66,7%)", "3/3 (100,0%)"],
        ],
        col_widths_cm=[4.6, 1.4, 5.0, 5.0],
        col_aligns=[WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.CENTER],
    )

    add_table_caption(doc, "Tabela 6: Identificação de restrição por categoria (apenas violações).")
    add_styled_table(
        doc,
        ["Categoria", "N", "Baseline (por design)", "Augmented"],
        [
            ["omissao", "4", "0/4 (0,0%)", "4/4 (100,0%)"],
            ["contradicao", "4", "0/4 (0,0%)", "4/4 (100,0%)"],
            ["estrutural_ufo", "3", "0/3 (0,0%)", "3/3 (100,0%)"],
        ],
        col_widths_cm=[4.6, 1.4, 5.0, 5.0],
        col_aligns=[WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.CENTER],
    )

    if FIG2_PATH.exists():
        add_figure(
            doc,
            FIG2_PATH,
            "Figura 2: Acurácia de status por categoria (baseline vs. augmented).",
            width_inches=5.6,
        )

    add_styled_heading(doc, "4.4 Matriz de confusão", level=2)
    add_body(
        doc,
        "A Tabela 7 apresenta a matriz de confusão 2×2 completa do campo status. No baseline há "
        "8 falsos negativos (violações preditas como valido) e nenhum falso positivo; no augmented "
        "não há erros de classificação de status."
    )

    add_table_caption(doc, "Tabela 7: Matriz de confusão 2×2 completa do campo status.")
    add_styled_table(
        doc,
        ["Padrão (ground truth / predito)", "Baseline", "Augmented"],
        [
            ["valido / valido (VN)", str(b["confusion_matrix"]["valido/valido"]), str(a["confusion_matrix"]["valido/valido"])],
            ["valido / violacao (FP)", str(b["confusion_matrix"]["valido/violacao"]), str(a["confusion_matrix"]["valido/violacao"])],
            ["violacao / valido (FN)", str(b["confusion_matrix"]["violacao/valido"]), str(a["confusion_matrix"]["violacao/valido"])],
            ["violacao / violacao (VP)", str(b["confusion_matrix"]["violacao/violacao"]), str(a["confusion_matrix"]["violacao/violacao"])],
        ],
        col_widths_cm=[8.4, 3.8, 3.8],
        col_aligns=[WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.CENTER],
    )

    # ===== 5. ANÁLISE QUALITATIVA DOS ERROS =====
    add_styled_heading(doc, "5 Análise Qualitativa dos Erros", level=1)
    add_body(
        doc,
        "Os 11 casos em que o baseline divergiu do ground truth (8 falsos negativos e 3 violações "
        "detectadas sem identificação de restrição) agrupam-se em quatro padrões. A saída completa "
        "gerada automaticamente está em data/results/qualitative_analysis.md."
    )

    add_styled_heading(doc, "5.1 Cardinalidades mínimas e máximas tratadas como opcionais", level=2)
    add_body(
        doc,
        "Em US-05 a US-09 e US-11, o baseline marcou valido com justificativas genéricas. Em US-08 "
        "(R6), o modelo reconheceu explicitamente a ausência de artefatos e ainda assim retornou "
        "valido: percebe a ausência, mas não sabe que é obrigatória. Já em US-09 (R4) e US-11 (R6), "
        "o modelo não detectou excessos de cardinalidade máxima (um artefato descrevendo dois "
        "requisitos; um artefato pertencendo simultaneamente a dois documentos), pois desconhece "
        "os limites superiores formalizados no ReqON."
    )

    add_styled_heading(doc, "5.2 Conhecimento geral contradiz axioma do ReqON", level=2)
    add_body(
        doc,
        "Em US-12 (R8), o baseline rejeitou explicitamente a violação argumentando que «um documento "
        "é comumente um tipo de item de informação». Em senso comum de Engenharia de Requisitos, "
        "Document costuma ser subclasse de Information Item; no ReqON, as duas classes são "
        "disjuntas sob :nature {disjoint, incomplete}. Sem o axioma explícito, o modelo aplica "
        "sua intuição pré-treinada e erra. Este é o caso mais forte em favor da tese: o valor da "
        "injeção ontológica está em fornecer os axiomas específicos do modelo-alvo."
    )

    add_styled_heading(doc, "5.3 Contradições semanticamente óbvias são detectadas", level=2)
    add_body(
        doc,
        "Em US-10, US-13 e US-14 o baseline acertou status=violacao e tipo_erro=contradicao, mas "
        "não identificou a restrição formal (por design). Nesses casos, o absurdo semântico é "
        "evidente: Requirement Artifact e Requirement Document na mesma instância (US-10), "
        "Stakeholder como supertipo de Requirement (US-13) e Requirements Engineer (role) como "
        "supertipo de Stakeholder (kind) (US-14). Em US-14, o modelo usou espontaneamente "
        "vocabulário UFO («classes com rigidez diferente»), mas não operacionaliza invariantes "
        "de forma sistemática."
    )

    add_styled_heading(doc, "5.4 Anti-rigidez relacional não é capturada (e divergência em US-15)", level=2)
    add_body(
        doc,
        "Em US-15 (R7d), o baseline afirmou que «a história descreve explicitamente a ausência de "
        "vínculos e interesses, o que é logicamente coerente». O raciocínio genérico não impõe a "
        "dependência existencial de um «role» anti-rígido em relação a uma relação fundante."
    )
    add_body(
        doc,
        "No cenário augmented, US-15 foi a única história com divergência em campos secundários: "
        "o modelo previu tipo_erro=omissao e entidade_faltante=\"Relação de elicitação ou interesse "
        "com Stakeholder\", enquanto o ground truth adota tipo_erro=contradicao e "
        "entidade_faltante=null. A auditoria técnica revelou a causa raiz: a versão de "
        "prompts/augmented.txt usada em 15/12/2026 incluía R7d explicitamente na definição "
        "operacional de \"omissao\", desalinhando-se do ground truth. Esse desalinhamento foi "
        "corrigido na versão atual do prompt."
    )

    add_styled_heading(doc, "5.5 Observação metodológica", level=2)
    add_body(
        doc,
        "No piloto manual (chat livre), o baseline detectou US-05 como violacao/omissao. Na "
        "execução automática (temperature=0.0 e responseMimeType=application/json), marcou a mesma "
        "história como valido. Além do efeito da decodificação estrita, a versão v1 de baseline.txt "
        "continha uma frase ambígua («Em caso de dúvida, seja conservador e marque valido apenas se "
        "claramente completa»), enquanto augmented.txt instruía explicitamente a Closed-World "
        "Assumption (menção explícita obrigatória). A diferença observada baseline/augmented reflete, "
        "portanto, o efeito combinado dos axiomas injetados, do modo de decodificação e da "
        "assimetria de instruções entre prompts."
    )

    # ===== 6. AUDITORIA INTERATIVA =====
    add_styled_heading(doc, "6 Auditoria Interativa", level=1)
    add_body(
        doc,
        "O script scripts/chat_audit.py mantém a condição augmented e adiciona um system prompt "
        "conversacional multi-turno, permitindo perguntar por que uma história viola o modelo, "
        "qual alteração mínima a tornaria válida e se relaxar o modelo seria justificável à luz "
        "da UFO, além do comando /test para re-auditoria em JSON estrito. Foram conduzidas três "
        "sessões (US-05, US-12 e US-15); a síntese está em data/results/interactive_audit.md e as "
        "transcrições integrais constam no Apêndice C. (Nota de rastreabilidade: os logs JSON "
        "originais dessas três sessões não foram versionados no repositório inicial; o script "
        "scripts/chat_audit.py implementado nesta revisão grava automaticamente novas sessões em "
        "data/results/chat_logs/.)"
    )

    add_styled_heading(doc, "6.1 Sessão A: US-05 (R1, omissão)", level=2)
    add_body(
        doc,
        "O reparo sugerido («O Requirements Engineer João é responsável pelo Requirement Document "
        "DR-05...») foi re-auditado via /test em JSON estrito e devolveu status=valido. Ao avaliar "
        "o relaxamento de R1 (1..* para 0..*), o modelo considerou a alteração injustificável à "
        "luz da UFO. Quando perguntado sobre um Requirements Engineer fictício sem vínculo com "
        "Stakeholder, identificou espontaneamente violação colateral de R7d."
    )

    add_styled_heading(doc, "6.2 Sessão B: US-12 (R8, contradição)", level=2)
    add_body(
        doc,
        "O modelo defendeu a partição :nature {disjoint, incomplete} de R8 como escolha ontológica "
        "(«corromperia a pureza tipológica do metamodelo»), manteve postura normativa de auditor "
        "(corrigir a história, não contestar o modelo) e identificou que relaxar R8 não afeta R3, "
        "pois as partições mereológica e de natureza são independentes."
    )

    add_styled_heading(doc, "6.3 Sessão C: US-15 (R7d, anti-rigidez)", level=2)
    add_body(
        doc,
        "O modelo explicou anti-rigidez relacional em termos de UFO («órfãos ontológicos»), apontou "
        "ambiguidade na formulação textual de R7d (relação fundante conjuntiva vs. disjuntiva) e "
        "comparou R7c (contradição estática de categorias) com R7d (dependência existencial "
        "contextual no nível de instâncias)."
    )

    add_callout(
        doc,
        "Nota crítica pós-revisão sobre R7d nas Sessões A e C:",
        "As respostas das Sessões A e C mencionam «vínculo com Stakeholder» como se "
        "Requirements Stakeholder e Requirements Engineer se relacionassem com Stakeholder via "
        "associação. Em UFO/ReqON, porém, ambos são especializações (is-a) de Stakeholder; a "
        "anti-rigidez relacional decorre da participação em got from / interested in / inheres in "
        "(para Requirements Stakeholder) e em responsible for com Requirement Document (para "
        "Requirements Engineer). Esse texto foi corrigido na versão atual de extract_constraints.py "
        "e de data/restricoes.json.",
        accent_hex=NAVY_HEX,
    )

    add_styled_heading(doc, "6.4 Padrões emergentes", level=2)
    add_body(
        doc,
        "Cinco padrões emergem apenas na sessão interativa, não observáveis no batch: "
        "(1) encadeamento de restrições (R1 para R7d) não induzido pela pergunta; "
        "(2) análise de justificabilidade de alterações no modelo à luz da UFO; "
        "(3) detecção de ambiguidade no bloco de restrições extraído em linguagem natural; "
        "(4) postura normativa explícita (auditar contra o modelo, não contestá-lo); e "
        "(5) consciência de fronteira (declarar quando a pergunta sai do escopo)."
    )

    # ===== 7. LIMITAÇÕES E TRABALHOS FUTUROS =====
    add_styled_heading(doc, "7 Limitações e Trabalhos Futuros", level=1)
    add_bullet(doc, "1. Estereótipos fora do JSON do catálogo: ", "Todas as 57 classes têm stereotype: null em ontology.json; os estereótipos das 16 classes-âncora foram recuperados manualmente do artigo [1].")
    add_bullet(doc, "2. Extração híbrida (curada + automática): ", "Embora restricoes_full.json (41 relações) e os GeneralizationSets venham automaticamente do JSON, a seleção e redação de R1–R6 e o bloco R7a–R7e envolvem curadoria manual e meta-regras do metamodelo UFO.")
    add_bullet(doc, "3. Sobreposição de partições (US-10): ", "Requirement Artifact e Requirement Document herdam diretamente de dois eixos disjuntos (:mereological structure e :nature), violando R3 e R8 simultaneamente.")
    add_bullet(doc, "4. Dataset sintético, pequeno e com lacuna inicial: ", "O benchmark de 15 itens consiste em vinhetas controladas (13 ABox + 2 TBox) com 1 exemplo por maioria das regras, sem cobrir R7b e R7e (endereçado no dataset estendido de 19 casos, ainda pendente de execução em API) e sem histórias adversariais válidas no run de referência.")
    add_bullet(doc, "5. Assimetria de prompts e prompt leakage na execução v1: ", "O exemplo RQ-09a/RQ-09b em augmented.txt espelhava US-09, o baseline v1 trazia frase ambígua de conservadorismo, R7d estava mapeado como omissão no prompt e o augmented explicita a Closed-World Assumption. Os prompts foram corrigidos para futuras rodadas.")
    add_bullet(doc, "6. Sensibilidade ao modo de decodificação: ", "Chat livre vs. JSON estrito com temperature=0.0 altera o comportamento do baseline.")
    add_bullet(doc, "7. Auditoria por história individual: ", "Consistência global entre múltiplas histórias exigiria raciocinador formal sobre o conjunto (grafo/OWL).")
    add_bullet(doc, "8. Semântica fina de domínio e modelo único: ", "Classificações sem axiomas explícitos no ReqON (ex.: usabilidade vs. funcional) ficam fora do escopo, e avaliou-se apenas um modelo (gemini-3.5-flash-lite) em uma única passada.")

    add_body(
        doc,
        "Como trabalhos futuros, recomenda-se: (a) executar o pipeline sobre data/user_stories_extended.json "
        "com os prompts revisados e em múltiplos modelos (incluindo condição de ablação sem exemplos "
        "few-shot); (b) migrar para uma representação OWL/gUFO real ou pipeline TONTO com extração via "
        "rdflib/SPARQL e verificação híbrida com raciocinadores (HermiT/Pellet ou SHACL); e "
        "(c) incluir corpus real de user stories ágeis avaliado por juízes humanos para medir também "
        "taxa de alucinação nas justificativas.",
        bold_prefix="Trabalhos futuros: ",
    )

    # ===== 8. CONCLUSÃO =====
    add_styled_heading(doc, "8 Conclusão", level=1)
    add_body(
        doc,
        "O cenário augmented alcançou 100,0% de acurácia de status (15/15), 100,0% de identificação "
        "de restrição (11/11), 100,0% de acerto estrito (15/15) e 93,3% em tipo_erro e "
        "entidade_faltante (14/15), contra 46,7% de status (7/15), 26,7% de acerto estrito (4/15) "
        "e 0,0% de identificação de restrição (por design) no baseline, a um custo de 3,28× mais "
        "tokens (média de 1.694,5 tokens por chamada). A análise qualitativa mostra que o ganho "
        "principal não vem de «saber mais Engenharia de Requisitos», mas de explicitar os axiomas "
        "específicos do modelo-alvo — como em US-12 (disjunção contra o senso comum) e US-08 "
        "(cardinalidade mínima como obrigação)."
    )
    add_body(
        doc,
        "Retomando as questões de competência da proposta: QC2 e QC3 foram atendidas no benchmark "
        "controlado; QC1 e QC4 foram parcialmente atendidas (extração via ontology.json híbrida "
        "em vez de OWL/gUFO, e medição de tokens/acurácia sem métrica formal de alucinação livre). "
        "A auditoria interativa amplia o valor prático do pipeline ao explicar violações, sugerir "
        "reparos verificáveis e encadear restrições. Com os scripts ausentes agora implementados, "
        "a extração endurecida, a imprecisão de R7d corrigida e o dataset estendido criado, o "
        "projeto encontra-se reproduzível e preparado para avaliações mais amplas."
    )

    # ===== REFERÊNCIAS =====
    add_styled_heading(doc, "Referências", level=1)
    refs = [
        "[1] DUARTE, B. B.; LEAL, A. L. C.; FALBO, R. A.; GUIZZARDI, G.; GUIZZARDI, R. S. S.; SOUZA, V. E. S. Ontological Foundations for Software Requirements with a Focus on Requirements at Runtime. Applied Ontology, v. 13, n. 2, p. 73–105, 2018. DOI: 10.3233/AO-180197.",
        "[2] GUIZZARDI, G. Ontological Foundations for Structural Conceptual Models. Tese de Doutorado, University of Twente, Enschede, 2005.",
        "[3] ONTOUML/UFO CATALOG. Disponível em: https://ontouml.org/ e https://github.com/OntoUML/ontouml-models/tree/master/models/duarte2018reqon. Acesso em: 14 dez. 2026.",
        "[4] SANTOS, F. et al. When Axioms Become Tools: What Ontological Commitments Enable for LLM Agents, and What They Do Not. Anais do ONTOBRAS, 2026. (Referência indicada na versão original do relatório; recomenda-se completar lista de autores, páginas e DOI antes da submissão final.)",
        "[5] COUTINHO, M. L.; ALMEIDA, J. P. A.; GUIZZARDI, G. LLM-Based Modeling Assistance for Textual Ontology-Driven Conceptual Modeling. Companion Proceedings of the 44th International Conference on Conceptual Modeling (ER 2025): Posters and Demos. CEUR Workshop Proceedings, v. 4099, p. 338–342, 2025. ISSN 1613-0073.",
        "[6] COUTINHO, M. L.; ALMEIDA, J. P. A.; GUIZZARDI, G.; SALES, T. P. Tonto: A Textual Language for Ontology-Driven Conceptual Modeling. Dissertação de Mestrado / Trabalho Técnico, NEMO — Universidade Federal do Espírito Santo (UFES), 2023.",
        "[7] GUIZZARDI, G.; BENEVIDES, A. B.; FONSECA, C. M.; PORELLO, D.; ALMEIDA, J. P. A.; SALES, T. P. UFO: Unified Foundational Ontology. Applied Ontology, v. 17, n. 1, p. 167–210, 2022.",
    ]
    for ref in refs:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.left_indent = Cm(0.7)
        p.paragraph_format.first_line_indent = Cm(-0.7)
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.line_spacing = 1.12
        r = p.add_run(ref)
        r.font.name = "Calibri"
        r.font.size = Pt(9.5)
        r.font.color.rgb = TEXT_DARK

    # ===== APÊNDICE A =====
    doc.add_page_break()
    add_styled_heading(doc, "Apêndice A — Restrições Extraídas e Revisadas", level=1)
    add_body(
        doc,
        "As Tabelas 8, 9 e 10 reproduzem as 12 regras presentes em data/restricoes.json após as "
        "correções implementadas (cardinalidade bidirecional em R5, nota de derivação em R2, "
        "eliminação de duplicação em R8 e reformulação ontológica de R7d)."
    )

    rules_by_id = {r["id"]: r for r in restricoes}

    add_table_caption(doc, "Tabela 8: Regras de cardinalidade (R1, R2, R4, R5, R6).")
    card_rows = []
    for rid in ("R1", "R2", "R4", "R5", "R6"):
        r = rules_by_id[rid]
        rel_label = r["relacao"]
        if r.get("is_derived"):
            rel_label += " (derivada)"
        if r.get("aggregation") and r["aggregation"] != "NONE":
            rel_label += f" [{r['aggregation']}]"
        card_rows.append([rid, rel_label, r["regra_nl"]])
    add_styled_table(
        doc,
        ["ID", "Relação ReqON", "Regra revisada"],
        card_rows,
        col_widths_cm=[1.3, 4.7, 10.0],
        col_aligns=[WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.LEFT],
        font_size=8.9,
    )

    add_table_caption(doc, "Tabela 9: Regras de disjunção (R3, R8).")
    disj_rows = [
        [rid, rules_by_id[rid]["relacao"], rules_by_id[rid]["regra_nl"]]
        for rid in ("R3", "R8")
    ]
    add_styled_table(
        doc,
        ["ID", "GeneralizationSet", "Regra revisada"],
        disj_rows,
        col_widths_cm=[1.3, 5.2, 9.5],
        col_aligns=[WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.LEFT],
        font_size=8.9,
    )

    add_table_caption(doc, "Tabela 10: Bloco estrutural UFO (R7a–R7e).")
    r7_rows = [
        [rid, rules_by_id[rid]["regra_nl"]]
        for rid in ("R7a", "R7b", "R7c", "R7d", "R7e")
    ]
    add_styled_table(
        doc,
        ["ID", "Invariante revisado"],
        r7_rows,
        col_widths_cm=[1.3, 14.7],
        col_aligns=[WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT],
        font_size=8.7,
    )

    # ===== APÊNDICE B =====
    add_styled_heading(doc, "Apêndice B — Reprodutibilidade", level=1)
    add_body(
        doc,
        "Todos os scripts, dados, figuras e resultados encontram-se versionados no repositório "
        "https://github.com/Pedro-Miller/Trabalho-Final-Ontologia. Os comandos abaixo reproduzem "
        "integralmente o pipeline (os passos 4 e 8 exigem uma chave válida da API Gemini em .env):"
    )
    add_code_box(
        doc,
        "# 0) Instalar dependências opcionais (para figuras e DOCX)\n"
        "pip install -r requirements.txt\n\n"
        "# 1) Configurar credenciais (.env não versionado)\n"
        "cp .env.example .env\n"
        "# Edite .env com GEMINI_API_KEY=<sua_chave> e GEMINI_MODEL=gemini-3.5-flash-lite\n\n"
        "# 2) Extrair restrições do ReqON (41 relações canônicas + 12 regras)\n"
        "python scripts/extract_constraints.py\n\n"
        "# 3) Montar bloco de restrições (opcional; run_audit importa internamente)\n"
        "python scripts/build_restrictions_block.py\n\n"
        "# 4) Executar auditoria (30 chamadas, resume automático) — requer GEMINI_API_KEY\n"
        "python scripts/run_audit.py\n\n"
        "# 5) Avaliar métricas formais (data/results/metrics.json)\n"
        "python scripts/evaluate.py\n\n"
        "# 6) Gerar análise qualitativa (data/results/qualitative_analysis.md)\n"
        "python scripts/analyze_errors.py\n\n"
        "# 7) Gerar figuras 300 DPI e relatório final em DOCX\n"
        "python scripts/generate_figures.py\n"
        "python scripts/build_report_docx.py\n\n"
        "# 8) Auditoria interativa (opcional — requer GEMINI_API_KEY)\n"
        "python scripts/chat_audit.py US-05"
    )

    # ===== APÊNDICE C =====
    doc.add_page_break()
    add_styled_heading(doc, "Apêndice C — Registro das Interações com o Modelo", level=1)
    add_body(
        doc,
        "Este apêndice preserva as transcrições integrais das interações realizadas em modo de "
        "conversa com o modelo gemini-3.5-flash-lite na condição augmented (Seção 6). As sessões "
        "são apresentadas na ordem em que ocorreram. Novas sessões executadas via "
        "scripts/chat_audit.py passam a ser salvas automaticamente em data/results/chat_logs/."
    )

    add_styled_heading(doc, "C.1 Sessão US-05 (omissão de R1)", level=2)
    add_qa_block(
        doc,
        "Pergunta 1.",
        "Por que isso está errado?",
        "A história viola a restrição R1 porque o Requirement Document (DR-05) foi mencionado sem um "
        "Requirements Engineer responsável associado a ele. A ontologia ReqON estabelece em R1 que "
        "todo documento de requisito deve ter, obrigatoriamente, pelo menos um engenheiro de "
        "requisitos responsável. Para torná-la válida, bastaria incluir concretamente um engenheiro "
        "(ex.: «O engenheiro João é responsável pelo Requirement Document DR-05»), o que eliminaria "
        "a violação de R1. No nível do modelo, relaxar essa restrição removeria a violação, mas "
        "seria injustificável à luz da UFO/ReqON, pois descaracterizaria a responsabilidade essencial "
        "inerente a um documento de requisitos no domínio de engenharia de software."
    )
    add_qa_block(
        doc,
        "Pergunta 2.",
        "O que eu teria que mudar na história para estar correta?",
        "Para tornar a história correta, você precisa adicionar explicitamente a atribuição de um "
        "Requirements Engineer responsável pelo Requirement Document (DR-05), satisfazendo a "
        "restrição R1. Uma alteração concreta seria reescrever o trecho inicial para: «O Requirements "
        "Engineer João é responsável pelo Requirement Document DR-05, que contém o Requirement "
        "Artifact RA-05...». Com essa inclusão, a violação de R1 deixará de existir, uma vez que a "
        "exigência ontológica de haver pelo menos um engenheiro responsável pelo documento estará "
        "atendida."
    )
    add_body(
        doc,
        "A história corrigida abaixo foi submetida ao comando /test, que executa a mesma condição "
        "augmented em modo JSON estrito: «O Requirements Engineer João é responsável pelo "
        "Requirement Document DR-05, que contém o Requirement Artifact RA-05. O RA-05 descreve "
        "exatamente 1 Requirement RQ-05. O RQ-05 foi obtido do Requirements Stakeholder Maria. "
        "O Requirements Stakeholder Maria demonstra interesse pelo Requirement Artifact RA-05.»",
        bold_prefix="Teste (/test): ",
        space_after=3.0,
    )
    add_code_box(
        doc,
        '{\n'
        '  "status": "valido",\n'
        '  "tipo_erro": "nenhum",\n'
        '  "restricao_violada": null,\n'
        '  "entidade_faltante": null,\n'
        '  "justificativa": "A história satisfaz todas as restrições: há Requirements Engineer responsável por Requirement Document (R1), Requirement obtido de Stakeholder (R2), Requirement Artifact descrevendo exatamente 1 Requirement (R4), Stakeholder interessado no Artifact (R5), e Requirement Document contendo o Artifact (R6)."\n'
        '}'
    )
    add_qa_block(
        doc,
        "Pergunta 3.",
        "E se a gente quisesse manter a história do jeito que está, mas mudar o ReqON? Que alteração mínima no modelo removeria a violação de R1, e isso seria justificável à luz da UFO?",
        "Para remover a violação no modelo, seria necessário alterar a cardinalidade mínima de 1 "
        "para 0 na associação entre Requirement Document e Requirements Engineer em R1 (permitindo "
        "documentos sem engenheiros responsáveis). Contudo, essa alteração não seria justificável à "
        "luz da UFO, pois um Requirement Document é uma entidade social/documental que "
        "ontologicamente depende de agentes intencionais para sua criação e manutenção. Relaxar "
        "essa restrição descaracterizaria a essência do conceito no domínio, transformando um "
        "artefato de engenharia gerado por humanos em um objeto autônomo sem autoria ou "
        "responsabilidade atribuída."
    )
    add_qa_block(
        doc,
        "Pergunta 4.",
        "Se eu adicionar um Requirements Engineer fictício sem nenhum vínculo com Stakeholder, isso resolveria a violação de R1? E criaria outro problema ontológico?",
        "Adicionar um Requirements Engineer fictício vinculado ao Requirement Document resolve a "
        "violação de R1, pois satisfaz formalmente a cardinalidade mínima exigida. No entanto, isso "
        "criaria uma nova violação ontológica relacionada à restrição R7d: como Requirements "
        "Engineer é um papel (role), ele é um tipo anti-rígido que depende existencialmente de um "
        "contexto relacional fundamentado (ligando-se a Stakeholders e ao próprio documento). Um "
        "engenheiro sem conexão com a rede de stakeholders e fontes de requisitos perde sua "
        "fundamentação relacional no domínio, violando os princípios de dependência de papéis da "
        "UFO/ReqON."
    )

    add_styled_heading(doc, "C.2 Sessão US-12 (contradição de R8)", level=2)
    add_qa_block(
        doc,
        "Pergunta 1.",
        "Em engenharia de requisitos «de senso comum», Document normalmente é subclasse de Information Item. Então por que o ReqON classifica Information Item e Document como disjuntos? Essa modelagem é defensável ou é uma escolha questionável dos autores?",
        "Essa modelagem é plenamente defensável na ontologia UFO/ReqON, pois a partição em R8 separa "
        "itens de informação genéricos, itens de software e documentos estruturados com base em suas "
        "naturezas existenciais distintas. No senso comum há sobreposição, mas o rigor ontológico "
        "exige categorias excludentes para evitar ambiguidades sobre o princípio de individuação e "
        "suporte físico de cada artefato. Relaxar essa partição unificando-os exigiria transformar "
        "a taxonomia em uma hierarquia de poliespecificação, o que corromperia a pureza tipológica "
        "do metamodelo. Perguntas sobre usabilidade prática ou preferências de ferramentas "
        "gerenciais comuns estão fora do escopo estrito das restrições ReqON fornecidas."
    )
    add_qa_block(
        doc,
        "Pergunta 2.",
        "Se eu discordar dessa disjunção, o problema está na história que estou auditando ou no modelo ReqON? Como auditor, o que devo fazer: corrigir a história ou contestar o modelo?",
        "Como auditor, o seu papel é avaliar a conformidade da história estritamente em relação ao "
        "modelo normativo ReqON, logo, o problema reside na história analisada (violando R8). Você "
        "deve exigir a correção da história — classificando E-12 em apenas uma das subclasses — e "
        "não contestar o modelo. Questionar a validade ontológica do ReqON estaria fora do escopo "
        "da auditoria baseada em restrições fixas. Propostas de alteração do metamodelo para permitir "
        "sobreposição exigiriam redefinir a partição {disjoint, incomplete} em R8, o que "
        "comprometeria o rigor formal da ontologia."
    )
    add_qa_block(
        doc,
        "Pergunta 3.",
        "O que mudaria no ReqON se Information Item e Document deixassem de ser disjuntos? Isso afetaria outras restrições (ex.: R3)?",
        "Se Information Item e Document deixassem de ser disjuntos, a restrição R8 precisaria ser "
        "alterada de {disjoint, incomplete} para {overlapping, incomplete}, permitindo "
        "poliespecificação de instâncias. Isso não afetaria diretamente a restrição R3 — que trata "
        "da partição independente entre Simple Artifact e Composite Artifact —, mas enfraqueceria o "
        "rigor ontológico da taxonomia de naturezas no ReqON. Do ponto de vista da fundamentação "
        "UFO, tal mudança tornaria a distinção entre tipos de artefatos informacionais ambígua, "
        "sacrificando a precisão formal em prol de uma modelagem mais flexível, porém ontologicamente frouxa."
    )

    add_styled_heading(doc, "C.3 Sessão US-15 (anti-rigidez de R7d)", level=2)
    add_qa_block(
        doc,
        "Pergunta 1.",
        "Por que um Requirements Stakeholder sem vínculo com Stakeholder ou sem interesse em Requirement Artifacts é inválido? Qual é o princípio ontológico por trás disso?",
        "Essa situação viola a restrição R7d porque um «role» como Requirements Stakeholder é um "
        "tipo anti-rígido cujas instâncias dependem existencialmente de uma relação relacional de "
        "mediação para existir. Ontologicamente (conforme a UFO), papéis não possuem identidade "
        "própria nem podem existir de forma isolada; eles emergem apenas quando um indivíduo assume "
        "determinado contexto relacional (como ser fonte de elicitação ou manifestar interesse). "
        "Para tornar a história válida, deve-se conectar Carlos a um Stakeholder e associá-lo a um "
        "Requirement Artifact por meio de relações explícitas, eliminando a violação de R7d. "
        "Alternativamente, alterar o modelo para transformar Requirements Stakeholder em um kind "
        "removeria a restrição relacional, mas invalidaria a fundamentação UFO, pois confundiria a "
        "identidade essencial do indivíduo com um papel transiente. Trade-offs à parte, relaxar "
        "essa regra abriria margem para «órfãos ontológicos», entidades classificadas como papéis "
        "sem cumprir o requisito de relacionalidade da ontologia."
    )
    add_qa_block(
        doc,
        "Pergunta 2.",
        "Qual é a menor alteração na história US-15 que a tornaria válida? Basta adicionar um «interessado em RA-X» ou precisa também do vínculo com Stakeholder?",
        "A menor alteração para validar a história US-15 depende estritamente de como a relação "
        "fundante do role está definida no metamodelo: se a restrição R7d exige explicitamente "
        "tanto o vínculo de elicitação (got from) quanto o de interesse (interested in), adicionar "
        "apenas o interesse em um Requirement Artifact pode não bastar. Caso a relação fundante "
        "abranja ambas as pontas, seria necessário adicionar tanto o vínculo com o Stakeholder "
        "quanto o interesse no Requirement Artifact para satisfazer R7d. Se a relação for disjunta "
        "(basta uma das duas), adicionar apenas o interesse resolveria a violação. Modificar a "
        "história com essas adições faria com que a restrição R7d deixasse de ser violada."
    )
    add_qa_block(
        doc,
        "Pergunta 3.",
        "Compare US-15 com US-14: em US-14 o baseline detectou a violação semanticamente (rigidez incompatível entre role e kind), mas em US-15 não. Por que uma anti-rigidez é mais difícil de captar do que a outra em raciocínio genérico?",
        "A diferença ocorre porque a violação de rigidez (como em US-14, que infringe R7c) trata de "
        "uma contradição estática de categorias universais, sendo facilmente deduzida por lógica de "
        "classes. Já a violação de R7d (US-15) exige rastrear dependências existenciais contextuais "
        "e relacionais no nível de instâncias, o que demanda monitorar o acoplamento dinâmico entre "
        "papéis e suas relações fundantes. Para resolver US-15, basta estabelecer explicitamente que "
        "Carlos participa da relação exigida (como o interesse em um artefato), fazendo com que R7d "
        "deixe de ser violada. Modificar o modelo para relaxar R7d exigiria transformar o role em um "
        "kind, o que destruiria a fundamentação ontológica da UFO ao permitir que papéis existam "
        "independentemente de um contexto relacional. O trade-off reside entre manter a fidelidade "
        "semântica estrita da ontologia ou flexibilizar o modelo para aceitar dados incompletos, "
        "corrompendo a integridade dos conceitos relacionais."
    )

    OUT_DOCX.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(OUT_DOCX))
    print(f"[OK] Relatório DOCX gerado em {OUT_DOCX} ({OUT_DOCX.stat().st_size} bytes)")


if __name__ == "__main__":
    build_document()
