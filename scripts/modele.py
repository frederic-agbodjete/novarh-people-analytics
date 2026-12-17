"""Écrit le modèle sémantique TMDL de NovaRH (tables, relations, mesures DAX)."""
import os
import re
import uuid

NS = uuid.UUID("6a1f6b8e-6f3c-4c1e-9a4e-2b9e0c7d5a11")


def tag(*parts):
    return str(uuid.uuid5(NS, "/".join(parts)))


def q(name):
    """Met un nom TMDL entre apostrophes si nécessaire."""
    if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", name):
        return name
    return "'" + name.replace("'", "''") + "'"


T1, T2, T3 = "\t", "\t\t", "\t\t\t"


class Table:
    def __init__(self, name, hidden=False, data_category=None):
        self.name, self.hidden, self.data_category = name, hidden, data_category
        self.cols, self.measures, self.partition = [], [], None

    def col(self, name, dtype, fmt=None, hidden=False, sort_by=None, summarize="none", expr=None, key=False,
            source=None, category=None):
        self.cols.append(dict(name=name, dtype=dtype, fmt=fmt, hidden=hidden, sort_by=sort_by, summarize=summarize,
                              expr=expr, key=key, source=source, category=category))
        return self

    def measure(self, name, expr, fmt=None, folder=None, hidden=False):
        self.measures.append(dict(name=name, expr=expr.strip("\n"), fmt=fmt, folder=folder, hidden=hidden))
        return self

    def tmdl(self):
        out = [f"table {q(self.name)}"]
        if self.hidden:
            out.append(f"{T1}isHidden")
        if self.data_category:
            out.append(f"{T1}dataCategory: {self.data_category}")
        out.append(f"{T1}lineageTag: {tag(self.name)}")
        out.append("")
        for m in self.measures:
            lines = m["expr"].split("\n")
            if len(lines) == 1:
                out.append(f"{T1}measure {q(m['name'])} = {lines[0]}")
            else:
                out.append(f"{T1}measure {q(m['name'])} =")
                out += [T3 + l for l in lines if l.strip()]
            if m["fmt"]:
                out.append(f"{T2}formatString: {m['fmt']}")
            if m["folder"]:
                out.append(f"{T2}displayFolder: {m['folder']}")
            if m["hidden"]:
                out.append(f"{T2}isHidden")
            out.append(f"{T2}lineageTag: {tag(self.name, 'm', m['name'])}")
            out.append("")
        for c in self.cols:
            if c["expr"]:
                out.append(f"{T1}column {q(c['name'])} = {c['expr']}")
            else:
                out.append(f"{T1}column {q(c['name'])}")
            out.append(f"{T2}dataType: {c['dtype']}")
            if c["key"]:
                out.append(f"{T2}isKey")
            if c["fmt"]:
                out.append(f"{T2}formatString: {c['fmt']}")
            if c["hidden"]:
                out.append(f"{T2}isHidden")
            if c["category"]:
                out.append(f"{T2}dataCategory: {c['category']}")
            out.append(f"{T2}lineageTag: {tag(self.name, 'c', c['name'])}")
            out.append(f"{T2}summarizeBy: {c['summarize']}")
            if not c["expr"]:
                out.append(f"{T2}sourceColumn: {c['source'] or c['name']}")
            if c["sort_by"]:
                out.append(f"{T2}sortByColumn: {q(c['sort_by'])}")
            out.append("")
            out.append(f"{T2}annotation SummarizationSetBy = User")
            out.append("")
        kind, src = self.partition
        out.append(f"{T1}partition {q(self.name)} = {kind}")
        out.append(f"{T2}mode: import")
        out.append(f"{T2}source =")
        out += [T3 + "\t" * 0 + l for l in src.strip("\n").split("\n")]
        out.append("")
        return "\n".join(out) + "\n"


M_TYPES = {"int64": "Int64.Type", "double": "type number", "string": "type text", "dateTime": "type date"}


def csv_table(name, fichier, colonnes, **kw):
    """colonnes : liste de (nom, type TMDL, options)"""
    t = Table(name, **kw)
    for c in colonnes:
        nom, dtype = c[0], c[1]
        opts = c[2] if len(c) > 2 else {}
        t.col(nom, dtype, **opts)
    types = ", ".join(f'{{"{c[0]}", {M_TYPES[c[1]]}}}' for c in colonnes)
    t.partition = ("m", f"""let
    Source = Csv.Document(File.Contents(DossierDonnees & "{fichier}"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Entetes = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Types = Table.TransformColumnTypes(Entetes, {{{types}}}, "en-US")
in
    Types""")
    return t


