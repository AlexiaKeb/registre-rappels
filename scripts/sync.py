# Télécharge tous les rappels RappelConso et écrit rappels.json + meta.json dans le dossier donné.
# Usage : python3 scripts/sync.py <dossier>
import json, sys, os, urllib.request, datetime

out_dir = sys.argv[1] if len(sys.argv) > 1 else "."
fields = ("id,date_publication,categorie_produit,sous_categorie_produit,marque_produit,libelle,"
          "modeles_ou_references,motif_rappel,risques_encourus,distributeurs,"
          "conduites_a_tenir_par_le_consommateur,liens_vers_les_images")
url = ("https://data.economie.gouv.fr/api/explore/v2.1/catalog/datasets/rappelconso-v2-gtin-espaces/exports/json"
       "?select=" + fields + "&order_by=date_publication%20desc")
req = urllib.request.Request(url, headers={"User-Agent": "registre-rappels (GitHub Actions)"})
with urllib.request.urlopen(req, timeout=300) as r:
    rows = json.load(r)

out, seen = [], set()
for r in rows:
    if r["id"] in seen:
        continue
    seen.add(r["id"])

    def t(k, n=None):
        v = " ".join(str(r.get(k) or "").split())
        return v[:n] if n else v

    img = (r.get("liens_vers_les_images") or "").split("|")[0].strip()
    if not img.startswith("https://rappel.conso.gouv.fr/"):
        img = ""
    out.append([r["id"], (r["date_publication"] or "")[:10], t("categorie_produit"), t("sous_categorie_produit"),
                t("marque_produit", 80), t("libelle", 140), t("modeles_ou_references", 200), t("motif_rappel", 400),
                t("risques_encourus", 160), t("distributeurs", 160), t("conduites_a_tenir_par_le_consommateur", 200), img])

if len(out) < 15000:
    sys.exit(f"ERREUR : seulement {len(out)} rappels reçus, données non remplacées")

os.makedirs(out_dir, exist_ok=True)
with open(os.path.join(out_dir, "rappels.json"), "w", encoding="utf-8") as f:
    f.write("[\n" + ",\n".join(json.dumps(o, ensure_ascii=False) for o in out) + "\n]")
with open(os.path.join(out_dir, "meta.json"), "w", encoding="utf-8") as f:
    json.dump({"maj": datetime.date.today().isoformat(), "n": len(out), "dernier": out[0][1]}, f)
print(f"OK {len(out)} rappels, plus récent {out[0][1]}")
