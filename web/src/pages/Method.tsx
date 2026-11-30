import { Section } from "../components/ui";

export default function Method() {
  return (
    <div className="grid gap-4 max-w-4xl">
      <h1 className="text-2xl font-bold tracking-tight">Méthode, fiabilité et score</h1>
      <Section title="Score de pertinence sur 100">
        <table className="data">
          <thead><tr><th>Critère</th><th>Points</th><th>Comment il est calculé</th></tr></thead>
          <tbody>
            <tr><td>Correspondance avec l'immunologie</td><td>40</td><td>Termes immunologiques (FR/EN/DE/IT) dans l'intitulé (jusqu'à 32) puis dans la description (T/B cells, cytokines, vaccins, auto-immunité, infection…).</td></tr>
            <tr><td>Rémunération et contrat</td><td>20</td><td>Salaire chiffré (10), type de contrat (5), durée du contrat ou date de prise de poste (5).</td></tr>
            <tr><td>Fraîcheur</td><td>15</td><td>Âge de l'annonce : ≤ 7 j : 15 · ≤ 30 j : 12 · ≤ 60 j : 9 · ≤ 120 j : 6 · au-delà : 3. Date limite dépassée : 0.</td></tr>
            <tr><td>Contacts professionnels</td><td>15</td><td>Contact nominatif vérifié (15), e-mail personnel sans nom certain (12), adresse générique (8), aucun (0).</td></tr>
            <tr><td>Qualité des informations</td><td>10</td><td>Proportion des 10 champs clés renseignés (laboratoire, ville, description, missions, exigences, langues, date limite, prise de poste, durée, publication).</td></tr>
          </tbody>
        </table>
        <p className="text-sm muted mt-3">Chaque fiche détaille son score. Une information <b>manquante</b> (non publiée par la source) est affichée comme telle et distinguée d'un critère <b>défavorable</b> (bourse à obtenir, date limite dépassée, lien indirect avec l'immunologie).</p>
      </Section>
      <Section title="Fiabilité des données">
        <ul className="list-disc pl-5 text-sm grid gap-1.5 muted">
          <li>Aucune offre, adresse e-mail ou numéro de téléphone n'est inventé : seuls les éléments présents <b>littéralement</b> sur la page officielle sont retenus, avec le lien de la source et la date de vérification.</li>
          <li>Une offre est « <b>vérifiée</b> » si sa page officielle a été consultée avec succès dans les 48 dernières heures et qu'elle figure toujours sur le portail source. Sinon elle est « <b>statut incertain</b> ».</li>
          <li>Les annonces retirées (HTTP 404/410, « poste pourvu ») sont fermées puis archivées ; les offres dont la date limite est dépassée sont marquées expirées puis archivées après 30 jours. L'historique des modifications est conservé.</li>
          <li><b>Périmètre : emplois rémunérés accessibles après le doctorat.</b> Priorité aux <b>emplois postdoctoraux</b> (Postdoctoral Researcher / Fellow / Scientist / Research Associate, Postdoktorand·in, chercheur·e postdoctoral·e ou contractuel·le). Une catégorie distincte, « <b>Emplois scientifiques</b> », regroupe les postes hors postdoc qui exigent le doctorat et restent accessibles en début de carrière (Research Scientist, Research Fellow, Junior Scientist, chercheur·e, chargé·e de recherche, Wissenschaftler·in), en CDD comme en CDI. Recherches en français, anglais et allemand. Sont écartés automatiquement : offres de doctorat et tout poste consistant à préparer un doctorat (PhD student/candidate/position, doctorant·e, Doktorand·in, Promotionsstelle, contrat doctoral, thèse, CIFRE, programmes doctoraux, « opportunity to pursue a PhD », « Möglichkeit zur Promotion »), stages, masters, formations, bourses à obtenir, postes seniors, techniques ou cliniques, offres hors du pays de l'espace. Un contrôle final bloque toute offre de doctorat à l'export, en ligne et avant chaque déploiement du site. La mention « PhD required » est un critère favorable, jamais un motif de rejet. Les motifs d'exclusion sont visibles dans « Sources & collecte ».</li>
          <li>Avant publication dans « Emplois vérifiés » ou « Emplois scientifiques » : emploi (et non formation), niveau postdoctoral ou poste de chercheur de début de carrière, doctorat exigé, rémunération ou contrat mentionnés, thématique immunologique, offre active (page officielle consultée, date limite non dépassée), lien de candidature testé. Toute réserve place l'offre dans « <b>À vérifier</b> », avec la raison affichée.</li>
          <li>Les doublons entre plateformes sont fusionnés (même intitulé normalisé et même établissement, ou similarité ≥ 88 %).</li>
          <li>Les traductions françaises sont produites hors-ligne (Argos Translate) ; le texte original reste accessible sur chaque fiche.</li>
          <li>Les liens « LinkedIn – Rechercher » sont de simples recherches par nom, pas des profils vérifiés. Un profil n'est affiché comme tel que s'il est publié sur la page officielle.</li>
        </ul>
      </Section>
      <Section title="Respect des sources">
        <p className="text-sm muted">La collecte respecte robots.txt, espace les requêtes (≥ 2 s par domaine), s'identifie comme robot de veille personnelle et ne contourne aucune protection anti-bot. Les pages déjà connues ne sont re-téléchargées qu'au plus toutes les 12 heures.</p>
      </Section>
    </div>
  );
}