DATE_FMT = "dd/mm/yyyy"
EUR = "#,0 €"
PCT = "0.0 %"


def construire_modele(racine, dossier_donnees):
    defn = os.path.join(racine, "definition")
    os.makedirs(os.path.join(defn, "tables"), exist_ok=True)

    tables = []

    # ------------------------------------------------------------------ Employés
    emp = csv_table("Employes", "employes.csv", [
        ("EmployeID", "int64", {"fmt": "0"}),
        ("Prenom", "string"), ("Nom", "string"),
        ("NomComplet", "string"),
        ("Genre", "string"),
        ("DateNaissance", "dateTime", {"fmt": DATE_FMT, "hidden": True}),
        ("DateEmbauche", "dateTime", {"fmt": DATE_FMT}),
        ("DateDepart", "dateTime", {"fmt": DATE_FMT}),
        ("MotifDepart", "string"),
        ("DepartementID", "int64", {"fmt": "0", "hidden": True}),
        ("SiteID", "int64", {"fmt": "0", "hidden": True}),
        ("Poste", "string"),
        ("Niveau", "string", {"sort_by": "NiveauOrdre"}),
        ("NiveauOrdre", "int64", {"fmt": "0", "hidden": True}),
        ("Contrat", "string"),
        ("JoursTeletravail", "int64", {"fmt": "0"}),
        ("SalaireAnnuel", "double", {"fmt": EUR}),
        ("CompaRatio", "double", {"fmt": "0.00"}),
        ("DistanceKm", "double", {"fmt": "0.0"}),
        ("HeuresSupMois", "double", {"fmt": "0.0"}),
        ("Engagement", "double", {"fmt": "0.00"}),
        ("ScoreRisque", "double", {"fmt": "0 %"}),
        ("SourceRecrutement", "string"),
    ])
    ref = "DATE(2026, 11, 30)"
    emp.col("Statut", "string", expr='IF(ISBLANK(Employes[DateDepart]), "Actif", "Parti")')
    emp.col("Age", "int64", fmt="0", hidden=True,
            expr=f"INT(YEARFRAC(Employes[DateNaissance], COALESCE(Employes[DateDepart], {ref})))")
    emp.col("Tranche d'âge", "string", sort_by="OrdreAge",
            expr='SWITCH(TRUE(), Employes[Age] < 25, "< 25 ans", Employes[Age] < 35, "25-34 ans", Employes[Age] < 45, "35-44 ans", Employes[Age] < 55, "45-54 ans", "55 ans et +")')
    emp.col("OrdreAge", "int64", fmt="0", hidden=True,
            expr="SWITCH(TRUE(), Employes[Age] < 25, 1, Employes[Age] < 35, 2, Employes[Age] < 45, 3, Employes[Age] < 55, 4, 5)")
    emp.col("Ancienneté", "double", fmt="0.0",
            expr=f"YEARFRAC(Employes[DateEmbauche], COALESCE(Employes[DateDepart], {ref}))")
    emp.col("Tranche d'ancienneté", "string", sort_by="OrdreAnciennete",
            expr='SWITCH(TRUE(), Employes[Ancienneté] < 1, "< 1 an", Employes[Ancienneté] < 3, "1-2 ans", Employes[Ancienneté] < 6, "3-5 ans", Employes[Ancienneté] < 11, "6-10 ans", "> 10 ans")')
    emp.col("OrdreAnciennete", "int64", fmt="0", hidden=True,
            expr="SWITCH(TRUE(), Employes[Ancienneté] < 1, 1, Employes[Ancienneté] < 3, 2, Employes[Ancienneté] < 6, 3, Employes[Ancienneté] < 11, 4, 5)")
    emp.col("Niveau de risque", "string", sort_by="OrdreRisque",
            expr='SWITCH(TRUE(), ISBLANK(Employes[ScoreRisque]), "Non applicable", Employes[ScoreRisque] >= 0.5, "Élevé", Employes[ScoreRisque] >= 0.25, "Modéré", "Faible")')
    emp.col("OrdreRisque", "int64", fmt="0", hidden=True,
            expr="SWITCH(TRUE(), ISBLANK(Employes[ScoreRisque]), 4, Employes[ScoreRisque] >= 0.5, 1, Employes[ScoreRisque] >= 0.25, 2, 3)")
    emp.col("Télétravail", "string",
            expr='Employes[JoursTeletravail] & " j / semaine"')
    tables.append(emp)

    tables.append(csv_table("Departements", "departements.csv", [
        ("DepartementID", "int64", {"fmt": "0", "hidden": True}),
        ("Departement", "string"), ("Direction", "string")]))
    tables.append(csv_table("Sites", "sites.csv", [
        ("SiteID", "int64", {"fmt": "0", "hidden": True}),
        ("Site", "string", {"category": "City"}), ("Region", "string", {"category": "StateOrProvince"}),
        ("Pays", "string", {"category": "Country"}),
        ("Latitude", "double", {"category": "Latitude"}), ("Longitude", "double", {"category": "Longitude"})]))

    ev = csv_table("Evaluations", "evaluations.csv", [
        ("EvaluationID", "int64", {"fmt": "0", "hidden": True}),
        ("EmployeID", "int64", {"fmt": "0", "hidden": True}),
        ("DateEvaluation", "dateTime", {"fmt": DATE_FMT}),
        ("Annee", "int64", {"fmt": "0"}),
        ("NotePerformance", "double", {"fmt": "0.00"}),
        ("NotePotentiel", "double", {"fmt": "0.00"}),
        ("NoteEngagement", "double", {"fmt": "0.00"}),
        ("Recommandation", "int64", {"fmt": "0"})])
    ev.col("Performance", "string", sort_by="OrdrePerformance",
           expr='SWITCH(TRUE(), Evaluations[NotePerformance] >= 3.8, "Performance élevée", Evaluations[NotePerformance] >= 2.8, "Performance moyenne", "Performance faible")')
    ev.col("OrdrePerformance", "int64", fmt="0", hidden=True,
           expr="SWITCH(TRUE(), Evaluations[NotePerformance] >= 3.8, 3, Evaluations[NotePerformance] >= 2.8, 2, 1)")
    ev.col("Potentiel", "string", sort_by="OrdrePotentiel",
           expr='SWITCH(TRUE(), Evaluations[NotePotentiel] >= 3.6, "Potentiel élevé", Evaluations[NotePotentiel] >= 2.6, "Potentiel moyen", "Potentiel faible")')
    ev.col("OrdrePotentiel", "int64", fmt="0", hidden=True,
           expr="SWITCH(TRUE(), Evaluations[NotePotentiel] >= 3.6, 1, Evaluations[NotePotentiel] >= 2.6, 2, 3)")
    ev.col("Profil eNPS", "string",
           expr='SWITCH(TRUE(), Evaluations[Recommandation] >= 9, "Promoteur", Evaluations[Recommandation] >= 7, "Passif", "Détracteur")')
    tables.append(ev)

    tables.append(csv_table("Absences", "absences.csv", [
        ("AbsenceID", "int64", {"fmt": "0", "hidden": True}),
        ("EmployeID", "int64", {"fmt": "0", "hidden": True}),
        ("Date", "dateTime", {"fmt": DATE_FMT}),
        ("TypeAbsence", "string"),
        ("Jours", "int64", {"fmt": "0", "summarize": "sum"})]))
    tables.append(csv_table("Formations", "formations.csv", [
        ("FormationID", "int64", {"fmt": "0", "hidden": True}),
        ("EmployeID", "int64", {"fmt": "0", "hidden": True}),
        ("Date", "dateTime", {"fmt": DATE_FMT}),
        ("Formation", "string"), ("Categorie", "string"),
        ("Heures", "int64", {"fmt": "0", "summarize": "sum"}),
        ("Cout", "double", {"fmt": EUR, "summarize": "sum"}),
        ("Satisfaction", "double", {"fmt": "0.0"})]))
    tables.append(csv_table("Recrutements", "recrutements.csv", [
        ("RecrutementID", "int64", {"fmt": "0", "hidden": True}),
        ("EmployeID", "int64", {"fmt": "0", "hidden": True}),
        ("DepartementID", "int64", {"fmt": "0", "hidden": True}),
        ("SiteID", "int64", {"fmt": "0", "hidden": True}),
        ("Poste", "string"), ("Niveau", "string"), ("Source", "string"),
        ("DateOuverture", "dateTime", {"fmt": DATE_FMT}),
        ("DatePourvu", "dateTime", {"fmt": DATE_FMT}),
        ("DelaiJours", "int64", {"fmt": "0"}),
        ("Candidats", "int64", {"fmt": "0", "summarize": "sum"}),
        ("Preselectionnes", "int64", {"fmt": "0", "summarize": "sum"}),
        ("Entretiens", "int64", {"fmt": "0", "summarize": "sum"}),
        ("Offres", "int64", {"fmt": "0", "summarize": "sum"}),
        ("Embauches", "int64", {"fmt": "0", "summarize": "sum"}),
        ("CoutRecrutement", "double", {"fmt": EUR, "summarize": "sum"})]))

    # ------------------------------------------------------------------ Calendrier
    cal = Table("Calendrier", data_category="Time")
    cal.col("Date", "dateTime", fmt=DATE_FMT, key=True, source="[Date]")
    for n, d, f, h, s in [("Année", "int64", "0", False, None), ("NumMois", "int64", "0", True, None),
                          ("Mois", "string", None, False, "NumMois"), ("CleAnneeMois", "int64", "0", True, None),
                          ("Année-Mois", "string", None, False, "CleAnneeMois"), ("Trimestre", "string", None, False, None),
                          ("JourOuvre", "int64", "0", True, None)]:
        cal.col(n, d, fmt=f, hidden=h, sort_by=s, source=f"[{n}]")
    cal.partition = ("calculated", """ADDCOLUMNS(
    CALENDAR(DATE(2018, 1, 1), DATE(2026, 12, 31)),
    "Année", YEAR([Date]),
    "NumMois", MONTH([Date]),
    "Mois", FORMAT([Date], "mmm"),
    "CleAnneeMois", YEAR([Date]) * 100 + MONTH([Date]),
    "Année-Mois", FORMAT([Date], "mmm yyyy"),
    "Trimestre", "T" & QUARTER([Date]),
    "JourOuvre", IF(WEEKDAY([Date], 2) <= 5, 1, 0)
)""")
    tables.append(cal)

    # ------------------------------------------------------------------ Tables de paramètres
    wi = Table("Réduction du turnover")
    wi.col("Réduction du turnover", "double", fmt="0 %", source="[Value]")
    wi.measure("Valeur Réduction du turnover", "SELECTEDVALUE('Réduction du turnover'[Réduction du turnover], 0.2)", fmt="0 %")
    wi.partition = ("calculated", "GENERATESERIES(0, 0.5, 0.05)")
    tables.append(wi)

    etp = Table("Étapes recrutement")
    etp.col("Étape", "string", sort_by="Ordre", source="[Étape]")
    etp.col("Ordre", "int64", fmt="0", hidden=True, source="[Ordre]")
    etp.partition = ("calculated", """DATATABLE(
    "Étape", STRING, "Ordre", INTEGER,
    {
        {"Candidatures", 1},
        {"Présélections", 2},
        {"Entretiens", 3},
        {"Offres", 4},
        {"Embauches", 5}
    }
)""")
    tables.append(etp)

    # ------------------------------------------------------------------ Mesures
    m = Table("_Mesures")
    m.col("Ligne", "int64", fmt="0", hidden=True, source="[Ligne]")
    m.partition = ("calculated", 'ROW("Ligne", 0)')

    ACTIFS = """FILTER(
    Employes,
    Employes[DateEmbauche] <= d
        && ( ISBLANK(Employes[DateDepart]) || Employes[DateDepart] > d )
)"""
    F = "0. Référence"
    m.measure("Dernière date de données", """MAX(
    CALCULATE(MAX(Employes[DateEmbauche]), REMOVEFILTERS()),
    CALCULATE(MAX(Employes[DateDepart]), REMOVEFILTERS())
)""", fmt=DATE_FMT, folder=F)
    m.measure("Date de référence", """VAR dmin = MIN(Calendrier[Date])
VAR dmax = MAX(Calendrier[Date])
VAR dlast = [Dernière date de données]
RETURN
    IF(dmin > dlast, BLANK(), MIN(dmax, dlast))""", fmt=DATE_FMT, folder=F)

    F = "1. Effectifs"
    m.measure("Effectif", f"""VAR d = [Date de référence]
RETURN
    IF(
        NOT ISBLANK(d),
        CALCULATE(
            COUNTROWS(Employes),
            Employes[DateEmbauche] <= d,
            ISBLANK(Employes[DateDepart]) || Employes[DateDepart] > d
        )
    )""", fmt="#,0", folder=F)
    m.measure("Effectif moyen", "AVERAGEX(VALUES(Calendrier[CleAnneeMois]), [Effectif])", fmt="#,0", folder=F)
    m.measure("Effectif femmes", 'CALCULATE([Effectif], Employes[Genre] = "Femme")', fmt="#,0", folder=F)
    m.measure("% Femmes", "DIVIDE([Effectif femmes], [Effectif])", fmt=PCT, folder=F)
    m.measure("Effectif pyramide", """VAR e = [Effectif]
RETURN
    IF(SELECTEDVALUE(Employes[Genre]) = "Homme", -e, e)""", fmt="#,0;#,0", folder=F)
    # Le garde-fou sur MAX(Calendrier[Date]) écarte la ligne vide créée par les dates hors calendrier
    # (embauches avant 2018, salariés toujours présents).
    m.measure("Embauches", """IF(
    NOT ISBLANK(MAX(Calendrier[Date])),
    CALCULATE(COUNTROWS(Employes), USERELATIONSHIP(Employes[DateEmbauche], Calendrier[Date]))
)""", fmt="#,0", folder=F)
    m.measure("Départs", """IF(
    NOT ISBLANK(MAX(Calendrier[Date])),
    CALCULATE(COUNTROWS(Employes), USERELATIONSHIP(Employes[DateDepart], Calendrier[Date]))
)""", fmt="#,0", folder=F)
    m.measure("Départs (négatif)", "-[Départs]", fmt="#,0;#,0", folder=F)
    m.measure("Solde net", "[Embauches] - [Départs]", fmt="+#,0;-#,0;0", folder=F)
    m.measure("Ancienneté moyenne", f"""VAR d = [Date de référence]
RETURN
    AVERAGEX(
        {ACTIFS.replace(chr(10), chr(10) + '        ')},
        YEARFRAC(Employes[DateEmbauche], d)
    )""", fmt='0.0 "ans"', folder=F)
    m.measure("Âge moyen", f"""VAR d = [Date de référence]
RETURN
    AVERAGEX(
        {ACTIFS.replace(chr(10), chr(10) + '        ')},
        YEARFRAC(Employes[DateNaissance], d)
    )""", fmt='0.0 "ans"', folder=F)

    F = "2. Attrition"
    m.measure("Départs volontaires",
              'CALCULATE([Départs], Employes[MotifDepart] IN {"Démission", "Rupture conventionnelle"})', fmt="#,0", folder=F)
    m.measure("Effectif moyen 12M", """VAR d = [Date de référence]
VAR fins = SELECTCOLUMNS(GENERATESERIES(0, 11, 1), "Fin", EOMONTH(d, -[Value]))
RETURN
    IF(
        NOT ISBLANK(d),
        AVERAGEX(
            fins,
            VAR f = MIN([Fin], d)
            RETURN
                CALCULATE(
                    COUNTROWS(Employes),
                    Employes[DateEmbauche] <= f,
                    ISBLANK(Employes[DateDepart]) || Employes[DateDepart] > f
                )
        )
    )""", fmt="#,0", folder=F)
    m.measure("Départs 12M", """VAR d = [Date de référence]
RETURN
    IF(NOT ISBLANK(d), CALCULATE([Départs], DATESINPERIOD(Calendrier[Date], d, -12, MONTH)))""", fmt="#,0", folder=F)
    m.measure("Départs volontaires 12M", """VAR d = [Date de référence]
RETURN
    IF(NOT ISBLANK(d), CALCULATE([Départs volontaires], DATESINPERIOD(Calendrier[Date], d, -12, MONTH)))""",
              fmt="#,0", folder=F)
    m.measure("Turnover 12M", """IF([Date de référence] >= DATE(2018, 12, 31), DIVIDE([Départs 12M], [Effectif moyen 12M]))""",
              fmt=PCT, folder=F)
    m.measure("Turnover volontaire 12M",
              """IF([Date de référence] >= DATE(2018, 12, 31), DIVIDE([Départs volontaires 12M], [Effectif moyen 12M]))""",
              fmt=PCT, folder=F)
    m.measure("Turnover 12M N-1", "CALCULATE([Turnover 12M], DATEADD(Calendrier[Date], -12, MONTH))", fmt=PCT, folder=F)
    m.measure("Évolution turnover (pts)", """VAR a = [Turnover 12M]
VAR b = [Turnover 12M N-1]
RETURN
    IF(NOT ISBLANK(a) && NOT ISBLANK(b), (a - b) * 100)""", fmt='+0.0 "pts";-0.0 "pts";0.0 "pts"', folder=F)
    m.measure("% Départs avant 1 an", """DIVIDE(
    CALCULATE([Départs 12M], Employes[Ancienneté] < 1),
    [Départs 12M]
)""", fmt=PCT, folder=F)
    m.measure("Couleur turnover", """VAR t = [Turnover 12M]
RETURN
    SWITCH(TRUE(), ISBLANK(t), BLANK(), t >= 0.18, "#FB7185", t >= 0.13, "#FBBF24", "#2DD4BF")""", folder=F,
              hidden=True)

    F = "3. Prédiction & rétention"
    RISQUE = "FILTER(Employes, NOT ISBLANK(Employes[ScoreRisque]))"
    m.measure("Risque de départ", "AVERAGE(Employes[ScoreRisque])", fmt="0 %", folder=F)
    m.measure("Salariés à risque élevé", "CALCULATE(COUNTROWS(Employes), Employes[ScoreRisque] >= 0.5)", fmt="#,0",
              folder=F)
    m.measure("Départs attendus 12M", "SUM(Employes[ScoreRisque])", fmt="#,0", folder=F)
    m.measure("Coût de remplacement", """SUMX(
    Employes,
    Employes[SalaireAnnuel] * IF(Employes[NiveauOrdre] >= 3, 0.75, 0.4)
)""", fmt=EUR, folder=F)
    m.measure("Coût attendu des départs", f"""SUMX(
    {RISQUE},
    Employes[ScoreRisque] * Employes[SalaireAnnuel] * IF(Employes[NiveauOrdre] >= 3, 0.75, 0.4)
)""", fmt=EUR, folder=F)
    m.measure("Départs évités", "[Départs attendus 12M] * [Valeur Réduction du turnover]", fmt="#,0", folder=F)
    m.measure("Économies potentielles", "[Coût attendu des départs] * [Valeur Réduction du turnover]", fmt=EUR,
              folder=F)
    m.measure("Couleur risque", """VAR r = [Risque de départ]
RETURN
    SWITCH(TRUE(), ISBLANK(r), BLANK(), r >= 0.5, "#9F1239", r >= 0.25, "#92400E", "#134E4A")""", folder=F, hidden=True)

    F = "4. Talents"
    # Dernière campagne du contexte : on ignore seulement les cases de la 9-Box (pas l'année affichée)
    DERNIERE = ("VAR an = CALCULATE(MAX(Evaluations[Annee]), REMOVEFILTERS(Evaluations[Performance], "
                "Evaluations[OrdrePerformance], Evaluations[Potentiel], Evaluations[OrdrePotentiel], "
                "Evaluations[Profil eNPS]))")
    m.measure("Salariés évalués", f"""{DERNIERE}
RETURN
    CALCULATE(COUNTROWS(Evaluations), Evaluations[Annee] = an)""", fmt="#,0", folder=F)
    m.measure("Part des talents", """DIVIDE(
    [Salariés évalués],
    CALCULATE(
        [Salariés évalués],
        REMOVEFILTERS(Evaluations[Performance], Evaluations[OrdrePerformance], Evaluations[Potentiel], Evaluations[OrdrePotentiel])
    )
)""", fmt=PCT, folder=F)
    m.measure("Part des Étoiles", """CALCULATE(
    [Part des talents],
    Evaluations[Performance] = "Performance élevée",
    Evaluations[Potentiel] = "Potentiel élevé"
)""", fmt=PCT, folder=F)
    m.measure("Case 9-Box", """VAR perf = SELECTEDVALUE(Evaluations[OrdrePerformance])
VAR pot = SELECTEDVALUE(Evaluations[OrdrePotentiel])
VAR libelle =
    SWITCH(
        pot * 10 + perf,
        13, "★ Étoiles",
        12, "Futurs leaders",
        11, "Énigmes",
        23, "Piliers performants",
        22, "Contributeurs clés",
        21, "À accompagner",
        33, "Experts",
        32, "Contributeurs fiables",
        31, "Sous-performance"
    )
VAR n = [Salariés évalués]
RETURN
    IF(
        NOT ISBLANK(perf) && NOT ISBLANK(pot),
        libelle & "  ·  " & FORMAT(COALESCE(n, 0), "#,0") & " (" & FORMAT(COALESCE([Part des talents], 0), "0 %") & ")"
    )""", folder=F)
    m.measure("Couleur 9-Box", """VAR perf = SELECTEDVALUE(Evaluations[OrdrePerformance])
VAR pot = SELECTEDVALUE(Evaluations[OrdrePotentiel])
RETURN
    SWITCH(
        pot * 10 + perf,
        13, "#0F766E", 12, "#115E59", 23, "#115E59",
        11, "#854D0E", 22, "#334155", 33, "#334155",
        21, "#7C2D12", 32, "#7C2D12", 31, "#881337"
    )""", folder=F, hidden=True)
    m.measure("eNPS", f"""{DERNIERE}
VAR total = CALCULATE(COUNTROWS(Evaluations), Evaluations[Annee] = an)
VAR promo = CALCULATE(COUNTROWS(Evaluations), Evaluations[Annee] = an, Evaluations[Recommandation] >= 9)
VAR detr = CALCULATE(COUNTROWS(Evaluations), Evaluations[Annee] = an, Evaluations[Recommandation] <= 6)
RETURN
    IF(total > 0, (promo - detr) / total * 100)""", fmt="+0;-0;0", folder=F)
    m.measure("Engagement moyen", f"""{DERNIERE}
RETURN
    CALCULATE(AVERAGE(Evaluations[NoteEngagement]), Evaluations[Annee] = an)""", fmt='0.00 "/ 5"', folder=F)
    m.measure("Performance moyenne", f"""{DERNIERE}
RETURN
    CALCULATE(AVERAGE(Evaluations[NotePerformance]), Evaluations[Annee] = an)""", fmt='0.00 "/ 5"', folder=F)
    m.measure("Note de performance", "AVERAGE(Evaluations[NotePerformance])", fmt="0.00", folder=F)
    m.measure("Note de potentiel", "AVERAGE(Evaluations[NotePotentiel])", fmt="0.00", folder=F)
    m.measure("Note d'engagement", "AVERAGE(Evaluations[NoteEngagement])", fmt="0.00", folder=F)

    F = "5. Équité & diversité"
    m.measure("Salaire moyen", f"""VAR d = [Date de référence]
RETURN
    AVERAGEX(
        FILTER(
            Employes,
            Employes[Contrat] <> "Alternance"
                && Employes[DateEmbauche] <= d
                && ( ISBLANK(Employes[DateDepart]) || Employes[DateDepart] > d )
        ),
        Employes[SalaireAnnuel]
    )""", fmt=EUR, folder=F)
    m.measure("Masse salariale", f"""VAR d = [Date de référence]
RETURN
    SUMX({ACTIFS.replace(chr(10), chr(10) + '    ')}, Employes[SalaireAnnuel])""", fmt=EUR, folder=F)
    m.measure("Écart salarial H/F", """VAR h = CALCULATE([Salaire moyen], Employes[Genre] = "Homme")
VAR f = CALCULATE([Salaire moyen], Employes[Genre] = "Femme")
RETURN
    DIVIDE(h - f, h)""", fmt=PCT, folder=F)
    m.measure("Écart salarial à niveau égal", """AVERAGEX(
    VALUES(Employes[Niveau]),
    CALCULATE([Écart salarial H/F])
)""", fmt=PCT, folder=F)
    m.measure("% Femmes managers", """DIVIDE(
    CALCULATE([Effectif femmes], Employes[NiveauOrdre] >= 4),
    CALCULATE([Effectif], Employes[NiveauOrdre] >= 4)
)""", fmt=PCT, folder=F)
    m.measure("Objectif femmes managers", "0.4", fmt=PCT, folder=F)
    m.measure("Zéro", "0", fmt=PCT, folder=F, hidden=True)
    m.measure("Cent pour cent", "1", fmt=PCT, folder=F, hidden=True)

    F = "6. Absences & formation"
    m.measure("Jours d'absence", "SUM(Absences[Jours])", fmt="#,0", folder=F)
    m.measure("Absentéisme", """VAR dlast = [Dernière date de données]
VAR jours = CALCULATE(SUM(Calendrier[JourOuvre]), KEEPFILTERS(Calendrier[Date] <= dlast))
RETURN
    DIVIDE([Jours d'absence], [Effectif moyen] * jours)""", fmt=PCT, folder=F)
    m.measure("Heures de formation", "SUM(Formations[Heures])", fmt="#,0", folder=F)
    m.measure("Heures de formation par salarié", """VAR mois = COUNTROWS(FILTER(VALUES(Calendrier[CleAnneeMois]), NOT ISBLANK([Effectif])))
RETURN
    DIVIDE([Heures de formation], [Effectif moyen]) / DIVIDE(mois, 12)""", fmt='0.0 "h / an"', folder=F)
    m.measure("Budget formation", "SUM(Formations[Cout])", fmt=EUR, folder=F)
    m.measure("Satisfaction formation", "AVERAGE(Formations[Satisfaction])", fmt='0.0 "/ 5"', folder=F)
    m.measure("Sessions de formation", "COUNTROWS(Formations)", fmt="#,0", folder=F)

    F = "7. Recrutement"
    m.measure("Postes pourvus", "SUM(Recrutements[Embauches])", fmt="#,0", folder=F)
    m.measure("Délai moyen de recrutement", "AVERAGE(Recrutements[DelaiJours])", fmt='0 "j"', folder=F)
    m.measure("Coût par recrutement", "DIVIDE(SUM(Recrutements[CoutRecrutement]), [Postes pourvus])", fmt=EUR,
              folder=F)
    m.measure("Candidatures", "SUM(Recrutements[Candidats])", fmt="#,0", folder=F)
    m.measure("Taux de conversion", "DIVIDE([Postes pourvus], [Candidatures])", fmt=PCT, folder=F)
    m.measure("Taux d'acceptation des offres", "DIVIDE([Postes pourvus], SUM(Recrutements[Offres]))", fmt=PCT,
              folder=F)
    m.measure("Volume par étape", """SWITCH(
    SELECTEDVALUE('Étapes recrutement'[Ordre]),
    1, SUM(Recrutements[Candidats]),
    2, SUM(Recrutements[Preselectionnes]),
    3, SUM(Recrutements[Entretiens]),
    4, SUM(Recrutements[Offres]),
    5, SUM(Recrutements[Embauches])
)""", fmt="#,0", folder=F)

    F = "8. Fiche salarié"
    m.measure("Salarié", 'SELECTEDVALUE(Employes[NomComplet], "Sélectionnez un salarié")', folder=F)
    m.measure("Poste du salarié", 'SELECTEDVALUE(Employes[Poste], "—")', folder=F)
    m.measure("Département du salarié", 'SELECTEDVALUE(Departements[Departement], "—")', folder=F)
    m.measure("Ancienneté du salarié", "MAX(Employes[Ancienneté])", fmt='0.0 "ans"', folder=F)
    m.measure("Salaire du salarié", "MAX(Employes[SalaireAnnuel])", fmt=EUR, folder=F)
    m.measure("Compa-ratio du salarié", "MAX(Employes[CompaRatio])", fmt="0.00", folder=F)
    m.measure("Statut du salarié", """VAR s = SELECTEDVALUE(Employes[Statut])
VAR motif = SELECTEDVALUE(Employes[MotifDepart])
RETURN
    IF(s = "Parti", "Parti · " & motif, s)""", folder=F)
    tables.insert(0, m)

    # ------------------------------------------------------------------ Écriture
    for t in tables:
        nom_fichier = t.name.replace("/", "_") + ".tmdl"
        with open(os.path.join(defn, "tables", nom_fichier), "w", encoding="utf-8") as f:
            f.write(t.tmdl())

    rels = [
        ("Employes", "DepartementID", "Departements", "DepartementID", True),
        ("Employes", "SiteID", "Sites", "SiteID", True),
        ("Employes", "DateEmbauche", "Calendrier", "Date", False),
        ("Employes", "DateDepart", "Calendrier", "Date", False),
        ("Evaluations", "EmployeID", "Employes", "EmployeID", True),
        ("Evaluations", "DateEvaluation", "Calendrier", "Date", True),
        ("Absences", "EmployeID", "Employes", "EmployeID", True),
        ("Absences", "Date", "Calendrier", "Date", True),
        ("Formations", "EmployeID", "Employes", "EmployeID", True),
        ("Formations", "Date", "Calendrier", "Date", True),
        ("Recrutements", "DepartementID", "Departements", "DepartementID", True),
        ("Recrutements", "SiteID", "Sites", "SiteID", True),
        ("Recrutements", "DatePourvu", "Calendrier", "Date", True),
    ]
    with open(os.path.join(defn, "relationships.tmdl"), "w", encoding="utf-8") as f:
        for ft, fc, tt, tc, actif in rels:
            f.write(f"relationship {tag('rel', ft, fc, tt, tc)}\n")
            if not actif:
                f.write(f"{T1}isActive: false\n")
            f.write(f"{T1}fromColumn: {q(ft)}.{q(fc)}\n{T1}toColumn: {q(tt)}.{q(tc)}\n\n")

    with open(os.path.join(defn, "expressions.tmdl"), "w", encoding="utf-8") as f:
        f.write(f'expression DossierDonnees = "{dossier_donnees}" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]\n')
        f.write(f"{T1}lineageTag: {tag('expr', 'DossierDonnees')}\n\n{T1}annotation PBI_ResultType = Text\n\n")

    with open(os.path.join(defn, "database.tmdl"), "w", encoding="utf-8") as f:
        f.write("database\n\tcompatibilityLevel: 1600\n\n")

    with open(os.path.join(defn, "model.tmdl"), "w", encoding="utf-8") as f:
        f.write("model Model\n\tculture: fr-FR\n\tdefaultPowerBIDataSourceVersion: powerBI_V3\n"
                "\tsourceQueryCulture: fr-FR\n\tdataAccessOptions\n"
                "\t\tlegacyRedirects\n\t\treturnErrorValuesAsNull\n\n"
                "\tannotation __PBI_TimeIntelligenceEnabled = 0\n\n"
                "\tannotation PBI_ProTooling = [\"DevMode\"]\n\n")
        for t in tables:
            f.write(f"ref table {q(t.name)}\n")
        f.write("\n")
    return tables
