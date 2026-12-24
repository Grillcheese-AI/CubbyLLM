# Third test firm (order 0148), Cowork 2026-12-23: Paysages Laforêt inc., de Val-Marceau. French-first. All invented.
import json, os, unicodedata
def plain(s): return "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))
def em(n): return plain(n).lower().replace(" ", ".") + "@paysageslaforet.example"
T = {}
CLIENTS = [
 ["K-201","Résidence Les Tilleuls","Monique Desrosiers","Val-Marceau","Karine Laforêt",2015,"555-0141","mdesrosiers@lestilleuls.example"],
 ["K-202","Ville de Pointe-Grise","Stéphane Bolduc","Pointe-Grise","Hugo Laforêt",2012,"555-0142","sbolduc@pointegrise.example"],
 ["K-203","Clinique dentaire Beaupré","Annie Beaupré","Val-Marceau","Karine Laforêt",2019,"555-0143","abeaupre@cliniquebeaupre.example"],
 ["K-204","Coopérative d'habitation du Ruisseau","Fernand Ouellet","Rivière-aux-Saules","Mathieu Gendron",2017,"555-0144","fouellet@coopduruisseau.example"],
 ["K-205","Centre commercial Place Marceau","Isabelle Roy","Val-Marceau","Hugo Laforêt",2014,"555-0145","iroy@placemarceau.example"],
 ["K-206","École primaire des Érables","Lucie Fontaine","Pointe-Grise","Mathieu Gendron",2020,"555-0146","lfontaine@ecoledeserables.example"],
 ["K-207","Auberge du Vieux Moulin","Gilles Paradis","Rivière-aux-Saules","Karine Laforêt",2021,"555-0147","gparadis@vieuxmoulin.example"],
 ["K-208","Syndicat de copropriété Le Belvédère","Nathalie Simard","Val-Marceau","Mathieu Gendron",2018,"555-0148","nsimard@lebelvedere.example"],
 ["K-209","Ferme Lavallée et fils","Benoît Lavallée","Rivière-aux-Saules","Hugo Laforêt",2022,"555-0149","blavallee@fermelavallee.example"],
 ["K-210","Golf des Trois-Chênes","William Harper","Pointe-Grise","Karine Laforêt",2023,"555-0150","wharper@golftroischenes.example"]]
T["clients/liste_clients.xlsx"] = {
 "Actifs": [["No client","Client","Personne-ressource","Ville","Responsable","Client depuis"]] + [c[:6] for c in CLIENTS],
 "Archivés": [["No client","Client","Personne-ressource","Fermé","Raison"],
  ["K-190","Motel du Lac","Roger Bédard",2022,"Établissement vendu"],
  ["K-196","Garage Tremblay","Luc Tremblay",2023,"Client passé à un concurrent"]]}
T["clients/coordonnees_clients.csv"] = [["No client","Personne-ressource","Téléphone","Courriel"]] + [[c[0], c[2], c[6], c[7]] for c in CLIENTS]
CONTRATS = [
 ["C-2501","K-202","Entretien des parcs municipaux","Hugo Laforêt","En cours","2025-10-31",48000],
 ["C-2503","K-201","Tonte et entretien des plates-bandes","Karine Laforêt","Terminé","2025-10-15",6200],
 ["C-2504","K-205","Déneigement du stationnement de Place Marceau","Hugo Laforêt","En cours","2026-04-15",38500],
 ["C-2506","K-203","Aménagement de la façade de la clinique","Karine Laforêt","Terminé","2025-06-20",9400],
 ["C-2508","K-204","Tonte des aires communes","Mathieu Gendron","Terminé","2025-10-15",7800],
 ["C-2509","K-206","Aménagement de la cour d'école","Mathieu Gendron","En cours","2026-06-19",27500],
 ["C-2511","K-207","Entretien des jardins de l'auberge","Karine Laforêt","Terminé","2025-10-31",11200],
 ["C-2512","K-208","Déneigement des entrées du Belvédère","Mathieu Gendron","En cours","2026-04-15",14600],
 ["C-2514","K-209","Haie brise-vent","Hugo Laforêt","Suspendu","2026-05-29",5300],
 ["C-2515","K-210","Entretien des abords du pavillon","Karine Laforêt","En cours","2026-10-30",21000],
 ["C-2517","K-202","Déneigement des trottoirs municipaux","Hugo Laforêt","En cours","2026-04-15",52000],
 ["C-2518","K-201","Déneigement de l'entrée des Tilleuls","Karine Laforêt","En cours","2026-04-15",2900],
 ["C-2520","K-205","Plantation de quarante arbres","Hugo Laforêt","À venir","2026-05-22",16800],
 ["C-2521","K-204","Réfection du sentier piétonnier","Mathieu Gendron","À venir","2026-06-12",8900],
 ["C-2523","K-207","Terrasse en pavé uni","Karine Laforêt","À venir","2026-05-15",13400],
 ["C-2524","K-203","Déneigement du stationnement de la clinique","Karine Laforêt","En cours","2026-04-15",4200],
 ["C-2526","K-208","Taille des haies du Belvédère","Mathieu Gendron","À venir","2026-07-10",3100],
 ["C-2527","K-206","Tonte du terrain de soccer","Mathieu Gendron","À venir","2026-09-25",5600],
 ["C-2529","K-209","Drainage du champ nord","Hugo Laforêt","À venir","2026-08-14",12700],
 ["C-2530","K-210","Plantation annuelle du golf","Karine Laforêt","À venir","2026-06-05",4800]]
