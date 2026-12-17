"""Écrit le rapport PBIR de NovaRH : thème, pages, visuels."""
import json
import os
import uuid

SCH = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/"
V_VC, V_PAGE, V_REPORT = "2.4.0", "2.0.0", "3.0.0"
W, H = 1280, 720
M = "_Mesures"

# Palette « Nocturne »
BG, CARD, LINE, TXT, MUTED = "#0B1120", "#131C31", "#25324B", "#E2E8F0", "#94A3B8"
TEAL, VIOLET, CORAL, AMBER, SKY = "#2DD4BF", "#A78BFA", "#FB7185", "#FBBF24", "#38BDF8"


def nid(*parts):
    return uuid.uuid5(uuid.NAMESPACE_URL, "novarh/" + "/".join(parts)).hex[:20]


def L(v):
    if isinstance(v, bool):
        return {"expr": {"Literal": {"Value": "true" if v else "false"}}}
    if isinstance(v, (int, float)):
        return {"expr": {"Literal": {"Value": f"{v}D"}}}
    return {"expr": {"Literal": {"Value": "'" + str(v).replace("'", "''") + "'"}}}


def C(hexa):
    return {"solid": {"color": L(hexa)}}


def mes(nom, entite=M):
    return {"Measure": {"Expression": {"SourceRef": {"Entity": entite}}, "Property": nom}}


def col(table, nom):
    return {"Column": {"Expression": {"SourceRef": {"Entity": table}}, "Property": nom}}


def ref_name(field):
    k = "Measure" if "Measure" in field else "Column"
    return field[k]["Expression"]["SourceRef"]["Entity"] + "." + field[k]["Property"], field[k]["Property"]


def proj(field, display=None):
    qr, native = ref_name(field)
    p = {"field": field, "queryRef": qr, "nativeQueryRef": native}
    if display:
        p["displayName"] = display
    return p


