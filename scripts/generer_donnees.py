"""Génère un jeu de données RH fictif mais réaliste pour Nova Industries.

Simulation mensuelle de janvier 2018 à novembre 2026 : les départs dépendent
réellement de l'engagement, du compa-ratio, de l'ancienneté et du télétravail,
pour que les analyses du rapport révèlent de vraies tendances.
"""
import csv
import math
import os
import random
import sys
from datetime import date, timedelta

random.seed(2026)
OUT = sys.argv[1] if len(sys.argv) > 1 else "data"
os.makedirs(OUT, exist_ok=True)

DEBUT = date(2018, 1, 1)
FIN = date(2026, 11, 30)

PRENOMS_F = ["Camille", "Léa", "Manon", "Chloé", "Emma", "Inès", "Sarah", "Julie", "Laura", "Clara",
             "Pauline", "Marie", "Lucie", "Anaïs", "Élodie", "Amandine", "Fatou", "Aïcha", "Yasmine", "Nadia",
             "Sophie", "Charlotte", "Mathilde", "Océane", "Margaux", "Aminata", "Lina", "Zoé", "Jeanne", "Alice"]
PRENOMS_H = ["Lucas", "Hugo", "Thomas", "Nicolas", "Julien", "Maxime", "Antoine", "Alexandre", "Kevin", "Romain",
             "Mehdi", "Karim", "Moussa", "Ibrahima", "Théo", "Louis", "Arthur", "Paul", "Mathis", "Nathan",
             "Pierre", "Quentin", "Yanis", "Bilal", "Adrien", "Florian", "Mamadou", "Samuel", "Victor", "Gabriel"]
NOMS = ["Martin", "Bernard", "Dubois", "Thomas", "Robert", "Richard", "Petit", "Durand", "Leroy", "Moreau",
        "Simon", "Laurent", "Lefebvre", "Michel", "Garcia", "David", "Bertrand", "Roux", "Vincent", "Fournier",
        "Morel", "Girard", "Andre", "Mercier", "Dupont", "Lambert", "Bonnet", "Francois", "Martinez", "Diallo",
        "Ndiaye", "Traoré", "Benali", "Haddad", "Nguyen", "Lopez", "Fontaine", "Chevalier", "Robin", "Masson",
        "Sanchez", "Gauthier", "Diop", "Mbaye", "Faure", "Rousseau", "Blanc", "Guerin", "Muller", "Henry"]

SITES = [  # id, ville, région, pays, lat, lon, poids
    (1, "Paris", "Île-de-France", "France", 48.8566, 2.3522, 0.34),
    (2, "Lyon", "Auvergne-Rhône-Alpes", "France", 45.7640, 4.8357, 0.16),
    (3, "Lille", "Hauts-de-France", "France", 50.6292, 3.0573, 0.10),
    (4, "Nantes", "Pays de la Loire", "France", 47.2184, -1.5536, 0.09),
    (5, "Bordeaux", "Nouvelle-Aquitaine", "France", 44.8378, -0.5792, 0.09),
    (6, "Toulouse", "Occitanie", "France", 43.6047, 1.4442, 0.10),
    (7, "Marseille", "Provence-Alpes-Côte d'Azur", "France", 43.2965, 5.3698, 0.07),
    (8, "Dakar", "Dakar", "Sénégal", 14.7167, -17.4677, 0.05),
]
SITE_RISQUE = {1: 0.25, 2: 0.0, 3: -0.1, 4: -0.15, 5: 0.0, 6: 0.05, 7: 0.1, 8: -0.05}

