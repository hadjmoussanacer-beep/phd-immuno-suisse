import { Flag } from "../components/Flag";
import { useEffect, useMemo, useRef, useState } from "react";
import L from "leaflet";
import { useLabs, useOffers } from "../lib/data";
import { Tabs } from "../components/ui";
import { COUNTRY, type CC } from "../lib/country";

function esc(s: string) {
  return s.replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]!);
}

export default function MapPage({ cc, version }: { cc: CC; version: number }) {
  const { data: offers } = useOffers(cc, version);
  const { data: labs } = useLabs(cc, version);
  const [layer, setLayer] = useState<"tout" | "offres" | "labos">("tout");
  const el = useRef<HTMLDivElement>(null);
  const map = useRef<L.Map | null>(null);
  const group = useRef<L.LayerGroup | null>(null);

  useEffect(() => {
    if (!el.current || map.current) return;
    map.current = L.map(el.current, { zoomControl: true, scrollWheelZoom: true }).setView(COUNTRY[cc].center, COUNTRY[cc].zoom);
    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
      maxZoom: 18,
      attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">contributeurs OpenStreetMap</a>',
    }).addTo(map.current);
    group.current = L.layerGroup().addTo(map.current);
    return () => { map.current?.remove(); map.current = null; };
  }, []);

  const points = useMemo(() => {
    const pts: { lat: number; lng: number; html: string; kind: "offre" | "labo"; key: string }[] = [];
    const byPlace = new Map<string, { lat: number; lng: number; items: string[]; labs: string[] }>();
    const k = (lat: number, lng: number) => `${lat.toFixed(3)},${lng.toFixed(3)}`;
    if (layer !== "labos")
      for (const o of offers || []) {
        if (o.lat == null || o.lng == null || !(o.status === "active" || o.status === "uncertain")) continue;
        const p = byPlace.get(k(o.lat, o.lng)) || { lat: o.lat, lng: o.lng, items: [], labs: [] };
        p.items.push(`<li><a href="#/${cc}/offre/${o.id}"><b>${esc(o.title_fr || o.title)}</b></a><br><span>${esc(o.institution)} · score ${o.score.total}</span></li>`);
        byPlace.set(k(o.lat, o.lng), p);
      }
    if (layer !== "offres")
      for (const l of labs || []) {
        if (l.lat == null || l.lng == null) continue;
        const p = byPlace.get(k(l.lat, l.lng)) || { lat: l.lat, lng: l.lng, items: [], labs: [] };
        p.labs.push(`<li><a href="#/${cc}/laboratoire/${l.id}">${esc(l.name)}</a>${l.pi ? ` — ${esc(l.pi)}` : ""}</li>`);
        byPlace.set(k(l.lat, l.lng), p);
      }
    for (const [key, p] of byPlace) {
      const html = `<div style="max-height:260px;overflow:auto;min-width:220px">${p.items.length ? `<div style="font-weight:700;margin-bottom:4px">${p.items.length} offre(s)</div><ul style="padding-left:16px;margin:0 0 8px">${p.items.join("")}</ul>` : ""}${p.labs.length ? `<div style="font-weight:700;margin-bottom:4px">${p.labs.length} laboratoire(s)</div><ul style="padding-left:16px;margin:0">${p.labs.join("")}</ul>` : ""}</div>`;
      pts.push({ lat: p.lat, lng: p.lng, html, kind: p.items.length ? "offre" : "labo", key: `${key}|${p.items.length}|${p.labs.length}` });
    }
    return pts;
  }, [offers, labs, layer]);

  useEffect(() => {
    if (!group.current) return;
    group.current.clearLayers();
    for (const p of points) {
      const n = (p.html.match(/<li>/g) || []).length;
      const isOffer = p.kind === "offre";
      const icon = L.divIcon({
        className: "",
        html: `<div style="background:${isOffer ? "#0e9f8a" : "#16677d"};color:#fff;border:2px solid #fff;border-radius:999px;min-width:30px;height:30px;padding:0 6px;display:grid;place-items:center;font:700 12px system-ui;box-shadow:0 2px 6px rgba(0,0,0,.35)">${n}</div>`,
        iconSize: [30, 30],
        iconAnchor: [15, 15],
      });
      L.marker([p.lat, p.lng], { icon, title: `${n} élément(s)` }).bindPopup(p.html).addTo(group.current);
    }
  }, [points]);

  return (
    <div className="grid gap-4">
      <div className="flex flex-wrap justify-between items-end gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight"><Flag cc={cc} /> Carte – {COUNTRY[cc].name}</h1>
          <p className="text-sm muted">Position du campus / de l'établissement (approximative). Fond de carte © OpenStreetMap.</p>
        </div>
        <Tabs value={layer} onChange={setLayer} items={[{ v: "tout", label: "Tout" }, { v: "offres", label: "Offres" }, { v: "labos", label: "Laboratoires" }]} />
      </div>
      <div className="flex gap-4 text-sm muted">
        <span className="flex items-center gap-1.5"><span className="w-3 h-3 rounded-full bg-[#0e9f8a] inline-block" /> lieu avec offre(s)</span>
        <span className="flex items-center gap-1.5"><span className="w-3 h-3 rounded-full bg-[#16677d] inline-block" /> laboratoires seulement</span>
      </div>
      <div ref={el} className="card h-[62vh] min-h-[380px]" role="application" aria-label="Carte de la Suisse" />
    </div>
  );
}
