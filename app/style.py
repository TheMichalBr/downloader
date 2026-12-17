STYLE = """
QWidget { background: #1b1c1e; color: #dcdde0; font-size: 13px; }
QLabel, QScrollArea, QWidget#list { background: transparent; border: none; }
QFrame#panel { background: #222325; border: 1px solid #323438; border-radius: 6px; }
QFrame#panel QLabel, QFrame#job QLabel { background: transparent; }
QFrame#job { background: #222325; border: 1px solid #36383d; border-radius: 6px; }
QFrame#job[state="Failed"] { border-color: #8c4a4f; }
QLabel#title, QLabel#heading { font-weight: 600; }
QLabel#muted { color: #8d9096; }
QLabel#thumb { background: #141517; border-radius: 3px; color: #6b6e74; }
QLabel#error { color: #e58a8f; }
QLineEdit, QComboBox { background: #18191b; border: 1px solid #3a3c41; border-radius: 4px; padding: 8px 10px; }
QLineEdit:focus, QComboBox:focus, QComboBox:on { border-color: #4c82d6; }
QPushButton { background: #2c2e32; border: 1px solid #404247; border-radius: 4px; padding: 8px 16px; }
QPushButton:hover { background: #35373c; }
QPushButton:focus { border-color: #6c9ae0; }
QPushButton#primary { background: #3a6fc4; border-color: #3a6fc4; color: white; }
QPushButton:disabled, QPushButton#primary:disabled { background: #252628; border-color: #303135; color: #63666c; }
QPushButton#tool, QPushButton#close { padding: 0; background: transparent; }
QPushButton#tool:hover { background: #35373c; }
QPushButton#close:hover { background: #46292c; border-color: #8c4a4f; }
QProgressBar { background: #141517; border: none; max-height: 4px; }
QProgressBar::chunk { background: #4c82d6; }
QComboBox { combobox-popup: 0; padding-right: 26px; }
QComboBox::drop-down { border: none; width: 26px; }
QComboBox::down-arrow { image: url(ARROW); width: 10px; height: 7px; }
QComboBox QAbstractItemView { background: #222325; border: 1px solid #404247; outline: 0; }
QComboBox QAbstractItemView::item { min-height: 30px; padding: 0 12px; }
QComboBox QAbstractItemView::item:selected { background: #3a6fc4; color: white; }
QTabWidget::pane { border: none; border-top: 1px solid #323438; }
QTabBar::tab { background: transparent; color: #8d9096; padding: 10px 18px; border-bottom: 2px solid transparent; }
QTabBar::tab:selected { color: #f0f1f3; border-bottom-color: #4c82d6; }
QFrame#job:hover { border-color: #54575e; }
QToolTip { background: #2c2e32; color: #dcdde0; border: 1px solid #404247; padding: 4px; }
QScrollBar:vertical { background: transparent; width: 10px; margin: 0; }
QScrollBar::handle:vertical { background: #46484e; border-radius: 3px; min-height: 30px; margin: 2px; }
QScrollBar::add-line, QScrollBar::sub-line { height: 0; }
QScrollBar::add-page, QScrollBar::sub-page { background: transparent; }
"""
