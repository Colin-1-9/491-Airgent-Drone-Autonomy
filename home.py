import sys
import random
from PySide6 import QtCore, QtWidgets, QtGui

class MyWidget(QtWidgets.QWidget):
    def __init__(self):
        super().__init__()



        self.hello = ["Hallo Welt", "Hei maailma", "Hola Mundo", "Привет мир"] # Just a variable of a list of strings to choose from when the button is clicked

        self.button = QtWidgets.QPushButton("Click me!") # Creates a button object with the text "Click me!" on it
        self.text = QtWidgets.QLabel("Hello World", # Can use <font color='blue'>Hello World</font> to change the color of the text
                                     alignment=QtCore.Qt.AlignCenter) # Creates a text object with the text "Hello World" on it and centers it in the window

        #self.text.setStyleSheet("font-size: 30px; color: blue;") # Can use this to set the style of the text object

        self.layout = QtWidgets.QGridLayout(self) # Grid layout for application. 

        self.layout.addWidget(self.text, 0, 0) # Adds the text object to the grid layout at position (0, 0)
        self.layout.addWidget(self.button, 0, 1)

        self.button.clicked.connect(self.magic)



    @QtCore.Slot()
    def magic(self):
        self.text.setText(random.choice(self.hello))

if __name__ == "__main__":
    app = QtWidgets.QApplication([])
    with open("style.qss", "r") as f:    
        _style = f.read()
        app.setStyleSheet(_style)
    
    widget = MyWidget()
    widget.resize(800, 600)
    widget.show()

    sys.exit(app.exec())