class Page:
    def __init__(self, name, titre, sous_titre, hidden=False):
        self.name, self.titre, self.sous_titre, self.hidden = name, titre, sous_titre, hidden
        self.visuals, self.z = [], 0
        self.binding, self.filters = None, None

    def add(self, vtype, x, y, w, h, roles=None, titre=None, objects=None, container=None, sort=None, name=None):
        self.z += 1
        visual = {"visualType": vtype}
        if roles:
            visual["query"] = {"queryState": {r: {"projections": [proj(*f) if isinstance(f, tuple) else proj(f)
                                                                   for f in fs]} for r, fs in roles.items()}}
            if sort:
                field, direction = sort
                visual["query"]["sortDefinition"] = {"sort": [{"field": field, "direction": direction}],
                                                     "isDefaultSort": True}
        if objects:
            if vtype == "actionButton":
                # les boutons ont des états (par défaut, survol, pressé) : on cible l'état par défaut
                # « show » se déclare sans sélecteur, le reste sur l'état « default »
                for cle in ("icon", "text", "fill", "outline"):
                    nouvelles = []
                    for entree in objects.get(cle, []):
                        props = dict(entree["properties"])
                        if "show" in props:
                            nouvelles.append({"properties": {"show": props.pop("show")}})
                        if props:
                            nouvelles.append({"properties": props, "selector": {"id": "default"}})
                    if cle in objects:
                        objects[cle] = nouvelles
            visual["objects"] = objects
        vco = dict(container or {})
        if titre is not None:
            vco.setdefault("title", [{"properties": {"show": L(True), "text": L(titre)}}])
        if vco:
            visual["visualContainerObjects"] = vco
        visual["drillFilterOtherVisuals"] = True
        v = {"$schema": f"{SCH}visualContainer/{V_VC}/schema.json",
             "name": name or nid(self.name, str(self.z)),
             "position": {"x": x, "y": y, "z": self.z * 100, "width": w, "height": h, "tabOrder": self.z * 100},
             "visual": visual}
        self.visuals.append(v)
        return v

    # -------- briques réutilisables
    def entete(self, pages):
        self.add("textbox", 14, 2, 540, 82, objects={"general": [{"properties": {"paragraphs": [
            {"textRuns": [{"value": "NOVA INDUSTRIES · PEOPLE ANALYTICS",
                           "textStyle": {"fontFamily": "Segoe UI Semibold", "fontSize": "8pt", "color": TEAL}}]},
            {"textRuns": [{"value": self.titre,
                           "textStyle": {"fontFamily": "Segoe UI Semibold", "fontSize": "18pt", "color": "#F8FAFC"}}]},
            {"textRuns": [{"value": self.sous_titre,
                           "textStyle": {"fontFamily": "Segoe UI", "fontSize": "9pt", "color": MUTED}}]},
        ]}}]}, container={"background": [{"properties": {"show": L(False)}}],
                         "border": [{"properties": {"show": L(False)}}]})
        nav = [p for p in pages if not p.hidden]
        bw, gap = 104, 6
        x0 = W - 20 - len(nav) * (bw + gap) + gap
        for i, p in enumerate(nav):
            actif = p.name == self.name
            self.add("actionButton", x0 + i * (bw + gap), 22, bw, 34, objects={
                "icon": [{"properties": {"show": L(False)}}],
                "text": [{"properties": {"show": L(True), "text": L(p.court), "fontColor": C(BG if actif else TXT),
                                         "fontSize": L(9), "fontFamily": L("Segoe UI Semibold")}}],
                "fill": [{"properties": {"show": L(True), "fillColor": C(TEAL if actif else CARD),
                                         "transparency": L(0)}}],
                "outline": [{"properties": {"show": L(True), "lineColor": C(TEAL if actif else LINE),
                                            "roundEdge": L(10)}}],
            }, container={"visualLink": [{"properties": {"show": L(True), "type": L("PageNavigation"),
                                                          "navigationSection": L(p.name)}}],
                          "background": [{"properties": {"show": L(False)}}],
                          "border": [{"properties": {"show": L(False)}}]})

    def slicer(self, x, y, w, field, titre, mode="Dropdown", h=56):
        objs = {"data": [{"properties": {"mode": L(mode)}}],
                "header": [{"properties": {"show": L(True), "text": L(titre), "fontColor": C(MUTED),
                                           "textSize": L(8)}}],
                "items": [{"properties": {"fontColor": C(TXT), "background": C(CARD), "textSize": L(10)}}]}
        return self.add("slicer", x, y, w, h, roles={"Values": [field]}, objects=objs)

    def kpis(self, y, liste, h=92):
        n = len(liste)
        w = (W - 40 - (n - 1) * 12) / n
        couleurs = [TEAL, VIOLET, CORAL, AMBER, SKY, "#F472B6"]
        for i, (mesure, libelle) in enumerate(liste):
            self.add("card", round(20 + i * (w + 12)), y, round(w), h, roles={"Values": [(mes(mesure), libelle)]},
                     objects={"labels": [{"properties": {"color": C("#F8FAFC"), "fontSize": L(22),
                                                         "fontFamily": L("Segoe UI Semibold")}}],
                              "categoryLabels": [{"properties": {"show": L(True), "color": C(MUTED),
                                                                 "fontSize": L(9)}}]},
                     container={"title": [{"properties": {"show": L(False)}}],
                                "border": [{"properties": {"show": L(True), "color": C(couleurs[i % 6]),
                                                           "radius": L(14)}}],
                                "background": [{"properties": {"show": L(True), "color": C(CARD),
                                                               "transparency": L(0)}}]})

    def page_json(self):
        p = {"$schema": f"{SCH}page/{V_PAGE}/schema.json", "name": self.name, "displayName": self.titre,
             "displayOption": "FitToPage", "height": H, "width": W}
        if self.hidden:
            p["visibility"] = "HiddenInViewMode"
        if self.binding:
            p["pageBinding"] = self.binding
        if self.filters:
            p["filterConfig"] = {"filters": self.filters}
        return p


def couleur_par_mesure(mesure, cible, prop="backColor", obj="values"):
    """Mise en forme conditionnelle « valeur du champ » : la couleur vient d'une mesure."""
    return {obj: [{"properties": {prop: {"solid": {"color": {"expr": mes(mesure)}}}},
                   "selector": {"data": [{"dataViewWildcard": {"matchingOption": 1}}], "metadata": cible}}]}


def couleurs_series(liste):
    return [{"properties": {"fill": C(c)}, "selector": {"metadata": m}} for m, c in liste]


def axes(legende=True):
    o = {"valueAxis": [{"properties": {"show": L(True), "showAxisTitle": L(False), "gridlineShow": L(True)}}],
         "categoryAxis": [{"properties": {"show": L(True), "showAxisTitle": L(False)}}]}
    if legende:
        o["legend"] = [{"properties": {"show": L(True), "position": L("Top"), "showTitle": L(False)}}]
    return o


