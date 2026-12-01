"""La règle Catala des travailleurs manuels contre le moteur.
    node moteur_tm.mjs <dépôt> > moteur_tm.tsv ; python3 comparer_tm.py moteur_tm.tsv
Le moteur ne compte pas les cinq ans de travaux (approximation déclarée de la
fiche) : « travail pénible déclaré » y vaut cinq ans. Après soixante-cinq ans le
taux plein vient de l'âge : on ne compare le bénéfice qu'avant."""
import collections
import sys

from regles_py import travailleurs_manuels

n = 0
exigences = collections.OrderedDict()
benefices = collections.Counter()
exemples = {}
for ligne in open(sys.argv[1]):
    date, age, t, travail, exigence, ok = map(int, ligne.split())
    n += 1
    annees, taux = travailleurs_manuels((date // 10000, date // 100 % 100, date % 100), age, t,
                                        5 if travail else 0)
    catala = -1 if annees is None else annees * 4
    if catala != exigence:
        exigences.setdefault((catala, exigence), []).append(date // 100)
    if age < 780 and taux != bool(ok):
        cle = (date // 100, taux, bool(ok))
        benefices[cle] += 1
        exemples.setdefault(cle, (age, t, travail))
print(f"{n} cas comparés")
print("Écarts sur la durée exigée (trimestres ; -1 : pas de règle) :", "aucun" if not exigences else "")
for (c, m), mois in exigences.items():
    mois = sorted(set(mois))
    print(f"  texte {c}, moteur {m} : dates d'effet de {mois[0]} à {mois[-1]} ({len(mois)} mois)")
print("Écarts sur le bénéfice du taux de 65 ans avant 65 ans :", "aucun" if not benefices else sum(benefices.values()))
par_sens = collections.defaultdict(list)
for (mois, c, m), k in benefices.items():
    par_sens[(c, m)].append((mois, k))
for (c, m), l in par_sens.items():
    l.sort()
    age, t, travail = exemples[(l[0][0], c, m)]
    print(f"  texte {c}, moteur {m} : de {l[0][0]} à {l[-1][0]} ({len(l)} mois, {sum(k for _, k in l)} cas) ;"
          f" par exemple âge {age} mois, {t} trimestres, travail déclaré {travail}")
