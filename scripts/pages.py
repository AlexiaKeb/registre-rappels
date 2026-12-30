# Crée une page par rappel (depuis le 1er janvier 2026), les pages par catégorie et le plan du site.
# Usage : python3 scripts/pages.py <dossier> [fichier.json déjà téléchargé]
# Une page garde toujours la même adresse ; un rappel retiré par RappelConso est retiré du site.
import datetime, html, json, os, re, shutil, sys, unicodedata, urllib.parse, urllib.request

OUT = sys.argv[1] if len(sys.argv) > 1 else "."
DEBUT = "2026-01-01"
SITE = "https://registredesrappels.fr"
GOUV = "https://rappel.conso.gouv.fr/"
MOIS = "janvier février mars avril mai juin juillet août septembre octobre novembre décembre".split()
SEUIL_MOIS = 150   # au-delà, une catégorie a aussi une page par mois
RECENTS = 60

CATS = {  # catégorie RappelConso : (adresse, nom, titre, présentation)
 "alimentation": ("alimentation", "Alimentation", "Rappels de produits alimentaires", "Fromages, viandes, poissons, plats préparés, biscuits… : les produits alimentaires rappelés en France pour listeria, salmonelle, allergène non déclaré ou corps étranger."),
 "automobiles et moyens de déplacement": ("automobile", "Automobiles et déplacements", "Rappels de voitures, motos et trottinettes", "Voitures, motos, vélos, trottinettes et pièces détachées rappelés en France pour un défaut de sécurité."),
 "bébés-enfants (hors alimentaire)": ("bebes-enfants", "Bébés et enfants", "Rappels de jouets et d'articles pour bébés", "Jouets, peluches, sièges auto, poussettes, lits et articles de puériculture rappelés en France."),
 "maison-habitat": ("maison", "Maison et habitat", "Rappels de produits pour la maison", "Meubles, bougies, vaisselle, bricolage et décoration rappelés en France."),
 "appareils électriques, outils": ("appareils-electriques", "Appareils électriques, outils", "Rappels d'appareils électriques et d'outils", "Électroménager, chargeurs, batteries, luminaires et outils rappelés en France pour risque de choc électrique, de brûlure ou d'incendie."),
 "hygiène-beauté": ("hygiene-beaute", "Hygiène et beauté", "Rappels de cosmétiques et produits d'hygiène", "Crèmes, parfums, maquillage, savons et produits d'hygiène rappelés en France."),
 "vêtements, mode, epi": ("vetements", "Vêtements, mode, EPI", "Rappels de vêtements, bijoux et équipements de protection", "Vêtements, chaussures, bijoux et équipements de protection rappelés en France."),
 "sports-loisirs": ("sports-loisirs", "Sports et loisirs", "Rappels d'articles de sport et de loisirs", "Articles de sport, de plein air et de loisirs rappelés en France."),
 "equipements de communication": ("communication", "Équipements de communication", "Rappels de téléphones et équipements de communication", "Téléphones, casques et équipements de communication rappelés en France."),
 "autres": ("autres", "Autres", "Autres rappels de produits", "Les produits rappelés en France qui n'entrent dans aucune autre catégorie."),
}

e = lambda s: html.escape(str(s), quote=True)
def txt(r, k): return " ".join(str(r.get(k) or "").replace("¤", " ").split())
def lignes(r, k): return [x for x in (" ".join(p.split()) for p in str(r.get(k) or "").split("¤")) if x]
def cap(s): return s[:1].upper() + s[1:]
def nom_propre(s): return re.sub(r"(^|[\s\-/(&])(\w)", lambda m: m[1] + m[2].upper(), s)
def jour(d): return f"{d[8:10]}/{d[5:7]}/{d[:4]}" if re.match(r"\d{4}-\d\d-\d\d", d or "") else ""
def long(d): return f"{int(d[8:10])}{'er' if d[8:10] == '01' else ''} {MOIS[int(d[5:7]) - 1]} {d[:4]}"
def slug(s, n=60):
    s = unicodedata.normalize("NFKD", s.replace("œ", "oe").replace("æ", "ae")).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return s if len(s) <= n else s[:n + 1].rsplit("-", 1)[0][:n].strip("-")
def court(s, n): return s if len(s) <= n else s[:n].rsplit(" ", 1)[0].rstrip(" ,;:.-–(") + "…"
def marque(r):
    m = txt(r, "marque_produit")
    return "" if m.lower().startswith("sans marque") or m.lower() in ("", "-", "sans marque", "sans", "aucune", "non communiqué", "inconnue", "n/a", "nc", "/") else m

