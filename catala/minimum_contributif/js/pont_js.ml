(* Expose les règles Catala au JavaScript. Chaque fonction reçoit un tableau de nombres et en
   rend un autre : les montants en centimes entiers, la date en année, mois et jour aux trois
   premières cases, les booléens en 0 et 1. L'ordre des cases est celui des champs ci-dessous ;
   moteur/js/droit/minimum.js, seul à les appeler, leur redonne des noms. *)
open Catala_runtime
module Js = Jsoo_runtime.Js

let lire (t : Js.t array) i = Js.float_of_number t.(i)
let entier t i = integer_of_int (int_of_float (lire t i))
let vrai t i = lire t i <> 0.
let en_argent x = money_of_cents_string (Printf.sprintf "%.0f" x)
let argent t i = en_argent (lire t i)
let date t = date_of_numbers (int_of_float (lire t 0)) (int_of_float (lire t 1))
    (int_of_float (lire t 2))
let nombre = Js.number_of_float
let centimes m = nombre (float_of_string (integer_to_string (money_to_cents m)))
let en_nombre n = nombre (float_of_string (integer_to_string n))
let oui b = nombre (if b then 1. else 0.)
let montants t i = { Baremes.MontantsDuMinimum.depuis = date t; non_majore = argent t i;
  majore = argent t (i + 1) }
let donne x = Optional.Present (x, { filename = ""; start_line = 0; start_column = 0;
  end_line = 0; end_column = 0; law_headings = [] })

let minimum t =
  let open Minimum_contributif in
  let r = minimum_contributif {
    MinimumContributif_in.date_effet_in = date t; taux_plein_in = vrai t 3;
    trimestres_in = { Trimestres.valides_au_regime = entier t 4;
      valides_tous_regimes = entier t 5; cotises_au_regime = entier t 6;
      cotises_tous_regimes = entier t 7; parents_et_aidants = entier t 8 };
    duree_du_seuil_in = { DureeDuSeuil.cotises = entier t 9; parents_et_aidants = entier t 10;
      equivalents_fonction_publique = entier t 11 };
    duree_requise_in = entier t 12; duree_maximale_in = entier t 13;
    pension_in = argent t 14; surcote_in = argent t 15; majoration_handicap_in = argent t 16;
    montants_in = donne (montants t 17);
    (* Le plafond compte toutes les pensions de l'assuré : il s'applique à part (`reduit`). *)
    plafond_in = donne (en_argent 0.); trois_enfants_in = false;
    toutes_pensions_demandees_in = true; autres_pensions_in = en_argent 0.;
    complements_des_autres_regimes_in = en_argent 0. } in
  [| oui r.majoration_ouverte; centimes r.minimum_du; centimes r.complement_annuel |]

let avant_1983 t =
  let open Minimum_avant_1983 in
  let r = pension_minimum { PensionMinimum_in.date_effet_in = date t;
    regime_in = (match int_of_float (lire t 3) with
      | 0 -> Regime.RegimeGeneral | 1 -> Regime.SalariesAgricoles
      | _ -> Regime.ArtisansEtCommercants);
    au_taux_de_65_ans_in = vrai t 4; trimestres_in = entier t 5; ex_invalide_in = vrai t 6;
    minimum_entier_in = argent t 7; pension_in = argent t 8 } in
  [| centimes r.minimum_du; centimes r.complement |]

let avant_1973 t =
  let open Artisans_avant_1973 in
  let r = total_avec_avant1973 { TotalAvecAvant1973_in.date_effet_in = date t;
    trimestres_avant_1973_in = entier t 3; trimestres_depuis_1973_in = entier t 4;
    cotises_avant_1973_in = entier t 5; cotises_depuis_1973_in = entier t 6;
    duree_maximale_in = entier t 7; montants_in = montants t 8;
    majoration_ouverte_in = vrai t 10; pension_avant_1973_in = argent t 11;
    pension_depuis_1973_in = argent t 12; complement_in = argent t 13 } in
  [| centimes r.limite; centimes r.complement_servi |]

