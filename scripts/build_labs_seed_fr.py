"""Génère collector/labs_seed_fr.json : équipes françaises d'immunologie relevées sur les pages officielles (29/11/2026).
Responsables, intitulés et URL sont repris tels qu'imprimés sur les pages de liste (`found_on`)."""
import json
import re
import unicodedata
from pathlib import Path


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()).strip("-")[:70]


CIML = "https://ciml.univ-mrs.fr/fr/science/"
CURIE = "https://institut-curie.org/unit/u932"
COCHIN = "https://www.institutcochin.fr/equipes-0"
CIRI = "https://ciri.ens-lyon.fr/teams"
INF = "https://www.infinity.inserm.fr/equipes-de-recherche-2/"
IRIM = "https://www.irim.cnrs.fr/recherche/equipes/"
CR2TI = "https://cr2ti.univ-nantes.fr/research"
IBMC = "https://ibmc.cnrs.fr/laboratoire/i2ct/equipes/"
GR = "https://www.gustaveroussy.fr/equipes-recherche/immuno-oncologie?thematic=206"
IMAG = "https://www.institutimagine.org/en/teams"
CRCT = "https://www.crct-inserm.fr/equipes/"
C3M = "https://www.c3m-nice.fr/equipes/"
CRIBL = "https://www.unilim.fr/cribl/"

