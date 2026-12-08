import sys
import random
from PySide6 import QtCore, QtWidgets, QtGui


class HomeWidget(QtWidgets.QWidget):
    def __init__(self):
        super().__init__()

        tabs = QtWidgets.QTabWidget() # Creates a tab widget object

        self.hello = ["Hallo Welt", "Hei maailma", "Hola Mundo", "Привет мир"] # Just a variable of a list of strings to choose from when the button is clicked

        self.button = QtWidgets.QPushButton("Click me!") # Creates a button object with the text "Click me!" on it
        self.text = QtWidgets.QLabel("Hello World", # Can use <font color='blue'>Hello World</font> to change the color of the text
                                     alignment=QtCore.Qt.AlignCenter) # Creates a text object with the text "Hello World" on it and centers it in the window

        #self.text.setStyleSheet("font-size: 30px; color: blue;") # Can use this to set the style of the text object

        self.layout = QtWidgets.QVBoxLayout(self) # Grid layout for application. 

        # self.layout.addWidget(self.text) # Adds the text object to the grid layout at position (0, 0)
        # self.layout.addWidget(self.button)


        homeTab = QtWidgets.QWidget() # Creates a tab object for the home tab
        homeTabLayout = QtWidgets.QVBoxLayout(homeTab) # Creates a vertical box layout for the home tab
        homeTabLayout.addWidget(self.text) # Adds the text object to the home tab layout

        tabs.addTab(homeTab, "Home") # Adds the home tab to the tab widget


        settingsTab = QtWidgets.QWidget() # Creates a tab object for the settings tab
        settingsTabLayout = QtWidgets.QVBoxLayout(settingsTab) # Creates a vertical box layout for the settings tab
        settingsTabLayout.addWidget(QtWidgets.QLabel("Settings", alignment=QtCore.Qt.AlignCenter)) # Adds a label to the settings tab layout
        settingsTabLayout.addWidget(self.button) # Adds the button object to the settings tab layout

        tabs.addTab(settingsTab, "Settings") # Adds the settings tab to the tab widget

        self.layout.addWidget(tabs) # Adds the tab widget to the grid layout at position (0, 0) and spans 1 row and 2 columns

        self.button.clicked.connect(self.magic)



    @QtCore.Slot()
    def magic(self):
        self.text.setText(random.choice(self.hello))

if __name__ == "__main__":
    app = QtWidgets.QApplication([])
    with open("style.qss", "r") as f:    
        _style = f.read()
        app.setStyleSheet(_style)
    
    widget = HomeWidget()
    widget.resize(800, 600)
    widget.show()

    sys.exit(app.exec())