def construire_pages():
    P = [
        Page("p1_synthese", "Vue d'ensemble", "Effectifs, mouvements et climat social en un coup d'œil"),
        Page("p2_attrition", "Attrition", "Qui part, quand, et pourquoi ?"),
        Page("p3_prediction", "Prédiction & rétention",
             "Score de risque de départ à 12 mois et simulateur d'économies"),
        Page("p4_talents", "Talents & performance", "Matrice 9-Box, engagement et eNPS"),
        Page("p5_equite", "Équité & diversité", "Parité, écart salarial et pyramide des âges"),
        Page("p6_recrutement", "Recrutement & formation", "Efficacité du recrutement et développement des compétences"),
        Page("p7_fiche", "Fiche salarié", "Vue détaillée — accessible par clic droit › Extraire", hidden=True),
    ]
    courts = ["Synthèse", "Attrition", "Prédiction", "Talents", "Équité", "Recrutement", "Fiche"]
    for p, c in zip(P, courts):
        p.court = c
    p1, p2, p3, p4, p5, p6, p7 = P
    for p in P:
        p.entete(P)

    annee, direction, site, niveau = (col("Calendrier", "Année"), col("Departements", "Direction"),
                                      col("Sites", "Site"), col("Employes", "Niveau"))

    def filtres(page, champs):
        w = (W - 40 - (len(champs) - 1) * 12) / len(champs)
        for i, (f, t) in enumerate(champs):
            page.slicer(round(20 + i * (w + 12)), 84, round(w), f, t)

    standard = [(annee, "Année"), (direction, "Direction"), (site, "Site"), (niveau, "Niveau")]
    mois = col("Calendrier", "Année-Mois")
    dept = col("Departements", "Departement")

    # ================================================================ 1. Synthèse
    filtres(p1, standard)
    p1.kpis(152, [("Effectif", "Effectif"), ("Turnover 12M", "Turnover 12 mois"),
                  ("Évolution turnover (pts)", "Turnover vs N-1"), ("Ancienneté moyenne", "Ancienneté moyenne"),
                  ("% Femmes", "Part de femmes"), ("Absentéisme", "Absentéisme")])
    p1.add("lineChart", 20, 256, 610, 220, roles={"Category": [mois], "Y": [(mes("Effectif"), "Effectif")]},
           titre="Évolution de l'effectif", sort=(mois, "Ascending"),
           objects={**axes(False), "dataPoint": couleurs_series([("_Mesures.Effectif", TEAL)]),
                    "lineStyles": [{"properties": {"strokeWidth": L(3)}}]})
    p1.add("columnChart", 642, 256, 618, 220,
           roles={"Category": [mois], "Y": [(mes("Embauches"), "Embauches"), (mes("Départs (négatif)"), "Départs")]},
           titre="Flux mensuels : embauches vs départs", sort=(mois, "Ascending"),
           objects={**axes(), "dataPoint": couleurs_series([("_Mesures.Embauches", TEAL),
                                                            ("_Mesures.Départs (négatif)", CORAL)])})
    p1.add("barChart", 20, 488, 410, 220, roles={"Category": [dept], "Y": [(mes("Effectif"), "Effectif")]},
           titre="Effectif par département", sort=(mes("Effectif"), "Descending"),
           objects={**axes(False), "dataPoint": couleurs_series([("_Mesures.Effectif", VIOLET)]),
                    "labels": [{"properties": {"show": L(True)}}]})
    p1.add("donutChart", 442, 488, 300, 220,
           roles={"Category": [col("Employes", "Contrat")], "Y": [(mes("Effectif"), "Effectif")]},
           titre="Types de contrat",
           objects={"legend": [{"properties": {"show": L(True), "position": L("Bottom")}}],
                    "labels": [{"properties": {"show": L(True), "labelStyle": L("Percent of total")}}]})
    p1.add("clusteredColumnChart", 754, 488, 506, 220,
           roles={"Category": [site], "Y": [(mes("Effectif"), "Effectif")]},
           titre="Effectif par site", sort=(mes("Effectif"), "Descending"),
           objects={**axes(False), "dataPoint": couleurs_series([("_Mesures.Effectif", SKY)]),
                    "labels": [{"properties": {"show": L(True)}}]})

    # ================================================================ 2. Attrition
    filtres(p2, standard)
    p2.kpis(152, [("Départs 12M", "Départs (12 mois)"), ("Turnover 12M", "Turnover 12 mois"),
                  ("Turnover volontaire 12M", "Turnover volontaire"), ("% Départs avant 1 an", "Départs < 1 an"),
                  ("Effectif moyen 12M", "Effectif moyen (12 mois)")])
    p2.add("lineChart", 20, 256, 610, 220,
           roles={"Category": [mois], "Y": [(mes("Turnover 12M"), "Turnover total"),
                                            (mes("Turnover volontaire 12M"), "Turnover volontaire")]},
           titre="Turnover glissant sur 12 mois — la « grande démission » de 2021-2022", sort=(mois, "Ascending"),
           objects={**axes(), "dataPoint": couleurs_series([("_Mesures.Turnover 12M", CORAL),
                                                            ("_Mesures.Turnover volontaire 12M", AMBER)])})
    p2.add("scatterChart", 642, 256, 618, 220,
           roles={"Category": [dept], "X": [(mes("Engagement moyen"), "Engagement")],
                  "Y": [(mes("Turnover 12M"), "Turnover 12 mois")], "Size": [(mes("Effectif"), "Effectif")]},
           titre="Engagement vs turnover par département (taille = effectif)",
           objects={**axes(False), "categoryLabels": [{"properties": {"show": L(True)}}],
                    "dataPoint": [{"properties": {"fill": {"solid": {"color": {"expr": mes("Couleur turnover")}}}},
                                   "selector": {"data": [{"dataViewWildcard": {"matchingOption": 1}}]}}]})
    p2.add("barChart", 20, 488, 410, 220, roles={"Category": [dept], "Y": [(mes("Turnover 12M"), "Turnover 12 mois")]},
           titre="Turnover 12 mois par département", sort=(mes("Turnover 12M"), "Descending"),
           objects={**axes(False), "labels": [{"properties": {"show": L(True)}}],
                    "dataPoint": [{"properties": {"fill": {"solid": {"color": {"expr": mes("Couleur turnover")}}}},
                                   "selector": {"data": [{"dataViewWildcard": {"matchingOption": 1}}]}}]})
    p2.add("clusteredColumnChart", 442, 488, 400, 220,
           roles={"Category": [col("Employes", "Tranche d'ancienneté")], "Y": [(mes("Départs 12M"), "Départs")]},
           titre="Départs (12 mois) selon l'ancienneté au départ",
           objects={**axes(False), "dataPoint": couleurs_series([("_Mesures.Départs 12M", VIOLET)]),
                    "labels": [{"properties": {"show": L(True)}}]})
    p2.add("donutChart", 854, 488, 406, 220,
           roles={"Category": [col("Employes", "MotifDepart")], "Y": [(mes("Départs 12M"), "Départs")]},
           titre="Motifs de départ (12 mois)",
           objects={"legend": [{"properties": {"show": L(True), "position": L("Right")}}],
                    "labels": [{"properties": {"show": L(True), "labelStyle": L("Percent of total")}}]})

    # ================================================================ 3. Prédiction & rétention
    filtres(p3, [(direction, "Direction"), (site, "Site"), (niveau, "Niveau")])
    p3.slicer(20 + 3 * 316, 84, 292, col("Réduction du turnover", "Réduction du turnover"),
              "Simulateur : réduction du turnover visée", mode="Single")
    # (les 3 filtres occupent 3/4 de la largeur : on les recale)
    for i, v in enumerate([v for v in p3.visuals if v["visual"]["visualType"] == "slicer"][:3]):
        v["position"].update({"x": 20 + i * 316, "width": 304})
    p3.kpis(152, [("Départs attendus 12M", "Départs attendus (12 mois)"),
                  ("Salariés à risque élevé", "Salariés à risque élevé"),
                  ("Coût attendu des départs", "Coût attendu des départs"),
                  ("Départs évités", "Départs évités (simulation)"),
                  ("Économies potentielles", "Économies potentielles")])
    nom = col("Employes", "NomComplet")
    p3.add("tableEx", 20, 256, 560, 452,
           roles={"Values": [(nom, "Salarié"), (dept, "Département"),
                             (col("Employes", "Engagement"), "Engagement"),
                             (col("Employes", "CompaRatio"), "Compa-ratio"),
                             (mes("Risque de départ"), "Risque 12 mois")]},
           titre="Salariés prioritaires — clic droit › Extraire › Fiche salarié",
           sort=(mes("Risque de départ"), "Descending"),
           objects={**couleur_par_mesure("Couleur risque", "_Mesures.Risque de départ"),
                    "total": [{"properties": {"totals": L(False)}}]})
    p3.add("decompositionTreeVisual", 592, 256, 668, 170,
           roles={"Analyze": [(mes("Salariés à risque élevé"), "Salariés à risque élevé")],
                  "ExplainBy": [direction, dept, site, niveau, col("Employes", "Tranche d'ancienneté"),
                                col("Employes", "Télétravail")]},
           titre="Où se concentre le risque ? (cliquez sur + pour explorer)")
    p3.add("keyDriversVisual", 592, 438, 668, 270,
           roles={"Target": [col("Employes", "Statut")],
                  "ExplainBy": [col("Employes", "Engagement"), col("Employes", "CompaRatio"),
                                col("Employes", "Télétravail"), col("Employes", "HeuresSupMois"),
                                col("Employes", "DistanceKm"), col("Employes", "Contrat"), dept]},
           titre="Facteurs d'influence : qu'est-ce qui fait partir les salariés ?")

    # ================================================================ 4. Talents
    filtres(p4, [(annee, "Année d'évaluation"), (direction, "Direction"), (site, "Site"), (niveau, "Niveau")])
    p4.kpis(152, [("Salariés évalués", "Salariés évalués"), ("eNPS", "eNPS"),
                  ("Engagement moyen", "Engagement moyen"), ("Performance moyenne", "Performance moyenne"),
                  ("Part des Étoiles", "Part des « Étoiles »")])
    p4.add("pivotTable", 20, 256, 820, 452,
           roles={"Rows": [col("Evaluations", "Potentiel")], "Columns": [col("Evaluations", "Performance")],
                  "Values": [(mes("Case 9-Box"), "Talents")]},
           titre="Matrice 9-Box — potentiel × performance (dernière campagne)",
           objects={**couleur_par_mesure("Couleur 9-Box", "_Mesures.Case 9-Box"),
                    "subTotals": [{"properties": {"rowSubtotals": L(False), "columnSubtotals": L(False)}}],
                    "grid": [{"properties": {"rowPadding": L(34),"outlineColor": C(BG), "gridVertical": L(True),
                                             "gridVerticalColor": C(BG), "gridVerticalWeight": L(4),
                                             "gridHorizontal": L(True), "gridHorizontalColor": C(BG),
                                             "gridHorizontalWeight": L(4)}}],
                    "values": couleur_par_mesure("Couleur 9-Box", "_Mesures.Case 9-Box")["values"] + [
                        {"properties": {"fontSize": L(10), "fontColorPrimary": C("#F8FAFC")}}],
                    "columnHeaders": [{"properties": {"fontSize": L(10), "alignment": L("Center")}}],
                    "rowHeaders": [{"properties": {"fontSize": L(10)}}]})
    p4.add("lineChart", 852, 256, 408, 220,
           roles={"Category": [col("Calendrier", "Année")], "Y": [(mes("eNPS"), "eNPS")]},
           titre="eNPS par campagne annuelle", sort=(col("Calendrier", "Année"), "Ascending"),
           objects={**axes(False), "dataPoint": couleurs_series([("_Mesures.eNPS", AMBER)]),
                    "labels": [{"properties": {"show": L(True)}}],
                    "lineStyles": [{"properties": {"strokeWidth": L(3), "showMarker": L(True)}}]})
    p4.add("barChart", 852, 488, 408, 220,
           roles={"Category": [dept], "Y": [(mes("Engagement moyen"), "Engagement")]},
           titre="Engagement moyen par département", sort=(mes("Engagement moyen"), "Descending"),
           objects={**axes(False), "dataPoint": couleurs_series([("_Mesures.Engagement moyen", TEAL)]),
                    "labels": [{"properties": {"show": L(True)}}]})

    # ================================================================ 5. Équité
    filtres(p5, [(annee, "Année"), (direction, "Direction"), (site, "Site")])
    p5.kpis(152, [("% Femmes", "Part de femmes"), ("% Femmes managers", "Femmes managers & directrices"),
                  ("Écart salarial H/F", "Écart salarial brut H/F"),
                  ("Écart salarial à niveau égal", "Écart à niveau égal"), ("Âge moyen", "Âge moyen")])
    genre = col("Employes", "Genre")
    p5.add("barChart", 20, 256, 410, 452,
           roles={"Category": [col("Employes", "Tranche d'âge")], "Series": [genre],
                  "Y": [(mes("Effectif pyramide"), "Effectif")]},
           titre="Pyramide des âges (hommes ◄ | ► femmes)",
           objects={**axes(), "dataPoint": [{"properties": {"fill": C(SKY)}, "selector": {"data": [{"scopeId": {
               "Comparison": {"ComparisonKind": 0, "Left": col("Employes", "Genre"),
                              "Right": {"Literal": {"Value": "'Homme'"}}}}}]}},
                                            {"properties": {"fill": C(VIOLET)}, "selector": {"data": [{"scopeId": {
               "Comparison": {"ComparisonKind": 0, "Left": col("Employes", "Genre"),
                              "Right": {"Literal": {"Value": "'Femme'"}}}}}]}}]})
    p5.add("clusteredColumnChart", 442, 256, 818, 220,
           roles={"Category": [niveau], "Series": [genre], "Y": [(mes("Salaire moyen"), "Salaire moyen")]},
           titre="Salaire moyen par niveau et par genre",
           objects={**axes(), "labels": [{"properties": {"show": L(True), "labelDisplayUnits": L(1000)}}]})
    p5.add("clusteredColumnChart", 442, 488, 404, 220,
           roles={"Category": [niveau], "Y": [(mes("% Femmes"), "Part de femmes")]},
           titre="Part de femmes par niveau : le plafond de verre",
           objects={**axes(False), "dataPoint": couleurs_series([("_Mesures.% Femmes", VIOLET)]),
                    "labels": [{"properties": {"show": L(True)}}]})
    p5.add("gauge", 858, 488, 402, 220,
           roles={"Y": [(mes("% Femmes managers"), "Femmes managers")], "MinValue": [mes("Zéro")],
                  "MaxValue": [mes("Cent pour cent")], "TargetValue": [(mes("Objectif femmes managers"), "Objectif")]},
           titre="Femmes managers vs objectif 40 %",
           objects={"dataPoint": [{"properties": {"fill": C(VIOLET), "target": C(AMBER)}}]})

    # ================================================================ 6. Recrutement & formation
    filtres(p6, [(annee, "Année"), (direction, "Direction"), (site, "Site")])
    p6.kpis(152, [("Postes pourvus", "Postes pourvus"), ("Délai moyen de recrutement", "Délai moyen de recrutement"),
                  ("Coût par recrutement", "Coût par recrutement"),
                  ("Taux d'acceptation des offres", "Taux d'acceptation des offres"),
                  ("Heures de formation par salarié", "Formation par salarié")])
    source = col("Recrutements", "Source")
    p6.add("funnel", 20, 256, 410, 452,
           roles={"Category": [col("Étapes recrutement", "Étape")], "Y": [(mes("Volume par étape"), "Volume")]},
           titre="Entonnoir de recrutement",
           objects={"dataPoint": [{"properties": {"fill": C(TEAL)}}],
                    "labels": [{"properties": {"show": L(True)}}],
                    "percentBarLabel": [{"properties": {"show": L(True)}}]})
    p6.add("barChart", 442, 256, 404, 220,
           roles={"Category": [source], "Y": [(mes("Délai moyen de recrutement"), "Délai (jours)")]},
           titre="Délai moyen de recrutement par source", sort=(mes("Délai moyen de recrutement"), "Ascending"),
           objects={**axes(False), "dataPoint": couleurs_series([("_Mesures.Délai moyen de recrutement", SKY)]),
                    "labels": [{"properties": {"show": L(True)}}]})
    p6.add("barChart", 858, 256, 402, 220,
           roles={"Category": [source], "Y": [(mes("Coût par recrutement"), "Coût")]},
           titre="Coût par recrutement selon la source", sort=(mes("Coût par recrutement"), "Ascending"),
           objects={**axes(False), "dataPoint": couleurs_series([("_Mesures.Coût par recrutement", AMBER)]),
                    "labels": [{"properties": {"show": L(True)}}]})
    p6.add("columnChart", 442, 488, 404, 220,
           roles={"Category": [col("Calendrier", "Année")], "Series": [col("Formations", "Categorie")],
                  "Y": [(mes("Heures de formation"), "Heures")]},
           titre="Heures de formation par année et par thème", sort=(col("Calendrier", "Année"), "Ascending"),
           objects=axes())
    p6.add("tableEx", 858, 488, 402, 220,
           roles={"Values": [(col("Formations", "Formation"), "Formation"),
                             (mes("Sessions de formation"), "Sessions"),
                             (mes("Satisfaction formation"), "Satisfaction")]},
           titre="Catalogue : formations les plus suivies", sort=(mes("Sessions de formation"), "Descending"))

    # ================================================================ 7. Fiche salarié (extraction)
    filtre = nid("p7", "filtre")
    p7.filters = [{"name": filtre, "field": col("Employes", "NomComplet"), "type": "Categorical",
                   "howCreated": "Drillthrough"}]
    p7.binding = {"name": nid("p7", "binding"), "type": "Drillthrough", "referenceScope": "Default",
                  "parameters": [{"name": nid("p7", "param"), "boundFilter": filtre,
                                  "fieldExpr": col("Employes", "NomComplet")}]}
    p7.add("actionButton", 20, 84, 140, 36, objects={
        "icon": [{"properties": {"shapeType": L("back"), "lineColor": C(TEAL)}}],
        "text": [{"properties": {"show": L(True), "text": L("Retour"), "fontColor": C(TXT), "fontSize": L(10)}}],
        "fill": [{"properties": {"show": L(True), "fillColor": C(CARD), "transparency": L(0)}}],
        "outline": [{"properties": {"show": L(True), "lineColor": C(TEAL), "roundEdge": L(10)}}]},
           container={"visualLink": [{"properties": {"show": L(True), "type": L("Back")}}],
                      "background": [{"properties": {"show": L(False)}}],
                      "border": [{"properties": {"show": L(False)}}]})
    p7.kpis(132, [("Salarié", "Salarié"), ("Poste du salarié", "Poste"), ("Département du salarié", "Département"),
                  ("Statut du salarié", "Statut")], h=84)
    p7.kpis(228, [("Ancienneté du salarié", "Ancienneté"), ("Salaire du salarié", "Salaire annuel brut"),
                  ("Compa-ratio du salarié", "Compa-ratio (salaire / marché)"),
                  ("Risque de départ", "Risque de départ à 12 mois")], h=84)
    for v in p7.visuals:
        if v["visual"]["visualType"] == "card" and v["position"]["y"] == 132:
            v["visual"]["objects"]["labels"][0]["properties"]["fontSize"] = L(14)
    p7.add("lineChart", 20, 324, 610, 384,
           roles={"Category": [col("Evaluations", "Annee")],
                  "Y": [(mes("Note de performance"), "Performance"), (mes("Note de potentiel"), "Potentiel"),
                        (mes("Note d'engagement"), "Engagement")]},
           titre="Trajectoire annuelle (notes sur 5)", sort=(col("Evaluations", "Annee"), "Ascending"),
           objects={**axes(), "dataPoint": couleurs_series([("_Mesures.Note de performance", TEAL),
                                                            ("_Mesures.Note de potentiel", VIOLET),
                                                            ("_Mesures.Note d'engagement", AMBER)]),
                    "lineStyles": [{"properties": {"strokeWidth": L(3), "showMarker": L(True)}}]})
    p7.add("tableEx", 642, 324, 618, 220,
           roles={"Values": [(col("Formations", "Date"), "Date"), (col("Formations", "Formation"), "Formation"),
                             (mes("Heures de formation"), "Heures")]},
           titre="Parcours de formation", sort=(col("Formations", "Date"), "Descending"))
    p7.add("barChart", 642, 556, 618, 152,
           roles={"Category": [col("Absences", "TypeAbsence")], "Y": [(mes("Jours d'absence"), "Jours")]},
           titre="Absences par motif (jours)", sort=(mes("Jours d'absence"), "Descending"),
           objects={**axes(False), "dataPoint": couleurs_series([("_Mesures.Jours d'absence", CORAL)]),
                    "labels": [{"properties": {"show": L(True)}}]})
    return P


