#class secteur+avions

from PyQt5.QtCore import QPointF, Qt, QTimer
from PyQt5.QtGui import QBrush, QColor, QPainter, QPen, QPolygonF
from PyQt5.QtWidgets import (
    QGraphicsEllipseItem, QGraphicsItem, QGraphicsLineItem,
    QGraphicsPolygonItem, QGraphicsScene, QGraphicsSimpleTextItem,
    QGraphicsView, QMainWindow, QGraphicsRectItem
)
from geometry import Point
from math import *
from pan_zoom_view import PanZoomView
from modelisation_avions import Avions


class RadarView(QGraphicsView):
    def __init__(self, scene):
        super().__init__(scene)
        self.setBackgroundBrush(QBrush(QColor("#0A1117")))
        self.scale(1, -1)
    def wheelEvent(self, event):
        facteur = 1.15 if event.angleDelta().y() > 0 else 1 / 1.15
        self.scale(facteur, facteur)


class Fenetre(QMainWindow):
    def __init__(self, donnees_secteur, plans_de_vol):
        super().__init__()
        self.setWindowTitle("Exemple de Secteur")
        self.resize(900, 700)
    
        self.positions = []
        # Scène
        self.scene = QGraphicsScene()
        self.vue = RadarView(self.scene)
        self.setCentralWidget(self.vue)

        self.dessiner_secteur(donnees_secteur["sommets"])


        self.balises = {
            b["nom"]: Point(b["x"], b["y"]) for b in donnees_secteur["balises"]
        }
        self.dessiner_balises()
        view = PanZoomView(self.scene)

        # Trafic et horloge de simulation
        self.plans_en_attente = sorted(plans_de_vol, key=lambda p: p["heure_entree_s"])
        self.avions_actifs = []
        self.temps_s = self.plans_en_attente[0]["heure_entree_s"] if self.plans_en_attente else 0.0
        self.dt = 5  # Pas de temps donc 1 seconde (0.2)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.mettre_a_jour_simulation)
        self.timer.start(200) # 5 ticks soit 200 ms



    def dessiner_secteur(self, sommets):
        polygone = QPolygonF([QPointF(x, y) for x, y in sommets])
        secteur_item = QGraphicsPolygonItem(polygone)
        secteur_item.setPen(QPen(QColor("#228E54"), 1.5))
        secteur_item.setBrush(QBrush(QColor(0, 229, 255, 25)))
        self.scene.addItem(secteur_item)

    def dessiner_balises(self):
        for nom, pt in self.balises.items():
            # Point de la balise
            point = QGraphicsEllipseItem(-4, -4, 8, 8)
            point.setPos(pt.x, pt.y)
            point.setPen(QPen(QColor("#A7A49D"), 1.5))
            point.setBrush(QBrush(QColor("#A7A49D")))
            self.scene.addItem(point)

            texte = QGraphicsSimpleTextItem(nom)
            texte.setBrush(QBrush(QColor("#FFFFFF")))
            texte.setPos(pt.x + 6, pt.y + 6)
            texte.setFlag(QGraphicsItem.ItemIgnoresTransformations, True)
            self.scene.addItem(texte)

    def ajouter_avion(self,plan):
            balise_depart = plan["route"][0]["balise"]
            pos_depart = self.balises[balise_depart]
            couleur = QColor("#20B64D")
    
            plot = QGraphicsEllipseItem(-3, -3, 7, 7)
            plot.setPos(pos_depart.x, pos_depart.y)
            plot.setPen(QPen(couleur, 1.5))
            plot.setBrush(QBrush(couleur))
            plot.setFlag(QGraphicsItem.ItemIgnoresTransformations, True)
            plot.setZValue(10)
            self.scene.addItem(plot)
    
    
            etiquette = QGraphicsSimpleTextItem()
            etiquette.setPos(pos_depart.x, pos_depart.y)
            etiquette.setPen(QPen(QColor("#51EDEA"), 0.87))
            etiquette.setFlag(QGraphicsItem.ItemIgnoresTransformations, True)
            etiquette.setZValue(10)
            self.scene.addItem(etiquette)
    
            vecteur_item = QGraphicsLineItem()
            vecteur_item.setPen(QPen(couleur, 0.6))
            vecteur_item.setZValue(10)
            self.scene.addItem(vecteur_item)
    
    
    
            avion = {
                "callsign": plan["callsign"],
                "vitesse_kt": plan["vitesse_kt"],
                "vitesse_nm_s": plan["vitesse_kt"]*5.5 / 3600.0,
                "route": plan["route"],
                "etape_i": 1,
                "pos": pos_depart,
                "vel": Point(0.0, 0.0),
                "fl": plan["route"][0]["fl"],
                "plot": plot,
                "actif": False,
                "vecteur_item": vecteur_item,
                "etiquette": etiquette,
            }
            self.avions_actifs.append(avion)
            self.rafraichir_avion(avion)
            self.deplacer_avion(avion)
            print(self.positions)

    def deplacer_avion(self, avion):
            #vérifie si l'avion a atteint la fin de sa route
            if avion["etape_i"] >= len(avion["route"]):
                avion["actif"] = False
                self.scene.removeItem(avion["plot"])
                self.scene.removeItem(avion["etiquette"])
                self.scene.removeItem(avion["vecteur_item"])
                return
            #print(avion)
            trajectoire= avion["route"][avion["etape_i"] - 1] #Recup l'étape précédente de la route de l'avion
            avion["fl"] = trajectoire["fl"] # Mettre à jour FL
            balise_suivante = avion["route"][avion["etape_i"]]["balise"] # Recup le nom de la prochaine balise
            traj_suiv = self.balises[balise_suivante] # Recup les coordonnées de cette balise dans le dictionnaire des balises
    
            vecteur = traj_suiv - avion["pos"] # Calcule le vecteur entre la position actuelle de l'avion et la prochaine balise
            dist = abs(vecteur) # distance jusqu'à la prochaine balise
            # Calcule la distance que l'avion peut parcourir pendant le pas de temps
            pas = avion["vitesse_nm_s"] * self.dt 
            #print(f'trajectoir{traj_suiv}, vecteur{vecteur}, pos{avion["pos"]}, etape{avion["etape_i"]}')
    
            # Vérifie si l'avion peut atteindre ou dépasser la prochaine balise pendant le pas de temps, et s'il lui reste une distance à parcourir
            if dist <= pas and dist > 0:
                avion["pos"] = traj_suiv
                avion["etape_i"] += 1
                self.deplacer_avion(avion)
                self.positions.append(avion["pos"])
            elif dist > 0: 
            # Direction dans laquelle l'avion doit se déplacer
                direction = (1.0 / dist) * vecteur
                avion["vel"] = avion["vitesse_nm_s"] * direction
                avion["pos"] = avion["pos"] + pas * direction
                self.positions.append(avion["pos"])
            else:
                avion["etape_i"] += 1


    def rafraichir_avion(self, avion):
            x, y = avion["pos"].x, avion["pos"].y
            vx, vy = avion["vel"].x, avion["vel"].y
    
            avion["plot"].setPos(x, y)
            avion["vecteur_item"].setLine(x, y, x + vx*10, y + vy*10 )
            try:
                avion["etiquette"].setText(f"{avion['callsign']}\nFL{avion['fl']}\nCap{avion["route"][avion["etape_i"]]["cap"]}")
            except Exception as e:
                avion["etiquette"].setText(f"{avion['callsign']}\nFL{avion['fl']}")
            avion["etiquette"].setPos(x + 1.5, y + 1.5)


    def mettre_a_jour_simulation(self):
            while self.plans_en_attente and self.plans_en_attente[0]["heure_entree_s"] <= self.temps_s:
                plan = self.plans_en_attente.pop(0)
                self.ajouter_avion(plan)
    
            for avion in list(self.avions_actifs):
                self.deplacer_avion(avion)
                if avion in self.avions_actifs:
                    self.rafraichir_avion(avion)
    
    
            h, rem = divmod(int(self.temps_s), 3600)
            m, s = divmod(rem, 60)
            self.setWindowTitle(
                f"Temps : {h:02d}:{m:02d}:{s:02d} | Avions actifs : {len(self.avions_actifs)}"
            )
    
    
            self.temps_s += self.dt