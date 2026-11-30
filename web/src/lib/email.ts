import type { Contact, Lab, Offer } from "./types";

export type Lang = "fr" | "en" | "de";
export type Profile = { name: string; degree: string; university: string; expertise: string; motivation: string; availability: string };

const PROFILE_KEY = "phdimmuno.profile.v1";
export function loadProfile(): Profile {
  try {
    return { name: "", degree: "", university: "", expertise: "", motivation: "", availability: "", ...JSON.parse(localStorage.getItem(PROFILE_KEY) || "{}") };
  } catch {
    return { name: "", degree: "", university: "", expertise: "", motivation: "", availability: "" };
  }
}
export function saveProfile(p: Profile) {
  localStorage.setItem(PROFILE_KEY, JSON.stringify(p));
}

function salutation(c: Contact | null, lang: Lang): string {
  const n = c?.name?.replace(/^(Prof\.?\s*(Dr\.?\s*)?|Dr\.?\s*|PD\s+Dr\.?\s*)/i, "").trim();
  const last = n ? n.split(/\s+/).slice(-1)[0] : null;
  const isProf = /prof/i.test(c?.name || "") || /PI|Responsable/i.test(c?.role || "");
  if (lang === "fr") return last ? `Madame, Monsieur ${isProf ? "le Professeur " : ""}${last},`.replace("Madame, Monsieur le Professeur", "Madame la Professeure, Monsieur le Professeur") : "Madame, Monsieur,";
  if (lang === "de") return last ? `Sehr geehrte/r ${isProf ? "Prof. " : "Dr. "}${last},` : "Sehr geehrte Damen und Herren,";
  return last ? `Dear ${isProf ? "Prof." : "Dr."} ${last},` : "Dear Sir or Madam,";
}

const or = (v: string, fb: string) => (v && v.trim() ? v.trim() : fb);

