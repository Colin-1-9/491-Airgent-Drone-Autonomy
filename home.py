import sys
import random
from pathlib import Path
from PySide6.QtGui import QFont, QFontDatabase
from PySide6 import QtCore, QtWidgets, QtGui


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



def addCustomFont(path, familyName): # Path to the font file and the custom name for the font
    font_id = QFontDatabase.addApplicationFont(path)

    if font_id != -1:
        font_families = QFontDatabase.applicationFontFamilies(font_id)
        actual_family_name = font_families[0]
        QFont.insertSubstitution(familyName, actual_family_name)
        return True
    return False

if __name__ == "__main__":
    app = QtWidgets.QApplication([])

    addCustomFont("Fonts/HeavyData/HeavyDataNerdFont-Regular.ttf", "HeavyData") # Adds the font to the application font database and sets the family name to "HeavyData"

    with open("style.qss", "r") as f:    
        _style = f.read()
        app.setStyleSheet(_style)
    
    widget = HomeWidget()
    widget.resize(800, 600)
    widget.show()

    sys.exit(app.exec())