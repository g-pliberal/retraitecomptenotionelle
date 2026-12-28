"""Pose un journal dans une COPIE du moteur : ce que `completer` reçoit et rend pour le minimum contributif."""
import sys
from pathlib import Path
f = Path(sys.argv[1]) / "js/droit/completer.js"
s = f.read_text(encoding="utf-8")
def un(avant, apres):
    global s
    assert s.count(avant) == 1, (s.count(avant), avant[:60])
    s = s.replace(avant, apres)
un("export function completer(...etape) {\n", """let interneDuMinimum = null;
export function completer(...etape) {
  interneDuMinimum = null;
  const servi = completerSansJournal(...etape);
  if (globalThis.journalDuMinimum && interneDuMinimum === null) {
    globalThis.journalDuMinimum.push({ sansContributif: true, servi, liquidees: etape[3],
      nature: etape[9] ?? "definitive", carriere: etape[1].carriere, durees: etape[1].durees });
  }
  if (globalThis.journalDuMinimum && interneDuMinimum !== null) {
    globalThis.journalDuMinimum.push({ ...interneDuMinimum, servi,
      liquidees: etape[3], servies: etape[5] ?? 0.0, serviesAuPlafond: etape[11] ?? etape[5] ?? 0.0, nationales: etape[8] ?? null,
      nature: etape[9] ?? "definitive", carriere: etape[1].carriere, durees: etape[1].durees });
  }
  return servi;
}
function completerSansJournal(...etape) {
""")
un("    limites = laLimite(eligiblesMinimum.filter(", "    const complementsAvantLimite = new Map(complements);\n    limites = laLimite(eligiblesMinimum.filter(")
un("    if (releveMinimum > 0) {\n      ajoutsDuMinimum = new Map(complements);\n", """    if (!mesure && partDuMinimum === 1.0) {
      interneDuMinimum = { regle, montantBase, montantMajore, plafond, avpf, majoree,
        trimestresCotises, pensionMinimum, eligibles: eligiblesMinimum,
        pensionsAvant: pensions.map((p) => ({ ...p })), complements: complementsAvantLimite, garantis: new Map(garantis), pensionsServies };
    }
    if (releveMinimum > 0) {
      ajoutsDuMinimum = new Map(complements);
""")
un("  const servi = part === 1.0 ? entier : completerAvecLeMinimum(part, {}, ...etape);\n",
   "  const servi = part === 1.0 ? entier : completerAvecLeMinimum(part, {}, ...etape);\n  servi.entierDuMinimum = entier;\n")
f.write_text(s, encoding="utf-8")
print("journal posé")