THEME = {
    "name": "Nova RH Nocturne",
    "dataColors": [TEAL, VIOLET, CORAL, AMBER, SKY, "#F472B6", "#34D399", "#F97316", "#818CF8", "#94A3B8"],
    "background": CARD, "foreground": TXT, "tableAccent": TEAL,
    "good": "#34D399", "bad": CORAL, "neutral": AMBER, "maximum": TEAL, "center": AMBER, "minimum": CORAL,
    "textClasses": {
        "callout": {"fontSize": 22, "fontFace": "Segoe UI Semibold", "color": "#F8FAFC"},
        "title": {"fontSize": 11, "fontFace": "Segoe UI Semibold", "color": TXT},
        "header": {"fontSize": 11, "fontFace": "Segoe UI Semibold", "color": TXT},
        "label": {"fontSize": 9, "fontFace": "Segoe UI", "color": MUTED},
    },
    "visualStyles": {
        "*": {"*": {
            "background": [{"show": True, "color": {"solid": {"color": CARD}}, "transparency": 0}],
            "border": [{"show": True, "color": {"solid": {"color": LINE}}, "radius": 14}],
            "title": [{"show": True, "fontColor": {"solid": {"color": TXT}}, "fontSize": 11,
                       "fontFamily": "Segoe UI Semibold"}],
            "visualHeader": [{"show": True, "background": {"solid": {"color": CARD}},
                              "foreground": {"solid": {"color": MUTED}}, "border": {"solid": {"color": CARD}}}],
            "padding": [{"top": 8, "bottom": 8, "left": 12, "right": 12}],
            "categoryAxis": [{"labelColor": {"solid": {"color": MUTED}}, "titleColor": {"solid": {"color": MUTED}},
                              "fontSize": 9, "gridlineShow": False}],
            "valueAxis": [{"labelColor": {"solid": {"color": MUTED}}, "titleColor": {"solid": {"color": MUTED}},
                           "fontSize": 9, "gridlineColor": {"solid": {"color": LINE}}, "gridlineStyle": "dotted"}],
            "legend": [{"labelColor": {"solid": {"color": "#CBD5E1"}}, "fontSize": 9}],
            "labels": [{"color": {"solid": {"color": TXT}}, "fontSize": 9}],
            "categoryLabels": [{"color": {"solid": {"color": MUTED}}}],
            "outspacePane": [{"backgroundColor": {"solid": {"color": BG}}, "foregroundColor": {"solid": {"color": TXT}},
                              "borderColor": {"solid": {"color": LINE}}, "titleSize": 12,
                              "searchTextSize": 10, "headerSize": 10, "checkboxAndApplyColor": {"solid": {"color": TEAL}},
                              "inputBoxColor": {"solid": {"color": CARD}}}],
            "filterCard": [{"$id": "Applied", "backgroundColor": {"solid": {"color": CARD}},
                            "foregroundColor": {"solid": {"color": TXT}}, "borderColor": {"solid": {"color": TEAL}},
                            "inputBoxColor": {"solid": {"color": BG}}},
                           {"$id": "Available", "backgroundColor": {"solid": {"color": CARD}},
                            "foregroundColor": {"solid": {"color": TXT}}, "borderColor": {"solid": {"color": LINE}},
                            "inputBoxColor": {"solid": {"color": BG}}}],
        }},
        "page": {"*": {"background": [{"color": {"solid": {"color": BG}}, "transparency": 0}],
                       "outspace": [{"color": {"solid": {"color": "#060A14"}}, "transparency": 0}]}},
        "tableEx": {"*": {
            "grid": [{"gridHorizontal": True, "gridHorizontalColor": {"solid": {"color": LINE}},
                      "gridVertical": False, "outlineColor": {"solid": {"color": LINE}}, "rowPadding": 4}],
            "columnHeaders": [{"fontColor": {"solid": {"color": TEAL}}, "backColor": {"solid": {"color": CARD}},
                               "fontFamily": "Segoe UI Semibold"}],
            "values": [{"fontColorPrimary": {"solid": {"color": "#CBD5E1"}}, "backColorPrimary": {"solid": {"color": CARD}},
                        "fontColorSecondary": {"solid": {"color": "#CBD5E1"}},
                        "backColorSecondary": {"solid": {"color": "#18233A"}}}],
            "total": [{"fontColor": {"solid": {"color": TXT}}, "backColor": {"solid": {"color": BG}}}]}},
        "pivotTable": {"*": {
            "columnHeaders": [{"fontColor": {"solid": {"color": TEAL}}, "backColor": {"solid": {"color": CARD}},
                               "fontFamily": "Segoe UI Semibold"}],
            "rowHeaders": [{"fontColor": {"solid": {"color": TEAL}}, "backColor": {"solid": {"color": CARD}},
                            "fontFamily": "Segoe UI Semibold"}],
            "values": [{"fontColorPrimary": {"solid": {"color": TXT}}, "backColorPrimary": {"solid": {"color": CARD}},
                        "fontColorSecondary": {"solid": {"color": TXT}}, "backColorSecondary": {"solid": {"color": CARD}}}]}},
        "slicer": {"*": {
            "items": [{"fontColor": {"solid": {"color": TXT}}, "background": {"solid": {"color": CARD}}}],
            "header": [{"fontColor": {"solid": {"color": MUTED}}}],
            "title": [{"show": False}]}},
        "card": {"*": {"title": [{"show": False}]}},
        "textbox": {"*": {"background": [{"show": False}], "border": [{"show": False}],
                          "visualHeader": [{"show": False}], "title": [{"show": False}]}},
        "actionButton": {"*": {"background": [{"show": False}], "border": [{"show": False}],
                               "visualHeader": [{"show": False}], "title": [{"show": False}]}},
        "decompositionTreeVisual": {"*": {
            "tree": [{"barsPerLevel": 6}],
            "dataBars": [{"positiveColor": {"solid": {"color": CORAL}}}]}},
    },
}


