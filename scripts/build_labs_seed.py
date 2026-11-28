"""Génère collector/labs_seed.json à partir des listes de groupes relevées sur les pages officielles (28/11/2026).

Chaque entrée reprend le nom du groupe, le responsable et l'URL tels qu'imprimés sur la page de liste officielle
(`found_on`). Le collecteur (collector/labs.py) re-télécharge chaque page pour confirmer le responsable et relever
les coordonnées publiées."""
import json
import re
import unicodedata
from pathlib import Path


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()).strip("-")[:60]


IRB = "https://irb.usi.ch/research/"
UZH = "https://www.immunology.uzh.ch/en/researchunit.html"
UNIL = "https://www.unil.ch/fbm/en/home/menuinst/recherche/ssf/dib/recherche.html"
SIAF = "https://www.siaf.uzh.ch/"
DBM = "https://biomedizin.unibas.ch/en/research/research-groups/"
DBMR = "https://www.dbmr.unibe.ch/research/research_programs/index_eng.html"
LUD = "https://www.ludwigcancerresearch.org/location/lausanne/"
rows = []


def add(inst, city, group, pi, themes, url, found, dept=None):
    rows.append({
        "id": slug(inst[:12] + "-" + group + "-" + (pi or "")), "name": group, "pi": pi, "institution": inst,
        "department": dept, "city": city,
        "themes": [t.strip() for t in re.split(r"[;]", themes) if t.strip()] if themes else [group],
        "url": url or found, "found_on": found, "spontaneous": True,
    })


for g, pi, u in [
    ("Cellular Immunology", "Federica Sallusto", None), ("Chemokines in Immunity", "Mariagrazia Uguccioni", None),
    ("Immune Mechanisms", "Greta Guarda", None), ("Immunobiology", "Caroline Junqueira", None),
    ("Immunology and Infectious Disease", "Davide Robbiani", None), ("Infection and Immunity", "Santiago F. González", None),
    ("Molecular Immunology", "Silvia Monticelli", None),
    ("Microbiome Immune Interactions", "Samuel Nobs", "https://irb.usi.ch/microbiome-immune-interactions/"),
    ("Systems Immunology", "Roger Geiger", None)]:
    add("Institute for Research in Biomedicine (IRB), Bellinzona", "Bellinzona", g, pi, None, u, IRB, "IRB – USI")

for g, p in [
    ("Mucosal Immunology", "mucosalimmunology"), ("Inflammation Research", "inflammationresearch"),
    ("Cellular Immunotherapy", "cellularimmunotherapy"), ("Molecular Innate Immunity", "molecularinnateimmunity"),
    ("Myeloid Cell Immunology", "myeloidcellimmunology"), ("Translational Neuroimmunology", "translationalneuroimmunology"),
    ("Precision Cancer Immunology", "precisioncancerimmunology"), ("Viral Immunobiology", "immunobiology"),
    ("Molecular Immune Regulation", "molecularimmuneregulation"), ("Innate Lymphoid Cells and cancer", "innatelymphoidcellsandcancer")]:
    add("Université de Zurich (UZH)", "Zurich", g, None, None, f"https://www.immunology.uzh.ch/en/researchunit/{p}.html", UZH,
        "Institute of Experimental Immunology")

for n, s in [
    ("Petr Broz", "broz"), ("Peter Draber", "draber"), ("Julia Esser-von Bieren", "esser-von-bieren"),
    ("Ella Hartenian", "hartenian"), ("Alexis Jourdain", "jourdain"), ("Sanjiv Luther", "luther"),
    ("Fabio Martinon", "martinon"), ("Andreas Mayer", "mayer"), ("Manuele Rebsamen", "rebsamen"),
    ("Pascal Schneider", "schneider"), ("Margot Thome-Miazza", "thome-miazza")]:
    add("Université de Lausanne (UNIL)", "Epalinges", f"Laboratoire {n.split()[-1]}", n, "Immunobiologie",
        f"https://www.unil.ch/fbm/en/home/menuinst/recherche/ssf/dib/recherche/{s}.html", UNIL, "Département d'immunobiologie (DIB)")

for g, pi, th, u in [
    ("Immunology", "Cezmi A. Akdis", None, "immunology.html"),
    ("B Cell Immunology", "Willem van de Veen", None, "Bcell_immunology.html"),
    ("Immune Metabolism", "Milena Sokolowska", "Metabolic reprogramming of epithelial cells and T cells; allergens and respiratory viruses; single-cell omics", "immune_metabolism.html"),
    ("Immune Regulation", "Mübeccel Akdis", "Peripheral T-cell tolerance; Th2 effectors in allergy; regulatory T cells (Treg, Tr1)", "dermatology.html"),
    ("Molecular Allergology", "Katja Bärenfaller", "Proteomics and immunopeptidomics of allergy; allergen immunotherapy; tolerance", "molecular_allergology_katja.html"),
    ("Vaccine Development", "Claudio Rhyner", None, "vaccine_development.html")]:
    add("SIAF – Swiss Institute of Allergy and Asthma Research (UZH)", "Davos", g, pi, th, "https://www.siaf.uzh.ch/" + u, SIAF, "SIAF")