T["contrats/registre_contrats.xlsx"] = {"Contrats": [["No contrat","Client","Service","Responsable","État","Date de fin","Montant (CAD)"]] + CONTRATS}
STAFF = [["Hugo Laforêt","Président","555-0101","2008-04-01"],["Karine Laforêt","Directrice des opérations","555-0102","2010-05-17"],
 ["Mathieu Gendron","Chargé de projets","555-0103","2014-03-10"],["Josée Pelletier","Adjointe administrative","555-0104","2016-09-06"],
 ["Réjean Côté","Comptable","555-0105","2019-01-21"],["Olivier Tanguay","Chef d'équipe à l'entretien","555-0106","2015-04-20"],
 ["Sabrina Morin","Horticultrice","555-0107","2021-05-03"],["Dany Lévesque","Opérateur de machinerie","555-0108","2017-11-13"],
 ["Amélie Girard","Architecte paysagiste","555-0109","2022-02-07"],["Kevin Boucher","Journalier","555-0110","2024-05-06"],
 ["Marcel Dubé","Mécanicien","555-0111","2018-08-27"]]
T["rh/repertoire_employes.csv"] = [["Nom","Poste","Cellulaire","Courriel","Date d'embauche"]] + [[n, p, c, em(n), d] for n, p, c, d in STAFF]
T["rh/formations.csv"] = [["Nom","Formation","Terminée le","Expire le"],
 ["Dany Lévesque","Conduite de chargeuse","2024-10-15","2027-10-15"],["Olivier Tanguay","Secourisme en milieu de travail","2025-03-12","2028-03-12"],
 ["Josée Pelletier","Secourisme en milieu de travail","2025-03-12","2028-03-12"],["Sabrina Morin","Application de pesticides","2025-04-08","2030-04-08"],
 ["Kevin Boucher","Santé et sécurité sur les chantiers","2024-05-14","aucune"],["Marcel Dubé","Mécanique de petits moteurs","2023-02-20","aucune"],
 ["Mathieu Gendron","Signalisation de chantier","2025-05-27","2028-05-27"],["Dany Lévesque","Signalisation de chantier","2025-05-27","2028-05-27"],
 ["Amélie Girard","Abattage manuel sécuritaire","2025-09-18","2030-09-18"]]
T["equipement/inventaire_equipement.xlsx"] = {"Équipement": [["No","Article","Modèle","No de série","Année d'achat","Attribué à"],
 ["E-01","Tracteur à gazon T-1","Vertex Z48","VZ48-11873",2021,"Équipe d'entretien"],["E-02","Tracteur à gazon T-2","Vertex Z48","VZ48-12544",2023,"Équipe d'entretien"],
 ["E-03","Chargeuse compacte","Brago L35","BL35-7701",2019,"Dany Lévesque"],["E-04","Souffleuse industrielle S-1","Nordik 900","N9-30418",2020,"Équipe de déneigement"],
 ["E-05","Souffleuse industrielle S-2","Nordik 900","N9-31277",2025,"Équipe de déneigement"],["E-06","Déchiqueteuse","Castor 150","C150-5562",2018,"Olivier Tanguay"],
 ["E-07","Plaque vibrante","Compac P60","CP60-2209",2016,"Équipe d'aménagement"],["E-08","Remorque fermée","Atlas 16","AT16-9034",2022,"Équipe d'aménagement"],
 ["E-09","Épandeur de sel","Salix 2T","SX2-1180",2025,"Équipe de déneigement"]]}
T["equipement/vehicules.csv"] = [["Unité","Véhicule","Plaque","Attribué à","Prochain entretien"],
 ["V-1","Camionnette 2021","FLR 101","Équipe d'entretien","2026-02-10"],["V-2","Camionnette 2023","FLR 102","Équipe d'aménagement","2026-03-17"],
 ["V-3","Camion à benne 2018","FLR 103","Dany Lévesque","2026-01-22"],["V-4","Camion de déneigement 2020","FLR 104","Équipe de déneigement","2026-01-08"],
 ["V-5","Voiture 2022","FLR 105","Bureau","2026-04-06"]]