# (établissement, ville, unité, équipe, responsable(s), thématiques, url équipe, page source)
T = [
    ("Centre d'Immunologie de Marseille-Luminy (CIML)", "Marseille", None, "Affinités dans le répertoire immunitaire", "Thomas Dupic", "Répertoire immunitaire adaptatif", "https://ciml.univ-mrs.fr/fr/team/affinites-dans-le-repertoire-adaptatif/", CIML),
    ("Centre d'Immunologie de Marseille-Luminy (CIML)", "Marseille", None, "B cell immunity to infection", "Mauro Gaya", "Réponses des lymphocytes B aux infections", "https://ciml.univ-mrs.fr/fr/team/immunite-des-cellules-b-a-linfection/", CIML),
    ("Centre d'Immunologie de Marseille-Luminy (CIML)", "Marseille", None, "Biologie des cellules dendritiques", "Philippe Pierre", "Cellules dendritiques", "https://ciml.univ-mrs.fr/fr/team/biologie-des-cellules-dendritiques/", CIML),
    ("Centre d'Immunologie de Marseille-Luminy (CIML)", "Marseille", None, "Biologie intégrative des cellules T", "Romain Roncagalli", "Lymphocytes T", "https://ciml.univ-mrs.fr/fr/team/biologie-integrative-des-cellules-t/", CIML),
    ("Centre d'Immunologie de Marseille-Luminy (CIML)", "Marseille", None, "Cellules dendritiques et défense antivirale", "Marc Dalod", "Cellules dendritiques ; défense antivirale", "https://ciml.univ-mrs.fr/fr/team/cellules-dendritiques-et-defense-antivirale/", CIML),
    ("Centre d'Immunologie de Marseille-Luminy (CIML)", "Marseille", None, "Développement du système immunitaire", "Serge van de Pavert", "Développement du système immunitaire", "https://ciml.univ-mrs.fr/fr/team/developpement-du-systeme-immunitaire/", CIML),
    ("Centre d'Immunologie de Marseille-Luminy (CIML)", "Marseille", None, "Dynamique membranaire et signalisation lymphocytaire", "Hai-Tao He", "Signalisation des lymphocytes T", "https://ciml.univ-mrs.fr/fr/team/dynamique-de-la-membrane-et-signalisation-du-lymphocyte-t/", CIML),
    ("Centre d'Immunologie de Marseille-Luminy (CIML)", "Marseille", None, "Immunobiologie des cellules stromales", "Marc Bajenoff", "Cellules stromales ; immunobiologie", "https://ciml.univ-mrs.fr/fr/team/immunobiologie-des-cellules-stromales/", CIML),
    ("Centre d'Immunologie de Marseille-Luminy (CIML)", "Marseille", None, "Immunologie intégrative des lymphocytes B", "Pierre Milpied", "Lymphocytes B", "https://ciml.univ-mrs.fr/fr/team/immunologie-integrative-des-lymphocytes-b/", CIML),
    ("Centre d'Immunologie de Marseille-Luminy (CIML)", "Marseille", None, "Immunosurveillance du système nerveux central", "Rejane Rua", "Neuro-immunologie", "https://ciml.univ-mrs.fr/fr/team/immunosurveillance-du-systeme-nerveux-central/", CIML),
    ("Centre d'Immunologie de Marseille-Luminy (CIML)", "Marseille", None, "Inflammation Biology", "Toby Lawrence", "Inflammation", "https://ciml.univ-mrs.fr/fr/team/biologie-de-linflammation/", CIML),
    ("Centre d'Immunologie de Marseille-Luminy (CIML)", "Marseille", None, "L'immunité innée au niveau des muqueuses", "Achille Broggi", "Immunité innée ; muqueuses", "https://ciml.univ-mrs.fr/fr/team/limmunite-innee-au-niveau-des-muqueuses/", CIML),
    ("Centre d'Immunologie de Marseille-Luminy (CIML)", "Marseille", None, "Les cellules lymphoïdes innées", "Eric Vivier", "Cellules lymphoïdes innées", "https://ciml.univ-mrs.fr/fr/team/les-cellules-lymphoides-innees/", CIML),
    ("Centre d'Immunologie de Marseille-Luminy (CIML)", "Marseille", None, "Régulation neuronale de l'immunité", "Sophie Ugolini", "Neuro-immunologie", "https://ciml.univ-mrs.fr/fr/team/la-regulation-neuronale-de-limmunite/", CIML),
    ("Centre d'Immunologie de Marseille-Luminy (CIML)", "Marseille", None, "Tolérance immunitaire et différenciation des cellules T", "Magali Irla", "Tolérance ; thymus ; lymphocytes T", "https://ciml.univ-mrs.fr/fr/team/tolerance-immunitaire-et-differenciation-des-cellules-t/", CIML),
    ("Institut Curie", "Paris", "U932 Immunité et cancer", "Immune responses to cancer", "Sebastian Amigorena", "Immuno-oncologie", "https://institut-curie.org/team/amigorena", CURIE),
    ("Institut Curie", "Paris", "U932 Immunité et cancer", "Myeloid cells and immunity", "Philippe Benaroch", "Cellules myéloïdes", "https://institut-curie.org/team/benaroch", CURIE),
    ("Institut Curie", "Paris", "U932 Immunité et cancer", "Tolerance and anti-tumour immunity", "Marianne Burbage", "Tolérance ; immunité anti-tumorale", "https://institut-curie.org/team/burbage", CURIE),
    ("Institut Curie", "Paris", "U932 Immunité et cancer", "Integrative analysis of T cell activation", "Claire Hivroz", "Activation des lymphocytes T", "https://institut-curie.org/team/hivroz", CURIE),
    ("Institut Curie", "Paris", "U932 Immunité et cancer", "Innate Like and CD4 T Cells in Cancer", "Olivier Lantz", "Lymphocytes T non conventionnels ; cancer", "https://institut-curie.org/team/lantz", CURIE),
    ("Institut Curie", "Paris", "U932 Immunité et cancer", "Spatio-temporal dynamics of immune cells", "Ana-Maria Lennon Dumenil", "Dynamique des cellules immunitaires", "https://institut-curie.org/team/lennon", CURIE),
    ("Institut Curie", "Paris", "U932 Immunité et cancer", "Innate immunity", "Nicolas Manel", "Immunité innée", "https://institut-curie.org/team/manel", CURIE),
    ("Institut Curie", "Paris", "U932 Immunité et cancer", "Translational immunotherapy", "Eliane Piaggio", "Immunothérapie translationnelle", "https://institut-curie.org/team/piaggio", CURIE),
    ("Institut Curie", "Paris", "U932 Immunité et cancer", "Innate immunity in physiology and cancer", "Enzo Poirier", "Immunité innée ; cancer", "https://institut-curie.org/team/poirier", CURIE),
    ("Institut Curie", "Paris", "U932 Immunité et cancer", "Stroma and immunity", "Hélène Salmon", "Stroma ; immunité", "https://institut-curie.org/team/salmon", CURIE),
    ("Institut Curie", "Paris", "U932 Immunité et cancer", "Extracellular vesicles, immune responses and cancer", "Clotilde Théry", "Vésicules extracellulaires ; réponses immunes", "https://institut-curie.org/team/thery", CURIE),
    ("Institut Cochin", "Paris", None, "Pathogénie et traitements innovants des maladies fibro-inflammatoires chroniques", "Yannick Allanore", "Maladies fibro-inflammatoires", "https://www.institutcochin.fr/equipes/pathogenie-traitements-innovants-maladies-fibro-inflammatoires-chroniques", COCHIN),
    ("Institut Cochin", "Paris", None, "Pathogenèse bactérienne et signalisation immunitaire innée", "Cécile Arrieumerlou", "Infections bactériennes ; immunité innée", "https://www.institutcochin.fr/equipes/pathogenese-bacterienne-signalisation-immunitaire-innee", COCHIN),
    ("Institut Cochin", "Paris", None, "Immunothérapie du cancer et reprogrammation cellulaire", "Nadège Bercovici", "Immunothérapie du cancer", "https://www.institutcochin.fr/equipes/immunotherapie-cancer-reprogrammation-cellulaire", COCHIN),
    ("Institut Cochin", "Paris", None, "Entrée muqueuse, persistance et contrôle neuro-immunitaire du VIH", "Morgane Bomsel", "VIH ; muqueuses ; neuro-immunité", "https://www.institutcochin.fr/equipes/entree-muqueuse-persistance-controle-neuro-immunitaire-vih-dautres-virus", COCHIN),
    ("Institut Cochin", "Paris", None, "Biologie des cellules vasculaires dans l'infection, l'inflammation et le cancer", "Sandrine Bourdoulous", "Infection ; inflammation", "https://www.institutcochin.fr/equipes/biologie-cellules-vasculaires-dans-linfection-linflammation-cancer", COCHIN),
    ("Institut Cochin", "Paris", None, "Dynamique des réponses immunes dépendantes du cytosquelette", "Jérôme Delon", "Réponses immunes ; cytosquelette", "https://www.institutcochin.fr/equipes/dynamique-reponses-immunes-dependantes-cytosquelette", COCHIN),
    ("Institut Cochin", "Paris", None, "Métabolisme, Immunité, Cancer et Thérapies", "Renaud Dentin", "Métabolisme ; immunité ; cancer", "https://www.institutcochin.fr/equipes/metabolisme-immunite-cancer-therapies", COCHIN),
    ("Institut Cochin", "Paris", None, "Phagocytes et immunologie des cancers", "Julie Helft", "Phagocytes ; immunologie des cancers", "https://www.institutcochin.fr/equipes/phagocytes-immunologie-cancers", COCHIN),
    ("Institut Cochin", "Paris", None, "Inflammation et immunité des muqueuses", "Molly Ingersoll", "Immunité des muqueuses", "https://www.institutcochin.fr/equipes/inflammation-immunite-muqueuses", COCHIN),
    ("Institut Cochin", "Paris", None, "Immunologie et génétique du diabète et des maladies endocriniennes", "Agnès Lehuen", "Diabète auto-immun", "https://www.institutcochin.fr/equipes/immunologie-genetique-diabete-maladies-endocriniennes", COCHIN),
    ("Institut Cochin", "Paris", None, "Régulation des fonctions effectrices des lymphocytes T", "Bruno Lucas", "Lymphocytes T", "https://www.institutcochin.fr/equipes/regulation-fonctions-effectrices-lymphocytes-t", COCHIN),
    ("Institut Cochin", "Paris", None, "Biologie des phagocytes, infection et immunité", "Florence Niedergang", "Phagocytes ; infection", "https://www.institutcochin.fr/equipes/biologie-phagocytes-infection-immunite", COCHIN),
    ("Institut Cochin", "Paris", None, "Immunopathologie des neutrophiles dans l'inflammation et l'infection pulmonaire", "Véronique Witko-Sarsat", "Neutrophiles ; poumon", "https://www.institutcochin.fr/equipes/immunopathologie-dysregulation-neutrophiles-dans-linflammation-linfection-pulmonaire", COCHIN),
    ("Institut Cochin", "Paris", None, "Dialogue Immuno-Endocrine dans le Diabète", "Roberto Mallone", "Auto-immunité ; diabète", "https://www.institutcochin.fr/equipes/dialogue-immuno-endocrine-dans-diabete", COCHIN),
    ("Institut Cochin", "Paris", None, "Fer et immunité", "Carole Peyssonnaux", "Fer ; immunité", "https://www.institutcochin.fr/equipes/fer-immunite", COCHIN),
    ("Centre International de Recherche en Infectiologie (CIRI)", "Lyon", None, "APY – Autophagie Infection Immunité", "Faure M", "Autophagie ; infection ; immunité", "https://ciri.ens-lyon.fr/teams/APY", CIRI),
    ("Centre International de Recherche en Infectiologie (CIRI)", "Lyon", None, "LIB – Immuno-Biologie des Lymphomes", "Genestier L", "Lymphomes ; immunobiologie", "https://ciri.ens-lyon.fr/teams/lib", CIRI),
    ("Centre International de Recherche en Infectiologie (CIRI)", "Lyon", None, "I2BA – Inflammasome, infections bactériennes et autoinflammation", "Henry T", "Inflammasome ; auto-inflammation", "https://ciri.ens-lyon.fr/teams/I2BA", CIRI),
    ("Centre International de Recherche en Infectiologie (CIRI)", "Lyon", None, "IbIV – Immunobiologie des Infections Virales", "Horvat B", "Infections virales ; immunobiologie", "https://ciri.ens-lyon.fr/teams/IbIV", CIRI),
    ("Centre International de Recherche en Infectiologie (CIRI)", "Lyon", None, "ICL – Immunité et lymphocytes T CD8 cytotoxiques", "Marvel J", "Lymphocytes T CD8", "https://ciri.ens-lyon.fr/teams/icl", CIRI),
    ("Centre International de Recherche en Infectiologie (CIRI)", "Lyon", None, "GIMAP – Infections muqueuses, biothérapies et vaccination", "Paul S", "Vaccination ; muqueuses", "https://ciri.ens-lyon.fr/teams/gimap", CIRI),
    ("Centre International de Recherche en Infectiologie (CIRI)", "Lyon", None, "NLRP3 – Inflammasome et réponse immunitaire au sepsis", "Py B", "Inflammasome ; sepsis", "https://ciri.ens-lyon.fr/teams/nlrp3", CIRI),
    ("Centre International de Recherche en Infectiologie (CIRI)", "Lyon", None, "NOPAB – Cellules B normales et pathogéniques", "Thaunat O", "Lymphocytes B", "https://ciri.ens-lyon.fr/teams/nopab", CIRI),
    ("Centre International de Recherche en Infectiologie (CIRI)", "Lyon", None, "VIRIMI – Infection virale, métabolisme et immunité", "Vidalain PO", "Infection virale ; immunité", "https://ciri.ens-lyon.fr/teams/VIRIMI", CIRI),
    ("Centre International de Recherche en Infectiologie (CIRI)", "Lyon", None, "EIA – Immunité de l'Epiderme & Allergie", "Vocanson M", "Immunité cutanée ; allergie", "https://ciri.ens-lyon.fr/teams/eia", CIRI),
    ("Centre International de Recherche en Infectiologie (CIRI)", "Lyon", None, "LYACTS – Activation et signalisation des lymphocytes", "Walzer T", "Lymphocytes ; NK", "https://ciri.ens-lyon.fr/teams/lyacts", CIRI),
    ("Centre International de Recherche en Infectiologie (CIRI)", "Lyon", None, "LP2L – Interaction hôte-pathogène (lentivirus)", "Cimarelli A", "Interaction hôte-pathogène", "https://ciri.ens-lyon.fr/teams/lp2l", CIRI),
    ("Centre International de Recherche en Infectiologie (CIRI)", "Lyon", None, "VirPath – Virologie et pathologies humaines", "Lina B", "Virologie ; pathologies", "https://ciri.ens-lyon.fr/teams/VirPath", CIRI),
    ("Infinity – Institut Toulousain des Maladies Infectieuses et Inflammatoires", "Toulouse", None, "Immunobiologie intégrative des cellules T", "J. van Meerwijk", "Lymphocytes T", "https://www.infinity.inserm.fr/equipes-de-recherche/equipe-1-j-van-meerwijk/", INF),
    ("Infinity – Institut Toulousain des Maladies Infectieuses et Inflammatoires", "Toulouse", None, "Régulation post-transcriptionnelle de la réponse immunitaire adaptative", "M. Diaz Munoz", "Immunité adaptative", "https://www.infinity.inserm.fr/equipes-de-recherche-2/equipe-2-manuel-diaz-munoz/", INF),
    ("Infinity – Institut Toulousain des Maladies Infectieuses et Inflammatoires", "Toulouse", None, "Différences liées au sexe dans l'immunité", "J.C. Guéry", "Sexe et immunité", "https://www.infinity.inserm.fr/equipes-de-recherche/equipe-3-j-c-guery/", INF),
    ("Infinity – Institut Toulousain des Maladies Infectieuses et Inflammatoires", "Toulouse", None, "Cellules présentatrices de l'antigène et réponses T CD4", "N. Fazilleau", "Présentation de l'antigène ; T CD4", "https://www.infinity.inserm.fr/equipes-de-recherche/equipe-4-fazilleau-guerder/", INF),
    ("Infinity – Institut Toulousain des Maladies Infectieuses et Inflammatoires", "Toulouse", None, "Maladies inflammatoires du système nerveux central", "R. Liblau", "Neuro-inflammation ; neuro-immunologie", "https://www.infinity.inserm.fr/equipes-de-recherche/equipe-5-r-liblau-a-saoudi/", INF),
    ("Infinity – Institut Toulousain des Maladies Infectieuses et Inflammatoires", "Toulouse", None, "Infection virale : persistance et réponse de l'hôte", "J. Izopet", "Infection virale", "https://www.infinity.inserm.fr/equipes-de-recherche/equipe-6-j-izopet/", INF),
    ("Infinity – Institut Toulousain des Maladies Infectieuses et Inflammatoires", "Toulouse", None, "Signalisation dans les lymphocytes", "R. Lesourne", "Signalisation lymphocytaire", "https://www.infinity.inserm.fr/equipes-de-recherche/equipe-10-r-lesourne/", INF),
    ("Infinity – Institut Toulousain des Maladies Infectieuses et Inflammatoires", "Toulouse", None, "Asthme, allergie et immunothérapie", "L. Reber", "Allergie ; asthme", "https://www.infinity.inserm.fr/equipes-de-recherche-2/equipe-12-l-reber/", INF),
    ("Infinity – Institut Toulousain des Maladies Infectieuses et Inflammatoires", "Toulouse", None, "Régulation neuronale du système immunitaire", "N. Gaudenzio", "Neuro-immunologie", "https://www.infinity.inserm.fr/equipes-de-recherche-2/equipe-3-n-gaudenzio/", INF),
    ("Infinity – Institut Toulousain des Maladies Infectieuses et Inflammatoires", "Toulouse", None, "Biologie cellulaire de l'immunité contre les bactéries intracellulaires", "J. Pellegrini", "Immunité anti-bactérienne", "https://www.infinity.inserm.fr/equipes-de-recherche-2/equipe-17-j-pellegrini/", INF),
    ("Institut de Recherche en Infectiologie de Montpellier (IRIM)", "Montpellier", "UMR 9004", "Interféron et restriction antivirale", "Caroline Goujon", "Interféron ; restriction antivirale", "https://www.irim.cnrs.fr/interferon-et-restriction-antivirale/", IRIM),
    ("Institut de Recherche en Infectiologie de Montpellier (IRIM)", "Montpellier", "UMR 9004", "Trafic viral, restriction et immunité innée", "Nathalie Arhel", "Immunité innée ; virus", "https://www.irim.cnrs.fr/trafic-viral-restriction-et-immunite-innee/", IRIM),
    ("Institut de Recherche en Infectiologie de Montpellier (IRIM)", "Montpellier", "UMR 9004", "Biologie cellulaire et moléculaire des infections bactériennes", "Matteo Bonazzi", "Infections bactériennes", "https://www.irim.cnrs.fr/biologie-cellulaire-et-moleculaire-des-infections-bacteriennes/", IRIM),
    ("Institut de Recherche en Infectiologie de Montpellier (IRIM)", "Montpellier", "UMR 9004", "Autophagie et mécanismes associés dans les infections", "Lucile Espert", "Autophagie ; infection", "https://www.irim.cnrs.fr/ami/", IRIM),
    ("Institut de Recherche en Infectiologie de Montpellier (IRIM)", "Montpellier", "UMR 9004", "Pathogénie mycobactérienne", "Laurent Kremer", "Mycobactéries", "https://www.irim.cnrs.fr/pathogenie-mycobacterienne-et-nouvelles-cibles-therapeutiques2/", IRIM),
    ("CR2TI – Nantes", "Nantes", "UMR1064", "Team 1 – Mononuclear phagocytes, immunopathology", None, "Phagocytes mononucléés ; immunopathologie", "https://cr2ti.univ-nantes.fr/research/team-1", CR2TI),
    ("CR2TI – Nantes", "Nantes", "UMR1064", "Team 2a – T cell development and immune tolerance", None, "Tolérance immunitaire", "https://cr2ti.univ-nantes.fr/research/team-2/team-2a-t-cell-development-and-immune-tolerance", CR2TI),
    ("CR2TI – Nantes", "Nantes", "UMR1064", "Team 4 – Organ immune regulation in inflammation and transplantation", None, "Transplantation ; régulation immunitaire", "https://cr2ti.univ-nantes.fr/research/team-4", CR2TI),
    ("CR2TI – Nantes", "Nantes", "UMR1064", "Team 5 – Neuroinflammation", None, "Neuro-inflammation", "https://cr2ti.univ-nantes.fr/research/team-5", CR2TI),
    ("CR2TI – Nantes", "Nantes", "UMR1064", "Team 6 – Host-pathogens interactions and mucosal immunity", None, "Immunité muqueuse", "https://cr2ti.univ-nantes.fr/research/team-6", CR2TI),
    ("IBMC – Immunologie, Immunopathologie et Chimie Thérapeutique (Strasbourg)", "Strasbourg", "I2CT", "Interactions du système immunitaire avec son micro-environnement", "Christopher Mueller", "Micro-environnement immunitaire", "https://ibmc.cnrs.fr/laboratoire/i2ct/equipes/immune-micro-environment/", IBMC),
    ("IBMC – Immunologie, Immunopathologie et Chimie Thérapeutique (Strasbourg)", "Strasbourg", "I2CT", "Régulation thérapeutique des réponses auto-immunes", "Hélène Dumortier", "Auto-immunité", "https://ibmc.cnrs.fr/laboratoire/i2ct/equipes/mecanismes-physiopathologiques-et-regulation-therapeutique-des-reponses-auto-immunes/", IBMC),
    ("Gustave Roussy", "Villejuif", "U1367", "Microbiote et immunité mucosale (immunothérapie anticancéreuse)", "Laurence Zitvogel", "Microbiote ; immunothérapie", "https://www.gustaveroussy.fr/equipes-recherche/microbiote-immunite-mucosale-cadre-limmunotherapie-anticancereuse", GR),
    ("Gustave Roussy", "Villejuif", "U1356", "Laboratoire de recherche translationnelle en immunothérapie", "Aurélien Marabelle", "Immunothérapie", "https://www.gustaveroussy.fr/equipes-recherche/laboratoire-recherche-translationnelle-immunotherapie-lrti", GR),
    ("Gustave Roussy", "Villejuif", "U1356", "Reprogrammation in vivo de l'immunité antitumorale", "Eric Vivier", "Immunité antitumorale", "https://www.gustaveroussy.fr/research-teams/reprogrammation-vivo-de-limmunite-antitumorale", GR),
    ("Gustave Roussy", "Villejuif", "U1356", "Thérapies cellulaires avancées", "Laurie Menger", "Thérapie cellulaire", "https://www.gustaveroussy.fr/equipes-recherche/therapies-cellulaires-avancees", GR),
    ("Gustave Roussy", "Villejuif", "U1356", "Immunité antitumorale des lymphocytes T", "Emmanuel Donnadieu", "Lymphocytes T ; immunothérapie", "https://www.gustaveroussy.fr/equipes-recherche/immunite-antitumorale-lymphocytes-t-immunotherapie-du-cancer", GR),
    ("Gustave Roussy", "Villejuif", "U1356", "Biologie des cellules myéloïdes et cancer", "Florent Ginhoux", "Cellules myéloïdes", "https://www.gustaveroussy.fr/equipes-recherche/biologie-cellules-myeloides-cancer", GR),
    ("Gustave Roussy", "Villejuif", "U1363", "Reprogrammation cellulaire, immunité et biothérapies innovantes", "Nathalie Chaput", "Biothérapies ; immunité", "https://www.gustaveroussy.fr/equipes-recherche/reprogrammation-cellulaire-immunite-biotherapies-innovantes", GR),
    ("Institut Imagine", "Paris", None, "Tissue immunity in health and disease", "Bana Jabri", "Immunité tissulaire", "https://www.institutimagine.org/en/equipes/bana-jabri", IMAG),
    ("Institut Imagine", "Paris", None, "Lymphocyte activation and susceptibility to EBV", "Sylvain Latour", "Activation lymphocytaire", "https://www.institutimagine.org/en/equipes/sylvain-latour", IMAG),
    ("Institut Imagine", "Paris", None, "Human genetics of infectious diseases", "Jean-Laurent Casanova", "Génétique des maladies infectieuses", "https://www.institutimagine.org/en/equipes/jean-laurent-casanova-and-vivien-beziat-ai", IMAG),
    ("Institut Imagine", "Paris", None, "Genome Dynamics and the Immune System", "Patrick Revy", "Génome et système immunitaire", "https://www.institutimagine.org/en/equipes/erika-brunet-and-patrick-revy", IMAG),
    ("Institut Imagine", "Paris", None, "Immunogenetics of pediatric autoimmune diseases", "Frédéric Rieux-Laucat", "Auto-immunité pédiatrique", "https://www.institutimagine.org/en/equipes/frederic-rieux-laucat", IMAG),
    ("Institut Imagine", "Paris", None, "Inflammatory responses and transcriptomic networks", "Mickaël Ménager", "Inflammation", "https://www.institutimagine.org/en/equipes/mickael-menager", IMAG),
    ("Institut Imagine", "Paris", None, "Molecular basis of immune homeostasis abnormalities", "Gaël Ménasché", "Homéostasie immunitaire", "https://www.institutimagine.org/en/equipes/fernando-sepulveda-and-gael-menasche", IMAG),
    ("Centre de Recherche en Cancérologie de Toulouse (CRCT)", "Toulouse", None, "T2i : Immunité anti-tumorale et immunothérapie", "Maya Ayyoub", "Immunothérapie", "https://www.crct-inserm.fr/t2i/", CRCT),
    ("Centre de Recherche en Cancérologie de Toulouse (CRCT)", "Toulouse", None, "NoLymIT : Nouvelles immunothérapies contre les lymphomes", "Camille Laurent", "Lymphomes ; immunothérapie", "https://www.crct-inserm.fr/nolymit/", CRCT),
    ("Centre de Recherche en Cancérologie de Toulouse (CRCT)", "Toulouse", None, "DynAct : Dynamique des interactions lymphocytaires", "Salvatore Valitutti", "Synapse immunologique", "https://www.crct-inserm.fr/dynact/", CRCT),
    ("Centre de Recherche en Cancérologie de Toulouse (CRCT)", "Toulouse", None, "NetB(IO)² : Network Biology for Immuno-oncology", "Vera Pancaldi", "Immuno-oncologie computationnelle", "https://www.crct-inserm.fr/netbio2/", CRCT),
    ("Centre de Recherche en Cancérologie de Toulouse (CRCT)", "Toulouse", None, "GENIM : Oncogénomique et immunologie du myélome", "Ludovic Martinet", "Myélome ; immunologie", "https://www.crct-inserm.fr/genim/", CRCT),
    ("C3M – Nice", "Nice", "Inserm U1065", "Métabolisme, cancer et réponses immunes (mCARE)", "JE. Ricci", "Métabolisme ; réponses immunes", "https://www.c3m-nice.fr/equipes/equipe-03/", C3M),
    ("C3M – Nice", "Nice", "Inserm U1065", "Virulence microbienne et signalisation inflammatoire", "L. Boyer", "Inflammation ; virulence", "https://www.c3m-nice.fr/equipes/equipe-06/", C3M),
    ("C3M – Nice", "Nice", "Inserm U1065", "Immunophysiologie dans la santé et les maladies inflammatoires", "V. Angeli", "Immunophysiologie", "https://www.c3m-nice.fr/equipes/equipe-09/", C3M),
    ("C3M – Nice", "Nice", "Inserm U1065", "Épigénétique du cancer et immunothérapies (CEPIMMY)", "P. Dominguez", "Immunothérapies", "https://www.c3m-nice.fr/equipes/equipe-14/", C3M),
    ("CRIBL – Université de Limoges", "Limoges", "UMR CNRS 7276 / INSERM U1262", "2MB2C – Lymphomagenèse B", "Jean Feuillard", "Lymphocytes B ; lymphomes", "https://www.unilim.fr/cribl/equipes-de-recherche-cribl/2mb2c-cribl/", CRIBL),
]

out, ids = [], set()
for inst, city, unit, team, pi, themes, url, found in T:
    i = slug(inst[:14] + "-" + team)
    while i in ids:
        i += "-2"
    ids.add(i)
    out.append({"id": i, "name": team, "pi": pi, "institution": inst, "department": unit, "city": city,
                "themes": [t.strip() for t in themes.split(";")], "url": url, "found_on": found, "spontaneous": True, "country": "fr"})
dest = Path(__file__).resolve().parent.parent / "collector" / "labs_seed_fr.json"
dest.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print(len(out), "laboratoires français ->", dest)
