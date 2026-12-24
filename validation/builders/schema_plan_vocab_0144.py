"""The schema-planning bench's word lists (order 0144, Cowork 2026-12-23 18:15 and 18:21).

Written from what business tables hold, never from a held-out firm: no surveying (Brightwater), property management
(Cedar Row) or landscaping and snow removal (the third firm) trade or vocabulary. Each column concept has several
header wordings in each language; the first half of each list is the dev side's, the second half the test side's
(``split_half``). ``GENERIC`` is the closed list of one-word headers any firm may share (a held-out firm's "Email" is
no leak); the test that pins no held-out header in these lists allows those only.

Wired: STANDALONE (read by ``schema_plan_0144``).
"""
from __future__ import annotations

__wiring__ = "STANDALONE"

# concept: (kind, English headers, French headers, English ask words, French ask words)
CONCEPTS = {
    "name_person": ("person", ["Name", "Full name", "Employee", "Staff member"], ["Nom", "Nom complet", "Employé", "Membre"],
                    ["name"], ["nom"]),
    "name_org": ("org", ["Company", "Business name", "Organisation", "Firm"], ["Entreprise", "Raison sociale", "Société", "Organisme"],
                 ["company", "name"], ["entreprise", "nom"]),
    "role": ("text", ["Role", "Job title", "Position", "Function"], ["Poste", "Fonction", "Titre", "Emploi"],
             ["job", "role", "position"], ["poste", "fonction"]),
    "department": ("text", ["Department", "Team", "Unit", "Division"], ["Service", "Équipe", "Unité", "Département"],
                   ["team", "department"], ["service", "équipe"]),
    "start_date": ("date", ["Start date", "Hired on", "Date started", "Joined"], ["Embauché le", "Entrée", "Date de début", "Arrivée"],
                   ["start", "join", "hired"], ["embauché", "commencé", "arrivé"]),
    "phone": ("text", ["Phone", "Telephone", "Phone number", "Tel."], ["Téléphone", "Tél.", "Numéro de téléphone", "Tél. bureau"],
              ["phone", "number", "call"], ["téléphone", "numéro", "appeler"]),
    "email": ("text", ["Email", "E-mail address", "Email address", "Mail"], ["Courriel", "Adresse courriel", "Courriel pro", "Adresse électronique"],
              ["email", "write"], ["courriel", "écrire"]),
    "manager": ("person", ["Manager", "Reports to", "Supervisor", "Team lead"], ["Responsable", "Supérieur", "Gestionnaire", "Chef d'équipe"],
                ["manager", "boss", "supervisor"], ["responsable", "chef", "supérieur"]),
    "city": ("text", ["City", "Town", "Location", "Municipality"], ["Ville", "Localité", "Lieu", "Municipalité"],
             ["city", "where", "located"], ["ville", "où", "situé"]),
    "status": ("status", ["Status", "State", "Stage", "Current status"], ["Statut", "État", "Étape", "Statut actuel"],
               ["status", "state"], ["statut", "état"]),
    "price": ("amount", ["Price", "Unit price", "Cost", "List price"], ["Prix", "Prix unitaire", "Coût", "Tarif catalogue"],
              ["price", "cost"], ["prix", "coûte"]),
    "quantity": ("number", ["Quantity", "Qty", "In stock", "Count"], ["Quantité", "Qté", "En stock", "Nombre"],
                 ["many", "quantity", "stock"], ["combien", "quantité", "stock"]),
    "issue_date": ("date", ["Issue date", "Issued", "Date issued", "Invoice date"], ["Date d'émission", "Émise le", "Date de facture", "Date"],
                   ["issued", "dated"], ["émise", "datée"]),
    "due_date": ("date", ["Due date", "Due", "Payment due", "Deadline"], ["Échéance", "Date limite", "À payer le", "Date d'échéance"],
                 ["due", "deadline"], ["échéance", "limite"]),
    "total": ("amount", ["Total", "Amount", "Total (CAD)", "Amount due"], ["Total", "Montant", "Montant ($)", "Montant dû"],
              ["total", "amount", "much"], ["total", "montant", "combien"]),
    "rate": ("amount", ["Rate", "Hourly rate", "Rate (CAD)", "Fee"], ["Taux", "Taux horaire", "Tarif", "Honoraires"],
             ["rate", "charge", "fee"], ["taux", "tarif", "facture"]),
    "serial": ("id", ["Serial", "Serial no.", "S/N", "Serial number"], ["N° de série", "Série", "Numéro de série", "No série"],
               ["serial"], ["série"]),
    "supplier_ref": ("id", ["Supplier", "Supplier code", "Vendor", "Supplied by"], ["Fournisseur", "Code fournisseur", "Vendeur", "Fourni par"],
                     ["supplier", "supplied", "vendor"], ["fournisseur", "fourni"]),
    "client_ref": ("id", ["Client", "Client no.", "Customer", "Account"], ["Client", "N° client", "Compte", "Client no"],
                   ["client", "customer"], ["client", "compte"]),
    "lead": ("person", ["Lead", "Assigned to", "Owner", "Handled by"], ["Responsable", "Assigné à", "Chargé", "Suivi par"],
             ["charge", "handles", "assigned"], ["charge", "suit", "assigné"]),
    "name_item": ("text", ["Item", "Description", "Product", "Equipment"], ["Libellé", "Désignation", "Produit", "Équipement"],
                  ["item", "product"], ["article", "produit"]),
    "capacity": ("number", ["Capacity", "Seats", "Max size", "Max guests"], ["Capacité", "Places", "Taille max", "Effectif max"],
                 ["capacity", "many", "seats"], ["capacité", "combien", "places"]),
}

