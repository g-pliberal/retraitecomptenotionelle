(* Expose la règle Catala au JavaScript : un tableau de nombres en entrée, un autre en sortie.
   Les montants passent en centimes entiers, les dates en année, mois, jour. *)
open Catala_runtime
module Js = Jsoo_runtime.Js

let lire (t : Js.t array) i = Js.float_of_number t.(i)
let entier t i = integer_of_int (int_of_float (lire t i))
let vrai t i = lire t i <> 0.
let argent t i = money_of_cents_string (Printf.sprintf "%.0f" (lire t i))
let centimes m = Js.number_of_float (float_of_string (integer_to_string (money_to_cents m)))
let part d = Js.number_of_float (decimal_to_float d)
let oui b = Js.number_of_float (if b then 1. else 0.)

let minimum (js : Js.t) : Js.t =
  let t = Js.to_array js in
  let open Minimum_contributif in
  let date = date_of_numbers (int_of_float (lire t 0)) (int_of_float (lire t 1))
      (int_of_float (lire t 2)) in
  let r = minimum_contributif {
    MinimumContributif_in.date_effet_in = date;
    taux_plein_in = vrai t 3;
    trimestres_in = { Trimestres.valides_au_regime = entier t 4;
      valides_tous_regimes = entier t 5; cotises_au_regime = entier t 6;
      cotises_tous_regimes = entier t 7; parents_et_aidants = entier t 8 };
    duree_du_seuil_in = { DureeDuSeuil.cotises = entier t 9; parents_et_aidants = entier t 10;
      equivalents_fonction_publique = entier t 11 };
    duree_requise_in = entier t 12; duree_maximale_in = entier t 13;
    pension_in = argent t 14; surcote_in = argent t 15; majoration_handicap_in = argent t 16;
    trois_enfants_in = vrai t 17; toutes_pensions_demandees_in = vrai t 18;
    autres_pensions_in = argent t 19; complements_des_autres_regimes_in = argent t 20;
    montants_in = if Array.length t > 21 then
        Optional.Present ({ Baremes.MontantsDuMinimum.depuis = date; non_majore = argent t 21;
          majore = argent t 22 }, 
          { filename = ""; start_line = 0; start_column = 0; end_line = 0; end_column = 0;
            law_headings = [] })
      else Optional.Absent } in
  Js.array [| oui r.droit_ouvert; oui r.majoration_ouverte; part r.part_du_minimum;
    part r.part_de_la_majoration; centimes r.minimum_du; centimes r.complement_annuel;
    centimes r.complement_mensuel; centimes r.depassement; centimes r.majoration_enfants;
    centimes r.pension_mensuelle |]

let cumul (simultanees : Js.t) (anterieures : Js.t) : Js.t =
  let open Cumul_avant_2004 in
  let pensions js = Array.map (fun ligne ->
      let t = Js.to_array ligne in
      { PensionAuMinimum.duree = entier t 0; rang = entier t 1; calculee = argent t 2;
        minimum_entier = argent t 3; portee_au_minimum = argent t 4 }) (Js.to_array js) in
  let r = cumul_des_minimums { CumulDesMinimums_in.simultanees_in = pensions simultanees;
    anterieures_in = pensions anterieures } in
  Js.array (Array.map centimes r.CumulDesMinimums.servies)

let () =
  let global : Js.t = Js.pure_js_expr "globalThis" in
  Js.set global (Js.string "regleCatala") (Js.obj [|
    "minimum", Obj.magic (Js.callback_with_arity 1 minimum);
    "cumul", Obj.magic (Js.callback_with_arity 2 cumul) |])