T["equipement/journal_entretien.csv"] = [["Unité","Date","Travail","Garage","Coût (CAD)"],
 ["V-1","2025-04-11","Changement d'huile et pneus d'été","Atelier interne",180],["V-3","2025-06-03","Remplacement des freins arrière","Garage Pointe-Grise",940],
 ["V-2","2025-08-19","Changement d'huile","Atelier interne",95],["V-4","2025-10-28","Inspection avant l'hiver","Garage Pointe-Grise",420],
 ["V-1","2025-11-06","Pneus d'hiver","Atelier interne",160],["V-5","2025-12-02","Pneus d'hiver et alignement","Garage Pointe-Grise",310],
 ["V-4","2025-12-16","Réparation du système hydraulique","Mécanique Lourde Marceau",2350]]
T["fournisseurs/liste_fournisseurs.csv"] = [["Fournisseur","Produits","Personne-ressource","Téléphone","No de compte"],
 ["Pépinière du Coteau","Arbres, arbustes et vivaces","Mireille Caron","555-0171","PC-4410"],
 ["Matériaux Rive-Sud","Pavé, pierre et terre","Yvon Bergeron","555-0172","MRS-2087"],
 ["Sel et Abrasifs du Nord","Sel de déglaçage et abrasifs","Claude Nadeau","555-0173","SAN-0915"],
 ["Équipements Verdure","Pièces et machinerie","Patrick Hamel","555-0174","EV-7732"],
 ["Garage Pointe-Grise","Entretien des véhicules","Sylvain Gagné","555-0175","GPG-118"],
 ["Pétroles Marceau","Carburant","Diane Fortin","555-0176","PM-3306"],
 ["Mécanique Lourde Marceau","Réparation de machinerie lourde","Rémi Allard","555-0177","MLM-052"]]
FH = ["Facture","Date","Client","Contrat","Montant (CAD)","État","Payée le"]
T["finances/factures_2025_T1.xlsx"] = {"Factures": [FH,
 ["F-25-004","2025-01-15","K-205","C-2404",9625,"Payée","2025-02-10"],["F-25-009","2025-02-14","K-202","C-2417",13000,"Payée","2025-03-12"],
 ["F-25-013","2025-02-28","K-208","C-2412",3650,"Payée","2025-03-21"],["F-25-017","2025-03-14","K-205","C-2404",9625,"Payée","2025-04-08"],
 ["F-25-021","2025-03-31","K-203","C-2424",1050,"Payée","2025-04-22"]]}
T["finances/factures_2025_T2.xlsx"] = {"Factures": [FH,
 ["F-25-026","2025-04-30","K-203","C-2506",4700,"Payée","2025-05-23"],["F-25-030","2025-05-15","K-202","C-2501",8000,"Payée","2025-06-11"],
 ["F-25-034","2025-05-30","K-201","C-2503",1550,"Payée","2025-06-18"],["F-25-038","2025-06-20","K-203","C-2506",4700,"Payée","2025-07-15"],
 ["F-25-041","2025-06-30","K-204","C-2508",2600,"Payée","2025-07-24"]]}
T["finances/factures_2025_T3.xlsx"] = {"Factures": [FH,
 ["F-25-045","2025-07-15","K-202","C-2501",8000,"Payée","2025-08-08"],["F-25-049","2025-07-31","K-207","C-2511",3700,"Payée","2025-08-27"],
 ["F-25-053","2025-08-29","K-204","C-2508",2600,"Payée","2025-09-24"],["F-25-057","2025-09-15","K-202","C-2501",8000,"Payée","2025-10-09"],
 ["F-25-060","2025-09-30","K-207","C-2511",3700,"En souffrance",""]]}
T["finances/factures_2025_T4.xlsx"] = {"Factures": [FH,
 ["F-25-064","2025-10-15","K-201","C-2503",1550,"Payée","2025-11-07"],["F-25-068","2025-10-31","K-209","C-2514",2650,"En souffrance",""],
 ["F-25-072","2025-11-14","K-206","C-2509",6875,"Payée","2025-12-10"],["F-25-076","2025-11-28","K-205","C-2504",7700,"Payée","2025-12-19"],
 ["F-25-080","2025-12-15","K-202","C-2517",10400,"En souffrance",""]]}