def ecrire_json(chemin, data):
    os.makedirs(os.path.dirname(chemin), exist_ok=True)
    with open(chemin, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def construire_rapport(racine, chemin_modele):
    pages = construire_pages()
    d = os.path.join(racine, "definition")
    ecrire_json(os.path.join(racine, "definition.pbir"), {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definitionProperties/2.0.0/schema.json",
        "version": "4.0", "datasetReference": {"byPath": {"path": chemin_modele}}})
    ecrire_json(os.path.join(d, "version.json"),
                {"$schema": f"{SCH}versionMetadata/1.0.0/schema.json", "version": "2.0.0"})
    theme_nom = "NovaRH_Nocturne.json"
    ecrire_json(os.path.join(racine, "StaticResources", "RegisteredResources", theme_nom), THEME)
    ecrire_json(os.path.join(d, "report.json"), {
        "$schema": f"{SCH}report/{V_REPORT}/schema.json",
        "themeCollection": {"customTheme": {"name": theme_nom, "type": "RegisteredResources",
                                            "reportVersionAtImport": {"visual": V_VC, "page": V_PAGE,
                                                                      "report": V_REPORT}}},
        "resourcePackages": [{"name": "RegisteredResources", "type": "RegisteredResources",
                              "items": [{"name": theme_nom, "path": theme_nom, "type": "CustomTheme"}]}],
        "settings": {"useStylableVisualContainerHeader": True, "defaultDrillFilterOtherVisuals": True,
                     "allowChangeFilterTypes": True, "useEnhancedTooltips": True},
    })
    ecrire_json(os.path.join(d, "pages", "pages.json"), {
        "$schema": f"{SCH}pagesMetadata/1.0.0/schema.json",
        "pageOrder": [p.name for p in pages], "activePageName": pages[0].name})
    for p in pages:
        ecrire_json(os.path.join(d, "pages", p.name, "page.json"), p.page_json())
        for v in p.visuals:
            ecrire_json(os.path.join(d, "pages", p.name, "visuals", v["name"], "visual.json"), v)
    return pages
