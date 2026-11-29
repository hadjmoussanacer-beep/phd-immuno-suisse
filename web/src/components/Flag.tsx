import type { CC } from "../lib/country";

/** Drapeaux en SVG : rendu identique partout (Windows n'affiche pas les drapeaux emoji). */
export function Flag({ cc, size = 22, className = "" }: { cc: CC; size?: number; className?: string }) {
  const h = Math.round(size * (cc === "ch" ? 1 : 2 / 3));
  return cc === "ch" ? (
    <svg width={size} height={h} viewBox="0 0 32 32" className={`inline-block align-[-0.2em] rounded-[3px] flex-none ${className}`} role="img" aria-label="Suisse">
      <rect width="32" height="32" fill="#d52b1e" />
      <path d="M13 6h6v7h7v6h-7v7h-6v-7H6v-6h7z" fill="#fff" />
    </svg>
  ) : (
    <svg width={size} height={h} viewBox="0 0 3 2" className={`inline-block align-[-0.15em] rounded-[2px] flex-none shadow-[0_0_0_1px_rgba(0,0,0,.08)] ${className}`} role="img" aria-label="France">
      <rect width="1" height="2" x="0" fill="#0055a4" />
      <rect width="1" height="2" x="1" fill="#fff" />
      <rect width="1" height="2" x="2" fill="#ef4135" />
    </svg>
  );
}
