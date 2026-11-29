/**
 * Repasser le test d'admission après la fin d'une période de 3 mois.
 *
 * Le serveur signale une admission expirée par `admissionExpiree: <parcours>` dans ses
 * refus (leçon, quiz, validation). Les écrans s'en servent pour offrir le seul geste utile —
 * repasser le test — au lieu du seul « Retour à la leçon », qui ramenait l'étudiant devant
 * le même refus.
 */

/** Où se passe le test d'un parcours : le MEAL garde son test historique sur /elearning. */
export function adresseTestAdmission(programId: string): string {
  return programId === "meal" ? "/elearning?test=meal" : `/academy/test/${programId}`;
}

/**
 * Ce que coûte une ré-admission — dit AVANT le clic, jamais découvert après.
 * Le cursus MEAL efface ses leçons validées et repart d'un planning neuf (grantAdmission,
 * api/index.ts) ; les autres parcours conservent leur progression (grantProgramAdmission).
 */
export function consequenceReadmission(programId: string): string {
  return programId === "meal"
    ? "Le test réussi ouvre une nouvelle période de 3 mois. Le cursus MEAL repart alors de zéro : les leçons déjà validées sont effacées et un nouveau planning commence."
    : "Le test réussi ouvre une nouvelle période de 3 mois. Vos leçons déjà validées sont conservées.";
}