# a table type: (English file stem, French file stem, key header (en, fr), key prefix, concepts)
TABLES = {
    "staff": (("hr/staff", "rh/personnel"), ("Employee ID", "Matricule"), "E", ["name_person", "role", "department", "start_date", "phone", "email", "manager"]),
    "contractors": (("hr/contractors", "rh/sous_traitants"), ("Contractor ID", "N° sous-traitant"), "K", ["name_person", "role", "start_date", "phone", "email", "rate"]),
    "clients": (("sales/clients", "ventes/clients"), ("Client no.", "N° client"), "C", ["name_org", "city", "phone", "email", "status", "lead"]),
    "clients_archive": (("sales/clients_archive", "ventes/clients_archives"), ("Client no.", "N° client"), "C", ["name_org", "city", "status"]),
    "suppliers": (("purchasing/suppliers", "achats/fournisseurs"), ("Supplier code", "Code fournisseur"), "S", ["name_org", "city", "phone", "email", "status"]),
    "inventory": (("stock/inventory", "stock/inventaire"), ("Item code", "Code article"), "I", ["name_item", "supplier_ref", "quantity", "price", "serial"]),
    "orders": (("sales/orders", "ventes/commandes"), ("Order no.", "N° commande"), "O", ["client_ref", "status", "due_date", "total", "lead"]),
    "invoices": (("finance/invoices", "finance/factures"), ("Invoice no.", "N° facture"), "F", ["client_ref", "issue_date", "due_date", "total", "status"]),
    "rates": (("finance/rates", "finance/tarifs"), ("Service", "Prestation"), None, ["rate", "status"]),
    "rooms": (("site/rooms", "site/salles"), ("Room", "Salle"), "R", ["capacity", "city", "status"]),
}

