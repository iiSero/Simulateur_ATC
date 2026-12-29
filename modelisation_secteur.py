from PyQt5.QtCore import QPointF, Qt, QTimer
from PyQt5.QtGui import QBrush, QColor, QPainter, QPen, QPolygonF
from PyQt5.QtWidgets import (
    QGraphicsEllipseItem, QGraphicsItem, QGraphicsPolygonItem,
    QGraphicsScene, QGraphicsSimpleTextItem, QGraphicsView, QMainWindow, QWidget,QVBoxLayout,QHBoxLayout,QPushButton,QLabel,
    QLineEdit, QMainWindow, QPushButton, QShortcut, QSlider,
    QVBoxLayout, QWidget, QCheckBox
)
from geometry import Point
from modelisation_avions import Avions
from pan_zoom_view import PanZoomView
from PyQt5.QtCore import QCoreApplication, QRectF, Qt, pyqtSignal
from PyQt5.QtGui import QBrush, QColor, QKeySequence, QPainterPath, QPen
from PyQt5.QtWidgets import (QGraphicsEllipseItem, QGraphicsItemGroup,
                             QGraphicsLineItem, QGraphicsPathItem,
                             QGraphicsRectItem, QGraphicsScene, QHBoxLayout,
                             QLabel, QLineEdit, QPushButton, QShortcut,
                             QSlider, QVBoxLayout, QWidget)

import timestep
from pan_zoom_view import PanZoomView
from time_manager import TimeManager
from flight_inspector import FlightInspector

#class RadarView(QGraphicsView):
#    def __init__(self, scene):
#        super().__init__(scene)
#        self.setBackgroundBrush(QBrush(QColor("#0A1117")))
#        self.scale(1, -1) #

#    def wheelEvent(self, event):
#        facteur = 1.05 if event.angleDelta().y() > 0 else 1 / 1.05
#        self.scale(facteur, facteur)

