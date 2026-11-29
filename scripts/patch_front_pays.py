"""Adapte les pages existantes au pays courant (cc). Script ponctuel de migration de l'interface."""
from pathlib import Path

W = Path(__file__).resolve().parent.parent / "web" / "src" / "pages"


def patch(name, pairs):
    p = W / name
    s = p.read_text(encoding="utf-8")
    for a, b in pairs:
        if a not in s:
            raise SystemExit(f"{name}: motif introuvable : {a[:80]!r}")
        s = s.replace(a, b)
    p.write_text(s, encoding="utf-8")
    print("ok", name)


patch("News.tsx", [
    ('import { Empty, Tabs } from "../components/ui";', 'import { Empty, Tabs } from "../components/ui";\nimport { COUNTRY, type CC } from "../lib/country";'),
    ("export default function News({ version }: { version: number }) {", "export default function News({ cc, version }: { cc: CC; version: number }) {"),
    ("useOffers(version)", "useOffers(cc, version)"),
    ('<h1 className="text-2xl font-bold tracking-tight">Nouveautés</h1>', '<h1 className="text-2xl font-bold tracking-tight">{COUNTRY[cc].flag} Nouveautés – {COUNTRY[cc].name}</h1>'),
])

patch("MapPage.tsx", [
    ('import { Tabs } from "../components/ui";', 'import { Tabs } from "../components/ui";\nimport { COUNTRY, type CC } from "../lib/country";'),
    ("export default function MapPage({ version }: { version: number }) {", "export default function MapPage({ cc, version }: { cc: CC; version: number }) {"),
    ("useOffers(version)", "useOffers(cc, version)"),
    ("useLabs(version)", "useLabs(cc, version)"),
    (".setView([46.8, 8.2], 8);", ".setView(COUNTRY[cc].center, COUNTRY[cc].zoom);"),
    ("href=\"#/offre/${o.id}\"", "href=\"#/${cc}/offre/${o.id}\""),
    ("href=\"#/laboratoire/${l.id}\"", "href=\"#/${cc}/laboratoire/${l.id}\""),
    ('<h1 className="text-2xl font-bold tracking-tight">Carte des offres et laboratoires</h1>', '<h1 className="text-2xl font-bold tracking-tight">{COUNTRY[cc].flag} Carte – {COUNTRY[cc].name}</h1>'),
])

patch("Labs.tsx", [
    ('import { OfferCard } from "../components/OfferCard";', 'import { OfferCard } from "../components/OfferCard";\nimport { COUNTRY, type CC } from "../lib/country";'),
    ("export function LabsPage({ version }: { version: number }) {", "export function LabsPage({ cc, version }: { cc: CC; version: number }) {"),
    ("export function LabPage({ id, version }: { id: string; version: number }) {", "export function LabPage({ cc, id, version }: { cc: CC; id: string; version: number }) {"),
    ("  const { data: labs } = useLabs(version);\n  const [q, setQ]", "  const { data: labs } = useLabs(cc, version);\n  const [q, setQ]"),
    ("  const { data: labs } = useLabs(version);\n  const { data: offers } = useOffers(version);", "  const { data: labs } = useLabs(cc, version);\n  const { data: offers } = useOffers(cc, version);"),
    ('<h1 className="text-2xl font-bold tracking-tight">Annuaire des laboratoires d\'immunologie</h1>', '<h1 className="text-2xl font-bold tracking-tight">{COUNTRY[cc].flag} Laboratoires d\'immunologie – {COUNTRY[cc].name}</h1>'),
    ("href={`#/laboratoire/${l.id}`}", "href={`#/${cc}/laboratoire/${l.id}`}"),
    ('<a href="#/laboratoires" className="text-sm muted', '<a href={`#/${cc}/laboratoires`} className="text-sm muted'),
    ('<a className="underline" href="#/laboratoires">Retour</a>', '<a className="underline" href={`#/${cc}/laboratoires`}>Retour</a>'),
    ('<FavButton id={`lab:${l.id}`} title={l.name} kind="lab" />', '<FavButton id={`lab:${l.id}`} title={l.name} kind="lab" country={cc} />'),
    ('<FavButton id={tid} title={l.name} kind="lab" />', '<FavButton id={tid} title={l.name} kind="lab" country={cc} />'),
    ('<TrackPanel id={tid} title={l.name} kind="lab" />', '<TrackPanel id={tid} title={l.name} kind="lab" country={cc} />'),
    ('title: l.name, kind: "lab" })', 'title: l.name, kind: "lab", country: cc })'),
    ("{l.pi || \"Responsable non indiqué\"} · {l.institution}{l.department ? ` · ${l.department}` : \"\"} · {l.city}",
     "{l.pi || \"Responsable non indiqué\"} · {l.institution}{l.department ? ` · ${l.department}` : \"\"} · {l.city}{cc === \"fr\" && l.region ? ` (${l.region})` : \"\"}"),
])

patch("Applications.tsx", [
    ('import { Empty, Icon, Tabs } from "../components/ui";', 'import { Empty, Icon, Tabs } from "../components/ui";\nimport { COUNTRY, type CC } from "../lib/country";'),
    ("export default function Applications({ version }: { version: number }) {", "export default function Applications({ cc, version }: { cc: CC; version: number }) {"),
    ("useOffers(version)", "useOffers(cc, version)"),
    ("useArchive(version)", "useArchive(cc, version)"),
    ("useLabs(version)", "useLabs(cc, version)"),
    (".filter(([, t]) => t.favorite || (t.status && t.status !== \"aucun\") || t.notes || t.applied_at || t.contacted_at)",
     ".filter(([id, t]) => id !== \"__prefs__\" && (t.favorite || (t.status && t.status !== \"aucun\") || t.notes || t.applied_at || t.contacted_at))"),
    ("        return { id, t, title:", "        const here = !!(o || l);\n        if (t.country ? t.country !== cc : !(here || cc === \"ch\")) return null;\n        return { id, t, title:"),
    ("href: isLab ? `#/laboratoire/${id.slice(4)}` : `#/offre/${id}`", "href: isLab ? `#/${cc}/laboratoire/${id.slice(4)}` : `#/${cc}/offre/${id}`"),
    ("      })\n      .sort(", "      })\n      .filter((r): r is NonNullable<typeof r> => r !== null)\n      .sort("),
    ('<h1 className="text-2xl font-bold tracking-tight">Mes candidatures</h1>', '<h1 className="text-2xl font-bold tracking-tight">{COUNTRY[cc].flag} Mes candidatures – {COUNTRY[cc].name}</h1>'),
])

patch("Sources.tsx", [
    ('import { RefreshButton } from "../components/Layout";', 'import { RefreshButton } from "../components/Layout";\nimport { COUNTRY, type CC } from "../lib/country";'),
    ("export default function Sources({ version, onRefreshed }: { version: number; onRefreshed: () => void }) {", "export default function Sources({ cc, version, onRefreshed }: { cc: CC; version: number; onRefreshed: () => void }) {"),
    ("useSources(version)", "useSources(cc, version)"),
    ("useMeta(version)", "useMeta(cc, version)"),
    ('<h1 className="text-2xl font-bold tracking-tight">Sources & collecte automatique</h1>', '<h1 className="text-2xl font-bold tracking-tight">{COUNTRY[cc].flag} Sources & collecte – {COUNTRY[cc].name}</h1>'),
])
