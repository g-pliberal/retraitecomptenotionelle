# Mayotte : le salarié cotise aux taux de sa caisse, sous son plafond

**La demande.** Le 4 décembre, le propriétaire demande d'intégrer en priorité les régimes
du dossier du projet absents de `main`. Pour Mayotte
(`architecture/salaries-de-mayotte/` des fichiers du projet, préparé le
24 novembre), la partie qui n'attend aucune décision : les cotisations (étape 4
du dossier). Règle 1 du projet : le texte est clair. Sur Opus 5.5, relu sur
Fable 5.2 ; aucun autre chantier sur Mayotte.

**Les textes.** Décret n° 2003-589, article 21 (LEGIARTI000006781041 et ses
rédactions de 2010 et 2012) : taux « fixés à 10 % pour l'employeur et à 4 %
pour le salarié », sous le plafond de l'article 19, II, de l'ordonnance
n° 2002-411. Sa notice (JORFTEXT000000240389) : une « montée en puissance des
cotisations jusqu'en 1991 », un taux qui « reste inchangé » en 2003. Depuis
2012, l'article 4 du décret n° 2011-2085, ses deux premières colonnes
(LEGIARTI000025097520, LEGIARTI000026514552, et LEGIARTI000053469930 depuis
2026, au tableau tourné), « dans la limite du plafond » (ordonnance
n° 96-1122, article 28-2) ; rien sur la totalité.

**Fait.** `dila_legi_taux_mayotte.py` lit toutes les rédactions de l'article 4,
le tableau tourné de 2026 compris, et rend la série `salaries` au 1er janvier.
`legislation/taux_cotisation_mayotte.csv` transcrit 1987-2011 ;
`verifier_donnees.py` verse les deux dans `taux_cotisation_annuels.csv`, où
Mayotte ne porte plus la série du régime général : `certifiee` depuis 2003,
`moyenne` en 2002, `estimee` de 1987 à 2001 (arrêtés préfectoraux non lus). Le
compte et la fiche de paie du salarié s'arrêtent au plafond de la caisse, comme
ceux de l'indépendant (Python et JavaScript). Le bloc `cotisation` de la fiche
`cssm_mayotte` porte les taux de la caisse jusqu'en 2036.

**Ce qui bouge.** Le compte notionnel du salarié de Mayotte, non sa pension de
base. 12 000 € en 2015 : 1 707,60 € versés au compte, non 2 094,00 € ;
30 000 € en 2020 : 23 208 × 14,78 % = 3 430,14 €, non 5 325,00 € ; 10 000 €
en 2005 : 1 400 €, non 1 645 €. Le témoin du droit (`fusion.fusionner`) est
refait.

**La relecture.** Fable a trouvé, et la session a corrigé : 2012 à 4,00 %,
quand la rédaction du 1er janvier dit 4,11 % et que celle du 21 octobre n'a pas
d'effet rétroactif (décret n° 2012-1168, articles 19 et 23) ; 1991-2001 en
`moyenne`, que la notice ne fonde pas ; un test hors des deux plafonds ; un
lecteur du tableau tourné qui pouvait lire de travers sans erreur.

**Vérifié.** `tests/test_mayotte.py`, trente-trois cas ; la suite rapide.

**Reste.** Le plafond de la caisse avant 2005 (9 900 € en 2003, article 21 ;
étape 3 du dossier) : avant 2005, le compte reste assis sous celui de la
Sécurité sociale. La formule du décret de 1987 et la liquidation à nouveau de
2003 (étape 5), le minimum, les années du salaire moyen, les coefficients de
2004 à 2012 : étapes suivantes, sans décision. La minoration et le Smig
d'avant 2002 attendent le propriétaire. Hors du diff : la fiche de paie du profil
`salarie_prive` prélève au salarié de Mayotte la contribution d'équilibre
général de l'Agirc-Arrco, qui ne s'y applique pas.