for g, pi, p in [
    ("Blood Cancer Biology and Immunotherapy", "Petya Apostolova", "apostolova-lab"),
    ("Immunobiology and Immunotherapy", "Jean-Christophe Beltra", "beltra-lab"),
    ("Translational Immuno-Oncology", "Mascha Binder", "binder-lab"), ("Translational Immunology", "Christoph Berger", "berger-lab"),
    ("Immune Cell Biology", "Mariana Borsa", "borsa-lab"), ("Pulmonary Infection Biology", "Lucas Boeck", "boeck-lab"),
    ("Clinical Neuroimmunology", "Tobias Derfuss", "derfuss-/-kuhle-lab"), ("Cancer Neuroimmunology", "Karen Dixon", "dixon-lab"),
    ("Liver Immunology", "Magdalena Filipowicz Sinnreich", "filipowicz-sinnreich-lab"),
    ("Developmental Immunology", "Daniela Finke", "finke-lab"), ("Allergy and Immunity", "Karin Hartmann", "hartmann-lab"),
    ("Immunobiology", "Christoph Hess", "hess-lab"), ("Brain Tumor Immunotherapy and Biology", "Gregor Hutter", "hutter-/-mariani-lab"),
    ("Infection Immunology", "Carolyn King", "king-lab"), ("Cancer Immunotherapy", "Heinz Läubli", "laeubli-lab"),
    ("Translational Neuroimmunology", "Matthias Mehling", "mehling-lab"),
    ("Pathology of Infectious and Immunologic Diseases", "Kirsten Mertz", "mertz-lab"),
    ("Experimental Neuroimmunology", "Anne-Katrin Pröbstel", "proebstel-lab"), ("Immunodeficiency", "Mike Recher", "recher-lab"),
    ("Clinical Immunology", "Marten Trendelenburg", "trendelenburg-lab"), ("Cancer Immunology", "Alfred Zippelius", "zippelius-lab"),
    ("Cancer- and Immunobiology", "Matthias P. Wymann", "wymann-lab"),
    ("Molecular and Computational Hematology-Immunology", "Judith Zaugg", "zaugg-lab"),
    ("Molecular Immune Regulation", "Lukas Jeker", "jeker-lab"), ("Pediatric Immunology", "Georg Holländer", "hollaender-lab"),
    ("Infection Biology", "Nina Khanna Gremmelmaier", "khanna-gremmelmaier-lab"), ("Experimental Rheumatology", "Diego Kyburz", "kyburz-lab")]:
    add("Université de Bâle", "Bâle", g, pi, g, f"https://biomedizin.unibas.ch/en/research/research-groups/{p}/", DBM,
        "Department of Biomedicine (DBM)")

for g, p, th in [
    ("Bachmann Lab", "bachmann_lab", "Translational Immunology"), ("Eggel Lab 2", "eggel_lab_2", "Translational Immunology"),
    ("Schlapbach Lab", "schlapbach_lab", "Translational Immunology"), ("Eggel Lab 1", "eggel_lab_1", "Rheumatology/Immunology"),
    ("Gote-Schniering Lab", "gote_schniering_lab", "Rheumatology/Immunology"), ("Klein Lab", "klein_lab", "Rheumatology/Immunology"),
    ("Maurer Lab", "maurer_lab", "Rheumatology/Immunology"), ("Allam Lab", "allam_lab", "Inflammation; hematopoiesis"),
    ("Schaller Tschan Lab", "schaller_tschan_lab", "Thrombotic autoimmune diseases")]:
    # la page de liste ne donne que le nom du laboratoire (= nom de famille du responsable)
    add("Université de Berne", "Berne", g, re.sub(r" Lab( \d)?$", "", g), th,
        f"https://www.dbmr.unibe.ch/research/research_programs/{p}/index_eng.html", DBMR, "Department for BioMedical Research (DBMR)")

for pi, s, th in [
    ("Michal Bassani-Sternberg", "michal-bassani-sternberg", "Tumor immunology; tumor biology"),
    ("Ping-Chih Ho", "ping-chih-ho", "Tumor immunology; tumor microenvironment"),
    ("Johanna Joyce", "johanna-joyce", "Tumor immunology; tumor microenvironment"),
    ("Mikaël Pittet", "mikael-pittet", "Tumor immunology; tumor microenvironment"),
    ("Denarda Dangaj", "denarda-dangaj", "Tumor immunology"), ("Alexandre Harari", "alexandre-harari", "Tumor immunology"),
    ("Melita Irving", "melita-irving", "Tumor immunology")]:
    add("Ludwig Institute for Cancer Research Lausanne", "Lausanne", f"Groupe {pi}", pi, th,
        f"https://www.ludwigcancerresearch.org/scientist/{s}/", LUD, "Ludwig Lausanne Branch")

for pi, u in [] and [("Camilla Jandus", "https://www.unil.ch/dof/jandus"), ("Nathalie Rufer", "https://www.unil.ch/dof/rufer"),
              ("Grégory Verdeil", "https://www.unil.ch/dof/verdeil"), ("David Gfeller", "https://www.unil.ch/dof/gfeller")]:
    add("Université de Lausanne (UNIL)", "Lausanne", f"Groupe {pi}", pi, "Tumor immunology", u, LUD, "Département d'oncologie UNIL-CHUV")

ids, out = set(), []
for r in rows:
    while r["id"] in ids:
        r["id"] += "-2"
    ids.add(r["id"])
    out.append(r)
dest = Path(__file__).resolve().parent.parent / "collector" / "labs_seed.json"
dest.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print(len(out), "laboratoires ->", dest)