let proratise t =
  let open Minimum_international in
  let r = minimum_proratise { MinimumProratise_in.date_effet_in = date t;
    carriere_in = { Carriere.au_regime = entier t 3; cotises_au_regime = entier t 4;
      totale = entier t 5; totale_cotisee = entier t 6;
      parents_et_aidants_au_regime = entier t 7; parents_et_aidants = entier t 8;
      etrangeres_negligees = entier t 9 };
    duree_requise_in = entier t 10; duree_maximale_in = entier t 11;
    total_ramene_a_la_duree_maximale_in = vrai t 12; montants_in = montants t 13 } in
  [| oui r.majoration_ouverte; centimes r.minimum_proratise |]

let cultes t =
  let open Cultes in
  let r = majoration_des_cultes { MajorationDesCultes_in.date_effet_in = date t;
    annee_de_naissance_in = entier t 3; taux_plein_in = vrai t 4;
    cotises_du_seuil_in = entier t 5; duree_maximale_in = entier t 6;
    trimestres_avant_1979_in = entier t 7; cotises_1979_1997_in = entier t 8;
    forfait_maximal_in = argent t 9; montants_in = montants t 10 } in
  [| centimes r.majoration_1979_1997; en_nombre r.retenus_1979_1997; oui r.au_minimum_majore;
    centimes (money_of_decimal r.part_de_generation); centimes r.majoration_avant_1979;
    en_nombre r.retenus_avant_1979 |]

(* Une ligne par régime spécial : ses trimestres validés, puis cotisés. *)
let parts t =
  let open Regimes_speciaux in
  let n = (Array.length t - 2) / 2 in
  let r = durees_des_parts { DureesDesParts_in.valides_au_regime_general_in = entier t 0;
    duree_maximale_in = entier t 1;
    regimes_in = Array.init n (fun i ->
      { PartDuRegime.valides = entier t (2 + 2 * i); cotises = entier t (3 + 2 * i) }) } in
  Array.concat (Array.to_list (Array.map (fun (p : PartDuRegime.t) ->
    [| en_nombre p.valides; en_nombre p.cotises |]) r.retenues))

(* La date, le nombre de pensions du même jour, ces pensions, puis celles déjà servies : cinq
   cases chacune. *)
let cumul t =
  let open Cumul_avant_2004 in
  let simultanees = int_of_float (lire t 3) in
  let pension i = let d = 4 + 5 * i in
    { PensionAuMinimum.duree = entier t d; rang = entier t (d + 1); calculee = argent t (d + 2);
      minimum_entier = argent t (d + 3); portee_au_minimum = argent t (d + 4) } in
  let n = (Array.length t - 4) / 5 in
  let r = cumul_des_minimums { CumulDesMinimums_in.date_effet_in = date t;
    simultanees_in = Array.init simultanees pension;
    anterieures_in = Array.init (n - simultanees) (fun i -> pension (simultanees + i)) } in
  Array.map centimes r.CumulDesMinimums.servies

let en_decimal x = decimal_of_string (Printf.sprintf "%.12f" x)

let reduit t = [| centimes (Minimum_contributif.reduit_au_plafond (argent t 0) (argent t 1)
  (argent t 2) (en_decimal (lire t 3))) |]

let revision t =
  let open Revision in
  let r = revision_du_minimum { RevisionDuMinimum_in.pension_in = en_argent 0.;
    complement_avant_plafond_in = argent t 0; taux_majoration_enfants_in = en_decimal (lire t 1);
    autres_pensions_in = argent t 2; complements_des_autres_regimes_in = en_argent 0.;
    plafond_a_l_attribution_in = argent t 3;
    coefficient_de_revalorisation_in = en_decimal (lire t 4) } in
  [| centimes r.complement |]

let () =
  let exposer f = Obj.magic (Js.callback_with_arity 1 (fun js -> Js.array (f (Js.to_array js)))) in
  let global : Js.t = Js.pure_js_expr "globalThis" in
  Js.set global (Js.string "regleCatala") (Js.obj [|
    "minimum", exposer minimum; "avant1983", exposer avant_1983;
    "avant1973", exposer avant_1973; "proratise", exposer proratise;
    "cultes", exposer cultes; "parts", exposer parts; "cumul", exposer cumul;
    "reduit", exposer reduit; "revision", exposer revision |])
