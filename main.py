import sys
from PyQt5.QtWidgets import QApplication
from generateur_traffic import *
from modelisation_secteur import *

if __name__ == "__main__":

    balises_secteur = [
        {"nom": "M3",     "x": 350.0, "y": 50.0,  "role": "entree_sortie"},
        {"nom": "M2",     "x": 90.0,  "y": 350.0,  "role": "entree_sortie"},
        {"nom": "WISHK",  "x": 300.0,  "y": 250.0, "role": "entree_sortie"},
        {"nom": "WISHK2",  "x": 45.0,  "y": -3.0, "role": "entree_sortie"},
        {"nom": "WISHK3",  "x": -55.0,  "y": 200.0, "role": "entree_sortie"},
        {"nom": "BLGN",   "x": 153.0, "y": 167.0,  "role": "interne"},
        {"nom": "YANKE",  "x": 20.0,   "y": 150.0,   "role": "interne"},
        #{"nom": "VRTLS3", "x": 150.0,  "y": 206.0,  "role": "interne"},
        #{"nom": "VRTLS4", "x": 75.0,   "y": 209.0,  "role": "interne"},
        #{"nom": "BLGN4",   "x": 223.0, "y": 24.0,  "role": "interne"},
        {"nom": "YANKE67",  "x": 137.0,   "y": 257.0,   "role": "interne"},
        {"nom": "VRTLS20", "x": 227.0,  "y": 98.0, "role": "interne"},
        {"nom": "VRTLS30", "x": 80.0,  "y": 98.0,  "role": "interne"},
        #{"nom": "VRTLS40", "x": 139.0,   "y": 128.0,  "role": "interne"},
    ]

    # secteur de max 71nm, facteur de 5.5 (Echelle en nm et Polygone)
    donnees_secteur = {
        "sommets": [ (300, 0), (150, 320), (-50, 180), (-1,80)],
        "balises": balises_secteur,
    }

    scenario = plan_vol(balises_secteur, nbre_avions=10, duree_simulation_s=1000)
    export_json(scenario, "scenario_trafic.json")



    app = QApplication(sys.argv)
    fenetre = Fenetre(donnees_secteur, scenario["plans_de_vol"])
    fenetre.show()
    sys.exit(app.exec_())


