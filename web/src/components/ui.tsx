import { useState, type ReactNode } from "react";
import type { Contact, Offer } from "../lib/types";
import { cls, daysUntil, fmtDate, fmtShort, ND, scoreTone, STATUS_LABEL } from "../lib/format";
import { useStore } from "../lib/store";

/* ---------- icônes (traits 1.8px, 20px) ---------- */
const P: Record<string, string> = {
  home: "M3 10.5 12 3l9 7.5V20a1 1 0 0 1-1 1h-5v-6H9v6H4a1 1 0 0 1-1-1z",
  list: "M8 6h13M8 12h13M8 18h13M3.5 6h.01M3.5 12h.01M3.5 18h.01",
  spark: "M12 3v4M12 17v4M3 12h4M17 12h4M5.6 5.6l2.8 2.8M15.6 15.6l2.8 2.8M5.6 18.4l2.8-2.8M15.6 8.4l2.8-2.8",
  map: "M9 4 3 6v14l6-2 6 2 6-2V4l-6 2-6-2zM9 4v14M15 6v14",
  flask: "M9 3h6M10 3v6L4.5 18.5A1.7 1.7 0 0 0 6 21h12a1.7 1.7 0 0 0 1.5-2.5L14 9V3M7.5 14h9",
  briefcase: "M4 7h16a1 1 0 0 1 1 1v11a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1V8a1 1 0 0 1 1-1zM9 7V5a1 1 0 0 1 1-1h4a1 1 0 0 1 1 1v2M3 13h18",
  server: "M4 4h16v6H4zM4 14h16v6H4zM8 7h.01M8 17h.01",
  bell: "M6 16V11a6 6 0 1 1 12 0v5l1.5 2h-15zM10 21h4",
  refresh: "M20 11a8 8 0 1 0-2.3 5.7M20 4v7h-7",
  star: "m12 3 2.7 5.6 6.1.9-4.4 4.3 1 6.1L12 17l-5.4 2.9 1-6.1L3.2 9.5l6.1-.9z",
  mail: "M3 6h18v12H3zM3 7l9 6 9-6",
  phone: "M5 4h4l2 5-2.5 1.5a11 11 0 0 0 5 5L15 13l5 2v4a1 1 0 0 1-1 1A16 16 0 0 1 4 5a1 1 0 0 1 1-1z",
  link: "M10 14a4 4 0 0 0 5.7 0l3-3a4 4 0 0 0-5.7-5.7l-1 1M14 10a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.7 5.7l1-1",
  ext: "M14 4h6v6M20 4l-9 9M18 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1h5",
  check: "m4 12 5 5L20 6",
  x: "M6 6l12 12M18 6 6 18",
  info: "M12 8h.01M11 12h1v5h1M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18z",
  alert: "M12 9v4M12 17h.01M10.3 3.9 2.4 18a2 2 0 0 0 1.7 3h15.8a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0z",
  search: "M11 19a8 8 0 1 1 0-16 8 8 0 0 1 0 16zM21 21l-4.3-4.3",
  filter: "M3 5h18M6 12h12M10 19h4",
  grid: "M4 4h7v7H4zM13 4h7v7h-7zM4 13h7v7H4zM13 13h7v7h-7z",
  table: "M3 5h18v14H3zM3 10h18M3 15h18M9 5v14",
  download: "M12 4v11M7 10l5 5 5-5M4 20h16",
  user: "M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8zM4 21a8 8 0 0 1 16 0",
  moon: "M20 14.5A8 8 0 0 1 9.5 4a8 8 0 1 0 10.5 10.5z",
  sun: "M12 4V2M12 22v-2M4 12H2M22 12h-2M5.6 5.6 4.2 4.2M19.8 19.8l-1.4-1.4M5.6 18.4l-1.4 1.4M19.8 4.2l-1.4 1.4M12 17a5 5 0 1 0 0-10 5 5 0 0 0 0 10z",
  menu: "M4 6h16M4 12h16M4 18h16",
  pin: "M12 21s7-6.1 7-11.5A7 7 0 0 0 5 9.5C5 14.9 12 21 12 21zM12 12a2.5 2.5 0 1 0 0-5 2.5 2.5 0 0 0 0 5z",
  calendar: "M4 6h16v15H4zM4 10h16M8 3v4M16 3v4",
  copy: "M8 8h12v12H8zM4 16V4h12",
  cloud: "M7 18a5 5 0 1 1 1-9.9A6 6 0 0 1 19 10a4 4 0 0 1-1 7.9z",
  settings: "M12 15a3 3 0 1 0 0-6 3 3 0 0 0 0 6zM19.4 15a1.7 1.7 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-1.8-.3 1.7 1.7 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.1a1.7 1.7 0 0 0-1.1-1.5 1.7 1.7 0 0 0-1.8.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 .3-1.8 1.7 1.7 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.1a1.7 1.7 0 0 0 1.5-1.1 1.7 1.7 0 0 0-.3-1.8l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 1.8.3H9a1.7 1.7 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 1 1.5 1.7 1.7 0 0 0 1.8-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0-.3 1.8V9a1.7 1.7 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1z",
  archive: "M3 4h18v4H3zM5 8v12h14V8M10 12h4",
};
export function Icon({ name, size = 18, className = "", fill = false }: { name: keyof typeof P | string; size?: number; className?: string; fill?: boolean }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill={fill ? "currentColor" : "none"} stroke="currentColor" strokeWidth={1.8} strokeLinecap="round" strokeLinejoin="round" className={cls("flex-none", className)} aria-hidden="true">
      <path d={P[name] || P.info} />
    </svg>
  );
}

