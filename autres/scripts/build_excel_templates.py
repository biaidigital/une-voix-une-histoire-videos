import datetime as dt
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.workbook.defined_name import DefinedName
from openpyxl.formatting.rule import FormulaRule, CellIsRule
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.comments import Comment
from openpyxl.utils import get_column_letter as L

OUT = "/home/user/une-voix-une-histoire/excel/"
GREEN = "1F4E3D"; MID = "2E7D5B"; LIGHT = "E8F1EC"; INPUT = "FFF6D5"; GREY = "F2F2F2"
EUR = '#,##0.00 "€";[Red]-#,##0.00 "€";"-"'
PCT = '0.0%;[Red]-0.0%;"-"'
DATE = 'dd/mm/yyyy'
F = "Arial"
thin = Side(style="thin", color="BFBFBF")
BORDER = Border(left=thin, right=thin, top=thin, bottom=thin)
MOIS = ["Janv.", "Févr.", "Mars", "Avr.", "Mai", "Juin", "Juil.", "Août", "Sept.", "Oct.", "Nov.", "Déc."]


def font(**k):
    k.setdefault("name", F); k.setdefault("size", 10)
    return Font(**k)


def header(ws, row, c1, c2, fill=GREEN):
    for c in range(c1, c2 + 1):
        cell = ws.cell(row, c)
        cell.font = font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor=fill)
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = BORDER


def title(ws, text, sub=None, width=8):
    ws["A1"] = text
    ws["A1"].font = font(bold=True, size=16, color=GREEN)
    if sub:
        ws["A2"] = sub
        ws["A2"].font = font(italic=True, size=9, color="666666")
    ws.sheet_view.showGridLines = False


def inp(cell, fmt=None):
    """Input cell: yellow fill, blue font."""
    cell.fill = PatternFill("solid", fgColor=INPUT)
    cell.font = font(color="0000FF")
    cell.border = BORDER
    if fmt: cell.number_format = fmt


def calc(cell, fmt=None, bold=False, fill=None):
    cell.font = font(bold=bold)
    cell.border = BORDER
    if fill: cell.fill = PatternFill("solid", fgColor=fill)
    if fmt: cell.number_format = fmt


def widths(ws, d):
    for k, v in d.items():
        ws.column_dimensions[k].width = v


def legend(ws, row, col=1):
    a = ws.cell(row, col, "Saisie"); inp(a)
    b = ws.cell(row, col + 1, "→ cellule à remplir (fond jaune, texte bleu)"); b.font = font(size=9)
    c = ws.cell(row + 1, col, "Calcul"); calc(c, fill=GREY)
    d = ws.cell(row + 1, col + 1, "→ formule automatique, ne pas modifier"); d.font = font(size=9)


def mode_emploi(wb, titre, lignes):
    ws = wb.active; ws.title = "Mode d'emploi"
    ws.sheet_properties.tabColor = GREEN
    title(ws, titre, "Modèle Excel — compatible Excel 2010+, LibreOffice Calc et Google Sheets")
    ws.column_dimensions["A"].width = 4; ws.column_dimensions["B"].width = 110
    r = 4
    for l in lignes:
        if l.startswith("#"):
            r += 1
            c = ws.cell(r, 2, l[1:].strip()); c.font = font(bold=True, size=12, color="FFFFFF")
            c.fill = PatternFill("solid", fgColor=GREEN)
        else:
            c = ws.cell(r, 2, l); c.font = font(size=10); c.alignment = Alignment(wrap_text=True, vertical="top")
        r += 1
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.page_setup.fitToWidth = 1; ws.page_setup.fitToHeight = 0
    r += 1
    a = ws.cell(r, 2, "Cellules à fond jaune et texte bleu = à remplir.  Cellules grises / texte noir = formules, ne pas modifier.")
    a.fill = PatternFill("solid", fgColor=INPUT); a.font = font(bold=True, color="0000FF")
    return ws


def dn(wb, name, ref):
    wb.defined_names[name] = DefinedName(name, attr_text=ref)


def fix_chart(ch):
    ch.roundedCorners = False
    if ch.legend is not None: ch.legend.overlay = False
    ch.x_axis.delete = False; ch.y_axis.delete = False


