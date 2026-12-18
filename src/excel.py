"""Build the two Excel workbooks (Spanish) from outputs/:
excel/85_Teoria_Pruebas_t_F.xlsx          - pruebas t unilaterales, alpha de regresión, distribución F e intervalo del cociente de varianzas (INV.F), pruebas múltiples; trampas, traductor y funciones
excel/85_Esqueleto_Falso_Alpha.xlsx       - 120 meses de 10 fondos y SPY, pruebas t de alpha, pruebas F e intervalos, Pitman-Morgan, Bonferroni/Holm/BH, falso alpha y ejercicios
Formulas are stored in Excel's internal (English) form; Excel in Spanish shows them as DISTR.T.CD, INV.F, etc., with ';'.
"""
import datetime
import math
import json
from pathlib import Path

from openpyxl import Workbook
from openpyxl.chart import LineChart, Reference
from openpyxl.comments import Comment
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

ROOT = Path(__file__).resolve().parents[1]
XL = ROOT / "excel"
F = "Arial"
BLUE, BLACK, GREEN, WHITE = "0000FF", "000000", "008000", "FFFFFF"
YELLOW = PatternFill("solid", fgColor="FFFF00")
HEAD = PatternFill("solid", fgColor="1F2430")
SOFT = PatternFill("solid", fgColor="EEF4F6")
THIN = Border(bottom=Side(style="thin", color="D0D5DD"))
SRC = "Fuente: Yahoo Finance, retornos mensuales totales (dividendos incluidos), dic 2016 - nov 2026; tasa libre de riesgo: T-bill a 13 semanas (^IRX)."


def font(cell, color=BLACK, bold=False, size=10, italic=False):
    cell.font = Font(name=F, color=color, bold=bold, size=size, italic=italic)


def title(ws, text, sub=None):
    ws["A1"] = text
    font(ws["A1"], bold=True, size=14)
    if sub:
        ws["A2"] = sub
        font(ws["A2"], color="5B6475", italic=True)


def header(ws, row, labels, col=1):
    for j, t in enumerate(labels):
        c = ws.cell(row=row, column=col + j, value=t)
        c.fill = HEAD
        font(c, WHITE, bold=True)
        c.alignment = Alignment(wrap_text=True, vertical="center")


def put(ws, ref, v, color=BLACK, fmt=None, bold=False, fill=None, wrap=False):
    c = ws[ref]
    c.value = v
    font(c, color, bold)
    if fmt:
        c.number_format = fmt
    if fill:
        c.fill = fill
    if wrap:
        c.alignment = Alignment(wrap_text=True, vertical="top")
    return c


def widths(ws, w):
    for i, x in enumerate(w, 1):
        ws.column_dimensions[get_column_letter(i)].width = x


def rows(ws, start, data, wrap=True, fmts=None):
    for i, r in enumerate(data):
        for j, v in enumerate(r):
            c = ws.cell(row=start + i, column=1 + j, value=v)
            font(c)
            c.alignment = Alignment(wrap_text=wrap, vertical="top")
            c.border = THIN
            if fmts and fmts[j]:
                c.number_format = fmts[j]


GRAY = PatternFill("solid", fgColor="F1F2F4")