export function Val({ v, children }: { v: unknown; children?: ReactNode }) {
  if (v === null || v === undefined || v === "" || (Array.isArray(v) && v.length === 0)) return <span className="nd">{ND}</span>;
  return <>{children ?? String(v)}</>;
}

export function ScoreBadge({ score, size = "md" }: { score: number; size?: "md" | "sm" }) {
  return (
    <div className={cls("score", scoreTone(score), size === "sm" && "!w-9 !h-9 !text-sm !rounded-lg")} title={`Score de pertinence : ${score}/100`} aria-label={`Score ${score} sur 100`}>
      {score}
    </div>
  );
}

export function StatusChip({ o }: { o: Offer }) {
  if (o.status === "active" && o.verification_status === "vérifiée")
    return (
      <span className="chip chip-ok" title={`Annonce vérifiée sur la source officielle le ${fmtDate(o.last_verified, true)}`}>
        <Icon name="check" size={13} /> Vérifiée
      </span>
    );
  if (o.status === "active" || o.status === "uncertain")
    return (
      <span className="chip chip-warn" title={o.status_reason || "Statut à confirmer"}>
        <Icon name="alert" size={13} /> Statut incertain
      </span>
    );
  return <span className="chip chip-bad">{STATUS_LABEL[o.status] || o.status}</span>;
}

export function DeadlineChip({ o }: { o: Offer }) {
  const d = daysUntil(o.deadline);
  if (d === null) return o.deadline_note ? <span className="chip" title={o.deadline_note}><Icon name="calendar" size={13} /> Sans date fixe</span> : null;
  if (d < 0) return <span className="chip chip-bad"><Icon name="calendar" size={13} /> Clôturée</span>;
  return (
    <span className={cls("chip", d <= 7 ? "chip-bad" : d <= 30 ? "chip-warn" : "")} title={`Date limite : ${fmtDate(o.deadline)}`}>
      <Icon name="calendar" size={13} /> {d === 0 ? "Dernier jour" : `J-${d}`} · {fmtShort(o.deadline)}
    </span>
  );
}

export function FavButton({ id, title, kind = "offer", country }: { id: string; title?: string; kind?: "offer" | "lab"; country?: "ch" | "fr" }) {
  const { get, update } = useStore();
  const t = get(id);
  return (
    <button
      className={cls("btn btn-ghost btn-sm !px-2", t.favorite && "text-amber-500")}
      onClick={(e) => {
        e.preventDefault();
        e.stopPropagation();
        update(id, { favorite: !t.favorite, title, kind, ...(country ? { country } : {}) });
      }}
      aria-pressed={!!t.favorite}
      title={t.favorite ? "Retirer des favoris" : "Ajouter aux favoris"}
    >
      <Icon name="star" size={20} fill={!!t.favorite} />
    </button>
  );
}

export function Section({ title, children, right, id }: { title: string; children: ReactNode; right?: ReactNode; id?: string }) {
  return (
    <section className="card p-4 sm:p-5" id={id}>
      <div className="flex items-center justify-between gap-3 mb-3">
        <h2 className="font-semibold text-[1.02rem]">{title}</h2>
        {right}
      </div>
      {children}
    </section>
  );
}