# =====================================================================
# 1) BUDGET MENSUEL PERSONNEL
# =====================================================================
def budget():
    wb = Workbook()
    mode_emploi(wb, "Budget Mensuel Personnel", [
        "# 1. Démarrer",
        "Onglet « Paramètres » : indiquez l'année suivie (cellule B4) et adaptez la liste des catégories (nom + type Revenu/Dépense). Jusqu'à 30 catégories.",
        "# 2. Saisir vos opérations",
        "Onglet « Saisie » : une ligne par opération. Date, libellé, catégorie (liste déroulante), montant en positif. Le type, le mois et l'année se remplissent tout seuls.",
        "Les dépenses se saisissent aussi en positif : c'est la catégorie qui indique s'il s'agit d'un revenu ou d'une dépense.",
        "# 3. Suivre",
        "Onglet « Tableau de bord » : totaux par mois et par catégorie, épargne, taux d'épargne et graphique revenus / dépenses. Tout est calculé automatiquement.",
        "# 4. Effacer les exemples",
        "Les lignes en italique marquées « (exemple) » dans l'onglet Saisie sont des données de démonstration. Sélectionnez Saisie!A6:D505 puis appuyez sur Suppr : le tableau de bord se remet à zéro. Ne supprimez pas les colonnes E à G (formules).",
        "# Astuces",
        "Ajouter une catégorie : écrivez-la dans une ligne vide de Paramètres (colonnes A et B) — elle apparaît automatiquement dans la liste déroulante et le tableau de bord.",
        "Changer d'année : modifiez Paramètres!B4 ; seules les opérations de cette année sont comptées.",
    ])

    # --- Paramètres
    p = wb.create_sheet("Paramètres"); p.sheet_properties.tabColor = MID
    title(p, "Paramètres")
    p["A4"] = "Année suivie"; p["A4"].font = font(bold=True)
    p["B4"] = 2026; inp(p["B4"], "0")
    p["A7"], p["B7"] = "Catégorie", "Type"; header(p, 7, 1, 2)
    cats = [("Salaire", "Revenu"), ("Primes / extras", "Revenu"), ("Aides (CAF, etc.)", "Revenu"), ("Autres revenus", "Revenu"),
            ("Loyer / crédit", "Dépense"), ("Électricité / gaz / eau", "Dépense"), ("Internet / téléphone", "Dépense"),
            ("Assurances", "Dépense"), ("Courses", "Dépense"), ("Transport / carburant", "Dépense"), ("Santé", "Dépense"),
            ("Loisirs / sorties", "Dépense"), ("Abonnements", "Dépense"), ("Shopping / vêtements", "Dépense"),
            ("Cadeaux", "Dépense"), ("Imprévus", "Dépense")]
    for i in range(30):
        r = 8 + i
        if i < len(cats):
            p.cell(r, 1, cats[i][0]); p.cell(r, 2, cats[i][1])
        inp(p.cell(r, 1)); inp(p.cell(r, 2))
    dv = DataValidation(type="list", formula1='"Revenu,Dépense"', allow_blank=True)
    p.add_data_validation(dv); dv.add("B8:B37")
    legend(p, 4, 4)
    widths(p, {"A": 28, "B": 14, "C": 4, "D": 10, "E": 40})
    p.freeze_panes = "A8"
    dn(wb, "Liste_Categories", "'Paramètres'!$A$8:$A$37")
    dn(wb, "Annee", "'Paramètres'!$B$4")

    # --- Saisie
    s = wb.create_sheet("Saisie"); s.sheet_properties.tabColor = MID
    title(s, "Saisie des opérations", "Lignes « (exemple) » = données de démonstration : sélectionnez A6:D505 puis Suppr pour les effacer.")
    hdr = ["Date", "Libellé", "Catégorie", "Montant (€)", "Type", "Mois", "Année"]
    for i, h in enumerate(hdr, 1): s.cell(5, i, h)
    header(s, 5, 1, 7); header(s, 5, 5, 7, fill=MID)
    s.freeze_panes = "A6"
    ex = []
    import random
    random.seed(7)
    for m in range(1, 7):
        ex += [(dt.date(2026, m, 1), "Salaire", "Salaire", 1850.00),
               (dt.date(2026, m, 3), "Loyer", "Loyer / crédit", 690.00),
               (dt.date(2026, m, 5), "Forfait mobile + box", "Internet / téléphone", 39.98),
               (dt.date(2026, m, 6), "EDF", "Électricité / gaz / eau", 72.00),
               (dt.date(2026, m, 8), "Assurance habitation + auto", "Assurances", 58.40),
               (dt.date(2026, m, 10), "Supermarché", "Courses", round(random.uniform(140, 210), 2)),
               (dt.date(2026, m, 18), "Supermarché", "Courses", round(random.uniform(90, 160), 2)),
               (dt.date(2026, m, 12), "Pass Navigo / essence", "Transport / carburant", 86.40),
               (dt.date(2026, m, 15), "Streaming + musique", "Abonnements", 21.98),
               (dt.date(2026, m, 20), "Resto / ciné", "Loisirs / sorties", round(random.uniform(30, 120), 2))]
        if m in (2, 5): ex.append((dt.date(2026, m, 22), "Pharmacie / médecin", "Santé", 35.50))
        if m in (3, 6): ex.append((dt.date(2026, m, 25), "Vente Vinted", "Autres revenus", round(random.uniform(40, 120), 2)))
        if m == 4: ex.append((dt.date(2026, m, 14), "Réparation voiture", "Imprévus", 320.00))
        if m == 6: ex.append((dt.date(2026, m, 28), "Prime d'été", "Primes / extras", 250.00))
    ex.sort(key=lambda x: x[0])
    N = 500
    for i in range(N):
        r = 6 + i
        for c in range(1, 5): inp(s.cell(r, c))
        s.cell(r, 1).number_format = DATE; s.cell(r, 4).number_format = EUR
        if i < len(ex):
            d, lib, cat, mt = ex[i]
            s.cell(r, 1, d); s.cell(r, 2, lib + " (exemple)"); s.cell(r, 3, cat); s.cell(r, 4, mt)
            for c in range(1, 5): s.cell(r, c).font = font(color="0000FF", italic=True)
        s.cell(r, 5, f'=IF(C{r}="","",IFERROR(INDEX(\'Paramètres\'!$B$8:$B$37,MATCH(C{r},\'Paramètres\'!$A$8:$A$37,0)),"?"))')
        s.cell(r, 6, f'=IF(A{r}="","",MONTH(A{r}))')
        s.cell(r, 7, f'=IF(A{r}="","",YEAR(A{r}))')
        for c in (5, 6, 7): calc(s.cell(r, c), fill=GREY); s.cell(r, c).alignment = Alignment(horizontal="center")
    last = 5 + N
    dv = DataValidation(type="list", formula1="=Liste_Categories", allow_blank=True,
                        showErrorMessage=True, errorTitle="Catégorie inconnue",
                        error="Choisissez une catégorie de la liste (modifiable dans l'onglet Paramètres).")
    s.add_data_validation(dv); dv.add(f"C6:C{last}")
    dvd = DataValidation(type="date", operator="greaterThan", formula1="36526", allow_blank=True,
                         showErrorMessage=True, error="Saisissez une date (jj/mm/aaaa).")
    s.add_data_validation(dvd); dvd.add(f"A6:A{last}")
    dvm = DataValidation(type="decimal", operator="greaterThanOrEqual", formula1="0", allow_blank=True,
                         showErrorMessage=True, error="Montant positif uniquement (le type vient de la catégorie).")
    s.add_data_validation(dvm); dvm.add(f"D6:D{last}")
    s.conditional_formatting.add(f"E6:E{last}", CellIsRule(operator="equal", formula=['"Revenu"'], font=Font(name=F, color="2E7D32", bold=True)))
    s.conditional_formatting.add(f"E6:E{last}", CellIsRule(operator="equal", formula=['"?"'], fill=PatternFill("solid", fgColor="F8CBAD")))
    widths(s, {"A": 13, "B": 36, "C": 26, "D": 15, "E": 11, "F": 8, "G": 8})
    s.auto_filter.ref = f"A5:G{last}"

    rng = lambda col: f"Saisie!${col}$6:${col}${last}"

    # --- Tableau de bord
    t = wb.create_sheet("Tableau de bord"); t.sheet_properties.tabColor = "C9A227"
    title(t, "Tableau de bord")
    t["A2"] = '="Année "&Annee'; t["A2"].font = font(bold=True, color=MID, size=12)
    t.cell(4, 1, "Synthèse");
    for j, m in enumerate(MOIS): t.cell(4, 2 + j, m)
    t.cell(4, 14, "Total année"); header(t, 4, 1, 14)
    labels = ["Revenus", "Dépenses", "Épargne (revenus − dépenses)", "Taux d'épargne", "Épargne cumulée"]
    for k, lab in enumerate(labels):
        r = 5 + k; t.cell(r, 1, lab); calc(t.cell(r, 1), bold=True, fill=LIGHT)
    for j in range(12):
        c = 2 + j; col = L(c); m = j + 1
        t.cell(5, c, f'=SUMIFS({rng("D")},{rng("E")},"Revenu",{rng("F")},{m},{rng("G")},Annee)')
        t.cell(6, c, f'=SUMIFS({rng("D")},{rng("E")},"Dépense",{rng("F")},{m},{rng("G")},Annee)')
        t.cell(7, c, f"={col}5-{col}6")
        t.cell(8, c, f'=IF({col}5=0,"",{col}7/{col}5)')
        t.cell(9, c, f"=SUM($B$7:{col}7)")
    t["N5"] = "=SUM(B5:M5)"; t["N6"] = "=SUM(B6:M6)"; t["N7"] = "=N5-N6"
    t["N8"] = '=IF(N5=0,"",N7/N5)'; t["N9"] = "=M9"
    for r in range(5, 10):
        for c in range(2, 15):
            calc(t.cell(r, c), PCT if r == 8 else EUR, bold=(c == 14), fill=LIGHT if c == 14 else None)
    t.conditional_formatting.add("B7:N7", CellIsRule(operator="lessThan", formula=["0"], fill=PatternFill("solid", fgColor="F8CBAD")))

    # KPIs
    t["P4"] = "Indicateurs"; header(t, 4, 16, 17)
    kpis = [("Revenus de l'année", "=N5", EUR), ("Dépenses de l'année", "=N6", EUR), ("Épargne de l'année", "=N7", EUR),
            ("Taux d'épargne", "=N8", PCT), ("Dépense moyenne / mois saisi", '=IFERROR(N6/COUNTIF(B6:M6,">0"),0)', EUR),
            ("Plus grosse catégorie de dépense", '=IFERROR(INDEX(A14:A43,MATCH(MAX(O14:O43),O14:O43,0)),"")', None)]
    for k, (lab, f, fmt) in enumerate(kpis):
        r = 5 + k; t.cell(r, 16, lab).font = font(bold=True); t.cell(r, 16).border = BORDER
        t.cell(r, 17, f); calc(t.cell(r, 17), fmt, bold=True, fill=LIGHT)

    # Détail par catégorie
    t["A12"] = "Détail par catégorie"; t["A12"].font = font(bold=True, size=12, color=GREEN)
    t.cell(13, 1, "Catégorie")
    for j, m in enumerate(MOIS): t.cell(13, 2 + j, m)
    t.cell(13, 14, "Total année"); t.cell(13, 15, "Type"); t.cell(13, 16, "% du total (rev. ou dép.)")
    header(t, 13, 1, 16)
    for i in range(30):
        r = 14 + i; pr = 8 + i
        t.cell(r, 1, f"=IF('Paramètres'!A{pr}=\"\",\"\",'Paramètres'!A{pr})"); calc(t.cell(r, 1), fill=LIGHT)
        for j in range(12):
            c = 2 + j
            t.cell(r, c, f'=IF($A{r}="","",SUMIFS({rng("D")},{rng("C")},$A{r},{rng("F")},{j+1},{rng("G")},Annee))')
            calc(t.cell(r, c), EUR)
        t.cell(r, 14, f'=IF($A{r}="","",SUM(B{r}:M{r}))'); calc(t.cell(r, 14), EUR, bold=True, fill=LIGHT)
        t.cell(r, 15, f"=IF($A{r}=\"\",\"\",'Paramètres'!B{pr})"); calc(t.cell(r, 15)); t.cell(r, 15).alignment = Alignment(horizontal="center")
        t.cell(r, 16, f'=IF($A{r}="","",IF(O{r}="Revenu",IF($N$5=0,"",N{r}/$N$5),IF($N$6=0,"",N{r}/$N$6)))')
        calc(t.cell(r, 16), PCT)
    # KPI "plus grosse dépense" uses only dépenses: helper col R hidden-ish
    for i in range(30):
        r = 14 + i
        t.cell(r, 18, f'=IF(O{r}="Dépense",N{r},0)').font = font(color="FFFFFF", size=8)
    t["Q10"] = '=IFERROR(INDEX(A14:A43,MATCH(MAX(R14:R43),R14:R43,0)),"")'
    t["Q10"].value = None
    t.cell(10, 17, '=IF(MAX(R14:R43)=0,"",INDEX(A14:A43,MATCH(MAX(R14:R43),R14:R43,0)))')
    calc(t.cell(10, 17), bold=True, fill=LIGHT)
    t.column_dimensions["R"].hidden = True
    t.conditional_formatting.add("O14:O43", CellIsRule(operator="equal", formula=['"Revenu"'], font=Font(name=F, color="2E7D32", bold=True)))

    # chart
    ch = BarChart(); ch.type = "col"; ch.grouping = "clustered"
    ch.title = "Revenus vs dépenses par mois"; ch.y_axis.title = "€"
    data = Reference(t, min_col=1, max_col=13, min_row=5, max_row=6)
    ch.add_data(data, from_rows=True, titles_from_data=True)
    ch.set_categories(Reference(t, min_col=2, max_col=13, min_row=4))
    ch.series[0].graphicalProperties.solidFill = MID
    ch.series[1].graphicalProperties.solidFill = "C0504D"
    ch.y_axis.numFmt = '#,##0 "€"'; ch.y_axis.majorGridlines = None
    ch.height = 8; ch.width = 22; ch.legend.position = "b"
    fix_chart(ch); ch.title.overlay = False; ch.y_axis.title.overlay = False
    t.add_chart(ch, "S4")

    widths(t, {"A": 30, **{L(c): 11.5 for c in range(2, 14)}, "N": 13, "O": 10, "P": 30, "Q": 26})
    t.freeze_panes = "B5"
    t.page_setup.orientation = "landscape"; t.page_setup.fitToWidth = 1; t.sheet_properties.pageSetUpPr.fitToPage = True
    t.page_setup.fitToHeight = 0

    # reorder: Mode d'emploi, Tableau de bord, Saisie, Paramètres
    wb._sheets = [wb["Mode d'emploi"], wb["Tableau de bord"], wb["Saisie"], wb["Paramètres"]]
    wb.active = 0
    wb.save(OUT + "Budget_Mensuel_Personnel.xlsx")