class Fenetre(QMainWindow):
    flight_selected = pyqtSignal(object)
    def __init__(self, donnees_secteur, plans_de_vol):
        super().__init__()
        self.setWindowTitle("Secteur")
        self.resize(900, 700)

        # Scène et vue
        self.scene = QGraphicsScene()
        self.vue = PanZoomView(self.scene)
        self.real_time=False
        


        self.dessiner_secteur(donnees_secteur["sommets"])
        self.balises = {
            b["nom"]: Point(b["x"], b["y"]) for b in donnees_secteur["balises"]
        }
        self.dessiner_balises()


        # Trafic et horloge de simulation
        self.plans_initiaux = sorted(plans_de_vol, key=lambda p: p["heure_entree_s"])
        self.plans_par_callsign = {p["callsign"]: p for p in self.plans_initiaux}
        print(list(self.plans_par_callsign))
        self.plans_en_attente = list(self.plans_initiaux)
        self.avions_actifs = []
        self.avion_selectionne = None


        self.temps_s = self.plans_en_attente[0]["heure_entree_s"] if self.plans_en_attente else 0.0
        self.t_debut = self.plans_en_attente[0]["heure_entree_s"] if self.plans_en_attente else 0.0
        self.dt = 4  # Pas de temps donc 1 seconde (0.2) # TO REMOVE
        self.time = self.t_debut #TO REMOVE
        self.temps_courant = self.t_debut
        self.t_max = self.t_debut


        while self.plans_en_attente and self.plans_en_attente[0]["heure_entree_s"] <= self.t_debut:
            plan = self.plans_en_attente.pop(0)
            self.avions_actifs.append(Avions(plan, self.balises, self.scene, self))

        self.historique = {
            self.t_debut: [
                (i.callsign, Point(i.pos.x, i.pos.y), Point(i.vel.x, i.vel.y), i.fl, i.cap_deg, i.etape_i)
                for i in self.avions_actifs
            ]
        }

        self.time_manager = TimeManager(self)
        # vue radar + toolbar en bas
        central = QWidget()
        layout = QVBoxLayout(central)
        layout.addWidget(self.vue)
        layout.addLayout(self.create_toolbar())
        self.setCentralWidget(central)

        #self.timer = QTimer(self)
        self.time_manager.time_changed.connect(self.mettre_a_jour_simulation)
        #self.timer_manager.set_time(200) # 5 ticks soit 200 ms
        #self.time_manager.time_changed.connect(1)
        self.time_manager.send_initialization_signals()

        self.flight_selected.connect(self.selectionner_avion)
        #self.vue.clic_gauche.connect(self.definir_point_evitement)
        self.inspector = FlightInspector(self)

    def set_time(self, t):
        self.time = max(self.t_debut, min(int(t), 24 * 3600 - 1))

    def increment_time(self, incr):
        self.set_time(self.time + incr)

    def create_toolbar(self):
        """ Create the toolbar """
        #### Toolbar (a horizontal layout to hold time controls)
        toolbar = QHBoxLayout()

        #### Buttons
        # Factor the creation of buttons in a nested function
        def add_button(text, slot):
            button = QPushButton(text)    # Create and setup the button
            toolbar.addWidget(button)     # Add it to its parent
            button.clicked.connect(slot)  # Connect the button's clicked signal to the slot

        # Add buttons to toolbar
        # (using lambda function allows to pass extra arguments to slots)
        add_button("-", lambda: self.vue.zoom_view(1/1.1))
        add_button("+", lambda: self.vue.zoom_view(1.1))
        toolbar.addStretch()
        add_button("<<", lambda: self.time_manager.set_time_increment(-5))
        add_button(" <", lambda: self.time_manager.set_time_increment(-1))
        add_button("|>", self.time_manager.play_pause)
        add_button(" >", lambda: self.time_manager.set_time_increment(1))
        add_button(">>", lambda: self.time_manager.set_time_increment(5))

        #### Time entry
        # Add a QLineEdit to display simulation's time and let the user change it at will
        time_entry = QLineEdit()
        toolbar.addWidget(time_entry)
        time_entry.setInputMask("00:00:00")

        # Slot to react to user's entries on the time entry widget
        def on_time_entry_change():
            # Modify time in time manager according to the user's input
            self.time_manager.set_time(timestep.of_hms(time_entry.text()))
            time_entry.clearFocus()

        # Connect the QLineEdit's editingFinished signal to slot
        time_entry.editingFinished.connect(on_time_entry_change)

        # Conversely, react to time changes in time manager:
        # change the value displayed by the time entry
        self.time_manager.time_changed.connect(lambda int_val: time_entry.setText(timestep.to_hms(int_val)))

        #### Shortcuts
        # Factor the creation of shotcuts in a nested function
        def add_shortcut(text, slot):
            shortcut = QShortcut(QKeySequence(text), self)
            shortcut.activated.connect(slot)

        # Add shortcuts
        add_shortcut("-", lambda: self.vue.zoom_view(1/1.1))
        add_shortcut("+", lambda: self.vue.zoom_view(1.1))
        add_shortcut(" ", self.time_manager.play_pause)
        add_shortcut("q", QCoreApplication.instance().quit)

        #### TP1
        ## Layout
        # Create slider
        speed_sld = QSlider(Qt.Horizontal)
        speed_sld.setMinimum(-5)
        speed_sld.setMaximum(5)

        # Create labels
        descr_lbl = QLabel("Speed")
        value_lbl = QLabel()
        value_lbl.setFixedWidth(25)

        # Ajout d'un bouton pour Soit affichage en temps réel ou /3s comme sur les écran 
        rafraichir_lbl=QLabel('Real Time Update')
        rafraichir_but =QCheckBox()

        # Add slider and labels to toolbar, in the correct order
        toolbar.addStretch()
        toolbar.addWidget(descr_lbl)
        toolbar.addWidget(speed_sld)
        toolbar.addWidget(value_lbl)
        toolbar.addWidget(rafraichir_lbl)
        toolbar.addWidget(rafraichir_but)
        def toggled(rl):
            if rl: 
                self.real_time=True
            else:
                self.real_time=False
     
        rafraichir_but.toggled.connect(toggled)

        ## Interactivity
        # React to slider's value changes: modify simulation's time increment in the time manager
        speed_sld.valueChanged.connect(self.time_manager.set_time_increment)

        # Conversely, react to time increment changes in time manager:
        # change the value displayed by the slider
        self.time_manager.time_increment_changed.connect(speed_sld.setValue)

        # React to time increment changes in time manager:
        # change the value displayed by the label
        self.time_manager.time_increment_changed.connect(lambda int_val: value_lbl.setText(str(int_val)))

        return toolbar

    def selectionner_avion(self, avion):
        if self.avion_selectionne is not None and self.avion_selectionne is not avion:
            self.avion_selectionne.selectionne = False
            self.avion_selectionne.rafraichir()
        self.avion_selectionne = avion
        avion.selectionne = True
        avion.rafraichir()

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

    def mettre_a_jour_simulation(self, temps_s):
        t = int(temps_s)
        ancien_t = self.temps_courant
        dt = t - ancien_t
        #Apparition des nouveaux avions
        if t > self.t_max:
            if self.temps_courant != self.t_max:
                return None
            while self.t_max < t:
                self.t_max += 1
                for avion in list(self.avions_actifs):
                    avion.deplacer_avion(1.0)
                    if not avion.actif:
                        self.avions_actifs.remove(avion)
                while self.plans_en_attente and self.plans_en_attente[0]["heure_entree_s"] <= self.t_max:
                    plan = self.plans_en_attente.pop(0)
                    self.avions_actifs.append(Avions(plan, self.balises, self.scene, self))
                self.historique[self.t_max] = [
                    (i.callsign, Point(i.pos.x, i.pos.y), Point(i.vel.x, i.vel.y), i.fl, i.cap_deg, i.etape_i)
                    for i in self.avions_actifs
                ]
            self.temps_courant = self.t_max
        else:
            return None

        # nettoyage des avions sortis du secteur
        if not self.real_time and t // 3 != ancien_t // 3:
            for avion in list(self.avions_actifs):
                
                for autres_avion in list(self.avions_actifs):
                        if autres_avion!= avion:
                            avion.conflits(autres_avion)

                if not avion.actif:
                    self.avions_actifs.remove(avion)
                else:
                    avion.rafraichir()
        elif self.real_time: 
            for avion in list(self.avions_actifs):
                
                for autres_avion in list(self.avions_actifs):
                        if autres_avion!= avion:
                            avion.conflits(autres_avion)

                if not avion.actif:
                    self.avions_actifs.remove(avion)
                else:
                    avion.rafraichir()
                    print(self.historique)

        # mise à jour de l'horloge
        h, rem = divmod(int(self.temps_s), 3600)
        m, s = divmod(rem, 60)
        #dt_affiche = (self.timer.interval() / 1000.0) * self.multiplicateur_temps
        self.setWindowTitle(
            f"le temps : {h:02d}:{m:02d}:{s:02d} | dt simu = {dt:+.2f} s avions actifs : {len(self.avions_actifs)}"
        )



        self.temps_s += self.dt