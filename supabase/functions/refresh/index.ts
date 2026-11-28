// Fonction Supabase « refresh » : déclenche le workflow GitHub Actions « collecte » (bouton « Actualiser maintenant »).
// Secrets (supabase secrets set) : GH_TOKEN (jeton GitHub fine-grained, permission « Actions: write » sur le dépôt),
// GH_REPO (ex. utilisateur/phd-immuno-suisse), ALLOWED_EMAILS (optionnel : e-mails autorisés, séparés par des virgules).
import { createClient } from "jsr:@supabase/supabase-js@2";

const cors = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Headers": "authorization, x-client-info, apikey, content-type",
  "Access-Control-Allow-Methods": "POST, OPTIONS",
};
const json = (o: unknown, status = 200) => new Response(JSON.stringify(o), { status, headers: { ...cors, "Content-Type": "application/json" } });

Deno.serve(async (req) => {
  if (req.method === "OPTIONS") return new Response("ok", { headers: cors });
  const sb = createClient(Deno.env.get("SUPABASE_URL")!, Deno.env.get("SUPABASE_ANON_KEY")!, {
    global: { headers: { Authorization: req.headers.get("Authorization") || "" } },
  });
  const { data: { user } } = await sb.auth.getUser();
  if (!user) return json({ error: "Connexion requise" }, 401);
  const allowed = (Deno.env.get("ALLOWED_EMAILS") || "").split(",").map((s) => s.trim().toLowerCase()).filter(Boolean);
  if (allowed.length && !allowed.includes((user.email || "").toLowerCase())) return json({ error: "Non autorisé" }, 403);
  const r = await fetch(`https://api.github.com/repos/${Deno.env.get("GH_REPO")}/actions/workflows/collecte.yml/dispatches`, {
    method: "POST",
    headers: { Authorization: `Bearer ${Deno.env.get("GH_TOKEN")}`, Accept: "application/vnd.github+json", "User-Agent": "phd-immuno-refresh" },
    body: JSON.stringify({ ref: "main" }),
  });
  return json({ started: r.status === 204, status: r.status }, r.status === 204 ? 200 : 502);
});
