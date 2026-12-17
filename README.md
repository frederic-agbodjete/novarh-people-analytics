# NovaRH — People Analytics avec Power BI

**De la donnée brute à la décision RH.** Un projet complet, du script Python qui génère les données jusqu'au rapport Power BI de 7 pages.

🌐 **Portfolio interactif :** https://frederic-agbodjete.github.io/projets/novarh/

![Vue d'ensemble du rapport](captures/ecran/01_synthese.png)

> Nova Industries est une entreprise **fictive**. Toutes les données sont générées par le simulateur de ce dépôt.

## La question métier

Une entreprise de 1 690 salariés perd 218 personnes par an. La direction RH veut savoir :

1. **Combien** coûtent ces départs ?
2. **Qui** risque de partir dans les 12 prochains mois ?
3. **Pourquoi** les salariés partent-ils ?

## Le cycle de vie de la donnée

| Étape | Outil | Ce qui est fait |
|---|---|---|
| 1. Générer | Python | Simulation mensuelle 2018 → 2026 : ~60 000 lignes réparties dans 7 tables |
| 2. Ingérer | Power Query | Import CSV piloté par un seul paramètre (`DossierDonnees`) |
| 3. Modéliser | Modèle sémantique (TMDL) | Schéma en étoile, table calendrier, 13 relations dont 2 inactives |
| 4. Calculer | DAX | Une soixantaine de mesures : turnover glissant, eNPS, 9-Box, risque, what-if |
| 5. Visualiser | Rapport (PBIR) | 7 pages, 139 visuels, thème sur mesure, drill-through, visuels IA |
| 6. Industrialiser | PBIP + Git | Projet généré par script et validé contre les schémas JSON de Microsoft |

## Les pages du rapport

| Attrition | Prédiction & rétention |
|---|---|
| ![Attrition](captures/ecran/02_attrition.png) | ![Prédiction](captures/ecran/03_prediction.png) |
| **Talents & performance** | **Équité & diversité** |
| ![Talents](captures/ecran/04_talents.png) | ![Équité](captures/ecran/05_equite.png) |
| **Recrutement & formation** | **Modèle de données (vue Modèle)** |
| ![Recrutement](captures/ecran/06_recrutement.png) | ![Modèle de données](captures/ecran/08_modele.png) |
| **Mesure DAX : effectif moyen 12 mois** | |
| ![Mesure DAX](captures/ecran/07_dax.png) | |

Une 7e page, la **fiche salarié**, s'ouvre par clic droit › Extraire sur n'importe quel salarié.

## Principaux enseignements

- 📉 Le turnover est passé de **22 %** (2018) à **13,2 %**, après un pic de « grande démission » en 2021-2022.
- 💶 Un salaire sous le marché (compa-ratio ≤ 0,68) multiplie par **1,8** la probabilité de départ.
- 🎯 Réduire le turnover de 20 % ferait économiser environ **952 K€ par an**.
- 👩‍💼 La part de femmes passe de **41 %** chez les techniciens à **24 %** chez les directeurs.
- ⏱️ La cooptation recrute en **38 jours**, contre 75 jours via les écoles.

## Exemple de mesure DAX

```dax
Départs 12M =
VAR d = [Date de référence]
RETURN
    IF(NOT ISBLANK(d),
        CALCULATE([Départs], DATESINPERIOD(Calendrier[Date], d, -12, MONTH)))

Turnover 12M =
IF([Date de référence] >= DATE(2018, 12, 31),
    DIVIDE([Départs 12M], [Effectif moyen 12M]))
```

## Structure du dépôt

```
├── Donnees/                 # CSV générés (employes, evaluations, absences…)
├── scripts/
│   ├── generer_donnees.py   # simulateur RH
│   ├── modele.py            # modèle sémantique TMDL et mesures DAX
│   ├── rapport.py           # pages, visuels et thème du rapport
│   └── construire_pbip.py   # assemble et valide le projet PBIP
├── NovaRH.SemanticModel/    # modèle (TMDL)
├── NovaRH.Report/           # rapport (PBIR)
├── NovaRH.pbix              # rapport prêt à ouvrir (données incluses)
├── NovaRH.pbip              # projet source (format Git) à ouvrir dans Power BI Desktop
├── captures/                # captures des pages
├── schemas/                 # schémas JSON officiels pour la validation
└── docs/                    # portfolio (GitHub Pages)
```

## Ouvrir le rapport

📥 **[Télécharger NovaRH.pbix](https://github.com/frederic-agbodjete/novarh-people-analytics/raw/main/NovaRH.pbix)** (1,2 Mo) puis l'ouvrir dans Power BI Desktop : les données sont incluses, aucune configuration n'est nécessaire.

## Reproduire le projet

Prérequis : Python 3.10+ et Power BI Desktop (version récente, format PBIP activé).

```bash
python scripts/generer_donnees.py Donnees
python scripts/construire_pbip.py . schemas
```

Ouvrez ensuite `NovaRH.pbip`, mettez à jour le paramètre `DossierDonnees` (Transformer les données › Gérer les paramètres) avec le chemin de votre dossier `Donnees`, puis cliquez sur **Actualiser**.

## Compétences mobilisées

Power BI · DAX · Power Query (M) · modélisation en étoile · Python · data storytelling · PBIP / TMDL / PBIR · Git

## Contact

Je recherche un poste de **Data Analyst / Consultant BI**. Retrouvez-moi sur LinkedIn : https://www.linkedin.com/in/fr%C3%A9deric-agbodjete
