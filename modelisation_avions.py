from PyQt5.QtCore import Qt
from PyQt5.QtGui import QBrush, QColor, QPen, QPainterPath
from PyQt5.QtWidgets import (
    QGraphicsEllipseItem, QGraphicsItem, QGraphicsLineItem,QGraphicsPathItem,
    QGraphicsSimpleTextItem, QWidget
)
from geometry import Point
import tkinter as tk
import easygui
import sys 
from PyQt5.QtWidgets import QGraphicsView, QMainWindow
import math

class PlotAvion(QGraphicsEllipseItem):
    """plot"""

    def __init__(self, avion):
        super().__init__(-3, -3, 7, 7)
        self.avion = avion
        self.trajectory_item = None

    def mousePressEvent(self, event):
        event.accept()

        path = QPainterPath()
        pt0 = self.avion.balises[self.avion.route[0]["balise"]]
        path.moveTo(pt0.x, pt0.y)
        for etape in self.avion.route[1:]:
            pt = self.avion.balises[etape["balise"]]
            path.lineTo(pt.x, pt.y)

        self.trajectory_item = QGraphicsPathItem(path)
        self.trajectory_item.setPen(QPen(Qt.blue, 0))
        self.trajectory_item.setZValue(5)
        self.scene().addItem(self.trajectory_item)

        self.avion.fenetre.flight_selected.emit(self.avion)

    def mouseReleaseEvent(self, event):
        event.accept()

        if self.trajectory_item is not None and self.scene() is not None:
            self.scene().removeItem(self.trajectory_item)
        self.trajectory_item = None