export function buildOfferEmail(o: Offer, c: Contact | null, p: Profile, lang: Lang): { subject: string; body: string } {
  const title = o.title;
  const lab = o.lab || o.institution;
  const topic = (o.domains[0] || "immunology").toLowerCase();
  if (lang === "fr") {
    return {
      subject: `Candidature – ${title}`,
      body: `${salutation(c, "fr")}

Je me permets de vous contacter au sujet de l'offre « ${title} » publiée par ${o.institution}${o.lab ? ` (${o.lab})` : ""}.

${or(p.degree, "[Diplôme]")} ${p.university ? `de ${p.university}` : "[université]"}, je m'intéresse particulièrement à ${or(p.motivation, `[préciser le lien entre votre parcours et le projet en ${topic}]`)}.

Au cours de mon doctorat et de mes travaux de recherche, j'ai acquis une expertise en ${or(p.expertise, "[techniques / compétences : p. ex. cytométrie en flux, culture cellulaire, modèles in vivo, bioinformatique]")}, que je souhaiterais mettre au service de votre projet de recherche.

Je serais disponible ${or(p.availability, "[à partir de …]")}. Vous trouverez ci-joint mon CV, ma liste de publications et les coordonnées de mes référents.

${o.apply_url ? `(J'ai bien noté que les candidatures se font via : ${o.apply_url})\n\n` : ""}Je vous remercie de l'attention portée à ma candidature et reste à votre disposition pour un échange.

Veuillez agréer, ${c?.name ? "" : "Madame, Monsieur, "}l'expression de mes salutations distinguées.

${or(p.name, "[Prénom Nom]")}`,
    };
  }
  if (lang === "de") {
    return {
      subject: `Bewerbung – ${title}`,
      body: `${salutation(c, "de")}

mit grossem Interesse habe ich Ihre Ausschreibung „${title}“ (${o.institution}${o.lab ? `, ${o.lab}` : ""}) gelesen und möchte mich hiermit als Postdoc bewerben.

Ich habe ${or(p.degree, "[Abschluss]")}${p.university ? ` an der ${p.university}` : " [Universität]"} abgeschlossen. Besonders interessiert mich ${or(p.motivation, `[Bezug zwischen Ihrem Profil und dem Projekt im Bereich ${topic}]`)}.

Während meiner Ausbildung habe ich Erfahrung in ${or(p.expertise, "[Methoden / Kompetenzen, z. B. Durchflusszytometrie, Zellkultur, In-vivo-Modelle, Bioinformatik]")} gesammelt.

Ich stehe ${or(p.availability, "[ab …]")} zur Verfügung. Meinen Lebenslauf, meine Publikationsliste sowie die Kontaktdaten meiner Referenzen finden Sie im Anhang.

${o.apply_url ? `(Mir ist bekannt, dass Bewerbungen über folgendes Portal erfolgen: ${o.apply_url})\n\n` : ""}Für ein persönliches Gespräch stehe ich Ihnen gerne zur Verfügung.

Mit freundlichen Grüssen
${or(p.name, "[Vorname Name]")}`,
    };
  }
  return {
    subject: `Application – ${title}`,
    body: `${salutation(c, "en")}

I am writing to express my strong interest in the position "${title}" at ${o.institution}${o.lab ? ` (${o.lab})` : ""}.

I hold ${or(p.degree, "[degree]")}${p.university ? ` from ${p.university}` : " [university]"}, and I am particularly interested in ${or(p.motivation, `[how your background connects to this ${topic} project]`)}.

During my training I gained hands-on experience in ${or(p.expertise, "[techniques / skills, e.g. flow cytometry, cell culture, in vivo models, bioinformatics]")}, which I would be eager to apply to your research.

I would be available ${or(p.availability, "[from …]")}. Please find attached my CV, publication list and the contact details of my referees.

${o.apply_url ? `(I understand that applications are submitted via: ${o.apply_url})\n\n` : ""}Thank you for considering my application. I would be glad to discuss it further at your convenience.

Kind regards,
${or(p.name, "[First name Last name]")}`,
  };
}

export function buildLabEmail(l: Lab, c: Contact | null, p: Profile, lang: Lang): { subject: string; body: string } {
  const themes = l.themes.join(", ");
  if (lang === "fr")
    return {
      subject: `Candidature spontanée – postdoctorat (${l.name})`,
      body: `${salutation(c, "fr")}

Je me permets de vous adresser une candidature spontanée pour un poste de chercheur·e postdoctoral·e au sein de votre laboratoire (${l.name}, ${l.institution}). Vos travaux sur ${themes} correspondent étroitement à mon projet professionnel.

${or(p.degree, "[Diplôme]")}${p.university ? ` de ${p.university}` : " [université]"}, j'ai développé une expertise en ${or(p.expertise, "[techniques / compétences]")}. ${or(p.motivation, "[Expliquez ce qui vous attire précisément dans les recherches du laboratoire, en citant une publication récente.]")}

Je serais disponible ${or(p.availability, "[à partir de …]")} et serais heureux·se d'échanger sur d'éventuelles ouvertures de postes postdoctoraux ou de construire ensemble une demande de financement. Vous trouverez ci-joint mon CV et ma liste de publications.

Je vous remercie de votre attention et reste à votre disposition.

Veuillez agréer l'expression de mes salutations distinguées.

${or(p.name, "[Prénom Nom]")}`,
    };
  if (lang === "de")
    return {
      subject: `Initiativbewerbung – Postdoc (${l.name})`,
      body: `${salutation(c, "de")}

hiermit möchte ich mich initiativ für eine Postdoc-Stelle in Ihrer Gruppe (${l.name}, ${l.institution}) bewerben. Ihre Forschung zu ${themes} entspricht genau meinen wissenschaftlichen Interessen.

Ich habe ${or(p.degree, "[Abschluss]")}${p.university ? ` an der ${p.university}` : " [Universität]"} abgeschlossen und Erfahrung in ${or(p.expertise, "[Methoden / Kompetenzen]")} gesammelt. ${or(p.motivation, "[Was Sie an der Forschung der Gruppe besonders interessiert – idealerweise mit Bezug auf eine aktuelle Publikation.]")}

Ich stehe ${or(p.availability, "[ab …]")} zur Verfügung und würde mich über einen Austausch zu möglichen Postdoc-Stellen freuen. Lebenslauf und Publikationsliste finden Sie im Anhang.

Mit freundlichen Grüssen
${or(p.name, "[Vorname Name]")}`,
    };
  return {
    subject: `Postdoctoral position enquiry – ${l.name}`,
    body: `${salutation(c, "en")}

I am writing to enquire about potential postdoctoral opportunities in your group (${l.name}, ${l.institution}). Your work on ${themes} closely matches my research interests.

I hold ${or(p.degree, "[degree]")}${p.university ? ` from ${p.university}` : " [university]"} and have experience in ${or(p.expertise, "[techniques / skills]")}. ${or(p.motivation, "[Explain what specifically attracts you to the lab's research, ideally referring to a recent publication.]")}

I would be available ${or(p.availability, "[from …]")} and would be happy to discuss open postdoctoral positions or a joint fellowship application. Please find attached my CV and publication list.

Thank you for your time and consideration.

Kind regards,
${or(p.name, "[First name Last name]")}`,
  };
}

export function mailto(to: string | null | undefined, subject: string, body: string): string {
  return `mailto:${to || ""}?subject=${encodeURIComponent(subject)}&body=${encodeURIComponent(body)}`;
}