def teoria(m):
    wb = Workbook()
    ws = wb.active
    ws.title = "Mapa"
    title(ws, "Proyecto 85 · Falso alpha: pruebas t, pruebas F y pruebas múltiples (teoría masticada)", "Probabilidad y Estadística (IIND2106) · Bloque 4: pruebas de hipótesis para medias y varianzas")
    rows(ws, 4, [
        ["Hoja", "Qué hay"],
        ["Conceptos", "Prueba t unilateral para una media, alpha de una regresión, distribución F, intervalo del cociente de varianzas con INV.F, prueba pareada de varianzas, error tipo I en muchas pruebas, Bonferroni, Holm y Benjamini-Hochberg. Ejemplo vivo."],
        ["Trampas", "Unilateral vs bilateral, DISTR.T.CD vs DISTR.T.2C, orden de los grados de libertad en F, intervalo de σ vs σ², muestras pareadas, \"no significativo\" no es \"cero\", p-hacking."],
        ["Traductor", "Frases del enunciado → hipótesis → fórmula en Excel."],
        ["Excel_ES", "DISTR.T.CD, INV.T, DISTR.F.N, DISTR.F.CD, INV.F, PRUEBA.F.N, PENDIENTE, INTERSECCION.EJE, ERROR.TIPICO.XY, JERARQUIA.EQV."],
        ["Cómo se evalúa", "Parciales en computador (opción múltiple e insertar valor) con Excel en español, Wolfram, GeoGebra y hoja de fórmulas. Redondea solo al final."],
    ])
    for c in ws[4]:
        c.fill = HEAD
        font(c, WHITE, bold=True)
    widths(ws, [18, 110])

    ws = wb.create_sheet("Conceptos")
    title(ws, "Conceptos con ejemplo vivo", "Celdas azules = datos (parecidos a Fidelity Contrafund contra el SPY). " + SRC)
    f = m["funds"]["FCNTX"]
    inp = (("n (meses)", m["months"], "0"), ("Retorno activo medio mensual (fondo − SPY)", round(f["active"]["mean"], 5), "0.000%"),
           ("Desviación del retorno activo (tracking error)", round(f["active"]["sd"], 5), "0.000%"), ("α", 0.05, "0%"),
           ("s fondo (mensual)", round(f["ann_vol"] / math.sqrt(12), 5), "0.000%"), ("s SPY (mensual)", round(m["bench_stats"]["ann_vol"] / math.sqrt(12), 5), "0.000%"),
           ("Número de fondos probados (m)", 10, "0"))
    for i, (lab, v, fm) in enumerate(inp):
        put(ws, f"A{4 + i}", lab)
        put(ws, f"B{4 + i}", v, BLUE, fm, fill=YELLOW)
    header(ws, 12, ["Concepto", "Qué es", "Fórmula", "En Excel (español)", "Resultado"])
    data = [
        ["Hipótesis de habilidad", "H₀: μ_activo ≤ 0 (no le gana al índice); H₁: μ_activo > 0. Unilateral a la derecha.", "—", "—", "=\"unilateral\""],
        ["Estadístico t", "Cuántos errores estándar está la media por encima de 0.", "t = x̄ / (s/√n)", "Escribe: =media/(desv/RAIZ(n))", "=B5/(B6/SQRT(B4))"],
        ["Valor p unilateral", "P(T > t) con n − 1 grados de libertad.", "p = 1 − F_t(t)", "Escribe: =DISTR.T.CD(t;n-1)", "=_xlfn.T.DIST.RT(E14,B4-1)"],
        ["Valor crítico", "Rechazo H₀ si t > t_{1−α}.", "t_{1−α, n−1}", "Escribe: =INV.T(1-α;n-1)", "=_xlfn.T.INV(1-B7,B4-1)"],
        ["Information ratio anual", "Retorno activo por unidad de tracking error.", "IR = x̄/s · √12", "Escribe: =media/desv*RAIZ(12)", "=B5/B6*SQRT(12)"],
        ["Estadístico F", "Cociente de varianzas muestrales.", "F = s₁² / s₂²", "Escribe: =VAR.S(r1)/VAR.S(r2)", "=B8^2/B9^2"],
        ["¿Menos volátil?", "H₁: σ₁² < σ₂² (unilateral a la izquierda): p = P(F < F_obs).", "p = F_{n−1,n−1}(F)", "Escribe: =DISTR.F.N(F;n-1;n-1;VERDADERO)", "=_xlfn.F.DIST(E18,B4-1,B4-1,TRUE)"],
        ["IC 95% para σ₁²/σ₂²", "Se divide F por los cuantiles de la F.", "[F / F₀.₉₇₅ ; F / F₀.₀₂₅]", "Escribe: =F/INV.F(0,975;gl1;gl2)", "=E18/_xlfn.F.INV(0.975,B4-1,B4-1)"],
        ["  (extremo superior)", "", "", "Escribe: =F/INV.F(0,025;gl1;gl2)", "=E18/_xlfn.F.INV(0.025,B4-1,B4-1)"],
        ["Probabilidad de algún falso positivo", "Con m pruebas independientes de nivel α, aunque nadie tenga habilidad.", "1 − (1 − α)^m", "Escribe: =1-(1-α)^m", "=1-(1-B7)^B10"],
        ["Bonferroni", "Usar α/m en cada prueba (o p·m).", "α / m", "Escribe: =α/m", "=B7/B10"],
        ["Holm", "Ordenar p de menor a mayor; la i-ésima se compara con α/(m − i + 1). Más potente que Bonferroni.", "p₍ᵢ₎ ≤ α/(m − i + 1)", "ver Esqueleto", "=B7/B10"],
        ["Benjamini-Hochberg", "Controla la proporción de descubrimientos falsos (FDR): p₍ᵢ₎ ≤ i·α/m.", "p₍ᵢ₎ ≤ i·α/m", "ver Esqueleto", "=1*B7/B10"],
        ["Meses para detectar α", "Potencia 80%, prueba unilateral al 5%.", "n = ((z₀.₉₅ + z₀.₈₀)·TE/α_mes)²", "Escribe: =((INV.NORM.ESTAND(0,95)+INV.NORM.ESTAND(0,8))*TE/αmes)^2", "=((_xlfn.NORM.S.INV(0.95)+_xlfn.NORM.S.INV(0.8))*B6/(0.02/12))^2"],
    ]
    for i, r in enumerate(data):
        rr = 13 + i
        for j, v in enumerate(r):
            c = ws.cell(row=rr, column=1 + j, value=v)
            font(c, bold=(j == 0))
            c.alignment = Alignment(wrap_text=True, vertical="top")
            c.border = THIN
        ws.cell(row=rr, column=5).number_format = "0.0000"
    ws["E26"].number_format = "#,##0"
    widths(ws, [30, 50, 30, 52, 12])

    ws = wb.create_sheet("Trampas")
    title(ws, "Trampas de enunciado y cómo no caer", "Las que más aparecen en pruebas t y F")
    header(ws, 4, ["Trampa", "Cómo aparece", "Cómo detectarla", "Ejemplo", "Resultado"])
    rows(ws, 5, [
        ["Unilateral vs bilateral", "\"¿le gana al índice?\" (unilateral) vs \"¿es distinto?\" (bilateral).", "Unilateral: DISTR.T.CD. Bilateral: DISTR.T.2C (el doble).", "t = 1,34, gl 118: unilateral", "=_xlfn.T.DIST.RT(1.34,118)"],
        ["Signo del t unilateral", "H₁: μ > 0 pero t negativo.", "Si t < 0 el p unilateral es mayor que 0,5: no hay evidencia.", "t = −1,78", "=_xlfn.T.DIST.RT(-1.78,118)"],
        ["Orden de gl en F", "F = s₁²/s₂² con n₁ ≠ n₂.", "gl del numerador primero: INV.F(p; n₁−1; n₂−1).", "n₁ = 61, n₂ = 121", "=_xlfn.F.INV(0.975,60,120)"],
        ["σ vs σ²", "\"intervalo para el cociente de desviaciones\".", "Saca raíz a los extremos del intervalo de varianzas.", "IC σ² [0,82; 1,69] → σ", "=SQRT(0.82)"],
        ["Muestras pareadas", "Fondo y SPY en los MISMOS meses.", "La F clásica supone independencia. Con datos pareados usar Pitman-Morgan (correlación entre suma y diferencia).", "—", "—"],
        ["\"No significativo\" ≠ \"α = 0\"", "\"el fondo no tiene habilidad\".", "Solo dice que 120 meses no alcanzan para distinguirla del ruido.", "Meses para ver 2%/año con TE 2,2%", "=((_xlfn.NORM.S.INV(0.95)+_xlfn.NORM.S.INV(0.8))*0.022/(0.02/12))^2"],
        ["Muchas pruebas", "Probar 10 fondos y reportar el mejor.", "Con α = 5% y 10 fondos sin habilidad, hay 40% de probabilidad de que alguno 'gane'.", "1 − 0,95¹⁰", "=1-0.95^10"],
        ["Ganarle al índice ≠ alpha", "\"rindió más que el S&P 500\".", "Si β > 1 tomó más riesgo de mercado; el alpha es lo que queda después de ajustar por β.", "—", "—"],
    ], fmts=[None, None, None, None, "0.0000"])
    widths(ws, [26, 34, 58, 28, 14])

    ws = wb.create_sheet("Traductor")
    title(ws, "Traductor de palabras", "Del enunciado a la hipótesis")
    header(ws, 4, ["Frase en el enunciado", "Hipótesis", "En Excel (español)"])
    rows(ws, 5, [
        ["\"¿el fondo le gana al índice?\"", "H₁: μ_activo > 0", "DISTR.T.CD(t;n-1)"],
        ["\"¿tiene alpha positivo?\"", "H₁: α > 0 en la regresión", "DISTR.T.CD(α̂/se(α̂);n-2)"],
        ["\"¿es menos volátil que el mercado?\"", "H₁: σ²_fondo < σ²_mercado", "DISTR.F.N(F;gl1;gl2;VERDADERO)"],
        ["\"¿tiene distinta volatilidad?\"", "H₁: σ²₁ ≠ σ²₂", "PRUEBA.F.N(r1;r2) (bilateral)"],
        ["\"intervalo para el cociente de varianzas\"", "[F/F₀.₉₇₅ ; F/F₀.₀₂₅]", "INV.F(0,975;gl1;gl2)"],
        ["\"se probaron muchos fondos\"", "Corregir por pruebas múltiples", "Bonferroni: p·m ; Holm ; BH"],
    ])
    widths(ws, [44, 36, 46])

    ws = wb.create_sheet("Excel_ES")
    title(ws, "Funciones de Excel en español para este tema", "Separador ';'")
    header(ws, 4, ["Función (español)", "Sintaxis", "Qué devuelve", "Ejemplo", "Resultado"])
    rows(ws, 5, [
        ["DISTR.T.CD", "DISTR.T.CD(t; gl)", "P(T > t): p unilateral derecho", "DISTR.T.CD(1,34;118)", "=_xlfn.T.DIST.RT(1.34,118)"],
        ["DISTR.T.2C", "DISTR.T.2C(t; gl)", "p bilateral (t ≥ 0)", "DISTR.T.2C(1,34;118)", "=_xlfn.T.DIST.2T(1.34,118)"],
        ["INV.T", "INV.T(p; gl)", "Cuantil de la t", "INV.T(0,95;118)", "=_xlfn.T.INV(0.95,118)"],
        ["DISTR.F.N", "DISTR.F.N(x; gl1; gl2; acumulado)", "P(F ≤ x)", "DISTR.F.N(1,17;119;119;VERDADERO)", "=_xlfn.F.DIST(1.17,119,119,TRUE)"],
        ["DISTR.F.CD", "DISTR.F.CD(x; gl1; gl2)", "P(F > x)", "DISTR.F.CD(1,17;119;119)", "=_xlfn.F.DIST.RT(1.17,119,119)"],
        ["INV.F", "INV.F(p; gl1; gl2)", "Cuantil de la F (cola izquierda)", "INV.F(0,975;119;119)", "=_xlfn.F.INV(0.975,119,119)"],
        ["PRUEBA.F.N", "PRUEBA.F.N(r1; r2)", "p bilateral de varianzas iguales", "—", "—"],
        ["PENDIENTE / INTERSECCION.EJE", "PENDIENTE(y; x)", "β y α de la regresión", "—", "—"],
        ["ERROR.TIPICO.XY", "ERROR.TIPICO.XY(y; x)", "Desviación de los residuos (n − 2)", "—", "—"],
        ["JERARQUIA.EQV", "JERARQUIA.EQV(p; rango; 1)", "Posición de p de menor a mayor (Holm, BH)", "—", "—"],
    ], fmts=[None, None, None, None, "0.0000"])
    widths(ws, [28, 36, 38, 36, 14])
    for s in wb.worksheets:
        s.sheet_view.showGridLines = False
    return wb


