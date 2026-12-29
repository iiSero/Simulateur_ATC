"""
    Class displaying flight information.
    Wraps a widget designed with Qt Designer.
"""

from PyQt5 import uic
from PyQt5.QtCore import pyqtSlot
from PyQt5.QtWidgets import QWidget

import timestep
import modelisation_avions
import modelisation_secteur


class FlightInspector(QWidget):
    """ Widget displaying information about a Flight """

    def __init__(self, radar):
        super().__init__()

        # Instance variables
        self.radar_view = radar

        # load the flight inspector created with QtDesigner
        uic.loadUi("flight_inspector.ui", self)

        # Connect to flight_selected signal emitted by radarview
        self.radar_view.flight_selected.connect(self.inspect)

        self.show()

    @pyqtSlot(object)
    def inspect(self, flight):
        """ Display information about a flight """
        # Get and format information from the flight

        # Update the displayed information
        self.label_callsign.setText(flight.callsign)
        self.label_movement_type.setText(f'FL{flight.fl}')
        self.label_wake.setText(f"{int(round(flight.cap_deg)):03d}°")
        self.label_stand.setText(flight.route[0]["balise"])
        self.label_runway.setText(flight.route[-1]["balise"])
        self.label_qfu.setText(f"{flight.vitesse_kt} kt")
        self.label_time.setText(timestep.to_hms(flight.heure_entree_s))
        self.label_slot.setText("Dévié" if flight.fl is not None else "Direct")
