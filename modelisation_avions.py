from PyQt5.QtCore import Qt
from PyQt5.QtGui import QBrush, QColor, QPen
from PyQt5.QtWidgets import (
    QGraphicsEllipseItem, QGraphicsItem, QGraphicsLineItem,
    QGraphicsSimpleTextItem, QWidget
)
from geometry import Point
import tkinter as tk
import easygui
import sys 
from PyQt5.QtWidgets import QGraphicsView, QMainWindow

class Avions(QWidget):

    def __init__(self, plan, balises, scene):
        self.scene = scene
        self.balises = balises

        # Données du plan de vol
        self.callsign = plan["callsign"]
        self.vitesse_kt = plan["vitesse_kt"]
        self.vitesse_nm_s = (plan["vitesse_kt"] * 5.5) / 3600.0
        self.route = plan["route"]
        self.etape_i = 1
        self.actif = True

        # pos et altitude initiales sur la balise d'entrée
        balise_depart = self.route[0]["balise"]
        self.pos = self.balises[balise_depart]
        self.vel = Point(0.0, 0.0)
        self.fl = self.route[0]["fl"]

        #  objets graphiques mémorisés dans la scène
        couleur = QColor("#20B64D")

        self.plot = QGraphicsEllipseItem(-3, -3, 7, 7)
        self.plot.setPos(self.pos.x, self.pos.y)
        self.plot.setPen(QPen(couleur, 1.5))
        self.plot.setBrush(QBrush(couleur))
        self.plot.setFlag(QGraphicsItem.ItemIgnoresTransformations, True)
        self.plot.setZValue(10)
        self.scene.addItem(self.plot)

        self.etiquette = QGraphicsSimpleTextItem()
        self.etiquette.setPos(self.pos.x, self.pos.y)
        self.etiquette.setPen(QPen(QColor("#51EDEA"), 0.87))
        self.etiquette.setFlag(QGraphicsItem.ItemIgnoresTransformations, True)
        self.etiquette.setZValue(10)
        self.scene.addItem(self.etiquette)

        self.vecteur_item = QGraphicsLineItem()
        self.vecteur_item.setPen(QPen(couleur, 0.6))
        self.vecteur_item.setZValue(10)
        self.scene.addItem(self.vecteur_item)

        # init vecteur vitesse et l'étiquette
        self.deplacer_avion(0.0)
        self.rafraichir()

    def deplacer_avion(self, dt=0):
        #vérifie si l'avion a atteint la fin de sa route
        if self.etape_i >= len(self.route):
            self.actif = False
            self.scene.removeItem(self.plot)
            self.scene.removeItem(self.etiquette)
            self.scene.removeItem(self.vecteur_item)
            return

        trajectoire = self.route[self.etape_i - 1] #Recup l'étape précédente de la route de l'avion
        self.fl = trajectoire["fl"]  # Mettre à jour FL

        balise_suivante = self.route[self.etape_i]["balise"] # Recup le nom de la prochaine balise
        traj_suiv = self.balises[balise_suivante] # Recup les coordonnées de cette balise dans le dictionnaire des balises

        vecteur = traj_suiv - self.pos # Calcule le vecteur entre la position actuelle de l'avion et la prochaine balise
        dist = abs(vecteur) # distance jusqu'à la prochaine balise
        # Calcule la distance que l'avion peut parcourir pendant le pas de temps
        pas = self.vitesse_nm_s * dt


        # Vérifie si l'avion peut atteindre ou dépasser la prochaine balise pendant le pas de temps, et s'il lui reste une distance à parcourir
        if dist <= pas and dist > 0:
            self.pos = traj_suiv
            self.etape_i += 1
            self.deplacer_avion()
        elif dist > 0:
            # Direction dans laquelle l'avion doit se déplacer
            direction = (1.0 / dist) * vecteur
            self.vel = self.vitesse_nm_s * direction
            self.pos = self.pos + pas * direction
        else:
            self.etape_i += 1

    def conflits(self, other):
        vecteur_distances_avion = self.pos - other.pos
        distance_avion = abs(vecteur_distances_avion) / 5.5
        difference_altitude = abs(self.fl - other.fl)
        while (difference_altitude <= 1) and (distance_avion <= 5) :
            print(f'Conflits entre{self.callsign, self.fl} et {other.callsign, other.fl} avec une distance de {distance_avion}nm et difference de niveau {difference_altitude}')
            self.plot.setBrush(QBrush("#ff0000"))
            #popup2()


    def rafraichir(self):
        x, y = self.pos.x, self.pos.y
        vx, vy = self.vel.x, self.vel.y

        self.plot.setPos(x, y)
        self.vecteur_item.setLine(x, y, x + vx * 50, y + vy * 50)

        if self.etape_i < len(self.route):
            cap = self.route[self.etape_i]["cap"]
            self.etiquette.setText(f"{self.callsign}\nFL{self.fl}\nCap {cap}°")
        else:
            self.etiquette.setText(f"{self.callsign}\nFL{self.fl}")

        self.etiquette.setPos(x + 1.5, y + 1.5)
