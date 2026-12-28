from PyQt5.QtCore import QPointF, Qt, QTimer
from PyQt5.QtGui import QBrush, QColor, QPainter, QPen, QPolygonF
from PyQt5.QtWidgets import (
    QGraphicsEllipseItem, QGraphicsItem, QGraphicsPolygonItem,
    QGraphicsScene, QGraphicsSimpleTextItem, QGraphicsView, QMainWindow, QWidget,QVBoxLayout,QHBoxLayout,QPushButton,QLabel,
    QLineEdit, QMainWindow, QPushButton, QShortcut, QSlider,
    QVBoxLayout, QWidget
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

#class RadarView(QGraphicsView):
#    def __init__(self, scene):
#        super().__init__(scene)
#        self.setBackgroundBrush(QBrush(QColor("#0A1117")))
#        self.scale(1, -1) #

#    def wheelEvent(self, event):
#        facteur = 1.05 if event.angleDelta().y() > 0 else 1 / 1.05
#        self.scale(facteur, facteur)


def to_hms(t):
    """Converts to HH:MM:SS format.

    Args:
        t:  (int)  a time in simulation time-steps

    Returns:
        A string formatted as HH:MM:SS for time-step `t`.
    """
    h, rem = divmod(int(t), 3600)
    m, s = divmod(rem, 60)
    return f"{s // 3600:02d}:{s // 60 % 60:02d}:{s % 60:02d}"


def of_hms(str_hms):
    """Parse an HH:MM:SS string to time-steps.

    Args:
        str_hms:  (str)  a string of the form HH:MM:SS

    Returns:
        A time in simulation time-steps corresponding to `str_hms` (int)

    Raises:
        ValueError: if string @c str_hms is ill-formed.
    """
    h, m, s = str_hms.split(":")
    t = int(h) * 3600 + int(m) * 60 + int(s)
    return t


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
        self.plans_initiaux = sorted(plans_de_vol, key=lambda p: p["heure_entree_s"])
        self.plans_par_callsign = {p["callsign"]: p for p in self.plans_initiaux}
        print(list(self.plans_par_callsign))
        self.plans_en_attente = sorted(plans_de_vol, key=lambda p: p["heure_entree_s"])
        self.avions_actifs = []
        self.temps_s = self.plans_en_attente[0]["heure_entree_s"] if self.plans_en_attente else 0.0
        self.t_debut = self.plans_en_attente[0]["heure_entree_s"] if self.plans_en_attente else 0.0
        self.dt = 4  # Pas de temps donc 1 seconde (0.2)
        self.time = self.t_debut
        self.temps_courant = self.t_debut
        self.t_max = self.t_debut

        # Contrôle du temps
        self.vitesse = 1
        self.derniere_vitesse = 1
        self.en_pause = False

        while self.plans_en_attente and self.plans_en_attente[0]["heure_entree_s"] <= self.t_debut:
            plan = self.plans_en_attente.pop(0)
            self.avions_actifs.append(Avions(plan, self.balises, self.scene))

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

        # Add slider and labels to toolbar, in the correct order
        toolbar.addStretch()
        toolbar.addWidget(descr_lbl)
        toolbar.addWidget(speed_sld)
        toolbar.addWidget(value_lbl)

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

    def mousePressEvent(self, event):
        """ Overrides method in QGraphicsItemGroup for interaction on the scene """
        event.accept()

        path = QPainterPath()
                
        path.moveTo(self.flight.route[0].x, self.flight.route[0].y)
        for point in self.flight.route[1:]:
            path.lineTo(point.x, point.y)
        self.trajectory_item = QGraphicsPathItem(path)
        self.trajectory_item.setPen(QPen(Qt.blue, 10))
        self.scene().addItem(self.trajectory_item)
        #### TP2.4
        # Emit the flight_selected signal (listened by the flight inspector)
        self.radar_view.flight_selected.emit(self.flight)
        
    def mouseReleaseEvent(self, event):
        event.accept()
        self.scene().removeItem(self.trajectory_item)
        del self.trajectory_item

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
                    self.avions_actifs.append(Avions(plan, self.balises, self.scene))
                self.historique[self.t_max] = [
                    (i.callsign, Point(i.pos.x, i.pos.y), Point(i.vel.x, i.vel.y), i.fl, i.cap_deg, i.etape_i)
                    for i in self.avions_actifs
                ]
            self.temps_courant = self.t_max
        else:
            return None

        # nettoyage des avions sortis du secteur
        if t // 3 != ancien_t // 3:
            for avion in list(self.avions_actifs):
                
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
        #dt_affiche = (self.timer.interval() / 1000.0) * self.multiplicateur_temps
        self.setWindowTitle(
            f"le temps : {h:02d}:{m:02d}:{s:02d} | dt simu = {dt:+.2f} s avions actifs : {len(self.avions_actifs)}"
        )



        self.temps_s += self.dt