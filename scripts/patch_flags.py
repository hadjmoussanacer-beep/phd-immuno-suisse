"""Remplace les drapeaux emoji de l'interface par le composant SVG <Flag>. Script ponctuel."""
import re
from pathlib import Path

SRC = Path(__file__).resolve().parent.parent / "web" / "src"
REPL = [
    (r"\{COUNTRY\[cc\]\.flag\}", "<Flag cc={cc} />"),
    (r"\{C\.flag\}", "<Flag cc={cc} />"),
    (r"\{COUNTRY\[c\]\.flag\}", "<Flag cc={c} />"),
    (r"\{COUNTRY\[last\]\.flag\}", "<Flag cc={last} />"),
    (r"\{c\.flag\}", "<Flag cc={cc} size={46} />"),
]
for f in list((SRC / "pages").glob("*.tsx")) + [SRC / "components" / "Layout.tsx"]:
    s = f.read_text(encoding="utf-8")
    n0 = s
    for a, b in REPL:
        s = re.sub(a, b, s)
    if s != n0:
        imp = 'import { Flag } from "./Flag";' if f.parent.name == "components" else 'import { Flag } from "../components/Flag";'
        if imp not in s:
            s = imp + "\n" + s
        f.write_text(s, encoding="utf-8")
        print("ok", f.name)
