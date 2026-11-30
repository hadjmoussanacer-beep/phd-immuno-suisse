export type Contact = {
  name: string | null;
  role: string;
  email: string | null;
  phone: string | null;
  linkedin: string | null;
  institutional_page: string | null;
  lab_page: string | null;
  source_url: string;
  verified_at: string;
  verified: boolean;
  verification: string;
};

export type Criterion = {
  key: string;
  label: string;
  points: number;
  max: number;
  details: { kind: "ok" | "missing" | "unfavorable"; text: string }[];
};

export type Salary = {
  annual_min?: number;
  annual_max?: number;
  monthly_min?: number;
  monthly_max?: number;
  monthly_computed?: boolean;
  annual_computed?: boolean;
  text: string;
};

export type Offer = {
  id: string;
  title: string;
  title_fr?: string | null;
  kind: "offre";
  institution: string;
  lab: string | null;
  city: string | null;
  canton: string | null;
  canton_name: string | null;
  lat: number | null;
  lng: number | null;
  domains: string[];
  terms: string[];
  description: string | null;
  missions: string | null;
  requirements: string | null;
  degree: string | null;
  experience: string | null;
  experience_level: string;
  languages: string[];
  contract_type: string | null;
  duration: string | null;
  salary: Salary | null;
  funded: boolean | null;
  funding: string | null;
  date_published: string | null;
  deadline: string | null;
  deadline_note: string | null;
  start_date: string | null;
  url: string;
  apply_url: string | null;
  contacts: Contact[];
  lang: string;
  status: "active" | "uncertain" | "expired" | "closed" | "archived";
  status_reason?: string;
  verification_status: string;
  is_new: boolean;
  first_seen: string;
  last_seen: string;
  last_verified: string;
  last_changed: string;
  score: { total: number; criteria: Criterion[] };
  source_links: { id: string; name: string; url: string; first_seen: string; last_seen: string }[];
  sources: string[];
  lab_ids?: string[];
  manual_note?: string | null;
  country: "ch" | "fr";
  currency: "CHF" | "EUR";
  category: "ouverte" | "scientifique" | "a_verifier" | "archivee";
  job_level?: "postdoc" | "scientifique" | "à vérifier";
  level_reason?: string;
  review_reasons?: string[];
  apply_check?: { ok: boolean | null; code: number | null; checked_at: string; how: string };
  found_via?: string | null;
  region?: string | null;
  department?: string | null;
  dept_code?: string | null;
  unit_code?: string | null;
  documents?: string | null;
  // détail uniquement
  text_original?: string;
  text_fr?: string | null;
  translation?: string;
  history?: { ts: string; change: string; details: Record<string, unknown> }[];
};

export type Lab = {
  id: string;
  country?: "ch" | "fr";
  region?: string | null;
  dept_name?: string | null;
  name: string;
  pi: string | null;
  institution: string;
  department: string | null;
  city: string | null;
  canton: string | null;
  canton_name: string | null;
  lat: number | null;
  lng: number | null;
  themes: string[];
  url: string;
  found_on: string;
  contacts: Contact[];
  pi_confirmed: boolean;
  verification: string;
  status: string;
  last_verified: string;
};

export type Meta = {
  country?: string;
  categories?: Record<string, number>;
  generated: string;
  last_run: { started: string; finished: string; trigger: string; stats: Record<string, number> } | null;
  counts: Record<string, number>;
};

export type SourceInfo = {
  monitored: {
    id: string; name: string; type: string; home: string | null; ok: boolean | null; last_check: string | null;
    last_success: string | null; items: number | null; error: string | null; offers_total: number; duration: number | null;
    state?: "ok" | "aucune_offre" | "aucune_annonce" | "inaccessible" | null; detail?: string | null; last_with_offers?: string | null; pc_only?: boolean;
  }[];
  not_collected: { id: string; name: string; home: string; reason: string; advice: string }[];
  errors: { ts: string; source_id: string; url: string; message: string }[];
  rejected_summary: { reason: string; c: number }[];
  runs: { id: number; started: string; finished: string | null; trigger: string; stats: Record<string, number> }[];
};

export type Notice = { country?: "ch" | "fr"; id: string; ts: string; type: "new" | "deadline"; offer_id: string; title: string; body: string; score: number };

export type AppStatus = "aucun" | "intéressante" | "à préparer" | "contact sollicité" | "candidature envoyée" | "entretien" | "réponse positive" | "refus" | "abandon";

export type Tracking = {
  favorite?: boolean;
  status?: AppStatus;
  notes?: string;
  contacted_at?: string | null;
  applied_at?: string | null;
  response?: string;
  response_at?: string | null;
  interviews?: { date: string; note: string }[];
  followup_at?: string | null;
  updated_at?: string;
  kind?: "offer" | "lab" | "prefs";
  title?: string;
  country?: "ch" | "fr";
  // préférences (ligne « __prefs__ ») : pays et régions/cantons suivis pour les alertes
  countries?: ("ch" | "fr")[];
  regions?: { ch?: string[]; fr?: string[] };
  min_score?: number;
};