DEPTS = [  # id, nom, direction, poids, base salaire, risque, part femmes
    (1, "Direction Générale", "Direction Générale", 0.02, 1.6, -0.3, 0.40),
    (2, "Finance", "Fonctions Support", 0.06, 1.15, -0.1, 0.55),
    (3, "Ressources Humaines", "Fonctions Support", 0.04, 1.05, -0.1, 0.72),
    (4, "IT & Data", "Technologie", 0.12, 1.30, 0.45, 0.27),
    (5, "R&D", "Technologie", 0.10, 1.25, 0.15, 0.33),
    (6, "Marketing", "Commerce", 0.06, 1.10, 0.20, 0.62),
    (7, "Commercial", "Commerce", 0.14, 1.05, 0.35, 0.44),
    (8, "Production", "Opérations", 0.22, 0.85, -0.05, 0.24),
    (9, "Logistique", "Opérations", 0.12, 0.82, 0.10, 0.22),
    (10, "Service Client", "Commerce", 0.12, 0.80, 0.50, 0.66),
]
NIVEAUX = [  # nom, ordre, poids, multiplicateur salaire
    ("Employé", 1, 0.38, 1.0),
    ("Technicien", 2, 0.24, 1.25),
    ("Cadre", 3, 0.25, 1.75),
    ("Manager", 4, 0.10, 2.40),
    ("Directeur", 5, 0.03, 3.60),
]
POSTES = {
    1: ["Directeur général adjoint", "Chargé de mission", "Assistant de direction"],
    2: ["Contrôleur de gestion", "Comptable", "Analyste financier", "Trésorier"],
    3: ["Chargé RH", "Gestionnaire paie", "Responsable recrutement", "HR Business Partner"],
    4: ["Développeur", "Data Analyst", "Data Engineer", "Administrateur systèmes", "Product Owner"],
    5: ["Ingénieur R&D", "Chercheur", "Technicien de laboratoire", "Chef de projet innovation"],
    6: ["Chef de produit", "Chargé de communication", "Growth Marketer", "Designer"],
    7: ["Commercial terrain", "Key Account Manager", "Business Developer", "Assistant commercial"],
    8: ["Opérateur de production", "Technicien de maintenance", "Chef d'équipe", "Responsable qualité"],
    9: ["Préparateur de commandes", "Cariste", "Gestionnaire des stocks", "Responsable entrepôt"],
    10: ["Conseiller clientèle", "Superviseur", "Chargé de réclamations", "Responsable support"],
}
SALAIRE_BASE = 30000
SOURCES = [("Cooptation", 0.14, 0.15, 500), ("LinkedIn", 0.28, 0.0, 1800), ("Job boards", 0.24, -0.05, 900),
           ("Cabinet", 0.12, 0.05, 9000), ("Site carrière", 0.12, 0.05, 300), ("École / alternance", 0.10, 0.0, 400)]


def choix_pondere(items, poids):
    return random.choices(items, weights=poids, k=1)[0]


