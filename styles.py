DARK_STYLE = """
QMainWindow {
    background-color: #121212;
}

QWidget {
    background-color: #1e1e1e;
    color: #e0e0e0;
    font-family: 'Segoe UI', Roboto, Helvetica, Arial, sans-serif;
    font-size: 14px;
}

QGraphicsView {
    background-color: #121212;
    border: 1px solid #333333;
    border-radius: 8px;
}

/* Štýly pre klasické tlačidlá v bočnom paneli */
QPushButton {
    background-color: #2c2c2c;
    border: 1px solid #444444;
    border-radius: 6px;
    padding: 10px 20px;
    color: #ffffff;
    font-weight: 500;
}

QPushButton:hover {
    background-color: #3d3d3d;
    border: 1px solid #555555;
}

QPushButton#primaryButton {
    background-color: #0078d4;
    border: none;
}

QPushButton#primaryButton:hover {
    background-color: #1086e0;
}

/* ŠTÝLOVANIE TOOLBARU A JEHO TLAČIDIEL */
QToolBar {
    background-color: #252525;
    border-bottom: 1px solid #333333;
    spacing: 8px;
    padding: 4px;
}

QToolButton {
    background-color: transparent;
    border: 1px solid transparent;
    border-radius: 4px;
    padding: 6px;
    color: #e0e0e0;
    font-weight: bold;
}

QToolButton:hover {
    background-color: #3d3d3d;
    border: 1px solid #555555;
}

QToolButton:pressed {
    background-color: #1a1a1a;
}

/* Štýl pre AKTÍVNY nástroj (keď je QAction zaškrtnutá) */
QToolButton:checked {
    background-color: #0078d4;
    color: white;
    border: 1px solid #005a9e;
}

QToolButton:disabled {
    color: #555555;
}

QFrame#Sidebar {
    background-color: #1e1e1e;
    border-right: 1px solid #333333;
}

QLabel#Header {
    font-size: 18px;
    font-weight: bold;
    color: #ffffff;
    margin-bottom: 5px;
}

QLabel#Status {
    color: #aaaaaa;
    font-size: 13px;
}

QListWidget {
    background-color: #252525;
    border: 1px solid #333333;
    border-radius: 4px;
    outline: none;
}

QListWidget::item {
    padding: 8px;
    border-bottom: 1px solid #2d2d2d;
}

QListWidget::item:selected {
    background-color: #0078d4;
    color: white;
}
"""