# trade: (English name, French name, item nouns, service nouns, its own extra table types); dev or test half below
TRADES = {
    "bakery": ("bakery", "boulangerie", ["oven", "mixer", "proofer", "scale"], ["wedding cake", "catering tray", "bread order"], ["rooms"]),
    "dental": ("dental clinic", "clinique dentaire", ["chair", "x-ray unit", "autoclave", "scanner"], ["cleaning", "filling", "crown"], ["rooms"]),
    "it": ("IT services", "services informatiques", ["laptop", "router", "server", "switch"], ["setup", "support hour", "audit"], []),
    "plumbing": ("plumbing contractor", "entreprise de plomberie", ["pipe cutter", "camera", "pump", "press tool"], ["repair", "install", "inspection"], []),
    "freight": ("freight broker", "courtier en fret", ["pallet jack", "scanner", "tracker", "scale"], ["pickup", "delivery", "storage day"], ["rooms"]),
    "music": ("music school", "école de musique", ["piano", "drum kit", "amplifier", "violin"], ["lesson", "workshop", "recital"], ["rooms"]),
    "vet": ("veterinary clinic", "clinique vétérinaire", ["kennel", "x-ray unit", "scale", "monitor"], ["checkup", "vaccine", "surgery"], ["rooms"]),
    "print": ("print shop", "imprimerie", ["press", "cutter", "laminator", "plotter"], ["poster run", "business cards", "banner"], []),
    "catering": ("catering company", "traiteur", ["chafing dish", "van", "fridge", "warmer"], ["buffet", "brunch", "cocktail"], ["rooms"]),
    "architecture": ("architecture studio", "atelier d'architecture", ["plotter", "workstation", "laser cutter", "drone"], ["concept", "permit set", "site visit"], []),
    "bikes": ("bike repair shop", "atelier vélo", ["stand", "truing jig", "compressor", "press"], ["tune-up", "wheel build", "fitting"], []),
    "bookshop": ("bookshop", "librairie", ["till", "shelf unit", "scanner", "cart"], ["order", "signing", "gift wrap"], ["rooms"]),
}
DEV_TRADES = ["bakery", "dental", "it", "plumbing", "freight", "music"]
TEST_TRADES = ["vet", "print", "catering", "architecture", "bikes", "bookshop"]

# invented names: syllables that make no real person or firm on purpose
SYL = ["ka", "lo", "ve", "mi", "ra", "su", "den", "tor", "bel", "an", "mar", "ish", "qu", "ol", "fen", "zi", "ar", "nel"]
ORG_TAIL_EN = ["Works", "Supply", "Partners", "Group", "Trading", "& Co"]
ORG_TAIL_FR = ["et fils", "Distribution", "Services", "Groupe", "Associés", "inc."]
STATUS_EN = ["active", "on hold", "closed", "paid", "open", "late"]
STATUS_FR = ["actif", "en attente", "fermé", "payé", "ouvert", "en retard"]
ROLE_EN = ["coordinator", "technician", "assistant", "planner", "clerk", "specialist"]
ROLE_FR = ["coordonnateur", "technicien", "adjoint", "planificateur", "commis", "spécialiste"]
DEPT_EN = ["Front desk", "Workshop", "Accounts", "Field", "Sales"]
DEPT_FR = ["Accueil", "Atelier", "Comptabilité", "Terrain", "Ventes"]
CITY = ["Norvale", "Saint-Ambre", "Kelby", "Port Iver", "Lacombe-Nord", "Haverleigh"]

# one-word headers any firm may share; a held-out firm holding one of these is no leak
GENERIC = {"name", "nom", "email", "courriel", "phone", "telephone", "status", "statut", "city", "ville", "total", "client",
           "supplier", "fournisseur", "quantity", "quantite", "price", "prix", "role", "poste", "date", "rate", "taux",
           "service", "notes", "address", "adresse", "amount", "montant", "company", "entreprise", "manager", "responsable",
           "team", "equipe", "department", "departement", "location", "lieu", "cost", "cout", "fee", "tarif", "due",
           "customer", "account", "compte", "owner", "lead", "serial", "capacity", "capacite", "places", "position",
           "function", "fonction", "title", "titre", "state", "etat", "stage", "etape", "count", "nombre", "room",
           "salle", "vendor", "vendeur", "town", "unit", "unite", "division", "employee", "employe", "firm", "societe",
           "mail", "supervisor", "superieur", "gestionnaire", "seats", "deadline", "issued", "joined", "entree",
           "arrivee", "echeance", "honoraires", "serie", "qty", "qte", "tel", "organisation", "organisme", "localite",
           "municipality", "municipalite", "membre", "emploi", "prestation", "matricule", "owner", "charge"}