T["finances/factures_2026_01.csv"] = [FH,
 ["F-26-002","2026-01-09","K-208","C-2512",2920,"En souffrance",""],["F-26-005","2026-01-15","K-205","C-2504",7700,"En souffrance",""],
 ["F-26-008","2026-01-23","K-203","C-2524",840,"En souffrance",""],["F-26-011","2026-01-30","K-210","C-2515",3500,"En souffrance",""]]
TARIFS = [("Tonte de pelouse, terrain résidentiel","par visite",45,48),("Tonte de pelouse, terrain commercial (jusqu'à 1 ha)","par visite",160,175),
 ("Taille de haie de cèdres","par mètre linéaire",6,7),("Ouverture de terrain au printemps","forfait",220,240),
 ("Fermeture de terrain à l'automne","forfait",240,260),("Plantation d'un arbre (calibre de 50 mm)","par arbre",380,420),
 ("Pose de tourbe","par mètre carré",9,11),("Pose de pavé uni","par mètre carré",85,92),
 ("Paillis de cèdre, livré et étendu","par verge cube",95,105),("Déneigement d'une entrée résidentielle","par saison",520,560),
 ("Déneigement d'un stationnement commercial","par hectare et par saison",7800,8400),("Épandage de sel","par application",140,155),
 ("Architecte paysagiste","par heure",110,118),("Chargé de projets","par heure",85,90),("Horticultrice","par heure",68,72),
 ("Opérateur de machinerie avec chargeuse","par heure",125,135),("Journalier","par heure",48,52),
 ("Équipe de deux personnes avec camionnette","par heure",130,140),("Transport de matériaux","par voyage",90,100),
 ("Supplément pour travaux urgents (moins de 3 jours ouvrables)","pour cent",20,25)]
T["finances/grille_tarifaire_2025.xlsx"] = {"Tarifs": [["Service","Unité","Tarif (CAD)"]] + [[s, u, x] for s, u, _, x in TARIFS]}
T["deneigement/parcours_deneigement.csv"] = [["Parcours","Secteur","Chauffeur","Véhicule","Nombre d'entrées"],
 ["P-1","Val-Marceau nord","Dany Lévesque","V-4",42],["P-2","Val-Marceau sud","Olivier Tanguay","V-1",38],
 ["P-3","Pointe-Grise","Kevin Boucher","V-3",27],["P-4","Rivière-aux-Saules","Marcel Dubé","V-2",19],
 ["P-5","Place Marceau","Dany Lévesque","V-4",1]]
RUN2 = {"C-2501":{"Montant (CAD)":49500},"C-2503":{"Montant (CAD)":6450},"C-2504":{"Date de fin":"2026-04-30"},"C-2506":{"Montant (CAD)":9900},
 "C-2508":{"Responsable":"Hugo Laforêt"},"C-2509":{"Date de fin":"2026-08-21"},"C-2511":{"Montant (CAD)":11650},"C-2512":{"Responsable":"Karine Laforêt"},
 "C-2514":{"Montant (CAD)":5650},"C-2515":{"Date de fin":"2026-11-13"},"C-2517":{"Date de fin":"2026-04-30"},"C-2518":{"Montant (CAD)":3050},
 "C-2520":{"État":"En cours"},"C-2521":{"Date de fin":"2026-07-17"},"C-2523":{"État":"Suspendu"},"C-2524":{"Responsable":"Mathieu Gendron"},
 "C-2526":{"Date de fin":"2026-07-24"},"C-2527":{"État":"En cours"},"C-2529":{"Montant (CAD)":13900},"C-2530":{"Responsable":"Hugo Laforêt"}}
if __name__ == "__main__":
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "source") if os.path.isdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), "source")) else os.path.dirname(os.path.abspath(__file__))
    json.dump(T, open(out + "/tables.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump({"about": "Entre les deux versions : un fichier change (le registre des contrats : une cellule dans chacune de ses 20 lignes), un fichier est retiré, un fichier est ajouté (documents_run2.txt). Tout le reste est identique à l'octet près.",
      "changed": {"contrats/registre_contrats.xlsx": {"Contrats": RUN2}}, "removed": ["reunions/2025-02-11_reunion_direction.md"]},
      open(out + "/run2.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    n = sum(len(v) - 1 if isinstance(v, list) else sum(len(r) - 1 for r in v.values()) for v in T.values())
    phones = [c for v in T.values() for rows in (v.values() if isinstance(v, dict) else [v]) for r in rows for c in r if isinstance(c, str) and c.startswith("555-")]
    assert len(phones) == len(set(phones)), "phone reused"
    for k, v in RUN2.items():
        row = [r for r in CONTRATS if r[0] == k][0]; h, new = list(v.items())[0]
        assert row[["No contrat","Client","Service","Responsable","État","Date de fin","Montant (CAD)"].index(h)] != new, k
    print(len(T), "tables;", n, "rows;", out)