# =====================================================================
# 2) PLAN DE TRÉSORERIE 12 MOIS
# =====================================================================
def tresorerie():
    wb = Workbook()
    mode_emploi(wb, "Plan de trésorerie sur 12 mois (TPE / freelance)", [
        "# 1. Paramétrer",
        "Onglet « Plan de trésorerie » : nom de l'entreprise (C4), solde de trésorerie au départ (C5, ce que vous avez sur le compte pro) et mois de début (C6, ex. 01/01/2027). Les 12 mois s'affichent automatiquement.",
        "# 2. Saisir les prévisions",
        "Encaissements = argent qui ENTRE réellement sur le compte (ventes TTC encaissées, subventions, apports, autres).",
        "Décaissements = argent qui SORT (achats, salaires, charges sociales/URSSAF, loyer, TVA reversée, impôts, remboursements d'emprunt, autres). Montants en positif.",
        "Raisonnez en date d'encaissement / de paiement, pas en date de facture.",
        "# 3. Lire le résultat",
        "Solde du mois = encaissements − décaissements. Trésorerie fin de mois = trésorerie début + solde du mois. Une case rouge = trésorerie négative ce mois-là : anticipez (relance clients, report de dépense, découvert autorisé…).",
        "Le graphique « Trésorerie cumulée » montre l'évolution sur 12 mois. L'onglet « Synthèse » résume les points clés.",
        "# 4. Effacer les exemples",
        "Les montants affichés sont des EXEMPLES. Sélectionnez la plage C11:N14 puis C18:N25 et appuyez sur Suppr. Ne touchez pas aux lignes de total (formules).",
        "# Libellés",
        "Les libellés « Autres… » (colonne B) peuvent être renommés librement.",
    ])
    ws = wb.create_sheet("Plan de trésorerie"); ws.sheet_properties.tabColor = MID
    title(ws, "Plan de trésorerie prévisionnel — 12 mois", "Montants en € — données d'EXEMPLE à remplacer (voir Mode d'emploi)")
    ws["B4"], ws["B5"], ws["B6"] = "Entreprise", "Trésorerie de départ", "Premier mois"
    for r in (4, 5, 6): ws.cell(r, 2).font = font(bold=True)
    ws["C4"] = "Mon entreprise (exemple)"; inp(ws["C4"])
    ws["C5"] = 1500; inp(ws["C5"], EUR)
    ws["C6"] = dt.date(2027, 1, 1); inp(ws["C6"], "mmmm yyyy")
    ws.merge_cells("C4:E4")
    legend(ws, 4, 8)
    HR = 8
    ws.cell(HR, 2, "Poste")
    for j in range(12):
        c = 3 + j
        ws.cell(HR, c, "=$C$6" if j == 0 else f"=EDATE($C$6,{j})")
        ws.cell(HR, c).number_format = "mmm yy"
    ws.cell(HR, 15, "Total 12 mois"); header(ws, HR, 2, 15)

    def section(r, txt):
        ws.cell(r, 2, txt)
        for c in range(2, 16):
            ws.cell(r, c).fill = PatternFill("solid", fgColor=MID); ws.cell(r, c).font = font(bold=True, color="FFFFFF")

    enc = [("Ventes / chiffre d'affaires encaissé", [5200, 4800, 5600, 5100, 1800, 5400, 6200, 3600, 6400, 6800, 6200, 7800]),
           ("Subventions / aides", [0, 0, 1500, 0, 0, 0, 0, 0, 0, 0, 0, 0]),
           ("Apports (associé, compte courant)", [2000, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]),
           ("Autres encaissements", [0, 0, 0, 0, 0, 0, 300, 0, 0, 0, 0, 0])]
    dec = [("Achats / fournisseurs", [1200, 1000, 1400, 1300, 900, 1300, 1500, 800, 1500, 1600, 1500, 1900]),
           ("Salaires nets / rémunération", [1800] * 12),
           ("Charges sociales (URSSAF…)", [700, 700, 700, 1100, 700, 700, 1100, 700, 700, 1100, 700, 700]),
           ("Loyer & charges locatives", [650] * 12),
           ("TVA reversée", [0, 0, 0, 1450, 0, 0, 1300, 0, 0, 1350, 0, 0]),
           ("Impôts & taxes (CFE, IS…)", [0, 0, 0, 0, 900, 0, 0, 0, 0, 0, 0, 550]),
           ("Remboursements d'emprunt", [320] * 12),
           ("Autres décaissements (assurances, logiciels…)", [180, 180, 180, 180, 180, 180, 180, 180, 180, 180, 180, 450])]
    section(10, "ENCAISSEMENTS")
    r = 11
    for lab, vals in enc:
        ws.cell(r, 2, lab).font = font(); ws.cell(r, 2).border = BORDER
        for j, v in enumerate(vals): ws.cell(r, 3 + j, v); inp(ws.cell(r, 3 + j), EUR)
        ws.cell(r, 15, f"=SUM(C{r}:N{r})"); calc(ws.cell(r, 15), EUR, bold=True, fill=LIGHT)
        r += 1
    TE = 15
    ws.cell(TE, 2, "Total encaissements")
    for c in range(3, 16):
        ws.cell(TE, c, f"=SUM({L(c)}11:{L(c)}14)")
    for c in range(2, 16): calc(ws.cell(TE, c), EUR, bold=True, fill=LIGHT)
    section(17, "DÉCAISSEMENTS")
    r = 18
    for lab, vals in dec:
        ws.cell(r, 2, lab).font = font(); ws.cell(r, 2).border = BORDER
        for j, v in enumerate(vals): ws.cell(r, 3 + j, v); inp(ws.cell(r, 3 + j), EUR)
        ws.cell(r, 15, f"=SUM(C{r}:N{r})"); calc(ws.cell(r, 15), EUR, bold=True, fill=LIGHT)
        r += 1
    TD = 26
    ws.cell(TD, 2, "Total décaissements")
    for c in range(3, 16): ws.cell(TD, c, f"=SUM({L(c)}18:{L(c)}25)")
    for c in range(2, 16): calc(ws.cell(TD, c), EUR, bold=True, fill=LIGHT)
    section(28, "TRÉSORERIE")
    rows = {29: "Trésorerie début de mois", 30: "Solde du mois (encaiss. − décaiss.)", 31: "Trésorerie fin de mois (cumulée)"}
    for rr, lab in rows.items(): ws.cell(rr, 2, lab)
    for j in range(12):
        c = 3 + j; col = L(c)
        ws.cell(29, c, "=$C$5" if j == 0 else f"={L(c-1)}31")
        ws.cell(30, c, f"={col}{TE}-{col}{TD}")
        ws.cell(31, c, f"={col}29+{col}30")
    ws["O29"] = "=C29"; ws["O30"] = "=SUM(C30:N30)"; ws["O31"] = "=N31"
    for rr in (29, 30, 31):
        for c in range(2, 16): calc(ws.cell(rr, c), EUR, bold=(rr == 31 or c == 2), fill=LIGHT if c in (2, 15) else None)
    for c in range(2, 16): ws.cell(31, c).border = Border(left=thin, right=thin, top=Side(style="medium", color=GREEN), bottom=Side(style="medium", color=GREEN))
    red = PatternFill("solid", fgColor="F8CBAD")
    ws.conditional_formatting.add("C31:O31", CellIsRule(operator="lessThan", formula=["0"], fill=red, font=Font(name=F, color="9C0006", bold=True)))
    ws.conditional_formatting.add("C30:O30", CellIsRule(operator="lessThan", formula=["0"], font=Font(name=F, color="C00000")))
    ws.conditional_formatting.add("C31:O31", CellIsRule(operator="greaterThanOrEqual", formula=["0"], fill=PatternFill("solid", fgColor="D9EAD3")))
    ws["B33"] = "Une case rouge en ligne 31 = trésorerie négative : prévoir une solution (relances, report, financement)."
    ws["B33"].font = font(italic=True, size=9, color="9C0006")

    # graph line row
    ch = LineChart(); ch.title = "Trésorerie cumulée (fin de mois)"
    ch.add_data(Reference(ws, min_col=2, max_col=14, min_row=31), from_rows=True, titles_from_data=True)
    ch.set_categories(Reference(ws, min_col=3, max_col=14, min_row=HR))
    s0 = ch.series[0]; s0.graphicalProperties.line.solidFill = GREEN; s0.graphicalProperties.line.width = 28000
    s0.smooth = False; s0.marker.symbol = "circle"; s0.marker.size = 6
    ch.y_axis.numFmt = '#,##0 "€"'; ch.x_axis.number_format = "mmm yy"
    ch.height = 8; ch.width = 24; ch.legend = None
    fix_chart(ch); ch.title.overlay = False
    ws.add_chart(ch, "B35")
    widths(ws, {"A": 2, "B": 42, **{L(c): 11.5 for c in range(3, 15)}, "O": 14})
    ws.freeze_panes = "C9"
    ws.page_setup.orientation = "landscape"; ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.page_setup.fitToWidth = 1; ws.page_setup.fitToHeight = 0

    # Synthèse
    sy = wb.create_sheet("Synthèse"); sy.sheet_properties.tabColor = "C9A227"
    title(sy, "Synthèse")
    P = "'Plan de trésorerie'!"
    items = [("Entreprise", f"={P}C4", None),
             ("Trésorerie de départ", f"={P}C5", EUR),
             ("Total encaissements (12 mois)", f"={P}O15", EUR),
             ("Total décaissements (12 mois)", f"={P}O26", EUR),
             ("Variation de trésorerie", f"={P}O30", EUR),
             ("Trésorerie finale", f"={P}O31", EUR),
             ("Trésorerie la plus basse", f"=MIN({P}C31:N31)", EUR),
             ("Mois le plus tendu", f"=INDEX({P}C8:N8,MATCH(MIN({P}C31:N31),{P}C31:N31,0))", "mmmm yyyy"),
             ("Nombre de mois en négatif", f'=COUNTIF({P}C31:N31,"<0")', "0"),
             ("Encaissement moyen / mois", f"={P}O15/12", EUR),
             ("Décaissement moyen / mois", f"={P}O26/12", EUR)]
    sy["B4"], sy["C4"] = "Indicateur", "Valeur"; header(sy, 4, 2, 3)
    for k, (lab, f, fmt) in enumerate(items):
        r = 5 + k
        sy.cell(r, 2, lab); calc(sy.cell(r, 2), bold=True, fill=LIGHT)
        sy.cell(r, 3, f); calc(sy.cell(r, 3), fmt, bold=True)
    sy.conditional_formatting.add("C11:C11", CellIsRule(operator="lessThan", formula=["0"], fill=red))
    sy.conditional_formatting.add("C13", CellIsRule(operator="greaterThan", formula=["0"], fill=red))
    widths(sy, {"A": 2, "B": 34, "C": 26})
    wb.active = 0
    wb.save(OUT + "Plan_Tresorerie_12_mois.xlsx")