export function ContactCard({ c, onEmail }: { c: Contact; onEmail?: (c: Contact) => void }) {
  const li = c.linkedin || (c.name ? `https://www.linkedin.com/search/results/people/?keywords=${encodeURIComponent(c.name)}` : null);
  return (
    <div className="rounded-xl border hair p-3.5 flex flex-col gap-2">
      <div className="flex items-start justify-between gap-2">
        <div>
          <div className="font-semibold">{c.name || <span className="nd">Nom non publié</span>}</div>
          <div className="text-sm muted">{c.role}</div>
        </div>
        {c.verified && (
          <span className="chip chip-ok" title={c.verification}>
            <Icon name="check" size={12} /> Vérifié
          </span>
        )}
      </div>
      <dl className="text-sm grid gap-1">
        <div className="flex gap-2"><Icon name="mail" size={16} className="subtle mt-0.5" />{c.email ? <a className="text-[var(--color-brand-2)] dark:text-sky-300 break-all underline-offset-2 hover:underline" href={`mailto:${c.email}`}>{c.email}</a> : <span className="nd">E-mail non disponible</span>}</div>
        <div className="flex gap-2"><Icon name="phone" size={16} className="subtle mt-0.5" />{c.phone ? <a href={`tel:${c.phone.replace(/\s/g, "")}`} className="hover:underline">{c.phone}</a> : <span className="nd">Téléphone non disponible</span>}</div>
        {(c.institutional_page || c.lab_page) && (
          <div className="flex gap-2"><Icon name="link" size={16} className="subtle mt-0.5" /><a className="hover:underline break-all" href={c.institutional_page || c.lab_page || "#"} target="_blank" rel="noreferrer">Page institutionnelle / laboratoire</a></div>
        )}
      </dl>
      <div className="flex flex-wrap gap-2 mt-1">
        {c.email && onEmail && (
          <button className="btn btn-sm btn-primary" onClick={() => onEmail(c)}><Icon name="mail" size={15} /> Préparer un e-mail</button>
        )}
        {c.phone && <a className="btn btn-sm" href={`tel:${c.phone.replace(/\s/g, "")}`}><Icon name="phone" size={15} /> Appeler</a>}
        {li && (
          <a className="btn btn-sm" href={li} target="_blank" rel="noreferrer" title={c.linkedin ? "Profil LinkedIn publié sur la page officielle" : "Recherche LinkedIn par nom (profil non vérifié)"}>
            in {c.linkedin ? "Profil" : "Rechercher"}
          </a>
        )}
      </div>
      <div className="text-xs subtle">
        Source : <a className="underline break-all" href={c.source_url} target="_blank" rel="noreferrer">{c.source_url.replace(/^https?:\/\//, "").slice(0, 70)}</a> · vérifié le {fmtShort(c.verified_at)}
      </div>
    </div>
  );
}

export function BarList({ items, onPick, max }: { items: { label: string; value: number }[]; onPick?: (l: string) => void; max?: number }) {
  const top = Math.max(1, ...items.map((i) => i.value));
  const shown = max ? items.slice(0, max) : items;
  if (!items.length) return <p className="text-sm nd">Aucune donnée.</p>;
  return (
    <ul className="grid gap-2.5" role="list">
      {shown.map((i) => (
        <li key={i.label}>
          <button className="w-full text-left group" onClick={() => onPick?.(i.label)} title={`${i.label} : ${i.value} offre(s)`} disabled={!onPick}>
            <div className="flex justify-between text-sm mb-1 gap-3">
              <span className="truncate group-hover:underline">{i.label}</span>
              <span className="font-semibold tabular-nums">{i.value}</span>
            </div>
            <div className="bar-track"><div className="bar-fill" style={{ width: `${(100 * i.value) / top}%` }} /></div>
          </button>
        </li>
      ))}
    </ul>
  );
}

export function Empty({ title, children }: { title: string; children?: ReactNode }) {
  return (
    <div className="card p-8 text-center">
      <div className="mx-auto mb-3 w-11 h-11 rounded-full grid place-items-center bg-[var(--color-accent-soft)] text-[#0b6e60]"><Icon name="search" /></div>
      <h3 className="font-semibold">{title}</h3>
      {children && <div className="text-sm muted mt-1.5">{children}</div>}
    </div>
  );
}

export function Tabs<T extends string>({ value, onChange, items }: { value: T; onChange: (v: T) => void; items: { v: T; label: string; count?: number }[] }) {
  return (
    <div className="inline-flex p-1 rounded-xl border hair bg-[var(--card)] gap-1 scroll-x max-w-full" role="tablist">
      {items.map((i) => (
        <button key={i.v} role="tab" aria-selected={value === i.v} onClick={() => onChange(i.v)}
          className={cls("px-3 py-1.5 rounded-lg text-sm font-semibold whitespace-nowrap min-h-[36px]", value === i.v ? "bg-[var(--color-brand)] text-white" : "muted hover:bg-black/5 dark:hover:bg-white/5")}>
          {i.label}{i.count != null && <span className="ml-1.5 opacity-75 tabular-nums">{i.count}</span>}
        </button>
      ))}
    </div>
  );
}

export function Collapse({ title, children, defaultOpen = false }: { title: ReactNode; children: ReactNode; defaultOpen?: boolean }) {
  const [open, set] = useState(defaultOpen);
  return (
    <div className="border-t hair first:border-t-0">
      <button className="w-full flex justify-between items-center py-3 text-left font-semibold" onClick={() => set(!open)} aria-expanded={open}>
        {title}
        <span className={cls("transition-transform subtle", open && "rotate-180")}>⌄</span>
      </button>
      {open && <div className="pb-4">{children}</div>}
    </div>
  );
}
