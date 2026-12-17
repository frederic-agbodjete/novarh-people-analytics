"""Construit le projet Power BI NovaRH.pbip (modèle TMDL + rapport PBIR) puis le valide."""
import glob
import json
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(__file__))
from modele import construire_modele, tag  # noqa: E402
from rapport import construire_rapport, ecrire_json  # noqa: E402

RACINE = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "NovaRH")
SCHEMAS = sys.argv[2] if len(sys.argv) > 2 else None
NOM = "NovaRH"
DONNEES = os.path.join(RACINE, "Donnees") + "\\"

sm = os.path.join(RACINE, f"{NOM}.SemanticModel")
rp = os.path.join(RACINE, f"{NOM}.Report")
for d in (sm, rp):
    if os.path.isdir(d):
        # on conserve le cache local éventuel, on régénère les définitions
        for sous in ("definition", "StaticResources"):
            shutil.rmtree(os.path.join(d, sous), ignore_errors=True)

construire_modele(sm, DONNEES)
ecrire_json(os.path.join(sm, "definition.pbism"), {
    "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/semanticModel/definitionProperties/1.0.0/schema.json",
    "version": "4.2", "settings": {}})
pages = construire_rapport(rp, f"../{NOM}.SemanticModel")

PLAT = "https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.0.0/schema.json"
for d, typ in ((sm, "SemanticModel"), (rp, "Report")):
    ecrire_json(os.path.join(d, ".platform"), {"$schema": PLAT, "metadata": {"type": typ, "displayName": NOM},
                                              "config": {"version": "2.0", "logicalId": tag("platform", typ)}})
ecrire_json(os.path.join(RACINE, f"{NOM}.pbip"), {
    "$schema": "https://developer.microsoft.com/json-schemas/fabric/pbip/pbipProperties/1.0.0/schema.json",
    "version": "1.0", "artifacts": [{"report": {"path": f"{NOM}.Report"}}], "settings": {"enableAutoRecovery": True}})
with open(os.path.join(RACINE, ".gitignore"), "w", encoding="utf-8") as f:
    f.write("**/.pbi/localSettings.json\n**/.pbi/cache.abf\n")

nb_visuels = sum(len(p.visuals) for p in pages)
print(f"Projet écrit dans {RACINE} : {len(pages)} pages, {nb_visuels} visuels")

# ------------------------------------------------------------------ Validation
if SCHEMAS:
    from jsonschema import Draft7Validator
    from referencing import Registry, Resource
    from referencing.jsonschema import DRAFT7

    base_url = "https://developer.microsoft.com/json-schemas/"
    ressources = []
    for chemin in glob.glob(os.path.join(SCHEMAS, "fabric", "**", "*.json"), recursive=True):
        rel = os.path.relpath(chemin, SCHEMAS).replace("\\", "/")
        with open(chemin, encoding="utf-8") as f:
            contenu = json.load(f)
        ressources.append((base_url + rel, Resource.from_contents(contenu, default_specification=DRAFT7)))
    registry = Registry().with_resources(ressources)
    erreurs = 0
    fichiers = glob.glob(os.path.join(rp, "definition", "**", "*.json"), recursive=True) + [
        os.path.join(rp, "definition.pbir")]
    for chemin in fichiers:
        with open(chemin, encoding="utf-8") as f:
            doc = json.load(f)
        schema_url = doc["$schema"]
        try:
            schema = registry.contents(schema_url)
        except Exception:
            print("  schéma introuvable :", schema_url)
            continue
        v = Draft7Validator(schema, registry=registry)
        for e in sorted(v.iter_errors(doc), key=lambda e: list(e.path))[:3]:
            erreurs += 1
            print(f"  ✗ {os.path.relpath(chemin, rp)} @ {'/'.join(map(str, e.path))} : {e.message[:300]}")
    print(f"Validation : {len(fichiers)} fichiers JSON, {erreurs} erreur(s)")
