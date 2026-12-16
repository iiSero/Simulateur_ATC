# Générateur de traffic 
import json
import math
import random

COMPAGNIES = ['AFR', 'BAW', 'EZY', 'DLH', 'RYS', 'RYR']


# Intervalle des vitesses de croisière des avions suivants (Choix aleatoire dans le choix de la vitesse de l'avion)

AVIONS = {'A320' : (447, 450),
          'B737': (450, 453),
          'B747': (485, 497),
          'A380': (480, 488),
          'A350': (487, 488),
          'B777':(480, 485)
          }

# Faut mieux le faire dans une fonction 
PLAFONDS=[290, 410]
NIVEAUX_VOL_IMPAIR = [n for n in range(PLAFONDS[0],PLAFONDS[1],20)]
print(NIVEAUX_VOL_IMPAIR)

#BALISES -> choisir une entree et sortie -> et un chemin entre les deux

def choix(nbre_avions):
    vols = dict()
    ident_avions=[[] for i in range(nbre_avions)]
    for i in range (0, nbre_avions):
        cle_vol = random.choice(COMPAGNIES) + str(random.randint(1, 9999))
        type_avion = random.choice(list(AVIONS.keys()))
        #print(AVIONS[type_avion])
        vitesse_croisiere = random.randint(AVIONS[type_avion][0], AVIONS[type_avion][1])
        niveau_vol=random.choice(NIVEAUX_VOL_IMPAIR)
        ident_avions[i].append(cle_vol)
        ident_avions[i].append(type_avion)
        ident_avions[i].append(vitesse_croisiere)
        ident_avions[i].append(niveau_vol)
    return ident_avions


print(choix(1))

#with open('test.json', 'w') as outfile:
#    json.dump(AVIONS, outfile)

def calculer_cap_deg(b1, b2):
    """Calcule le cap [0, 360[ depuis b1 vers b2"""
    dx = b2["x"] - b1["x"]
    dy = b2["y"] - b1["y"]
    angle = math.degrees(math.atan2(dx, dy))
    return round(angle % 360.0, 1)

def min_cap(liste):
    balise, cap = liste[0]
    for i, _ in enumerate(liste): 
        if liste[i][1] < cap: 
            balise, cap = liste[i]
    return balise, cap


def ecart_angulaire(cap1, cap2):
    """Retourne le plus petit angle [0, 180] entre deux caps."""
    return abs(((cap1 - cap2 + 180.0) % 360.0) - 180.0) #A verifier (Probleme m3 yANKE67 VRTS20 WISHK)


def choisir_route(balises):
    """une entrée, une sortie et une balise interne."""
    entrees = [b for b in balises if b["role"] in ("entree", "entree_sortie")]
    sorties = [b for b in balises if b["role"] in ("sortie", "entree_sortie")]
    internes = [b for b in balises if b["role"] == "interne"]

    if not entrees or not sorties:
        raise ValueError("pas de balise d'entrée et/ou de sortie.")

    entree = random.choice(entrees)
    sorties_possibles = [s for s in sorties if s["nom"] != entree["nom"]]
    if not sorties_possibles:
        raise ValueError("Pas de balise de sortie différente de l'entrée")
    sortie = random.choice(sorties_possibles)

    etapes = [entree]
    noms_visites = {entree["nom"]}
    i=0

    while etapes[-1]["nom"] != sortie["nom"]: 
        actuel = etapes[-1]
        cap_direct = calculer_cap_deg(actuel, sortie)
        candidates_caps = []

        for b in internes:
            if b["nom"] not in noms_visites:
                ecart = ecart_angulaire(calculer_cap_deg(actuel, b), cap_direct)
                if ecart < 60:
                    candidates_caps.append([b, ecart])
        
        if candidates_caps:
            prochaine = min_cap(candidates_caps)[0]
        else:
            prochaine = sortie
        etapes.append(prochaine)
        noms_visites.add(prochaine["nom"])
        i+=1

    return entree, sortie, etapes


def semi_circlaire(altitude, etapes):
    #  caps c'est une liste de liste constitué de balise d'étape n, n+1, le cap et l'atltiude entre les deux
    caps = [[i, i+1, calculer_cap_deg(etapes[i],etapes[i+1]), altitude] for i in range(0,len(etapes)-1)] 
    for _, cap_etape in enumerate(caps):
        if 0<cap_etape[2] <= 180: # On suppose pour le moment que les avions au départ possède un niveau de vol impair
            cap_etape[3] = altitude
        else: 
            cap_etape[3] = altitude +10
    return caps



def plan_vol(balises, nbre_avions, duree_simulation_s=3600, nom_secteur="SECTEUR_1"): #duree_simulation_s=3600):

    avions_generes = choix(nbre_avions)
    plans = []

    for ident in avions_generes:
        cle_vol, type_avion, vitesse_kt, fl_base = ident
        entree, sortie, etapes = choisir_route(balises)
        segments = semi_circlaire(fl_base, etapes)

        # chaque balise de la route avec le FL du segment correspondant
        route = []
        for indice, balise in enumerate(etapes):
            fl_segment = segments[indice][3] if indice < len(segments) else segments[-1][3]
            cap_segment = segments[indice][2] if indice < len(segments) else segments[-1][2]
            route.append({
                "balise": balise["nom"],
                "fl": fl_segment,
                "cap": cap_segment
            })

        plans.append({
            "callsign": cle_vol,
            "type_avion": type_avion,
            "heure_entree_s": random.randint(0, max(0, duree_simulation_s)),
            "vitesse_kt": vitesse_kt,
            "cap_global_deg": calculer_cap_deg(entree, sortie),
            "balise_entree": entree["nom"],
            "balise_sortie": sortie["nom"],
            "route": route,
        })

    return {
            "secteur": nom_secteur,
            "nombre_vols": len(plans),
            "plafonds_fl": PLAFONDS,
            "plans_de_vol": plans,
    }


def export_json(scenario, chemin_fichier="scenario_trafic.json"):
    with open(chemin_fichier, "w", encoding="utf-8") as outfile:
        json.dump(scenario, outfile, indent=2)


balises_test = [
        {"nom": "M3", "x": -45.0, "y": 30.0,  "role": "entree_sortie"},
        {"nom": "M2", "x": 50.0,  "y": 40.0,  "role": "entree_sortie"},
        {"nom": "WISHK",   "x": 40.0,  "y": -35.0, "role": "entree_sortie"},
        {"nom": "BLGN",   "x": -11.0, "y": -4.0, "role": "interne"},
        {"nom": "YANKE",   "x": 0.0,   "y": 5.0,   "role": "interne"},
        {"nom": "VRTLS2",   "x": -1.0, "y": -23.0, "role": "interne"},
        {"nom": "VRTLS3",   "x": 11.0, "y": -3.0, "role": "interne"},
        {"nom": "VRTLS4",   "x": 8.0, "y": 29.0, "role": "interne"},
    ]

scenario = plan_vol(balises_test, nbre_avions=1)
export_json(scenario)
print(json.dumps(scenario, indent=2))