def ecrire(chemin, contenu):
    p = os.path.join(OUT, chemin)
    os.makedirs(os.path.dirname(p) or ".", exist_ok=True)
    if os.path.exists(p):
        with open(p, encoding="utf-8") as f:
            if f.read() == contenu: return
    with open(p, "w", encoding="utf-8") as f: f.write(contenu)

def lire_guides():   # textes dans scripts/guides.html : (adresse, date, titre, description, contenu)
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "guides.html"), encoding="utf-8") as f: t = f.read()
    return [(m[1], m[2], m[3], m[4], m[5].strip()) for m in re.finditer(
        r"<!-- guide: ([a-z-]+) \| (\d{4}-\d\d-\d\d) -->\s*<!-- titre: (.*?) -->\s*<!-- desc: (.*?) -->(.*?)(?=<!-- guide:|\Z)", t, re.S)]
GUIDES = lire_guides()

def guides_utiles(r):
    s = ["remboursement-produit-rappele"]
    if r["_c"] == "alimentation": s.insert(0, "produit-rappele-mange")
    if "listeria" in txt(r, "risques_encourus").lower(): s.insert(1, "listeria")
    if r["_c"] == "automobiles et moyens de déplacement": s = ["voiture-rappelee"]
    li = "".join(f'<li><a href="/guide/{g[0]}/">{e(g[2])}</a></li>' for x in s for g in GUIDES if g[0] == x)
    return f'<h2>Guides utiles</h2><ul class="docs">{li}</ul>' if li else ""

LOUPE = '<svg width="18" height="18" viewBox="0 0 20 20" aria-hidden="true"><circle cx="8.5" cy="8.5" r="5.5" fill="none" stroke="currentColor" stroke-width="1.8"/><path d="M13 13l4.5 4.5" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg>'

