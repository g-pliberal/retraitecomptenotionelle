# Une fiche pour chaque régime : les complémentaires que compte la DREES

*Action 193, 7 décembre 2026.*

**La demande.** Gilles, le 7 décembre : « J'aimerais que tous les régimes
soient traités de la même façon. Il faudrait connaître le ratio
cotisants/retraités. » Suite de `2026-12-07-une-fiche-par-regime-outre-mer-ircec.md`.

**Ce qui est fait.**
- `caisses_du_site.COMPLEMENTAIRES` : une complémentaire dont la DREES compte
  les retraités de droit direct (`effectifs_retraites.csv`) prend pour
  cotisants ceux de son régime de base au COR (`cotisants.csv`), parce que la
  loi affilie les mêmes personnes aux deux : code rural, L. 732-56, I et IV
  (le chef d'exploitation depuis 2003, le collaborateur et l'aide familial
  depuis 2011, LEGIARTI000051289591) ; code de la sécurité sociale, L. 654-1
  (tous les avocats, LEGIARTI000037057630). Source `DREES`, dite en note.
- La RCO agricole (« Agriculture ») et la complémentaire des avocats
  (« Indépendants et libéraux », avec le rendement de son point de 2026 :
  12,5229 € d'achat, 1,0262 € de service). Ses réserves sont dites comptées
  avec celles de la CNBF, où le COR les met (`texte.reserves`).
- Budget de lecture de `/caisses` relevé de 400 à 420 (416 lus), expliqué
  dans `tests/test_web.py`, en attendant la décision de Gilles.

**Exemple chiffré.** RCO 2024 : 425 916 cotisants pour 616 621 retraités de
droit direct, 1 cotisant pour 1,4 retraité ; 506 018 cotisants en 2014.
Avocats 2024 :
73 497 pour 15 731, 4,7 ; 100 € cotisés rapportent 8,19 € de pension par an.

**Ce qui reste.**
1. Les cinq ASV (PCV) : ni le recueil de la CNAVPL ni « La chronologie des
   chiffres de la CARMF 2025 » ne comptent leurs allocataires à part ; source
   cherchée : les rapports des sections (CARMF, CARPIMKO, CARCDSF, CAVP).
2. La section B de la CPRN, et les autres pastilles (outre-mer, État,
   régimes intégrés...).
3. La RCO : sa valeur de point seule (0,3954 € en 2026), sans prix publié.