def ajouter_mois(d, n):
    m = d.month - 1 + n
    return date(d.year + m // 12, m % 12 + 1, 1)


def jour_aleatoire(annee, mois):
    debut = date(annee, mois, 1)
    fin = ajouter_mois(debut, 1) - timedelta(days=1)
    return debut + timedelta(days=random.randint(0, (fin - debut).days))


employes = []
recrutements = []
next_id = [1000]


def nouvel_employe(date_embauche, historique=False, dept=None, site=None):
    next_id[0] += 1
    d = dept or choix_pondere(DEPTS, [x[3] for x in DEPTS])
    s = site or choix_pondere(SITES, [x[6] for x in SITES])
    genre = "Femme" if random.random() < d[6] else "Homme"
    prenom = random.choice(PRENOMS_F if genre == "Femme" else PRENOMS_H)
    nom = random.choice(NOMS)
    poids_niv = [n[2] for n in NIVEAUX]
    if d[0] == 1:
        poids_niv = [0.15, 0.05, 0.35, 0.25, 0.20]
    niv = choix_pondere(NIVEAUX, poids_niv)
    # Plafond de verre volontaire : les femmes accèdent moins souvent aux postes de manager/directeur
    if genre == "Femme" and niv[1] >= 4 and random.random() < 0.30:
        niv = NIVEAUX[2]
    age_embauche = max(19, min(60, int(random.gauss(31 + niv[1] * 3, 7))))
    naissance = date_embauche - timedelta(days=age_embauche * 365 + random.randint(0, 364))
    contrat = choix_pondere(["CDI", "CDD", "Alternance"], [0.84, 0.10, 0.06]) if niv[1] <= 2 else "CDI"
    salaire = SALAIRE_BASE * d[4] * niv[3] * random.uniform(0.85, 1.18)
    if genre == "Femme":
        salaire *= random.uniform(0.93, 1.0)  # écart salarial résiduel, à mettre en évidence
    if contrat == "Alternance":
        salaire = random.uniform(13000, 19000)
    salaire_marche = SALAIRE_BASE * d[4] * niv[3] * 1.02
    teletravail = choix_pondere([0, 1, 2, 3], [0.45, 0.15, 0.25, 0.15]) if d[0] not in (8, 9) else choix_pondere([0, 1], [0.92, 0.08])
    engagement = max(1.0, min(5.0, random.gauss(3.6, 0.7)))
    e = {
        "EmployeID": next_id[0], "Prenom": prenom, "Nom": nom, "Genre": genre,
        "DateNaissance": naissance, "DateEmbauche": date_embauche, "DateDepart": None, "MotifDepart": "",
        "DepartementID": d[0], "SiteID": s[0], "Niveau": niv[0], "NiveauOrdre": niv[1],
        "Poste": random.choice(POSTES[d[0]]), "Contrat": contrat, "JoursTeletravail": teletravail,
        "SalaireAnnuel": round(salaire, -1), "SalaireMarche": salaire_marche,
        "DistanceKm": round(max(1, random.lognormvariate(2.6, 0.7)), 1),
        "Engagement": engagement, "Performance": max(1.0, min(5.0, random.gauss(3.3, 0.8))),
        "Potentiel": max(1.0, min(5.0, random.gauss(3.0, 0.9))),
        "_dept": d, "_site": s, "_heures_sup": max(0.0, random.gauss(4, 4)),
        "_mois_sans_augmentation": random.randint(0, 24),
    }
    if not historique:
        source = choix_pondere(SOURCES, [x[1] for x in SOURCES])
        e["_source"] = source[0]
        e["Engagement"] = max(1.0, min(5.0, e["Engagement"] + source[2] * 3))
        vitesse = {"Cooptation": 0.65, "LinkedIn": 0.9, "Job boards": 1.05, "Cabinet": 0.8,
                   "Site carrière": 1.15, "École / alternance": 1.3}[source[0]]
        delai = int(max(10, random.gauss((38 + niv[1] * 9 + (15 if d[0] == 4 else 0)) * vitesse, 10)))
        ouverture = date_embauche - timedelta(days=delai + random.randint(14, 30))
        candidats = int(max(4, random.gauss(55 - niv[1] * 7 + (25 if d[0] in (8, 9, 10) else 0), 18)))
        preselection = max(2, int(candidats * random.uniform(0.18, 0.32)))
        entretiens = max(2, int(preselection * random.uniform(0.35, 0.6)))
        offres = max(1, int(entretiens * random.uniform(0.25, 0.45)))
        recrutements.append({
            "RecrutementID": len(recrutements) + 1, "EmployeID": e["EmployeID"],
            "DepartementID": d[0], "SiteID": s[0], "Poste": e["Poste"], "Niveau": niv[0],
            "Source": source[0], "DateOuverture": ouverture, "DatePourvu": date_embauche - timedelta(days=random.randint(14, 30)),
            "DelaiJours": delai, "Candidats": candidats, "Preselectionnes": preselection,
            "Entretiens": entretiens, "Offres": offres, "Embauches": 1,
            "CoutRecrutement": round(source[3] * random.uniform(0.6, 1.4) + (salaire * 0.2 if source[0] == "Cabinet" else 0), -1),
        })
    employes.append(e)
    return e


def risque_mensuel(e, mois_courant):
    anciennete = (mois_courant - e["DateEmbauche"]).days / 365.25
    compa = e["SalaireAnnuel"] / e["SalaireMarche"]
    z = -5.75
    z += (3.2 - e["Engagement"]) * 0.95
    z += (1.0 - compa) * 4.0
    z += 0.9 if anciennete < 1 else (0.4 if anciennete < 2 else (-0.4 if anciennete > 7 else 0))
    z += e["_dept"][5] + SITE_RISQUE[e["_site"][0]]
    z += -0.35 if e["JoursTeletravail"] >= 2 else 0
    z += 0.025 * max(0, e["DistanceKm"] - 25)
    z += 0.06 * e["_heures_sup"]
    z += 0.03 * e["_mois_sans_augmentation"]
    z += 0.5 if e["Contrat"] == "CDD" else 0
    z += 0.35 if (e["Performance"] > 4 and compa < 0.97) else 0
    if mois_courant.year in (2021, 2022):
        z += 0.45  # « Grande démission » post-Covid
    return 1 / (1 + math.exp(-z))


# Effectif initial (embauches historiques avant 2018)
for _ in range(1150):
    anciennete_j = int(random.expovariate(1 / (6.5 * 365)))
    d = DEBUT - timedelta(days=min(anciennete_j, 30 * 365) + 1)
    nouvel_employe(d, historique=True)

mois = DEBUT
while mois <= FIN:
    actifs = [e for e in employes if e["DateEmbauche"] <= mois and e["DateDepart"] is None]
    nb_departs_mois = 0
    for e in actifs:
        e["_mois_sans_augmentation"] += 1
        if random.random() < 1 / 18:  # augmentation
            e["SalaireAnnuel"] = round(e["SalaireAnnuel"] * random.uniform(1.02, 1.07), -1)
            e["_mois_sans_augmentation"] = 0
        e["SalaireMarche"] *= 1.0025  # le marché progresse de ~3 %/an
        e["Engagement"] = max(1.0, min(5.0, e["Engagement"] + random.gauss(-0.005, 0.08)))
        age = (mois - e["DateNaissance"]).days / 365.25
        if age >= 62 and random.random() < 0.08:
            motif = "Retraite"
        elif e["Contrat"] in ("CDD", "Alternance") and (mois - e["DateEmbauche"]).days > (365 if e["Contrat"] == "CDD" else 730):
            if random.random() < 0.55:
                e["Contrat"] = "CDI"  # titularisation
                continue
            motif = "Fin de contrat"
        elif random.random() < risque_mensuel(e, mois):
            motif = choix_pondere(["Démission", "Rupture conventionnelle", "Licenciement"], [0.72, 0.20, 0.08])
            if e["Performance"] < 2.2 and random.random() < 0.4:
                motif = "Licenciement"
        else:
            continue
        e["DateDepart"] = jour_aleatoire(mois.year, mois.month)
        e["MotifDepart"] = motif
        nb_departs_mois += 1
    # Recrutements : remplacement + croissance (forte en 2022-2023, gel partiel en 2024)
    croissance = {2018: 6, 2019: 8, 2020: 2, 2021: 9, 2022: 14, 2023: 11, 2024: 3, 2025: 7, 2026: 8}[mois.year]
    if mois.year == 2020 and mois.month in (4, 5):
        croissance, nb_departs_mois = 0, nb_departs_mois // 3  # confinement
    for _ in range(int(nb_departs_mois * random.uniform(0.85, 1.05)) + max(0, int(random.gauss(croissance, 3)))):
        dt = jour_aleatoire(mois.year, mois.month)
        if dt <= FIN:
            nouvel_employe(dt)
    mois = ajouter_mois(mois, 1)

# Score de risque de départ (modèle « prédictif ») pour les salariés encore présents
for e in employes:
    if e["DateDepart"] is None:
        p12 = 1 - (1 - risque_mensuel(e, FIN)) ** 12
        e["ScoreRisque"] = round(min(0.97, max(0.02, p12 * random.uniform(0.85, 1.15))), 3)
    else:
        e["ScoreRisque"] = None

# ---------- Évaluations annuelles (performance, potentiel, enquête d'engagement) ----------
evaluations = []
for annee in range(2019, 2026):
    d_eval = date(annee, 12, 15)
    for e in employes:
        if e["DateEmbauche"] <= date(annee, 6, 30) and (e["DateDepart"] is None or e["DateDepart"] > d_eval):
            perf = max(1.0, min(5.0, e["Performance"] + random.gauss(0, 0.45)))
            pot = max(1.0, min(5.0, e["Potentiel"] + random.gauss(0, 0.4)))
            eng = max(1.0, min(5.0, e["Engagement"] + random.gauss(0, 0.3)))
            recommandation = int(max(0, min(10, round(eng * 2.2 - 1 + random.gauss(0, 1.2)))))
            evaluations.append({
                "EvaluationID": len(evaluations) + 1, "EmployeID": e["EmployeID"], "DateEvaluation": d_eval,
                "Annee": annee, "NotePerformance": round(perf, 2), "NotePotentiel": round(pot, 2),
                "NoteEngagement": round(eng, 2), "Recommandation": recommandation,
            })

# ---------- Absences ----------
absences = []
TYPES_ABS = [("Maladie", 0.62, (1, 8)), ("Accident du travail", 0.05, (3, 30)), ("Enfant malade", 0.13, (1, 3)),
             ("Congé parental", 0.03, (20, 90)), ("Absence injustifiée", 0.05, (1, 2)), ("Événement familial", 0.12, (1, 4))]
for e in employes:
    debut = max(e["DateEmbauche"], date(2019, 1, 1))
    fin = e["DateDepart"] or FIN
    jours_presence = (fin - debut).days
    if jours_presence <= 0:
        continue
    taux = 2.1 + (3.2 - e["Engagement"]) * 0.9 + (1.2 if e["_dept"][0] in (8, 9, 10) else 0)
    n = sum(1 for _ in range(int(max(0.3, taux) * jours_presence / 365 * 3)) if random.random() < 1 / 3)
    for _ in range(n):
        t = choix_pondere(TYPES_ABS, [x[1] for x in TYPES_ABS])
        jour = debut + timedelta(days=random.randint(0, jours_presence))
        if t[0] == "Maladie" and jour.month in (1, 2, 12):
            pass
        absences.append({"AbsenceID": len(absences) + 1, "EmployeID": e["EmployeID"], "Date": jour,
                         "TypeAbsence": t[0], "Jours": random.randint(*t[2])})

# ---------- Formations ----------
formations = []
CATALOGUE = [("Leadership & management", "Management", 21, 1800), ("Excel & Power BI", "Digital", 14, 900),
             ("Python pour l'analyse de données", "Digital", 28, 1500), ("Sécurité au travail", "Sécurité", 7, 300),
             ("Négociation commerciale", "Commercial", 14, 1100), ("Anglais professionnel", "Langues", 30, 1200),
             ("Gestion de projet agile", "Méthodes", 14, 1000), ("Qualité & Lean", "Méthodes", 21, 1300),
             ("Relation client", "Commercial", 7, 500), ("IA générative au quotidien", "Digital", 7, 700),
             ("Prévention des risques psychosociaux", "Bien-être", 7, 450), ("Prise de parole en public", "Soft skills", 7, 650)]
for e in employes:
    debut = max(e["DateEmbauche"], date(2019, 1, 1))
    fin = e["DateDepart"] or FIN
    annees = (fin - debut).days / 365
    if annees <= 0:
        continue
    n = sum(1 for _ in range(int(annees * 3) + 1) if random.random() < (0.55 if e["NiveauOrdre"] >= 3 else 0.4))
    for _ in range(n):
        c = random.choice(CATALOGUE)
        jour = debut + timedelta(days=random.randint(0, max(0, (fin - debut).days)))
        formations.append({"FormationID": len(formations) + 1, "EmployeID": e["EmployeID"], "Date": jour,
                           "Formation": c[0], "Categorie": c[1], "Heures": c[2],
                           "Cout": round(c[3] * random.uniform(0.85, 1.15), -1),
                           "Satisfaction": round(max(1, min(5, random.gauss(4.1, 0.6))), 1)})


# ---------- Export ----------
def ecrire(nom, lignes, colonnes):
    with open(os.path.join(OUT, nom), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=colonnes, extrasaction="ignore")
        w.writeheader()
        for l in lignes:
            w.writerow({k: (v.isoformat() if isinstance(v, date) else ("" if v is None else v)) for k, v in l.items()})


for e in employes:
    e["NomComplet"] = f"{e['Prenom']} {e['Nom']} ({e['EmployeID']})"
    e["SourceRecrutement"] = e.get("_source", "Historique")
    e["SalaireAnnuel"] = round(e["SalaireAnnuel"], -1)
    e["CompaRatio"] = round(e["SalaireAnnuel"] / e["SalaireMarche"], 3)
    e["Engagement"] = round(e["Engagement"], 2)
    e["HeuresSupMois"] = round(e["_heures_sup"], 1)

ecrire("employes.csv", employes, ["EmployeID", "Prenom", "Nom", "NomComplet", "Genre", "DateNaissance", "DateEmbauche",
                                   "DateDepart", "MotifDepart", "DepartementID", "SiteID", "Poste", "Niveau", "NiveauOrdre",
                                   "Contrat", "JoursTeletravail", "SalaireAnnuel", "CompaRatio", "DistanceKm", "HeuresSupMois",
                                   "Engagement", "ScoreRisque", "SourceRecrutement"])
ecrire("departements.csv", [{"DepartementID": d[0], "Departement": d[1], "Direction": d[2]} for d in DEPTS],
       ["DepartementID", "Departement", "Direction"])
ecrire("sites.csv", [{"SiteID": s[0], "Site": s[1], "Region": s[2], "Pays": s[3], "Latitude": s[4], "Longitude": s[5]} for s in SITES],
       ["SiteID", "Site", "Region", "Pays", "Latitude", "Longitude"])
ecrire("evaluations.csv", evaluations, list(evaluations[0].keys()))
ecrire("absences.csv", absences, list(absences[0].keys()))
ecrire("formations.csv", formations, list(formations[0].keys()))
ecrire("recrutements.csv", recrutements, list(recrutements[0].keys()))

actifs = [e for e in employes if e["DateDepart"] is None]
print(f"Employés : {len(employes)} (actifs fin nov. 2026 : {len(actifs)})")
print(f"Évaluations : {len(evaluations)} | Absences : {len(absences)} | Formations : {len(formations)} | Recrutements : {len(recrutements)}")
for a in range(2018, 2027):
    dep = sum(1 for e in employes if e["DateDepart"] and e["DateDepart"].year == a)
    emb = sum(1 for e in employes if e["DateEmbauche"].year == a)
    eff = sum(1 for e in employes if e["DateEmbauche"] <= date(a, 6, 30) and (e["DateDepart"] is None or e["DateDepart"] > date(a, 6, 30)))
    print(f"  {a}: embauches {emb:4d}  départs {dep:4d}  effectif mi-année {eff:5d}  turnover {dep / eff:.1%}")