def page(chemin, titre, desc, corps, fil, image=None, type_og="website", attr=""):
    url = f"{SITE}/{chemin}"
    ld = json.dumps({"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "name": n, "item": f"{SITE}/{u}"} for i, (n, u) in enumerate(fil + [(titre, chemin)])]},
        ensure_ascii=False).replace("<", "\\u003c")
    nav = " › ".join(f'<a href="/{e(u)}">{e(n)}</a>' for n, u in fil)
    ecrire(chemin + "index.html", f"""<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'self'; script-src 'self' 'unsafe-inline' https://www.gstatic.com https://chacunsapart-app.fr; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; font-src 'self' data: https://fonts.gstatic.com https://chacunsapart-app.fr; img-src 'self' data: blob: https:; connect-src 'self' https://*.googleapis.com https://*.firebaseio.com wss://*.firebaseio.com https://*.firebaseapp.com https://chacunsapart-app.fr https://*.gouv.fr; frame-src https://*.firebaseapp.com; worker-src 'self'; manifest-src 'self'; object-src 'none'; base-uri 'self'; form-action 'self'; upgrade-insecure-requests">
<meta name="referrer" content="strict-origin-when-cross-origin">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(titre)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{e(url)}">
<meta name="robots" content="index,follow,max-image-preview:large">
<meta property="og:type" content="{type_og}">
<meta property="og:site_name" content="Registre des rappels produits">
<meta property="og:locale" content="fr_FR">
<meta property="og:title" content="{e(titre)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{e(url)}">
<meta property="og:image" content="{e(image or SITE + '/og-image.png')}">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="icon" href="/icon-48.png" sizes="48x48" type="image/png">
<link rel="icon" href="/icon-192.png" sizes="192x192" type="image/png">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<meta name="apple-mobile-web-app-title" content="Registre">
<meta name="theme-color" content="#0d0f11">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Inter+Tight:wght@700&family=Inter:wght@400;600;700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="/pages.css">
<script type="application/ld+json">{ld}</script>
</head>
<body{attr}>
<header class="tete"><div class="w"><a class="marque" href="/"><img src="/favicon.svg" alt="" width="30" height="30">Registre des rappels</a><a class="btn" href="/">{LOUPE}Rechercher</a></div></header>
<main class="w">
<nav class="fil" aria-label="Fil d'Ariane">{nav}</nav>
{corps}
</main>
<footer><div class="w"><p>Source : RappelConso (DGCCRF / DGAL), données publiques. Site indépendant : les informations officielles font foi, consultez toujours la fiche RappelConso avant d'agir.</p><p><a href="/">Le registre complet</a> · <a href="/categorie/">Rappels par catégorie</a> · <a href="/guide/">Guides</a> · <a href="/presentation/">Présentation</a> · <a href="/mentions-legales/">Mentions légales</a> · <a href="/confidentialite/">Confidentialité</a> · <a href="/cgu/">CGU</a></p></div></footer>
<script src="/pages.js" defer></script>
<script src="/stats.js" defer></script>
</body>
</html>
""")

def carte(r):
    im = r["_img"]
    v = f'<img src="{e(im[0])}" alt="" width="64" height="64" loading="lazy" referrerpolicy="no-referrer">' if im else '<span class="vide">sans photo</span>'
    m = f'<b>{e(r["_m"].upper())}</b>' if r["_m"] else ""
    return f'<li><a href="/{r["_url"]}">{v}<span><small>{jour(r["_d"])} · {e(cap(txt(r, "sous_categorie_produit")))}</small>{m}<span class="{"pr" if m else "seul"}">{e(cap(txt(r, "libelle")))}</span></span></a></li>'

def liste(rs): return '<ul class="cartes">' + "".join(map(carte, rs)) + "</ul>"

def lots(r):
    out = []
    v = r.get("identification_produits") or []
    for x in (v if isinstance(v, list) else [v]):
        p = [" ".join(q.replace("¤", " ").split()) for q in str(x).split("$")] + [""] * 5
        code, lot, typ, d1, d2 = p[:5]
        bouts = []
        if code: bouts.append(("Code-barres " if re.fullmatch(r"\d{8,14}", code) else "") + code)
        if lot: bouts.append(lot if re.search(r"\blots?\b", lot.lower()) else "lot " + lot)
        dates = [jour(d) or d for d in (d1, d2) if d]
        if typ and dates: bouts.append(f"{typ} : " + (" au ".join(dates) if dates[0] != dates[-1] or len(dates) == 1 else dates[0]))
        elif dates: bouts.append(" au ".join(dates))
        s = cap(" · ".join(bouts))
        if s and s not in out: out.append(s)
    return out

def nom_complet(r): return (nom_propre(r["_m"]) + " : " if r["_m"] else "") + cap(txt(r, "libelle"))

def fiche(r, voisins, double):
    m, l, d = r["_m"], txt(r, "libelle"), r["_d"]
    cs, cn = CATS[r["_c"]][:2]
    nom = nom_complet(r)
    titre = "Rappel " + (court(nom, 48) + f" (n° {r['id']})" if double else court(nom, 60))
    motif = cap(txt(r, "motif_rappel")).rstrip(".")
    risques = [cap(x.strip()) for x in re.split(r"[|;]", txt(r, "risques_encourus")) if x.strip()]
    faire = [cap(x.strip()) for x in txt(r, "conduites_a_tenir_par_le_consommateur").split("|") if x.strip()]
    desc = court(f"Rappel du {long(d)}. {nom}. Motif : {motif or 'voir la fiche'}." + (f" À faire : {', '.join(faire).lower()}." if faire else ""), 155)
    im = r["_img"]
    photo = (f'<div class="gal" data-photos="{e("|".join(im))}"><img src="{e(im[0])}" alt="{e("Photo du produit rappelé : " + court(nom, 90))}" width="320" height="320" referrerpolicy="no-referrer"></div>' if im else "")
    h1 = f'<h1>{"<b>" + e(m.upper()) + "</b> " if m else ""}<span class="{"pr" if m else "seul"}">{e(cap(l))}</span></h1>'
    ref = txt(r, "modeles_ou_references")
    tel = re.sub(r"[^\d+]", "", txt(r, "numero_contact"))
    d1, d2 = jour(r.get("date_debut_commercialisation")), jour(r.get("date_date_fin_commercialisation"))
    vente = f"Du {d1} au {d2}" if d1 and d2 else f"À partir du {d1}" if d1 else f"Jusqu'au {d2}" if d2 else ""
    lg = lambda k: "<br>".join(e(cap(x)) for x in lignes(r, k))
    rows = [("Publié le", long(d)), ("Motif", e(motif)), ("Risques", "<br>".join(map(e, risques))),
            ("Précisions sur le risque", lg("description_complementaire_risque")),
            ("Modèles / réf.", e(ref) if ref.lower() != l.lower() else ""), ("Conditionnement", lg("conditionnements")),
            ("Vendu", vente), ("Où", lg("zone_geographique_de_vente")), ("Distributeurs", lg("distributeurs")),
            ("Compensation", e(cap(txt(r, "modalites_de_compensation").replace("|", ", ")))),
            ("Contact", f'<a href="tel:{tel}">{e(txt(r, "numero_contact"))}</a>' if len(tel) >= 8 else ""),
            ("Fin du rappel", jour(r.get("date_de_fin_de_la_procedure_de_rappel"))),
            ("Nature du rappel", e(cap(txt(r, "nature_juridique_rappel")))),
            ("À savoir", "<br>".join(x for x in (lg("informations_complementaires"), lg("informations_complementaires_publiques")) if x))]
    dl = "".join(f"<dt>{k}</dt><dd>{v}</dd>" for k, v in rows if v and v.lower() not in ("none", "-", "/"))
    L = lots(r)
    li = lambda xs: "".join(f"<li>{e(x)}</li>" for x in xs)
    bl = f'<h2>Lots et codes concernés</h2><ul class="lots">{li(L[:12])}</ul>' + (f'<details><summary>Voir les {len(L) - 12} autres</summary><ul class="lots">{li(L[12:])}</ul></details>' if len(L) > 12 else "") if L else ""
    sante = lg("preconisations_sanitaires")
    docs = [(n, r.get(k)) for n, k in (("Affichette officielle (PDF)", "lien_vers_affichette_pdf"), ("Liste des produits", "lien_vers_la_liste_des_produits"), ("Liste des magasins", "lien_vers_la_liste_des_distributeurs"))]
    docs = "".join(f'<li><a href="{e(u)}" target="_blank" rel="noopener">{n}</a></li>' for n, u in docs if str(u or "").startswith(GOUV))
    corps = f"""<article>
{h1}
<p class="etat">Rappel n° {r["id"]} · {long(d)}</p>
{photo}
{'<section class="faire"><h2>Que faire ?</h2><ul>' + li(faire) + "</ul></section>" if faire else ""}
<h2>Pourquoi ce rappel ?</h2>
<dl>{dl}</dl>
{bl}
{"<h2>Consignes de santé</h2><p>" + sante + "</p>" if sante else ""}
<p><a class="btn rouge" href="{GOUV}fiche-rappel/{r["id"]}/interne" target="_blank" rel="noopener">Fiche officielle RappelConso</a></p>
{'<ul class="docs">' + docs + "</ul>" if docs else ""}
{guides_utiles(r)}
</article>
""" + (f'<section><h2>Rappels précédents : {e(cap(txt(r, "sous_categorie_produit")))}</h2>{liste(voisins)}<p><a href="/categorie/{cs}/">Tous les rappels « {e(cn)} »</a></p></section>' if voisins else "")
    page(r["_url"], titre, desc, corps, [("Registre", ""), (cn, f"categorie/{cs}/")], im[0] if im else None, "article", f' data-fiche="{r["id"]}"')

def main():
    if len(sys.argv) > 2:
        with open(sys.argv[2], encoding="utf-8") as f: rows = json.load(f)
    else:
        q = urllib.parse.urlencode({"where": f"date_publication>=date'{DEBUT}'", "order_by": "date_publication desc"})
        req = urllib.request.Request("https://data.economie.gouv.fr/api/explore/v2.1/catalog/datasets/rappelconso-v2-gtin-espaces/exports/json?" + q,
                                     headers={"User-Agent": "registre-rappels (GitHub Actions)"})
        with urllib.request.urlopen(req, timeout=300) as f: rows = json.load(f)
    vus, rs = set(), []
    for r in rows:
        if r.get("id") in vus or not re.fullmatch(r"\d{1,7}", str(r.get("id"))) or not re.match(r"\d{4}-\d\d-\d\d", str(r.get("date_publication"))): continue
        vus.add(r["id"]); rs.append(r)
    dos = os.path.join(OUT, "rappel"); os.makedirs(dos, exist_ok=True)
    deja = {d.split("-")[0]: d for d in os.listdir(dos) if re.match(r"\d+(-|$)", d)}
    if len(rs) < 3000 or len(rs) < .95 * len(deja):
        sys.exit(f"ERREUR : seulement {len(rs)} rappels reçus pour {len(deja)} pages, rien n'est modifié")
    rs.sort(key=lambda r: (r["date_publication"], r["id"]), reverse=True)
    for r in rs:
        r["_d"], r["_m"] = r["date_publication"][:10], marque(r)
        r["_c"] = txt(r, "categorie_produit") if txt(r, "categorie_produit") in CATS else "autres"
        r["_img"] = list(dict.fromkeys(u for u in (x.strip() for x in str(r.get("liens_vers_les_images") or "").split("|")) if u.startswith(GOUV)))
        i = str(r["id"])
        r["_url"] = "rappel/" + (deja.get(i) or "-".join(x for x in (i, slug(r["_m"], 30), slug(txt(r, "libelle"), 50)) if x)) + "/"
    parsous = {}
    for r in rs: parsous.setdefault((r["_c"], txt(r, "sous_categorie_produit")), []).append(r)
    noms = {}
    for r in rs: noms.setdefault(court(nom_complet(r), 60), []).append(r)
    for g in parsous.values():
        for n, r in enumerate(g): fiche(r, g[n + 1:n + 6], len(noms[court(nom_complet(r), 60)]) > 1)
    garde = {r["_url"].split("/")[1] for r in rs}
    for d in deja.values():
        if d not in garde: shutil.rmtree(os.path.join(dos, d))

    plan = [("", rs[0]["_d"]), ("presentation/", None), ("categorie/", rs[0]["_d"])]
    acc = ""
    for c, (s, n, t, intro) in CATS.items():
        g = [r for r in rs if r["_c"] == c]
        if not g: continue
        chemin, mois = f"categorie/{s}/", {}
        for r in g: mois.setdefault(r["_d"][:7], []).append(r)
        nb = lambda k: f"{k:,}".replace(",", " ") + (" rappel" if k == 1 else " rappels")
        acc += f'<li><a href="/{chemin}"><span><b>{e(n)}</b><span class="pr">{e(intro)}</span><small>{nb(len(g))} depuis janvier 2026</small></span></a></li>'
        navm, gros = "", len(g) > SEUIL_MOIS
        if gros:
            navm = '<h2>Par mois</h2><ul class="mois">' + "".join(f'<li><a href="/{chemin}{k}/">{cap(MOIS[int(k[5:]) - 1])} {k[:4]} <small>{len(v)}</small></a></li>' for k, v in mois.items()) + "</ul>"
            for k, v in mois.items():
                quand = f"{MOIS[int(k[5:]) - 1]} {k[:4]}"
                de = "d'" if quand[0] in "ao" else "de "
                page(f"{chemin}{k}/", f"{t} : {quand}", court(f"Les {nb(len(v))} {de}{quand}. {intro}", 155),
                     f'<h1><span class="seul">{e(t)}</span></h1><p class="intro">{nb(len(v))} en {quand}.</p>{liste(v)}<p><a href="/{chemin}">Tous les mois</a></p>', [("Registre", ""), (n, chemin)])
                plan.append((f"{chemin}{k}/", v[0]["_d"]))
        page(chemin, f"{t} en France : liste à jour", court(intro + " Liste mise à jour chaque jour.", 155),
             f'<h1><span class="seul">{e(t)}</span></h1><p class="intro">{e(intro)} {nb(len(g))} depuis janvier 2026, liste mise à jour chaque jour.</p>'
             f'<h2>{"Les plus récents" if gros else "Tous les rappels"}</h2>{liste(g[:RECENTS] if gros else g)}{navm}', [("Registre", ""), ("Catégories", "categorie/")])
        plan.append((chemin, g[0]["_d"]))
    page("categorie/", "Rappels de produits par catégorie en France", "Alimentation, automobile, jouets, cosmétiques, appareils électriques… : tous les produits rappelés en France, classés par catégorie et mis à jour chaque jour.",
         f'<h1><span class="seul">Rappels de produits par catégorie</span></h1><ul class="cartes cat">{acc}</ul>', [("Registre", "")])
    for s, d, t, desc, c in GUIDES:
        page(f"guide/{s}/", t, desc, f'<article class="guide"><h1><span class="seul">{e(t)}</span></h1><p class="etat">Mis à jour le {long(d)}</p>\n{c}\n</article>', [("Registre", ""), ("Guides", "guide/")], None, "article")
        plan.append((f"guide/{s}/", d))
    if GUIDES:
        page("guide/", "Guides : que faire face à un produit rappelé ?", "Produit rappelé déjà mangé, remboursement, listeria, voiture rappelée : des guides clairs, appuyés sur des sources officielles, pour savoir quoi faire.",
             '<h1><span class="seul">Que faire face à un produit rappelé ?</span></h1><ul class="cartes cat">' + "".join(f'<li><a href="/guide/{s}/"><span><b>{e(t)}</b><span class="pr">{e(desc)}</span></span></a></li>' for s, d, t, desc, c in GUIDES) + "</ul>", [("Registre", "")])
        plan.append(("guide/", max(g[1] for g in GUIDES)))
    plan += [(r["_url"], r["_d"]) for r in rs]
    ecrire("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "".join(
        f"<url><loc>{SITE}/{e(u)}</loc>{f'<lastmod>{d}</lastmod>' if d else ''}</url>\n" for u, d in plan) + "</urlset>\n")
    ecrire(".nojekyll", "")
    print(f"OK {len(rs)} fiches, {len(plan)} adresses dans le plan du site, {len(set(deja.values()) - garde)} pages retirées")

main()
