import type { SupabaseClient, Session } from "@supabase/supabase-js";

function urlB64ToUint8Array(base64: string) {
  const padding = "=".repeat((4 - (base64.length % 4)) % 4);
  const raw = atob((base64 + padding).replace(/-/g, "+").replace(/_/g, "/"));
  return Uint8Array.from([...raw].map((c) => c.charCodeAt(0)));
}

export function pushSupport(): { ok: boolean; reason?: string } {
  if (!("serviceWorker" in navigator)) return { ok: false, reason: "Ce navigateur ne gère pas les service workers." };
  if (!("PushManager" in window)) {
    const ios = /iphone|ipad|ipod/i.test(navigator.userAgent);
    return {
      ok: false,
      reason: ios
        ? "Sur iPhone/iPad, les notifications push nécessitent iOS 16.4+ et l'installation de l'application sur l'écran d'accueil (Partager → « Sur l'écran d'accueil »), puis l'ouverture depuis l'icône."
        : "Ce navigateur ne gère pas les notifications push.",
    };
  }
  if (!window.isSecureContext) return { ok: false, reason: "Les notifications push exigent HTTPS (ou localhost)." };
  return { ok: true };
}

export async function subscribePush(sb: SupabaseClient, session: Session, vapidKey: string, minScore: number) {
  const perm = await Notification.requestPermission();
  if (perm !== "granted") throw new Error("Permission de notification refusée.");
  const reg = await navigator.serviceWorker.ready;
  let sub = await reg.pushManager.getSubscription();
  if (!sub) sub = await reg.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: urlB64ToUint8Array(vapidKey) });
  const json = sub.toJSON();
  const { error } = await sb.from("push_subscriptions").upsert(
    { user_id: session.user.id, endpoint: json.endpoint, subscription: json, min_score: minScore, user_agent: navigator.userAgent.slice(0, 200) },
    { onConflict: "endpoint" },
  );
  if (error) throw new Error(error.message);
}

export async function unsubscribePush(sb: SupabaseClient | null) {
  const reg = await navigator.serviceWorker.ready;
  const sub = await reg.pushManager.getSubscription();
  if (sub) {
    if (sb) await sb.from("push_subscriptions").delete().eq("endpoint", sub.endpoint);
    await sub.unsubscribe();
  }
}

export async function currentPush(): Promise<boolean> {
  if (!("serviceWorker" in navigator) || !("PushManager" in window)) return false;
  const reg = await navigator.serviceWorker.getRegistration();
  return !!(reg && (await reg.pushManager.getSubscription()));
}

/** Notification locale (onglet ouvert), sans serveur : nouvelles offres depuis la dernière visite. */
export async function localNotify(title: string, body: string, url: string) {
  if (!("Notification" in window) || Notification.permission !== "granted") return;
  const reg = await navigator.serviceWorker?.getRegistration();
  if (reg) reg.showNotification(title, { body, icon: "./icons/icon-192.png", badge: "./icons/icon-192.png", data: { url } });
  else new Notification(title, { body });
}