class Avions():

    def __init__(self, plan, balises, scene, fenetre, taux_virage =3.0):
        self.scene = scene
        self.balises = balises
        self.fenetre = fenetre
        self.selectionne = False

        # Données du plan de vol
        self.callsign = plan["callsign"]
        self.vitesse_kt = plan["vitesse_kt"]
        self.vitesse_nm_s = (plan["vitesse_kt"] * 5.5) / 3600.0
        self.route = plan["route"]
        self.etape_i = 1
        self.heure_entree_s = plan["heure_entree_s"]
        self.actif = True
        self.en_conflit = False

        # NOUVEAU
        self.taux_virage = taux_virage
        self.rayon_virage =  self.vitesse_nm_s / math.radians(self.taux_virage) #Rayon de Virage

        # pos et altitude initiales sur la balise d'entrée
        balise_depart = self.route[0]["balise"]
        self.pos = self.balises[balise_depart]
        self.vel = Point(0.0, 0.0)
        self.fl = self.route[0]["fl"]
        self.cap_deg = self.calculer_cap_deg(self.balises[self.route[1]["balise"]])

        #  objets graphiques mémorisés dans la scène
        couleur = QColor("#20B64D")

        self.plot = PlotAvion(self)
        self.plot.setPos(self.pos.x, self.pos.y)
        self.plot.setPen(QPen(couleur, 1.5))
        self.plot.setBrush(QBrush(couleur))
        self.plot.setFlag(QGraphicsItem.ItemIgnoresTransformations, True)
        self.plot.setZValue(10)
        self.scene.addItem(self.plot)

        self.etiquette = QGraphicsSimpleTextItem()
        self.etiquette.setPos(self.pos.x, self.pos.y)
        self.etiquette.setPen(QPen(QColor("#51EDEA"), 0.87))
        self.etiquette.setBrush(QBrush(QColor("#51EDEA")))
        self.etiquette.setFlag(QGraphicsItem.ItemIgnoresTransformations, True)
        self.etiquette.setZValue(10)
        self.scene.addItem(self.etiquette)

        self.vecteur_item = QGraphicsLineItem()
        self.vecteur_item.setPen(QPen(couleur, 0.6))
        self.vecteur_item.setZValue(10)
        self.scene.addItem(self.vecteur_item)

        # init vecteur vitesse et l'étiquette
        #self.deplacer_avion(0.0)
        self.rafraichir()

    def calculer_cap_deg(self, cible):
        """Calcule le cap [0, 360[ depuis b1 vers b2"""
        dx = cible.x - self.pos.x
        dy = cible.y - self.pos.y
        return math.degrees(math.atan2(dx, dy)) % 360.0

    
    def distance_anticipee(self, balise_courante, balise_apres):
        """Calcule d_ant = R * tan(delta_psi / 2) pour un virage tangent à 3°/s."""
        v1 = balise_courante - self.pos
        v2 = balise_apres - balise_courante
        
        # Cap 1 : avion -> balise actuelle (en radians)
        cap1 = math.atan2(balise_courante.x - self.pos.x, balise_courante.y - self.pos.y)
        # Cap 2 : balise actuelle -> balise suivante (en radians)
        cap2 = math.atan2(balise_apres.x - balise_courante.x, balise_apres.y - balise_courante.y)

        # Écart angulaire delta_psi ramené dans [0, pi]
        delta_psi = math.radians(abs((math.degrees(cap2 - cap1) + 180.0) % 360.0 - 180.0))
        if delta_psi < math.radians(1.0):
            return 0.0

        d_ant = self.rayon_virage * math.tan(delta_psi / 2.0)
        return d_ant

    def vecteur_vitesse(self, duree=60.0):
        distance_nm = (self.vitesse_kt / 3600.0) * duree
        cap_rad = math.radians(self.cap_deg)
        dx = distance_nm * math.sin(cap_rad)
        dy = distance_nm * math.cos(cap_rad)
        return dx, dy


    
    def deplacer_avion(self, dt=0):
        #vérifie si l'avion a atteint la fin de sa route
        if self.etape_i >= len(self.route) or not self.actif:
            self.actif = False
            self.scene.removeItem(self.plot)
            self.scene.removeItem(self.etiquette)
            self.scene.removeItem(self.vecteur_item)
            return

        trajectoire = self.route[self.etape_i - 1] #Recup l'étape précédente de la route de l'avion
        self.fl = trajectoire["fl"]  # Mettre à jour FL

        nom_balise_suivante = self.route[self.etape_i]["balise"] # Recup le nom de la prochaine balise
        traj_suiv = self.balises[nom_balise_suivante] # Recup les coordonnées de cette balise dans le dictionnaire des balises

        vecteur = traj_suiv - self.pos # Calcule le vecteur entre la position actuelle de l'avion et la prochaine balise
        dist = abs(vecteur) # distance jusqu'à la prochaine balise
        # Calcule la distance que l'avion peut parcourir pendant le pas de temps
        pas = self.vitesse_nm_s * dt

        # Détermination de la distance minimale d'anticipation du virage
        if self.etape_i < len(self.route) - 1:
            balise_apres = self.balises[self.route[self.etape_i + 1]["balise"]]
            d_min = max(pas, self.distance_anticipee(traj_suiv, balise_apres))
            print('distance min', d_min, dist)
        else:
            # Dernière balise (sortie du secteur) : on va jusqu'à la frontière
            d_min = pas

        # Passage à l'étape suivante dès que l'avion atteint d_min
        if dist <= d_min:
            self.etape_i += 1
            if self.etape_i >= len(self.route):
                self.actif = False
                self.scene.removeItem(self.plot)
                self.scene.removeItem(self.etiquette)
                self.scene.removeItem(self.vecteur_item)
                return
            traj_suiv = self.balises[self.route[self.etape_i]["balise"]]

        cap_cible = self.calculer_cap_deg(traj_suiv)
        ecart_cap = ((cap_cible - self.cap_deg + 180.0) % 360.0) - 180.0
        virage_max = self.taux_virage * dt

        if abs(ecart_cap) <= virage_max:
                    self.cap_deg = cap_cible
        else:
                    self.cap_deg = (self.cap_deg + math.copysign(virage_max, ecart_cap)) % 360.0

        # Avancée de l'avion selon son cap actuel
        cap_rad = math.radians(self.cap_deg)
        direction = Point(math.sin(cap_rad), math.cos(cap_rad))
        self.vel = self.vitesse_nm_s * direction        
        self.pos = self.pos + dt * self.vel
        print(cap_rad, self.vel)

        
        # Partie VIRAGE 
        #Distance minimale avant d'arriver à la balise à laquelle l'avion doit commencer à tourner vers rejoinder la route de laprochaine baloise
        dmin= 5
        vecteur_unitaire= Point(1,1)
        

    def conflits(self, other):
        vecteur_distances_avion = self.pos - other.pos
        distance_avion = abs(vecteur_distances_avion) / 5.5
        difference_altitude = abs(self.fl - other.fl)
        if (difference_altitude <= 10) and (distance_avion <= 5) :
            print(f'Conflits entre{self.callsign, self.fl} et {other.callsign, other.fl} avec une distance de {distance_avion} nm et difference de niveau {difference_altitude}')
            self.plot.setPen(QPen(QColor("#FF0000"), 1.5))
            self.plot.setBrush(QBrush(QColor("#FF0000")))
            other.plot.setPen(QPen(QColor("#FF0000"), 1.5))
            other.plot.setBrush(QBrush(QColor("#FF0000")))


    def rafraichir(self):
        x, y = self.pos.x, self.pos.y
        vx, vy = self.vecteur_vitesse()
        print(math.sqrt(vx**2 + vy**2),"vecteur vitesse", self.callsign)

        self.plot.setPos(x, y)
        self.vecteur_item.setLine(x, y, x + vx, y + vy)

        if self.etape_i < len(self.route):
            cap = self.route[self.etape_i]["cap"]
            self.etiquette.setText(f"{self.callsign}\nFL{self.fl}\nCap {self.cap_deg:0.1f}°")
        else:
            self.etiquette.setText(f"{self.callsign}\nFL{self.fl}")

        self.etiquette.setPos(x + 1.5, y + 1.5)