def esqueleto(m, a):
    wb = Workbook()
    ws = wb.active
    ws.title = "Leeme"
    title(ws, "Proyecto 85 · Esqueleto: ¿habilidad o ruido? Diez fondos contra el S&P 500", "Fórmulas nativas; cambia α y todo se recalcula.")
    rows(ws, 4, [
        ["Convención", "Significado"],
        ["Texto azul", "Dato (retornos mensuales)"],
        ["Texto negro", "Fórmula"],
        ["Texto verde", "Viene de otra hoja"],
        ["Fondo amarillo", "Celda para experimentar (α)"],
        ["Hojas", "Datos → Alpha_t → Volatilidad_F → Multiples → Falso_alpha → Ejercicios"],
        ["Fuente", SRC],
    ])
    for c in ws[4]:
        c.fill = HEAD
        font(c, WHITE, bold=True)
    font(ws["B5"], BLUE)
    font(ws["B7"], GREEN)
    ws["B8"].fill = YELLOW
    widths(ws, [18, 110])

    keys = list(a["funds"])
    ws = wb.create_sheet("Datos")
    title(ws, "Retornos mensuales totales", SRC)
    header(ws, 4, ["Mes"] + keys + ["SPY", "T-bill (mes)"])
    n = len(a["dates"])
    for i in range(n):
        r = 5 + i
        put(ws, f"A{r}", a["dates"][i], BLUE)
        for j, k in enumerate(keys + ["SPY"]):
            put(ws, f"{get_column_letter(2 + j)}{r}", a["R"][k][i], BLUE, "0.00%")
        put(ws, f"{get_column_letter(2 + len(keys) + 1)}{r}", a["rf"][i], BLUE, "0.000%")
    L = 4 + n
    col = {k: get_column_letter(2 + j) for j, k in enumerate(keys + ["SPY"])}
    col["rf"] = get_column_letter(2 + len(keys) + 1)
    rg = lambda k: f"Datos!${col[k]}$5:${col[k]}${L}"  # noqa: E731
    widths(ws, [9] + [8] * (len(keys) + 2))
    ws.freeze_panes = "B5"
    # excess-return helper columns for the regression
    ws2 = wb.create_sheet("Excesos")
    title(ws2, "Retornos en exceso de la tasa libre de riesgo (r − T-bill)", "Insumo de la regresión del alpha")
    header(ws2, 4, ["Mes"] + keys + ["SPY"])
    for i in range(n):
        r = 5 + i
        put(ws2, f"A{r}", f"=Datos!A{r}", GREEN)
        for k in keys + ["SPY"]:
            put(ws2, f"{col[k]}{r}", f"=Datos!{col[k]}{r}-Datos!{col['rf']}{r}", fmt="0.00%")
    rx = lambda k: f"Excesos!${col[k]}$5:${col[k]}${L}"  # noqa: E731
    widths(ws2, [9] + [8] * (len(keys) + 1))

    ws = wb.create_sheet("Alpha_t")
    title(ws, "Pruebas t unilaterales: ¿le gana al SPY? ¿tiene α > 0?", "Retorno activo = fondo − SPY. Alpha = intercepto de la regresión de excesos del fondo sobre excesos del SPY")
    put(ws, "A3", "α (significancia)")
    put(ws, "B3", m["level"], BLUE, "0%", fill=YELLOW)
    hdr = ["Fondo", "n", "Retorno activo medio", "Tracking error", "t activo", "p (DISTR.T.CD)", "β (PENDIENTE)", "α mensual (INTERSECCION.EJE)", "α anual", "s residuos (ERROR.TIPICO.XY)",
           "se(α)", "t(α)", "p(α) unilateral", "Valor crítico INV.T(1−α; n−2)", "¿Habilidad sin corregir?"]
    header(ws, 5, hdr)
    for i, k in enumerate(keys):
        r = 6 + i
        put(ws, f"A{r}", f"{a['funds'][k]} ({k})", bold=True)
        put(ws, f"B{r}", f"=COUNT({rg(k)})")
        put(ws, f"C{r}", f"=AVERAGE({rg(k)})-AVERAGE({rg('SPY')})", fmt="0.000%")
        put(ws, f"D{r}", f"=SQRT(SUMPRODUCT(({rg(k)}-{rg('SPY')}-C{r})^2)/(B{r}-1))", fmt="0.000%")
        put(ws, f"E{r}", f"=C{r}/(D{r}/SQRT(B{r}))", fmt="0.00")
        put(ws, f"F{r}", f"=_xlfn.T.DIST.RT(E{r},B{r}-1)", fmt="0.0000")
        put(ws, f"G{r}", f"=SLOPE({rx(k)},{rx('SPY')})", fmt="0.00")
        put(ws, f"H{r}", f"=INTERCEPT({rx(k)},{rx('SPY')})", fmt="0.000%")
        put(ws, f"I{r}", f"=H{r}*12", fmt="0.00%")
        put(ws, f"J{r}", f"=STEYX({rx(k)},{rx('SPY')})", fmt="0.000%")
        put(ws, f"K{r}", f"=J{r}*SQRT(1/B{r}+AVERAGE({rx('SPY')})^2/DEVSQ({rx('SPY')}))", fmt="0.000%")
        put(ws, f"L{r}", f"=H{r}/K{r}", fmt="0.00", bold=True)
        put(ws, f"M{r}", f"=_xlfn.T.DIST.RT(L{r},B{r}-2)", fmt="0.0000", bold=True)
        put(ws, f"N{r}", f"=_xlfn.T.INV(1-$B$3,B{r}-2)", fmt="0.000")
        put(ws, f"O{r}", f"=IF(L{r}>N{r},\"Sí\",\"No\")")
    put(ws, "A17", "Lectura: ningún fondo supera el valor crítico; el mejor (Contrafund) tiene t ≈ 1,34. Ganarle al SPY en retorno no basta: hay que ajustar por β.", wrap=True)
    ws.merge_cells("A17:O17")
    widths(ws, [44, 5, 11, 10, 8, 10, 8, 13, 9, 13, 9, 8, 11, 12, 11])

    ws = wb.create_sheet("Volatilidad_F")
    title(ws, "¿Es menos volátil que el SPY? Prueba F e intervalo del cociente de varianzas", "F = s²_fondo / s²_SPY; H₁: σ²_fondo < σ²_SPY. Intervalo 95%: [F/INV.F(0,975) ; F/INV.F(0,025)]")
    put(ws, "A3", "α")
    put(ws, "B3", m["level"], BLUE, "0%", fill=YELLOW)
    header(ws, 5, ["Fondo", "s² fondo", "s² SPY", "F", "gl1", "gl2", "p = DISTR.F.N(F; gl1; gl2; VERDADERO)", "IC inferior", "IC superior", "Conclusión",
                   "r(suma, diferencia)", "t Pitman-Morgan", "p pareado"])
    for i, k in enumerate(keys):
        r = 6 + i
        put(ws, f"A{r}", f"{a['funds'][k]} ({k})", bold=True)
        put(ws, f"B{r}", f"=_xlfn.VAR.S({rg(k)})", fmt="0.000000")
        put(ws, f"C{r}", f"=_xlfn.VAR.S({rg('SPY')})", fmt="0.000000")
        put(ws, f"D{r}", f"=B{r}/C{r}", fmt="0.000", bold=True)
        put(ws, f"E{r}", f"=COUNT({rg(k)})-1")
        put(ws, f"F{r}", f"=COUNT({rg('SPY')})-1")
        put(ws, f"G{r}", f"=_xlfn.F.DIST(D{r},E{r},F{r},TRUE)", fmt="0.0000")
        put(ws, f"H{r}", f"=D{r}/_xlfn.F.INV(1-$B$3/2,E{r},F{r})", fmt="0.000")
        put(ws, f"I{r}", f"=D{r}/_xlfn.F.INV($B$3/2,E{r},F{r})", fmt="0.000")
        put(ws, f"J{r}", f"=IF(I{r}<1,\"Menos volátil\",IF(H{r}>1,\"MÁS volátil\",\"Igual (no se distingue)\"))")
        put(ws, f"K{r}", f"=CORREL({rg(k)}+{rg('SPY')},{rg(k)}-{rg('SPY')})", fmt="0.000")
        put(ws, f"L{r}", f"=K{r}*SQRT(E{r}-1)/SQRT(1-K{r}^2)", fmt="0.00")
        put(ws, f"M{r}", f"=_xlfn.T.DIST(L{r},E{r}-1,TRUE)", fmt="0.0000")
    put(ws, "A17", "La prueba F supone muestras independientes; aquí son los mismos meses (pareadas). Pitman-Morgan usa que var(a) − var(b) = cov(a + b, a − b) y es la versión correcta: llega a la misma conclusión.", wrap=True)
    ws.merge_cells("A17:M17")
    ws.row_dimensions[17].height = 30
    widths(ws, [44, 10, 10, 8, 5, 5, 20, 10, 10, 20, 12, 12, 10])

    ws = wb.create_sheet("Multiples")
    title(ws, "Corrección por pruebas múltiples sobre los p de α", "Bonferroni (p·m), Holm (escalonado hacia abajo) y Benjamini-Hochberg (FDR)")
    put(ws, "A3", "α")
    put(ws, "B3", m["level"], BLUE, "0%", fill=YELLOW)
    put(ws, "C3", "m (fondos)")
    put(ws, "D3", len(keys))
    header(ws, 5, ["Fondo", "p(α)", "Rango (menor = 1)", "Bonferroni = mín(1; p·m)", "Umbral Holm α/(m − rango + 1)", "Umbral BH rango·α/m", "¿Pasa Bonferroni?", "¿Pasa Holm?*", "¿Pasa BH?*"])
    for i, k in enumerate(keys):
        r = 6 + i
        put(ws, f"A{r}", k, bold=True)
        put(ws, f"B{r}", f"=Alpha_t!M{6 + i}", GREEN, "0.0000")
        put(ws, f"C{r}", f"=_xlfn.RANK.EQ(B{r},$B$6:$B$15,1)")
        put(ws, f"D{r}", f"=MIN(1,B{r}*$D$3)", fmt="0.0000")
        put(ws, f"E{r}", f"=$B$3/($D$3-C{r}+1)", fmt="0.0000")
        put(ws, f"F{r}", f"=C{r}*$B$3/$D$3", fmt="0.0000")
        put(ws, f"G{r}", f"=IF(D{r}<$B$3,\"Sí\",\"No\")")
        put(ws, f"H{r}", f"=IF(B{r}<=E{r},\"Sí\",\"No\")")
        put(ws, f"I{r}", f"=IF(B{r}<=F{r},\"Sí\",\"No\")")
    put(ws, "A17", "* Holm se detiene en el primer p (en orden) que no pasa; BH acepta todos hasta el mayor rango que pasa. Con estos datos ningún fondo pasa ni siquiera sin corregir, así que el orden no cambia nada.", wrap=True)
    ws.merge_cells("A17:I17")
    ws.row_dimensions[17].height = 30
    widths(ws, [10, 10, 12, 18, 22, 18, 14, 12, 11])

    ws = wb.create_sheet("Falso_alpha")
    title(ws, "¿Cuántos 'genios' aparecen por azar?", "Probabilidad de al menos un falso positivo y meses necesarios para detectar habilidad real")
    put(ws, "A3", "α")
    put(ws, "B3", m["level"], BLUE, "0%", fill=YELLOW)
    header(ws, 5, ["Fondos sin habilidad (m)", "P(algún falso 'genio') = 1 − (1 − α)^m", "Con Bonferroni: 1 − (1 − α/m)^m"])
    for i, mm in enumerate([1, 2, 5, 10, 20, 50, 100]):
        r = 6 + i
        put(ws, f"A{r}", mm, BLUE)
        put(ws, f"B{r}", f"=1-(1-$B$3)^A{r}", fmt="0.0%")
        put(ws, f"C{r}", f"=1-(1-$B$3/A{r})^A{r}", fmt="0.0%")
    put(ws, "A14", "Simulación (Python, 5.000 mundos de 10 fondos)", bold=True)
    put(ws, "B14", m["sim"]["raw"], BLUE, "0.0%")
    put(ws, "A15", "Tracking error mensual (mediana real)")
    put(ws, "B15", f"=MEDIAN(Alpha_t!D6:D15)", GREEN, "0.000%")
    header(ws, 17, ["α real (% anual)", "Meses necesarios (potencia 80%)", "Años"])
    for i, al in enumerate([0.01, 0.02, 0.03, 0.05]):
        r = 18 + i
        put(ws, f"A{r}", al, BLUE, "0%")
        put(ws, f"B{r}", f"=((_xlfn.NORM.S.INV(1-$B$3)+_xlfn.NORM.S.INV(0.8))*$B$15/(A{r}/12))^2", fmt="#,##0")
        put(ws, f"C{r}", f"=B{r}/12", fmt="0")
    widths(ws, [40, 36, 30])
    return wb