# =====================================================================
# 3) FACTURES ET SUIVI DES PAIEMENTS
# =====================================================================
def factures():
    wb = Workbook()
    mode_emploi(wb, "Factures & suivi des paiements", [
        "# 1. Vos informations (une seule fois)",
        "Onglet « Paramètres » : remplacez tous les champs entre [crochets] (raison sociale, adresse, SIRET, n° de TVA, IBAN…). Indiquez le taux de TVA (20 % par défaut), le délai de paiement et si vous êtes en franchise de TVA (micro-entrepreneur : « Oui »).",
        "En franchise (« Oui ») : la TVA passe à 0 et la mention « TVA non applicable, art. 293 B du CGI » s'imprime automatiquement sur la facture.",
        "# 2. Vos clients",
        "Onglet « Clients » : une ligne par client (nom, adresse, code postal + ville, e-mail, SIREN/SIRET). Le nom apparaît ensuite dans la liste déroulante de la facture.",
        "# 3. Faire une facture",
        "Onglet « Facture » : saisissez le n° (numérotation continue sans trou, ex. 2026-001), la date, choisissez le client dans la liste, puis remplissez les lignes (désignation, quantité, prix unitaire HT). Totaux HT, TVA, TTC et date d'échéance sont calculés.",
        "Imprimez ou exportez en PDF (Fichier > Exporter > PDF) : la zone d'impression est déjà réglée sur une page A4.",
        "Pour la facture suivante : changez le n°, la date, le client et les lignes. Pensez à enregistrer le PDF de chaque facture.",
        "# 4. Suivre les paiements",
        "Onglet « Suivi » : reportez chaque facture émise (n°, date, client, montant HT). Quand le client paie, saisissez la date de paiement : le statut passe à « Payée ». Sinon le statut affiche « En attente » ou « En retard » (comparaison automatique de l'échéance avec la date du jour).",
        "# 5. Effacer les exemples",
        "Les clients, la facture et les lignes de suivi fournis sont des EXEMPLES. Effacez : Clients!A6:E9, Facture!B19:D28, Suivi!A7:D10 et Suivi!G7:G10 (touche Suppr). Ne supprimez pas les colonnes de formules (fond gris).",
        "# Mentions légales",
        "Les mentions obligatoires (pénalités de retard, indemnité forfaitaire de 40 € pour frais de recouvrement, absence d'escompte) sont incluses en bas de facture. Ce modèle ne remplace pas l'avis d'un expert-comptable ; depuis 2026-2027 la facturation électronique devient progressivement obligatoire entre entreprises en France : vérifiez vos obligations.",
    ])

    # Paramètres
    p = wb.create_sheet("Paramètres"); p.sheet_properties.tabColor = MID
    title(p, "Paramètres de l'entreprise", "Remplacez les champs entre [crochets]")
    fields = [("Raison sociale / Nom", "[Votre nom ou raison sociale]", None),
              ("Statut / forme juridique", "[EI / Micro-entreprise / SASU / EURL…]", None),
              ("Adresse", "[N° et rue]", None),
              ("Code postal et ville", "[00000 Ville]", None),
              ("Téléphone", "[06 00 00 00 00]", None),
              ("E-mail", "[contact@exemple.fr]", None),
              ("SIRET", "[000 000 000 00000]", None),
              ("N° TVA intracommunautaire", "[FR00 000000000]", None),
              ("IBAN", "[FR76 0000 0000 0000 0000 0000 000]", None),
              ("BIC", "[XXXXFRPPXXX]", None),
              (None, None, None),
              ("Taux de TVA", 0.20, '0.0%'),
              ("Franchise en base de TVA (micro-entrepreneur) ?", "Non", None),
              ("Délai de paiement (jours)", 30, "0"),
              ("Taux des pénalités de retard", "3 fois le taux d'intérêt légal", None),
              ("Mode de paiement accepté", "Virement bancaire", None)]
    p["A4"], p["B4"] = "Champ", "Valeur"; header(p, 4, 1, 2)
    names = {}
    for k, (lab, val, fmt) in enumerate(fields):
        r = 5 + k
        if lab is None: continue
        p.cell(r, 1, lab).font = font(bold=True); p.cell(r, 1).border = BORDER
        p.cell(r, 2, val); inp(p.cell(r, 2), fmt)
        p.cell(r, 2).alignment = Alignment(horizontal="left")
        names[lab] = f"'Paramètres'!$B${r}"
    dv = DataValidation(type="list", formula1='"Oui,Non"', allow_blank=False); p.add_data_validation(dv); dv.add("B17")
    p["C17"] = "Oui = TVA à 0 % + mention art. 293 B du CGI"; p["C17"].font = font(italic=True, size=9, color="666666")
    p["C18"] = "30 jours max. en général (60 jours date de facture max. par la loi)"; p["C18"].font = font(italic=True, size=9, color="666666")
    legend(p, 23, 1)
    widths(p, {"A": 44, "B": 42, "C": 50})
    dn(wb, "TauxTVA", "'Paramètres'!$B$16"); dn(wb, "Franchise", "'Paramètres'!$B$17"); dn(wb, "Delai", "'Paramètres'!$B$18")

    # Clients
    c = wb.create_sheet("Clients"); c.sheet_properties.tabColor = MID
    title(c, "Clients", "Les 4 clients ci-dessous sont des EXEMPLES")
    hdr = ["Nom du client", "Adresse", "Code postal et ville", "E-mail", "SIREN / SIRET"]
    for i, h in enumerate(hdr, 1): c.cell(5, i, h)
    header(c, 5, 1, 5)
    clients = [("Boulangerie Dupont (exemple)", "12 rue des Lilas", "69003 Lyon", "contact@boulangerie-dupont.fr", "123 456 789 00012"),
               ("Agence Horizon SARL (exemple)", "8 avenue Jean Jaurès", "31000 Toulouse", "compta@agence-horizon.fr", "987 654 321 00034"),
               ("Cabinet Martin (exemple)", "45 boulevard Voltaire", "75011 Paris", "secretariat@cabinet-martin.fr", "456 789 123 00056"),
               ("Association Sol'Ensemble (exemple)", "3 place du Marché", "44000 Nantes", "tresorier@solensemble.org", "321 654 987 00078")]
    for i in range(200):
        r = 6 + i
        for j in range(5):
            if i < len(clients): c.cell(r, j + 1, clients[i][j])
            inp(c.cell(r, j + 1))
    widths(c, {"A": 36, "B": 30, "C": 24, "D": 32, "E": 22})
    c.freeze_panes = "A6"
    dn(wb, "Liste_Clients", "Clients!$A$6:$A$205")

    # Facture
    f = wb.create_sheet("Facture"); f.sheet_properties.tabColor = "C9A227"
    f.sheet_view.showGridLines = False
    widths(f, {"A": 2, "B": 44, "C": 10, "D": 16, "E": 18, "F": 2})
    P = "'Paramètres'!"
    f["B2"] = f"={P}B5"; f["B2"].font = font(bold=True, size=16, color=GREEN)
    f["B3"] = f"={P}B6"; f["B4"] = f"={P}B7"; f["B5"] = f"={P}B8"
    f["B6"] = f'="Tél. "&{P}B9&" — "&{P}B10'
    f["B7"] = f'="SIRET : "&{P}B11'
    f["B8"] = f'=IF(Franchise="Oui","","N° TVA : "&{P}B12)'
    for r in range(3, 9): f.cell(r, 2).font = font(size=9, color="444444")
    f["D2"] = "FACTURE"; f["D2"].font = font(bold=True, size=22, color=GREEN); f["D2"].alignment = Alignment(horizontal="right")
    f.merge_cells("D2:E2")
    for r, lab in ((4, "N° de facture"), (5, "Date"), (6, "Échéance")):
        f.cell(r, 4, lab).font = font(bold=True); f.cell(r, 4).alignment = Alignment(horizontal="right")
    f["E4"] = "2026-012"; inp(f["E4"]); f["E5"] = dt.date(2026, 12, 15); inp(f["E5"], DATE)
    f["E6"] = '=IF(E5="","",E5+Delai)'; calc(f["E6"], DATE, fill=GREY)
    for r in (4, 5, 6): f.cell(r, 5).alignment = Alignment(horizontal="center")
    # client block
    f["D9"] = "Facturé à :"; f["D9"].font = font(bold=True, color=GREEN)
    f["D10"] = "Agence Horizon SARL (exemple)"; inp(f["D10"]); f.merge_cells("D10:E10")
    dvc = DataValidation(type="list", formula1="=Liste_Clients", allow_blank=True); f.add_data_validation(dvc); dvc.add("D10")
    def lk(col):
        return f'=IF($D$10="","",IFERROR(INDEX(Clients!${col}$6:${col}$205,MATCH($D$10,Clients!$A$6:$A$205,0))&"",""))'
    f["D11"] = lk("B"); f["D12"] = lk("C"); f["D13"] = lk("E")
    f["D13"] = '=IF($D$10="","",IFERROR("SIREN/SIRET : "&INDEX(Clients!$E$6:$E$205,MATCH($D$10,Clients!$A$6:$A$205,0)),""))'
    for r in (11, 12, 13): f.merge_cells(f"D{r}:E{r}"); f.cell(r, 4).font = font(size=10)
    f["B10"] = "Objet :"; f["B10"].font = font(bold=True, color=GREEN)
    f["B11"] = "Prestations de comptabilité — décembre 2026 (exemple)"; inp(f["B11"])
    # lines
    for i, h in enumerate(["Désignation", "Quantité", "Prix unitaire HT", "Total HT"]): f.cell(18, 2 + i, h)
    header(f, 18, 2, 5)
    lines = [("Tenue comptable mensuelle (exemple)", 1, 350), ("Rapprochements bancaires (exemple)", 3, 45),
             ("Préparation déclaration de TVA (exemple)", 1, 120)]
    for i in range(10):
        r = 19 + i
        if i < len(lines):
            f.cell(r, 2, lines[i][0]); f.cell(r, 3, lines[i][1]); f.cell(r, 4, lines[i][2])
        inp(f.cell(r, 2)); inp(f.cell(r, 3), '#,##0.##'); inp(f.cell(r, 4), EUR)
        f.cell(r, 3).alignment = Alignment(horizontal="center")
        f.cell(r, 5, f'=IF(OR(C{r}="",D{r}=""),"",C{r}*D{r})'); calc(f.cell(r, 5), EUR, fill=GREY)
    f["D30"] = "Total HT"; f["E30"] = "=SUM(E19:E28)"
    f["D31"] = '=IF(Franchise="Oui","TVA (0 %)","TVA ("&TEXT(TauxTVA,"0%")&")")'
    f["E31"] = '=IF(Franchise="Oui",0,ROUND(E30*TauxTVA,2))'
    f["D32"] = "Total TTC"; f["E32"] = "=E30+E31"
    for r in (30, 31, 32):
        f.cell(r, 4).font = font(bold=True); f.cell(r, 4).alignment = Alignment(horizontal="right")
        calc(f.cell(r, 5), EUR, bold=True, fill=LIGHT)
    f["D32"].fill = PatternFill("solid", fgColor=GREEN); f["D32"].font = font(bold=True, color="FFFFFF")
    f["E32"].fill = PatternFill("solid", fgColor=GREEN); f["E32"].font = font(bold=True, color="FFFFFF", size=12)
    f["B30"] = '=IF(Franchise="Oui","TVA non applicable, art. 293 B du CGI","")'; f["B30"].font = font(bold=True, italic=True)
    f["B32"] = '="Net à payer : "&TEXT(E32,"# ##0,00")&" €"'
    f["B32"] = None
    # payment info
    f["B34"] = "Règlement"; f["B34"].font = font(bold=True, color=GREEN)
    f["B35"] = f'="Mode de paiement : "&{P}B20&" — à régler avant le "&TEXT(E6,"dd/mm/yyyy")'
    f["B36"] = f'="IBAN : "&{P}B13&"   BIC : "&{P}B14'
    f["B38"] = "Mentions légales"; f["B38"].font = font(bold=True, color=GREEN)
    f["B39"] = ("Pas d'escompte pour paiement anticipé. En cas de retard de paiement, des pénalités de retard sont exigibles au taux de "
                "\"&'Paramètres'!B19&\", ainsi qu'une indemnité forfaitaire pour frais de recouvrement de 40 € (art. L441-10 et D441-5 du Code de commerce).")
    f["B39"] = ('="Pas d\'escompte pour paiement anticipé. En cas de retard de paiement, des pénalités sont exigibles au taux de "&'
                f"{P}B19" '&", sans qu\'un rappel soit nécessaire, ainsi qu\'une indemnité forfaitaire pour frais de recouvrement de 40 € '
                '(art. L441-10 et D441-5 du Code de commerce)."')
    f.merge_cells("B39:E41")
    f["B39"].alignment = Alignment(wrap_text=True, vertical="top"); f["B39"].font = font(size=8, color="444444")
    f["B42"] = f'={P}B5&" — "&{P}B6&" — SIRET "&{P}B11'
    f.merge_cells("B42:E42"); f["B42"].font = font(size=8, color="888888"); f["B42"].alignment = Alignment(horizontal="center")
    for r in (35, 36): f.cell(r, 2).font = font(size=9)
    f.print_area = "A1:F43"
    f.page_setup.paperSize = f.PAPERSIZE_A4; f.page_setup.orientation = "portrait"
    f.sheet_properties.pageSetUpPr.fitToPage = True; f.page_setup.fitToWidth = 1; f.page_setup.fitToHeight = 1
    f.print_options.horizontalCentered = True
    f.page_margins.left = f.page_margins.right = 0.5
    f["E4"].comment = Comment("Numérotation chronologique et continue, sans trou (obligation légale).", "Modèle")

    # Suivi
    s = wb.create_sheet("Suivi"); s.sheet_properties.tabColor = MID
    title(s, "Suivi des factures et des paiements", "Lignes 7 à 10 = EXEMPLES. Statut calculé avec la date du jour.")
    s["A3"] = "Date du jour :"; s["A3"].font = font(bold=True); s["B3"] = "=TODAY()"; calc(s["B3"], DATE, fill=GREY)
    hdr = ["N° facture", "Date facture", "Client", "Montant HT", "TVA", "Montant TTC", "Date de paiement", "Échéance", "Statut", "Jours de retard"]
    for i, h in enumerate(hdr, 1): s.cell(6, i, h)
    header(s, 6, 1, 10)
    for col in (5, 6, 8, 9, 10): s.cell(6, col).fill = PatternFill("solid", fgColor=MID)
    ex = [("2026-009", dt.date(2026, 10, 5), "Boulangerie Dupont (exemple)", 480, dt.date(2026, 10, 28)),
          ("2026-010", dt.date(2026, 10, 20), "Cabinet Martin (exemple)", 750, None),
          ("2026-011", dt.date(2026, 11, 30), "Association Sol'Ensemble (exemple)", 300, None),
          ("2026-012", dt.date(2026, 12, 15), "Agence Horizon SARL (exemple)", 605, None)]
    N = 300
    for i in range(N):
        r = 7 + i
        if i < len(ex):
            n, d, cl, ht, pay = ex[i]
            s.cell(r, 1, n); s.cell(r, 2, d); s.cell(r, 3, cl); s.cell(r, 4, ht)
            if pay: s.cell(r, 7, pay)
        inp(s.cell(r, 1)); inp(s.cell(r, 2), DATE); inp(s.cell(r, 3)); inp(s.cell(r, 4), EUR); inp(s.cell(r, 7), DATE)
        s.cell(r, 5, f'=IF(D{r}="","",IF(Franchise="Oui",0,ROUND(D{r}*TauxTVA,2)))')
        s.cell(r, 6, f'=IF(D{r}="","",D{r}+E{r})')
        s.cell(r, 8, f'=IF(B{r}="","",B{r}+Delai)')
        s.cell(r, 9, f'=IF(A{r}="","",IF(G{r}<>"","Payée",IF(H{r}="","En attente",IF(TODAY()>H{r},"En retard","En attente"))))')
        s.cell(r, 10, f'=IF(I{r}="En retard",TODAY()-H{r},"")')
        calc(s.cell(r, 5), EUR, fill=GREY); calc(s.cell(r, 6), EUR, fill=GREY); calc(s.cell(r, 8), DATE, fill=GREY)
        calc(s.cell(r, 9), fill=GREY); calc(s.cell(r, 10), "0", fill=GREY)
        s.cell(r, 9).alignment = Alignment(horizontal="center"); s.cell(r, 10).alignment = Alignment(horizontal="center")
    last = 6 + N
    dvc = DataValidation(type="list", formula1="=Liste_Clients", allow_blank=True, showErrorMessage=False)
    s.add_data_validation(dvc); dvc.add(f"C7:C{last}")
    rngI = f"I7:I{last}"
    s.conditional_formatting.add(rngI, CellIsRule(operator="equal", formula=['"Payée"'], fill=PatternFill("solid", fgColor="C6EFCE"), font=Font(name=F, color="006100", bold=True)))
    s.conditional_formatting.add(rngI, CellIsRule(operator="equal", formula=['"En attente"'], fill=PatternFill("solid", fgColor="FFEB9C"), font=Font(name=F, color="9C5700", bold=True)))
    s.conditional_formatting.add(rngI, CellIsRule(operator="equal", formula=['"En retard"'], fill=PatternFill("solid", fgColor="FFC7CE"), font=Font(name=F, color="9C0006", bold=True)))
    # totals block at top right
    s["L6"], s["M6"], s["N6"] = "Récapitulatif", "Nb", "Montant TTC"; header(s, 6, 12, 14)
    tot = [("Total facturé", f'=COUNTA(A7:A{last})', f"=SUM(F7:F{last})"),
           ("Payées", f'=COUNTIF({rngI},"Payée")', f'=SUMIFS(F7:F{last},{rngI},"Payée")'),
           ("En attente", f'=COUNTIF({rngI},"En attente")', f'=SUMIFS(F7:F{last},{rngI},"En attente")'),
           ("En retard", f'=COUNTIF({rngI},"En retard")', f'=SUMIFS(F7:F{last},{rngI},"En retard")'),
           ("Reste à encaisser", f"=M9+M10", "=N9+N10"),
           ("Total HT facturé", "", f"=SUM(D7:D{last})"),
           ("TVA collectée", "", f"=SUM(E7:E{last})")]
    for k, (lab, a, b) in enumerate(tot):
        r = 7 + k
        s.cell(r, 12, lab); calc(s.cell(r, 12), bold=True, fill=LIGHT)
        s.cell(r, 13, a if a else None); calc(s.cell(r, 13), "0"); s.cell(r, 13).alignment = Alignment(horizontal="center")
        s.cell(r, 14, b); calc(s.cell(r, 14), EUR, bold=True)
    s["L10"].fill = PatternFill("solid", fgColor="FFC7CE")
    s["L3"] = "Saisir le paiement en colonne G : le statut passe à « Payée »."; s["L3"].font = font(italic=True, size=9, color="666666")
    widths(s, {"A": 12, "B": 13, "C": 34, "D": 14, "E": 12, "F": 14, "G": 15, "H": 13, "I": 13, "J": 10, "K": 3, "L": 20, "M": 6, "N": 15})
    s.freeze_panes = "B7"
    s.auto_filter.ref = f"A6:J{last}"
    wb._sheets = [wb["Mode d'emploi"], wb["Facture"], wb["Suivi"], wb["Clients"], wb["Paramètres"]]
    wb.active = 0
    wb.save(OUT + "Factures_et_Suivi_Paiements.xlsx")


budget(); tresorerie(); factures()
print("ok")
