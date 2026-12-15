import sys
import random
from pathlib import Path
from PySide6 import QtCore, QtWidgets, QtGui

sys.path.insert(0, str(Path(__file__).parent / "scripts")) # Lets us import files from the scripts folder
from telemetry_collector import FakeSource


class TelemetryThread(QtCore.QThread):
    """Collects telemetry in the background so the window doesn't freeze."""
    newSample = QtCore.Signal(object)

    def run(self):
        for sample in FakeSource().samples(hz=5, seconds=600): # Stops by itself after 10 minutes
            if self.isInterruptionRequested():
                break
            self.newSample.emit(sample)


class HomeWidget(QtWidgets.QWidget):
    def __init__(self):
        super().__init__()


        tabs = QtWidgets.QTabWidget() # Creates a tab widget object

        self.hello = ["Hallo Welt", "Hei maailma", "Hola Mundo", "Привет мир"] # Just a variable of a list of strings to choose from when the button is clicked

        self.button = QtWidgets.QPushButton("Click me!") # Creates a button object with the text "Click me!" on it
        self.text = QtWidgets.QLabel("Hello World", # Can use <font color='blue'>Hello World</font> to change the color of the text
                                     alignment=QtCore.Qt.AlignCenter) # Creates a text object with the text "Hello World" on it and centers it in the window
        self.text.setProperty("type", "basicText") # Sets the property of the text object to "header" so that it can be styled in the style.qss file

        #self.text.setStyleSheet("font-size: 30px; color: blue;") # Can use this to set the style of the text object

        self.layout = QtWidgets.QVBoxLayout(self) # Grid layout for application. 


        # Home Tab -------------------------------------

        homeTab = QtWidgets.QWidget() 
        homeTabLayout = QtWidgets.QVBoxLayout(homeTab) 

        homeLabel = QtWidgets.QLabel("Home", alignment=QtCore.Qt.AlignCenter) # Creates a label object with the text "Home" and centers it in the window
        homeLabel.setProperty("type", "header") # Sets the property of the label object to "header" so that it can be styled in the style.qss file

        homeTabLayout.addWidget(homeLabel) 
        homeTabLayout.addWidget(self.text) 

        tabs.addTab(homeTab, "Home") # Adds the home tab to the tab widget

        # Flight Tab -----------------------------------

        flightTab = QtWidgets.QWidget() 
        flightTabLayout = QtWidgets.QVBoxLayout(flightTab) 

        flightLabel = QtWidgets.QLabel("Flight", alignment=QtCore.Qt.AlignCenter) 
        flightLabel.setProperty("type", "header")
        
        flightTabLayout.addWidget(flightLabel) 

        self.telemetryText = QtWidgets.QLabel("Press Start to see telemetry", alignment=QtCore.Qt.AlignCenter)
        self.telemetryText.setProperty("type", "basicText")
        flightTabLayout.addWidget(self.telemetryText)

        self.telemetryButton = QtWidgets.QPushButton("Start")
        flightTabLayout.addWidget(self.telemetryButton)

        self.telemetryThread = TelemetryThread()
        self.telemetryThread.newSample.connect(self.showSample)
        self.telemetryThread.started.connect(lambda: self.telemetryButton.setText("Stop"))
        self.telemetryThread.finished.connect(lambda: self.telemetryButton.setText("Start"))
        self.telemetryButton.clicked.connect(self.toggleTelemetry)

        tabs.addTab(flightTab, "Flight") 

        # Settings Tab ---------------------------------

        settingsTab = QtWidgets.QWidget() 
        settingsTabLayout = QtWidgets.QVBoxLayout(settingsTab) 
        
        settingsLabel = QtWidgets.QLabel("Settings", alignment=QtCore.Qt.AlignCenter)
        settingsLabel.setProperty("type", "header") 
        
        settingsTabLayout.addWidget(settingsLabel) 
        settingsTabLayout.addWidget(self.button) 

        tabs.addTab(settingsTab, "Settings") 



        self.layout.addWidget(tabs)

        self.button.clicked.connect(self.magic)



    @QtCore.Slot()
    def magic(self):
        self.text.setText(random.choice(self.hello))

    @QtCore.Slot()
    def toggleTelemetry(self):
        if self.telemetryThread.isRunning():
            self.telemetryThread.requestInterruption()
        else:
            self.telemetryThread.start()

    @QtCore.Slot(object)
    def showSample(self, s):
        self.telemetryText.setText(
            f"Altitude: {s.altitude} m\n"
            f"Position (N, E, D): {s.position} m\n"
            f"Velocity (N, E, D): {s.velocity} m/s\n"
            f"Orientation (roll, pitch, yaw): {s.attitude} deg\n"
            f"Battery: {s.battery} %\n"
            f"Mode: {s.flight_mode}   Armed: {s.armed}   Data: {s.validity}"
        )

    def closeEvent(self, event): # Stops the background thread when the window closes
        self.telemetryThread.requestInterruption()
        self.telemetryThread.wait()
        super().closeEvent(event)

if __name__ == "__main__":
    app = QtWidgets.QApplication([])
    
    with open("style.qss", "r") as f:    
        _style = f.read()
        app.setStyleSheet(_style)
    
    widget = HomeWidget()
    widget.resize(800, 600)
    widget.show()

    sys.exit(app.exec())