def ejercicios(wb):
    ws = wb.create_sheet("Ejercicios")
    title(ws, "Ejercicios tipo parcial (con respuesta)", "Intenta primero sin mirar; los datos en azul vienen del enunciado.")
    ex = [
        ("1. t unilateral", "Un fondo tuvo un retorno activo medio de 0,23% mensual con desviación 2,1% en 120 meses. ¿Valor p de H₁: μ > 0? 4 decimales.",
         [("x̄", 0.0023), ("s", 0.021), ("n", 120)], "=ROUND(_xlfn.T.DIST.RT(B{0}/(B{1}/SQRT(B{2})),B{2}-1),4)", "Trampa: unilateral = DISTR.T.CD, no DISTR.T.2C."),
        ("2. Valor crítico", "¿Cuál es el valor crítico de la prueba anterior al 5%? 4 decimales.",
         [("α", 0.05), ("n", 120)], "=ROUND(_xlfn.T.INV(1-B{0},B{1}-1),4)", "Trampa: INV.T(1 − α; gl), no INV.T(α; gl) (daría el negativo)."),
        ("3. Intervalo F", "s²_fondo = 0,00230 y s²_SPY = 0,00197, ambos con 120 meses. ¿Extremo superior del IC 95% de σ²_fondo/σ²_SPY? 4 decimales.",
         [("s² fondo", 0.0023), ("s² SPY", 0.00197), ("n", 120)], "=ROUND(B{0}/B{1}/_xlfn.F.INV(0.025,B{2}-1,B{2}-1),4)", "Trampa: el extremo superior divide por INV.F(0,025)."),
        ("4. ¿Menos volátil?", "Con los datos del punto 3, ¿valor p de H₁: σ²_fondo < σ²_SPY? 4 decimales.",
         [("s² fondo", 0.0023), ("s² SPY", 0.00197), ("n", 120)], "=ROUND(_xlfn.F.DIST(B{0}/B{1},B{2}-1,B{2}-1,TRUE),4)", "Trampa: H₁ 'menor' es la cola izquierda (DISTR.F.N acumulada)."),
        ("5. Pruebas múltiples", "Se prueban 20 fondos sin habilidad al 5%. ¿Probabilidad de que al menos uno parezca tener alpha? 4 decimales.",
         [("α", 0.05), ("m", 20)], "=ROUND(1-(1-B{0})^B{1},4)", "Trampa: no es 5%; crece con el número de pruebas."),
        ("6. Holm", "Diez p ordenados de menor a mayor empiezan en 0,004; 0,006; 0,03. Con α = 5%, ¿con qué umbral se compara el segundo p en Holm? 4 decimales.",
         [("α", 0.05), ("m", 10), ("Rango", 2)], "=ROUND(B{0}/(B{1}-B{2}+1),4)", "Trampa: α/(m − i + 1) = 0,05/9, no 0,05/10."),
    ]
    header(ws, 4, ["Ejercicio", "Dato", "Valor"])
    r = 5
    for name, text, data, formula, trap in ex:
        put(ws, f"A{r}", name, bold=True, fill=SOFT)
        ws.merge_cells(f"A{r}:F{r}")
        r += 1
        put(ws, f"A{r}", text, wrap=True)
        ws.merge_cells(f"A{r}:F{r}")
        ws.row_dimensions[r].height = 46
        r += 1
        cells = []
        for lab, v in data:
            put(ws, f"A{r}", lab)
            put(ws, f"B{r}", v, BLUE, "0.00000" if isinstance(v, float) and v < 0.1 else "#,##0.##")
            cells.append(r)
            r += 1
        put(ws, f"A{r}", "Respuesta", bold=True)
        put(ws, f"B{r}", formula.format(*cells), fmt="0.####", bold=True, fill=YELLOW)
        r += 1
        put(ws, f"A{r}", trap, wrap=True)
        font(ws[f"A{r}"], color="B3412E", italic=True)
        ws.merge_cells(f"A{r}:F{r}")
        ws.row_dimensions[r].height = 30
        r += 2
    widths(ws, [48, 16, 14, 14, 14, 14])


def main():
    m = json.loads((ROOT / "outputs" / "metrics.json").read_text())
    a = json.loads((ROOT / "outputs" / "app_data.json").read_text())
    XL.mkdir(exist_ok=True)
    teoria(m).save(XL / "85_Teoria_Pruebas_t_F.xlsx")
    wb = esqueleto(m, a)
    ejercicios(wb)
    for s in wb.worksheets:
        s.sheet_view.showGridLines = False
    wb.save(XL / "85_Esqueleto_Falso_Alpha.xlsx")


if __name__ == "__main__":
    main()
