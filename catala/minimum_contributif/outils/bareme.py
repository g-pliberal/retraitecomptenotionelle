"""Écrit baremes.catala_fr à partir des barèmes publiés par la Cnav (baremes.json)."""
import json, re, html, sys
from fractions import Fraction

def texte(h):
    h = re.sub(r"<(br|/tr|/p|/li|/h\d|/div)[^>]*>", "\n", h)
    h = re.sub(r"</t[dh]>", " | ", h)
    h = html.unescape(re.sub(r"<[^>]+>", "", h))
    return re.sub(r"[ \t\xa0\u200b\ufeff\r\u202f]+", " ", h)

def nombre(s):
    return Fraction(re.sub(r"[^\d,]", "", s).replace(",", "."))

def catala(x):
    """Un nombre en écriture Catala, centimes tronqués."""
    c = int(x * 100)
    e, d = divmod(c, 100)
    s = f"{e:,}".replace(",", " ")
    return f"{s},{d:02d}€"

def iso(d):
    j, m, a = d.split("/")
    return f"{a}-{m}-{j}"

fiches = {x["fileLeafRef"]: texte(x.get("contenu") or "")
          for x in json.loads(open(sys.argv[1], encoding="utf-8-sig").read())}
montants = []
for l in fiches["retraite_personnelle_montant_minimum_bar.aspx"].splitlines():
    c = [x.strip() for x in l.split("|")]
    if not re.fullmatch(r"\d\d/\d\d/\d{4}", c[0]):
        continue
    if "F" in c[1]:
        francs = nombre(c[1]); entier = majoré = francs / Fraction("6.55957"); note = f"{c[1]} — {c[3]}"
    elif len(c) >= 6 and "€" in c[3]:
        entier, majoré, note = nombre(c[1]), nombre(c[3]), c[5]
    else:
        entier = majoré = nombre(c[1]); note = c[3]
    montants.append((iso(c[0]), entier, majoré, note))
montants.sort()
plafonds = []
for l in fiches["retraite_personnelle_minimum_plafond_retraite_bar.aspx"].splitlines():
    c = [x.strip() for x in l.split("|")]
    if re.fullmatch(r"\d\d/\d\d/\d{4}", c[0]):
        plafonds.append((iso(c[0]), nombre(c[1]), c[2]))
plafonds.sort()

o = []
o.append("""# Les montants publiés

> Module Baremes

Les montants annuels du minimum et le plafond mensuel tous régimes, tels que la
Cnav les publie (barèmes « Montant minimum à l'attribution de la retraite
personnelle » et « Montant du plafond des retraites pour l'attribution du minimum
contributif »). Les montants en francs sont convertis à 6,55957 F pour un euro.
Avant 2004 la majoration pour périodes cotisées n'existe pas : les deux montants
sont égaux.

```catala-metadata
déclaration structure MontantsDuMinimum:
  donnée depuis contenu date
  donnée non_majoré contenu argent
  donnée majoré contenu argent

déclaration structure PlafondMensuel:
  donnée depuis contenu date
  donnée montant contenu argent

```

```catala
déclaration montants_publiés contenu liste de MontantsDuMinimum égal à [""")
o.append(";\n".join(
    f"  # {n}\n  MontantsDuMinimum {{ -- depuis: |{d}| -- non_majoré: {catala(e)} -- majoré: {catala(m)} }}"
    for d, e, m, n in montants))
o.append("""]

déclaration plafonds_publiés contenu liste de PlafondMensuel égal à [""")
o.append(";\n".join(
    f"  # {n}\n  PlafondMensuel {{ -- depuis: |{d}| -- montant: {catala(m)} }}" for d, m, n in plafonds))
o.append("""]
```

```catala-metadata
## Les montants annuels en vigueur un jour donné.
déclaration montants_au contenu MontantsDuMinimum
  dépend de le_jour contenu date
  égal à
    contenu de m parmi (liste de m parmi montants_publiés tel que m.depuis <= le_jour)
      tel que m.depuis est maximum

## Le plafond mensuel du total des pensions en vigueur un jour donné.
déclaration plafond_au contenu argent
  dépend de le_jour contenu date
  égal à
    (contenu de p parmi (liste de p parmi plafonds_publiés tel que p.depuis <= le_jour)
      tel que p.depuis est maximum).montant
```""")
print("\n".join(o))