T = {  # family: (English frames, French frames); {h} a header, {k} a key, {n} a row's name, {a} an ask word, {v} a value
    "Q1": (["What is the {h} of {k}?", "What's the {h} for {k}?"], ["Quel est le {h} de {k} ?", "Quelle est la valeur « {h} » pour {k} ?"]),
    "Q2": (["Which {a} is on file for {k}?", "What {a} do we have for {k}?"], ["Quel {a} avons-nous pour {k} ?", "Quel {a} est noté pour {k} ?"]),
    "Q3": (["What is the {h} of {n}?", "What's {n}'s {h}?"], ["Quel est le {h} de {n} ?", "Pour {n}, quel est le {h} ?"]),
    "Q4": (["Is {k} {v}?", "Is {k} currently {v}?"], ["{k} est-il {v} ?", "Est-ce que {k} est {v} ?"]),
    "Q5": (["What is the name of the {a} on {k}?", "What is the {a}'s company name for {k}?"],
           ["Quel est le nom du {a} de {k} ?", "Quelle est la raison sociale du {a} de {k} ?"]),
    "Q6": (["{k}'s {h}.", "Give me the {h} for {k}.", "{h} of {k}, please."], ["{h} de {k}.", "Donne-moi le {h} de {k}.", "Le {h} pour {k}, svp."]),
}
WHEN = {"dev": (["When was the {h} of {k}?"], ["Quand était le {h} de {k} ?"]),     # a date asked of a text column
        "test": (["When was {n}'s {h}?", "The date of the {h} for {k}, please."],
                 ["Pour {n}, quelle date pour le {h} ?", "La date du {h} de {k}, svp."])}


NOT_NOUNS = {"much", "many", "where", "combien", "où", "call", "write", "appeler", "écrire", "start", "join", "hired",
             "embauché", "commencé", "arrivé", "issued", "dated", "émise", "datée", "supplied", "fourni", "handles",
             "assigned", "suit", "assigné", "charge", "located", "situé", "coûte", "facture", "boss"}


def name(rng, words=2) -> str:
    """An invented name of syllables."""
    return " ".join(("".join(rng.choice(SYL) for _ in range(rng.randint(2, 3)))).capitalize() for _ in range(words))


def value(rng, concept: str, lang: str, keys: dict) -> str:
    kind = CONCEPTS[concept][0]
    if concept == "name_org":
        return f"{name(rng, 1)} {rng.choice(ORG_TAIL_EN if lang == 'en' else ORG_TAIL_FR)}"
    if kind == "person":
        return name(rng)
    if concept == "name_item":
        return f"{rng.choice(keys['items'])} {rng.choice(SYL).upper()}{rng.randint(1, 9)}"
    if concept == "supplier_ref":
        return rng.choice(keys["S"]) if keys["S"] else "S-100"
    if concept == "client_ref":
        return rng.choice(keys["C"]) if keys["C"] else "C-100"
    if kind == "date":
        return f"20{rng.randint(19, 26)}-{rng.randint(1, 12):02d}-{rng.randint(1, 28):02d}"
    if kind == "amount":
        return f"{rng.randint(20, 9000)}"
    if kind == "number":
        return str(rng.randint(1, 60))
    if kind == "status":
        return rng.choice(STATUS_EN if lang == "en" else STATUS_FR)
    if kind == "id":
        return f"{rng.choice('ABDGHJ')}{rng.randint(10, 99)}-{rng.randint(1000, 9999)}"
    if concept == "role":
        return rng.choice(ROLE_EN if lang == "en" else ROLE_FR)
    if concept == "department":
        return rng.choice(DEPT_EN if lang == "en" else DEPT_FR)
    if concept == "city":
        return rng.choice(CITY)
    if concept == "phone":
        return f"555-{rng.randint(1000, 9999)}"
    if concept == "email":
        return f"{rng.choice(SYL)}{rng.choice(SYL)}@example.test"
    return name(rng, 1).lower()


def header_words(name: str) -> set[str]:
    """A header's folded words, with the words of its same-place wording in the other language (a word that names
    one header in either language never asks for two)."""
    import re
    import unicodedata
    fold = lambda s: "".join(c for c in unicodedata.normalize("NFD", s.lower()) if unicodedata.category(c) != "Mn")
    names = [name]
    for c in CONCEPTS.values():
        for a, b in ((c[1], c[2]), (c[2], c[1])):
            if name in a:
                names.append(b[a.index(name)])
    return {w for n in names for w in re.findall(r"[a-z0-9]+", fold(n))}


def split_half(words: list[str], split: str) -> list[str]:
    """The dev side takes the first half of a list of wordings, the test side the second half."""
    h = len(words) // 2
    return words[:h] if split == "dev" else words[h:]


FITS = {"price": ("rate",), "rate": ("price",)}   # 0149: concepts a question for one fits (a service's price is its rate)
