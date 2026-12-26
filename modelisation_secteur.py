from PyQt5.QtCore import QPointF, Qt, QTimer
from PyQt5.QtGui import QBrush, QColor, QPainter, QPen, QPolygonF
from PyQt5.QtWidgets import (
    QGraphicsEllipseItem, QGraphicsItem, QGraphicsPolygonItem,
    QGraphicsScene, QGraphicsSimpleTextItem, QGraphicsView, QMainWindow
)
from geometry import Point
from modelisation_avions import Avions
from pan_zoom_view import PanZoomView


#class RadarView(QGraphicsView):
#    def __init__(self, scene):
#        super().__init__(scene)
#        self.setBackgroundBrush(QBrush(QColor("#0A1117")))
#        self.scale(1, -1) #

#    def wheelEvent(self, event):
#        facteur = 1.05 if event.angleDelta().y() > 0 else 1 / 1.05
#        self.scale(facteur, facteur)


class Fenetre(QMainWindow):
    def __init__(self, donnees_secteur, plans_de_vol):
        super().__init__()
        self.setWindowTitle("Secteur")
        self.resize(900, 700)

        # Scène et vue
        self.scene = QGraphicsScene()
        self.vue = PanZoomView(self.scene)
        self.setCentralWidget(self.vue)


        self.dessiner_secteur(donnees_secteur["sommets"])
        self.balises = {
            b["nom"]: Point(b["x"], b["y"]) for b in donnees_secteur["balises"]
        }
        self.dessiner_balises()


        # Trafic et horloge de simulation
        self.plans_en_attente = sorted(plans_de_vol, key=lambda p: p["heure_entree_s"])
        self.avions_actifs = []
        self.temps_s = self.plans_en_attente[0]["heure_entree_s"] if self.plans_en_attente else 0.0
        self.dt = 4  # Pas de temps donc 1 seconde (0.2)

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

    def mettre_a_jour_simulation(self):
        #Apparition des nouveaux avions
        while self.plans_en_attente and self.plans_en_attente[0]["heure_entree_s"] <= self.temps_s:
            plan = self.plans_en_attente.pop(0)
            # nouveau diff
            nouvel_avion = Avions(plan, self.balises, self.scene)
            self.avions_actifs.append(nouvel_avion)

        # nettoyage des avions sortis du secteur
        for avion in list(self.avions_actifs):

            avion.deplacer_avion(self.dt)
            for autres_avion in list(self.avions_actifs):
                    if autres_avion!= avion:
                        avion.conflits(autres_avion)

            if not avion.actif:
                self.avions_actifs.remove(avion)
            else:
                avion.rafraichir()

        # mise à jour de l'horloge
        h, rem = divmod(int(self.temps_s), 3600)
        m, s = divmod(rem, 60)
        self.setWindowTitle(
            f"le temps : {h:02d}:{m:02d}:{s:02d} avions actifs : {len(self.avions_actifs)}"
        )



        self.temps_s += self.dt