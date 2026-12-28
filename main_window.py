"""Ventana principal de 3 zonas para LQO - Química Orgánica Didáctica (PySide6 + RDKit)."""
import json
import os
import random
import unicodedata
import webbrowser
from pathlib import Path
from typing import Any, Optional
from PySide6.QtCore import QByteArray, QSettings, Qt, QTimer
from PySide6.QtGui import QAction, QColor, QIcon, QKeySequence, QPixmap
from PySide6.QtWidgets import (
    QApplication, QButtonGroup, QCheckBox, QColorDialog, QComboBox, QDialog,
    QDoubleSpinBox, QFileDialog, QFormLayout, QFrame, QGridLayout,
    QHBoxLayout, QLabel, QLineEdit, QMainWindow, QMessageBox,
    QPushButton, QScrollArea, QSizePolicy, QSlider, QSpinBox, QSplitter,
    QStackedWidget, QStatusBar, QTableWidget, QTableWidgetItem, QTabWidget,
    QTextBrowser, QVBoxLayout, QWidget,
)
from rdkit import Chem

try:
    from PySide6.QtSvgWidgets import QSvgWidget
    TIENE_SVG_WIDGET = True
except Exception:
    TIENE_SVG_WIDGET = False

from lqo.core.chemistry import (
    analizar_isomeros, analizar_mol, calcular_idh_desde_formula,
    consultar_pubchem_es, describir_subcadenas_es, exportar_mol_file,
    formatear_formula_html, formatear_formula_unicode,
    importar_mol_file, nombrar_iupac_es, renderizar_svg_rdkit,
)
from lqo.data.curated import (
    FLASHCARDS, MECANISMOS_BASE, MOLECULAS_CURADAS, TABLA_PKA,
    buscar_curada_por_smiles,
)
from lqo.data.mechanisms_data import MECANISMOS_GRAFICOS
from lqo.data.mechanisms_loader import cargar_mecanismos_extra
from lqo.data.study_data import (
    ESTUDIO_TEMAS, PREGUNTAS_EXAMEN_MIXTO,
    agregar_pdf_a_biblioteca, indexar_biblioteca_pdf,
    obtener_carpeta_pdfs, responder_duda_bot, resumen_biblioteca_pdf,
)
from lqo.data.synthesis_data import (
    REACTIVOS_REACCION, RETOS_SINTESIS, SUSTRATOS_REACCION,
    TABLA_IR_REF, TABLA_PRIORIDAD_IUPAC, TABLA_REACTIVOS,
    predecir_reaccion,
)
from lqo.ui.canvas import COLORES_CPK, ChemCanvas
from lqo.ui.themes import TEMAS_LQO, generar_qss
from lqo.ui.visuals import (
    MechanismWidget, Molecule3DWidget, NewmanWidget,
    ProjectionsWidget, ReactionSchemeWidget, SpectraWidget,
    StudySlideCanvas, list_newman_bonds,
    resumen_diagnostico_espectros, sugerir_mecanismos_para_mol,
)


ELEMENTOS_PERIODICA = [
    ("H", 1), ("He", 2), ("Li", 3), ("Be", 4), ("B", 5), ("C", 6), ("N", 7), ("O", 8), ("F", 9),
    ("Na", 11), ("Mg", 12), ("Al", 13), ("Si", 14), ("P", 15), ("S", 16), ("Cl", 17),
    ("K", 19), ("Ca", 20), ("Fe", 26), ("Cu", 29), ("Zn", 30), ("Br", 35), ("Pd", 46), ("I", 53),
]


class PeriodicTableDialog(QDialog):
    """Tabla periódica compacta para elegir cualquier átomo adicional."""

    def __init__(self, parent: QWidget):
        super().__init__(parent)
        self.setWindowTitle("Tabla periódica rápida")
        self.selected_symbol: Optional[str] = None
        grid = QGridLayout(self)
        for i, (sym, z) in enumerate(ELEMENTOS_PERIODICA):
            btn = QPushButton(f"{z}\n{sym}")
            btn.setFixedSize(56, 48)
            btn.clicked.connect(lambda _=False, s=sym: self._choose(s))
            grid.addWidget(btn, i // 6, i % 6)

    def _choose(self, sym: str) -> None:
        self.selected_symbol = sym
        self.accept()


class CustomThemeDialog(QDialog):
    """Editor de tema personalizado con vista previa de color, fondo, opacidad y letra."""

    def __init__(self, parent: "LQOMainWindow"):
        super().__init__(parent)
        self.setWindowTitle("Tema personalizado")
        self.resize(400, 260)
        self.accent_hex = parent.tema_actual.get("accent", "#10b981")
        self.bg_path = parent.custom_bg_path

        form = QFormLayout(self)
        self.btn_color = QPushButton(f"Elegir acento ({self.accent_hex})")
        self.btn_color.clicked.connect(self._pick_color)
        form.addRow("Color de acento:", self.btn_color)

        row_img = QHBoxLayout()
        self.lbl_img = QLabel(Path(self.bg_path).name if self.bg_path else "Ninguna")
        btn_img = QPushButton("Subir imagen...")
        btn_img.clicked.connect(self._pick_image)
        btn_clear_img = QPushButton("Quitar")
        btn_clear_img.clicked.connect(self._clear_image)
        row_img.addWidget(self.lbl_img, 1)
        row_img.addWidget(btn_img)
        row_img.addWidget(btn_clear_img)
        form.addRow("Imagen de fondo:", row_img)

        self.slider_op = QSlider(Qt.Horizontal)
        self.slider_op.setRange(5, 80)
        self.slider_op.setValue(int(parent.canvas.bg_opacity * 100))
        form.addRow("Opacidad de fondo:", self.slider_op)

        self.chk_grid = QCheckBox("Mostrar cuadrícula")
        self.chk_grid.setChecked(parent.canvas.show_grid)
        form.addRow("", self.chk_grid)

        self.spin_font = QSpinBox()
        self.spin_font.setRange(8, 14)
        self.spin_font.setValue(parent.font_size)
        form.addRow("Tamaño de letra:", self.spin_font)

        btns = QHBoxLayout()
        ok = QPushButton("Aplicar tema")
        ok.setObjectName("accentBtn")
        ok.clicked.connect(self.accept)
        cancel = QPushButton("Cancelar")
        cancel.clicked.connect(self.reject)
        btns.addStretch()
        btns.addWidget(cancel)
        btns.addWidget(ok)
        form.addRow(btns)

    def _pick_color(self) -> None:
        c = QColorDialog.getColor(QColor(self.accent_hex), self, "Elegir color de acento")
        if c.isValid():
            self.accent_hex = c.name()
            self.btn_color.setText(f"Elegir acento ({self.accent_hex})")

    def _pick_image(self) -> None:
        ruta, _ = QFileDialog.getOpenFileName(self, "Elegir imagen de fondo", "", "Imágenes (*.png *.jpg *.jpeg *.webp)")
        if ruta:
            self.bg_path = ruta
            self.lbl_img.setText(Path(ruta).name)

    def _clear_image(self) -> None:
        self.bg_path = None
        self.lbl_img.setText("Ninguna")


class LQOMainWindow(QMainWindow):
    def __init__(self, icono_personalizado: bool = True, archivo_inicial: Optional[str] = None, app_icon: Optional[QIcon] = None):
        super().__init__()
        self.setWindowTitle("LQO - Química Orgánica Didáctica")
        self.setMinimumSize(940, 580)
        scr = QApplication.primaryScreen()
        if scr is not None:
            avail = scr.availableGeometry()
            init_w = min(1300, max(940, int(avail.width() * 0.94)))
            init_h = min(800, max(580, int(avail.height() * 0.90)))
            self.resize(init_w, init_h)
            self.move(avail.x() + (avail.width() - init_w) // 2, avail.y() + (avail.height() - init_h) // 2)
            self._prefer_maximize = avail.width() <= 1366 or avail.height() <= 780
        else:
            init_w = 1220
            self.resize(1220, 740)
            self._prefer_maximize = False
        self._init_win_w = init_w
        self.settings = QSettings("LQO", "QuimicaOrganica")
        self.archivo_actual: Optional[Path] = None
        self.modo: str = "explora"   # explora, practica, examen, estudio
        self.aciertos_examen = 0
        self.intentos_examen = 0
        self._mix_q_actual: Optional[dict[str, Any]] = None
        self._mix_score = 0
        self._mix_total = 0
        self.flash_idx = 0
        self.flash_show_back = False
        self.custom_bg_path: Optional[str] = self.settings.value("custom_bg_path", None)
        self.font_size: int = int(self.settings.value("font_size", 9))
        saved_theme = str(self.settings.value("theme_key", "pizarron"))
        if saved_theme not in TEMAS_LQO:
            saved_theme = "pizarron"
        self.theme_key = saved_theme
        self.tema_actual: dict[str, Any] = dict(TEMAS_LQO[saved_theme])
        self._app_icon = app_icon
        self._last_summary = None
        self._last_curated: Optional[dict[str, Any]] = None
        self._last_auto_name_es: Optional[str] = None
        self._pista_visible = False
        self._respuesta_revelada = False
        self.syn_score = 0
        self.syn_total = 0
        self.syn_streak = 0
        self._syn_actual: Optional[dict[str, Any]] = None
        self._last_rxn_result: Optional[dict[str, Any]] = None
        self._study_family: str = ""
        self._study_topic: Optional[dict[str, Any]] = None
        self._study_slide_idx: int = 0
        self._study_slides_override: Optional[list[dict[str, Any]]] = None
        self._study_anim_override: str = ""
        self._last_bot_reply: Optional[dict[str, Any]] = None

        self.tool_btn_group = QButtonGroup(self)
        self.tool_btn_group.setExclusive(True)

        self._construir_ui()
        self._construir_menus()
        self._aplicar_tema(self.theme_key)

        if self.custom_bg_path and Path(self.custom_bg_path).exists():
            self.canvas.set_background_image(self.custom_bg_path, float(self.settings.value("bg_opacity", 0.25)))

        # Cargar molécula inicial (3-fenilbutan-2-ol) o archivo .lqo abierto con doble clic
        if archivo_inicial and Path(archivo_inicial).exists():
            self.abrir_lqo(Path(archivo_inicial))
        else:
            self.canvas.load_from_smiles("CC(O)C(C)c1ccccc1")

        if not icono_personalizado:
            self.statusBar().showMessage(
                "Icono temporal activo: agrega tu logo en assets/icon.png para usarlo en ventana, barra de tareas y accesos directos.",
                8000,
            )

    # ---------------- Construcción de la interfaz de 3 zonas ----------------
    def _construir_ui(self) -> None:
        root = QWidget()
        root_lay = QVBoxLayout(root)
        root_lay.setContentsMargins(0, 0, 0, 0)
        root_lay.setSpacing(0)

        # 1) Barra superior compacta (sin desborde en pantallas de laptop)
        header = QFrame()
        header.setObjectName("headerBar")
        hlay = QHBoxLayout(header)
        hlay.setContentsMargins(10, 6, 10, 6)
        hlay.setSpacing(6)

        lbl_logo = QLabel()
        if self._app_icon is not None:
            lbl_logo.setPixmap(self._app_icon.pixmap(26, 26))
        hlay.addWidget(lbl_logo)

        title_box = QVBoxLayout()
        title_box.setSpacing(0)
        t1 = QLabel("LQO · Química Orgánica")
        t1.setStyleSheet("font-weight: 800; font-size: 11pt;")
        t2 = QLabel("RDKit offline · ESIQIE · IPN")
        t2.setObjectName("sectionTitle")
        title_box.addWidget(t1)
        title_box.addWidget(t2)
        hlay.addLayout(title_box)

        hlay.addStretch(1)

        # Selector de modo (incluye Estudio)
        self.mode_buttons: dict[str, QPushButton] = {}
        for key, label in (("explora", "Explora"), ("practica", "Practica"), ("examen", "Examen"), ("estudio", "Estudio")):
            b = QPushButton(label)
            b.setCheckable(True)
            b.setChecked(key == self.modo)
            b.clicked.connect(lambda _=False, k=key: self.cambiar_modo(k))
            self.mode_buttons[key] = b
            hlay.addWidget(b)

        # Selector rápido de los 12 temas
        self.cmb_tema = QComboBox()
        for k, v in TEMAS_LQO.items():
            self.cmb_tema.addItem(v["nombre"], k)
        self.cmb_tema.setCurrentIndex(list(TEMAS_LQO.keys()).index(self.theme_key))
        self.cmb_tema.currentIndexChanged.connect(self._on_tema_combo)
        self.cmb_tema.setMinimumWidth(115)
        self.cmb_tema.setMaximumWidth(155)
        hlay.addWidget(self.cmb_tema)

        btn_open = QPushButton("Abrir")
        btn_open.setToolTip("Abrir archivo .lqo")
        btn_open.clicked.connect(self.dialogo_abrir)
        btn_save = QPushButton("Guardar")
        btn_save.setToolTip("Guardar archivo .lqo")
        btn_save.setObjectName("accentBtn")
        btn_save.clicked.connect(self.dialogo_guardar)
        hlay.addWidget(btn_open)
        hlay.addWidget(btn_save)
        root_lay.addWidget(header)

        # 2) Splitter central de 3 zonas (colapsable y proporcional al ancho de pantalla)
        self.main_splitter = QSplitter(Qt.Horizontal)
        self.main_splitter.setChildrenCollapsible(True)
        self.main_splitter.setContentsMargins(8, 8, 8, 6)
        self.main_splitter.addWidget(self._construir_sidebar_izquierda())
        self.main_splitter.addWidget(self._construir_zona_central())
        self.main_splitter.addWidget(self._construir_panel_derecho())
        self.main_splitter.setStretchFactor(0, 0)
        self.main_splitter.setStretchFactor(1, 1)
        self.main_splitter.setStretchFactor(2, 0)
        w_left = 200
        w_right = 345
        w_center = max(420, self._init_win_w - w_left - w_right - 32)
        self.main_splitter.setSizes([w_left, w_center, w_right])
        root_lay.addWidget(self.main_splitter, 1)

        self.setCentralWidget(root)

        # 3) Barra de estado inferior
        sb = QStatusBar()
        self.lbl_status_chem = QLabel("Listo")
        self.lbl_status_chem.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self.lbl_credit = QLabel("kevin ramirez  ")
        self.lbl_credit.setStyleSheet("font-weight: 700;")
        sb.addWidget(self.lbl_status_chem, 1)
        sb.addPermanentWidget(self.lbl_credit)
        self.setStatusBar(sb)

    def _construir_sidebar_izquierda(self) -> QWidget:
        card = QFrame()
        card.setObjectName("panelCard")
        card.setMinimumWidth(182)
        card.setMaximumWidth(250)
        outer = QVBoxLayout(card)
        outer.setContentsMargins(4, 4, 4, 4)

        self.left_stack = QStackedWidget()

        # Página 0: herramientas de dibujo
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        inner = QWidget()
        lay = QVBoxLayout(inner)
        lay.setContentsMargins(4, 4, 4, 4)
        lay.setSpacing(8)

        # Herramientas principales
        lay.addWidget(self._sec("Herramientas"))
        g_tools = QGridLayout()
        g_tools.setSpacing(4)
        tools = [
            ("Dibujar", "draw"), ("Mover", "select"), ("Borrar", "erase"),
            ("Mover mol.", "move_mol"), ("Carga +", "charge+"), ("Carga −", "charge-"),
            ("Radical •", "radical"),
        ]
        for i, (label, key) in enumerate(tools):
            btn = self._make_tool_btn(label, checked=(key == "draw"))
            btn.clicked.connect(lambda _=False, k=key: self._set_tool(k))
            g_tools.addWidget(btn, i // 2, i % 2)
        lay.addLayout(g_tools)

        # Elementos frecuentes + tabla periódica
        lay.addWidget(self._sec("Átomos frecuentes"))
        g_el = QGridLayout()
        g_el.setSpacing(4)
        elementos = ["C", "H", "O", "N", "S", "P", "F", "Cl", "Br", "I", "B", "Si", "Li", "Mg"]
        for i, sym in enumerate(elementos):
            btn = self._make_tool_btn(sym)
            col = COLORES_CPK.get(sym, "#94a3b8")
            btn.setStyleSheet(f"border-left: 3px solid {col}; font-weight: 800;")
            btn.clicked.connect(lambda _=False, s=sym: self._set_element(s))
            g_el.addWidget(btn, i // 4, i % 4)
        btn_pt = QPushButton("Tabla…")
        btn_pt.clicked.connect(self._open_periodic_table)
        g_el.addWidget(btn_pt, 3, 2, 1, 2)
        lay.addLayout(g_el)

        # Enlaces
        lay.addWidget(self._sec("Enlaces"))
        g_bonds = QGridLayout()
        g_bonds.setSpacing(4)
        bonds = [
            ("Simple —", 1, ""), ("Doble =", 2, ""), ("Triple ≡", 3, ""),
            ("Arom. ⋯", 4, ""), ("Cuña ▲", 1, "wedge"), ("Punt. ⋮", 1, "dash"),
            ("Ondul. ~", 1, "wavy"),
        ]
        for i, (lbl, order, stereo) in enumerate(bonds):
            btn = self._make_tool_btn(lbl)
            btn.clicked.connect(lambda _=False, o=order, st=stereo: self._set_bond(o, st))
            g_bonds.addWidget(btn, i // 2, i % 2)
        lay.addLayout(g_bonds)

        # Anillos rápidos
        lay.addWidget(self._sec("Anillos rápidos"))
        g_rings = QGridLayout()
        g_rings.setSpacing(4)
        rings = [
            ("Benceno", "benzene"), ("Ciclohex.", "cyclohexane"),
            ("Ciclopent.", "cyclopentane"), ("Ciclobut.", "cyclobutane"),
            ("Cicloprop.", "cyclopropane"), ("Ciclohept.", "cycloheptane"),
            ("Naftaleno", "naphthalene"), ("Piridina", "pyridine"),
            ("Pirrol", "pyrrole"), ("Furano", "furan"), ("Tiofeno", "thiophene"),
        ]
        for i, (lbl, key) in enumerate(rings):
            btn = self._make_tool_btn(lbl)
            btn.clicked.connect(lambda _=False, k=key: self._set_ring(k))
            g_rings.addWidget(btn, i // 2, i % 2)
        lay.addLayout(g_rings)

        # Grupos rápidos
        lay.addWidget(self._sec("Grupos funcionales rápidos"))
        g_grp = QGridLayout()
        g_grp.setSpacing(4)
        grupos = ["-OH", "-COOH", "-CHO", "-NH2", "-NO2", "-CN", "-OCH3", "-SO3H", "-SH", "Ph", "Me", "Et", "t-Bu", "Ac"]
        for i, grp in enumerate(grupos):
            btn = self._make_tool_btn(grp)
            btn.clicked.connect(lambda _=False, g=grp: self._set_group(g))
            g_grp.addWidget(btn, i // 3, i % 3)
        lay.addLayout(g_grp)

        # Ejemplos rápidos
        lay.addWidget(self._sec("Ejemplos didácticos"))
        self.cmb_ejemplos = QComboBox()
        for m in MOLECULAS_CURADAS:
            self.cmb_ejemplos.addItem(f"{m['iupac']} ({m['comun']})", m["smiles"])
        btn_load_ex = QPushButton("Cargar ejemplo en lienzo")
        btn_load_ex.clicked.connect(lambda: self.canvas.load_from_smiles(self.cmb_ejemplos.currentData()))
        lay.addWidget(self.cmb_ejemplos)
        lay.addWidget(btn_load_ex)

        lay.addStretch()
        scroll.setWidget(inner)
        self.left_stack.addWidget(scroll)

        # Página 1: Temas de Estudio (Alcanos / Alquenos / Alquinos)
        study_side_scroll = QScrollArea()
        study_side_scroll.setWidgetResizable(True)
        study_side_inner = QWidget()
        self.study_topics_lay = QVBoxLayout(study_side_inner)
        self.study_topics_lay.setContentsMargins(4, 4, 4, 4)
        self.study_topics_lay.setSpacing(6)
        self.lbl_study_side_hdr = QLabel("ESTUDIO")
        self.lbl_study_side_hdr.setObjectName("sectionTitle")
        self.study_topics_lay.addWidget(self.lbl_study_side_hdr)
        self.study_topics_lay.addStretch()
        study_side_scroll.setWidget(study_side_inner)
        self.left_stack.addWidget(study_side_scroll)

        outer.addWidget(self.left_stack)
        return card

    def _construir_zona_central(self) -> QWidget:
        self.center_stack = QStackedWidget()

        # ---------- Página 0: Editor químico 2D ----------
        box = QWidget()
        lay = QVBoxLayout(box)
        lay.setContentsMargins(4, 0, 4, 0)
        lay.setSpacing(6)

        # Barra superior en 2 filas compactas (evita desborde horizontal en laptops)
        top_card = QFrame()
        top_card.setObjectName("panelCard")
        tvlay = QVBoxLayout(top_card)
        tvlay.setContentsMargins(6, 5, 6, 5)
        tvlay.setSpacing(4)

        row_smi = QHBoxLayout()
        row_smi.setSpacing(5)
        self.input_smiles = QLineEdit()
        self.input_smiles.setPlaceholderText("SMILES (ej. CC, CC=C, Oc1ccccc1) + Enter…")
        self.input_smiles.returnPressed.connect(self._cargar_smiles_desde_barra)
        btn_smiles = QPushButton("Cargar")
        btn_smiles.setObjectName("accentBtn")
        btn_smiles.clicked.connect(self._cargar_smiles_desde_barra)
        row_smi.addWidget(self.input_smiles, 1)
        row_smi.addWidget(btn_smiles)
        tvlay.addLayout(row_smi)

        row_acts = QHBoxLayout()
        row_acts.setSpacing(4)
        for label, tip, fn in (
            ("↶", "Deshacer", lambda: self.canvas.undo()),
            ("↷", "Rehacer", lambda: self.canvas.redo()),
            ("Centrar", "Centrar vista", lambda: self.canvas.center_view()),
            ("Limpiar 2D", "Acomodar coordenadas con RDKit", lambda: self.canvas.clean_2d_rdkit()),
            ("Rotar", "Rotar 30°", lambda: self.canvas.rotate_molecule(30)),
            ("Espejo", "Espejo horizontal", lambda: self.canvas.mirror_molecule(True)),
            ("Borrar", "Borrar todo el lienzo", lambda: self.canvas.clear_canvas()),
        ):
            b = QPushButton(label)
            b.setToolTip(tip)
            b.clicked.connect(fn)
            row_acts.addWidget(b)
        row_acts.addStretch(1)
        tvlay.addLayout(row_acts)
        lay.addWidget(top_card)

        # Banner persistente de reacción completa (aparece al pulsar 'Cargar producto en lienzo')
        self.rxn_banner_frame = QFrame()
        self.rxn_banner_frame.setObjectName("panelCard")
        rblay = QVBoxLayout(self.rxn_banner_frame)
        rblay.setContentsMargins(6, 4, 6, 4)
        rblay.setSpacing(2)
        rb_hdr = QHBoxLayout()
        lbl_rb_t = QLabel("ESQUEMA COMPLETO DE REACCIÓN")
        lbl_rb_t.setObjectName("sectionTitle")
        btn_rb_close = QPushButton("×")
        btn_rb_close.setFixedSize(22, 20)
        btn_rb_close.clicked.connect(lambda: self.rxn_banner_frame.setVisible(False))
        rb_hdr.addWidget(lbl_rb_t)
        rb_hdr.addStretch()
        rb_hdr.addWidget(btn_rb_close)
        rblay.addLayout(rb_hdr)
        self.rxn_canvas_scheme = ReactionSchemeWidget(compact=True)
        rblay.addWidget(self.rxn_canvas_scheme)
        self.rxn_banner_frame.setVisible(False)
        lay.addWidget(self.rxn_banner_frame)

        # Lienzo interactivo de dibujo
        canvas_frame = QFrame()
        canvas_frame.setObjectName("panelCard")
        cflay = QVBoxLayout(canvas_frame)
        cflay.setContentsMargins(3, 3, 3, 3)
        self.canvas = ChemCanvas()
        self.canvas.molChanged.connect(self.actualizar_analisis)
        self.canvas.statusMessage.connect(lambda m: self.statusBar().showMessage(m, 5000))
        cflay.addWidget(self.canvas)
        lay.addWidget(canvas_frame, 1)

        # Tarjeta de nomenclatura inferior
        nom_card = QFrame()
        nom_card.setObjectName("nomenclatureCard")
        nlay = QVBoxLayout(nom_card)
        nlay.setContentsMargins(10, 8, 10, 8)
        nlay.setSpacing(5)

        row_top = QHBoxLayout()
        left_nom = QVBoxLayout()
        self.lbl_nom_sec = QLabel("NOMBRE IUPAC · ESPAÑOL")
        self.lbl_nom_sec.setObjectName("sectionTitle")
        self.lbl_iupac = QLabel("—")
        self.lbl_iupac.setObjectName("iupacTitle")
        self.lbl_iupac.setTextFormat(Qt.RichText)
        self.lbl_iupac.setWordWrap(True)
        self.lbl_comun = QLabel("—")
        self.lbl_comun.setWordWrap(True)
        left_nom.addWidget(self.lbl_nom_sec)
        left_nom.addWidget(self.lbl_iupac)
        left_nom.addWidget(self.lbl_comun)
        row_top.addLayout(left_nom, 1)

        right_actions = QVBoxLayout()
        right_actions.setSpacing(4)
        self.btn_pubchem = QPushButton("PubChem (ES)")
        self.btn_pubchem.setToolTip("Consulta PubChem en línea y traduce el nombre IUPAC al español")
        self.btn_pubchem.clicked.connect(self._consultar_pubchem)
        self.btn_hint = QPushButton("Mostrar pista")
        self.btn_hint.clicked.connect(self._toggle_pista)
        self.btn_reveal = QPushButton("Revelar respuesta")
        self.btn_reveal.clicked.connect(self._reveal_answer)
        right_actions.addWidget(self.btn_pubchem)
        right_actions.addWidget(self.btn_hint)
        right_actions.addWidget(self.btn_reveal)
        row_top.addLayout(right_actions)
        nlay.addLayout(row_top)

        # Zona de autoevaluación para modo Examen (nombre en español + quiz mixto aleatorio)
        self.exam_box = QWidget()
        ex_vlay = QVBoxLayout(self.exam_box)
        ex_vlay.setContentsMargins(0, 2, 0, 2)
        ex_vlay.setSpacing(4)
        ex_lay = QHBoxLayout()
        self.input_exam = QLineEdit()
        self.input_exam.setPlaceholderText("Nombre en español, común o fórmula (ej. etano, C2H6)…")
        self.input_exam.returnPressed.connect(self._verificar_examen)
        btn_check_exam = QPushButton("Calificar")
        btn_check_exam.setObjectName("accentBtn")
        btn_check_exam.clicked.connect(self._verificar_examen)
        btn_mix_toggle = QPushButton("🎲 Quiz mixto")
        btn_mix_toggle.setToolTip("Generar pregunta aleatoria (producto, solvente, mecanismo o nomenclatura)")
        btn_mix_toggle.clicked.connect(self._nueva_pregunta_mixta)
        self.lbl_exam_score = QLabel("0 / 0")
        self.lbl_exam_score.setObjectName("chip")
        ex_lay.addWidget(self.input_exam, 1)
        ex_lay.addWidget(btn_check_exam)
        ex_lay.addWidget(btn_mix_toggle)
        ex_lay.addWidget(self.lbl_exam_score)
        ex_vlay.addLayout(ex_lay)

        self.exam_mix_frame = QFrame()
        self.exam_mix_frame.setObjectName("panelCard")
        mxlay = QVBoxLayout(self.exam_mix_frame)
        mxlay.setContentsMargins(8, 6, 8, 6)
        mxlay.setSpacing(4)
        self.lbl_mix_q = QLabel("Pulsa 'Quiz mixto' para practicar producto, solvente, mecanismo y nomenclatura.")
        self.lbl_mix_q.setWordWrap(True)
        self.lbl_mix_q.setStyleSheet("font-weight: 700;")
        mxlay.addWidget(self.lbl_mix_q)
        self.mix_opts_grid = QGridLayout()
        self.mix_opts_grid.setSpacing(4)
        self.mix_opt_btns: list[QPushButton] = []
        for idx in range(4):
            ob = QPushButton(f"Opción {idx+1}")
            ob.clicked.connect(lambda _=False, i=idx: self._responder_mixta(i))
            self.mix_opt_btns.append(ob)
            self.mix_opts_grid.addWidget(ob, idx // 2, idx % 2)
        mxlay.addLayout(self.mix_opts_grid)
        self.lbl_mix_fb = QLabel("")
        self.lbl_mix_fb.setWordWrap(True)
        mxlay.addWidget(self.lbl_mix_fb)
        self.exam_mix_frame.setVisible(False)
        ex_vlay.addWidget(self.exam_mix_frame)

        self.exam_box.setVisible(False)
        nlay.addWidget(self.exam_box)

        # Chips informativos en cuadrícula adaptable (no se recortan)
        chips_grid = QGridLayout()
        chips_grid.setSpacing(4)
        self.chip_formula = QLabel("Fórmula: —")
        self.chip_formula.setTextFormat(Qt.RichText)
        self.chip_mass = QLabel("Masa: —")
        self.chip_idh = QLabel("IDH: —")
        self.chip_rings = QLabel("Anillos: —")
        self.chip_pol = QLabel("Don/Acep H: —")
        for idx, c in enumerate((self.chip_formula, self.chip_mass, self.chip_idh, self.chip_rings, self.chip_pol)):
            c.setObjectName("chip")
            chips_grid.addWidget(c, 0 if idx < 3 else 1, idx if idx < 3 else idx - 3)
        nlay.addLayout(chips_grid)

        lay.addWidget(nom_card)
        self.center_stack.addWidget(box)

        # ---------- Página 1: Módulo ESTUDIO (Alcanos / Alquenos / Alquinos) ----------
        study_page = QWidget()
        stlay = QVBoxLayout(study_page)
        stlay.setContentsMargins(6, 4, 6, 4)
        stlay.setSpacing(8)
        self.study_inner_stack = QStackedWidget()

        # Sub-página A: selector de 3 botones grandes en el centro
        picker = QFrame()
        picker.setObjectName("panelCard")
        pklay = QVBoxLayout(picker)
        pklay.setContentsMargins(20, 20, 20, 20)
        pklay.setSpacing(14)
        pklay.addStretch(1)
        lbl_pk_t = QLabel("Centro de Estudio · Química Orgánica")
        lbl_pk_t.setAlignment(Qt.AlignCenter)
        lbl_pk_t.setStyleSheet("font-size: 16pt; font-weight: 800;")
        lbl_pk_s = QLabel(
            "Elige una familia para desplegar todos sus temas en la barra izquierda:\n"
            "desde nomenclatura y síntesis hasta halogenación, mecanismos, bencenos y fenoles."
        )
        lbl_pk_s.setAlignment(Qt.AlignCenter)
        lbl_pk_s.setWordWrap(True)
        pklay.addWidget(lbl_pk_t)
        pklay.addWidget(lbl_pk_s)

        cards_row = QHBoxLayout()
        cards_row.setSpacing(12)
        for fam_key, title, desc, color in (
            ("alcanos", "Alcanos", "C–C simples (sp³)\nNomenclatura · Síntesis\nHalogenación radicalaria", "#10b981"),
            ("alquenos", "Alquenos", "Dobles enlaces (sp²)\nE/Z · E1/E2 · Markovnikov\nKharash · Br₂ · Ozonólisis", "#38bdf8"),
            ("alquinos", "Alquinos", "Triples C≡C (sp)\nLindlar / Na-NH₃ · HgSO₄\nBencenos (SEA) y Fenoles", "#a78bfa"),
        ):
            bf = QPushButton(f"{title}\n\n{desc}")
            bf.setMinimumHeight(140)
            bf.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
            bf.setStyleSheet(
                f"font-size: 10pt; font-weight: 700; padding: 14px; border: 2px solid {color}; border-radius: 12px;"
            )
            bf.clicked.connect(lambda _=False, fk=fam_key: self._seleccionar_familia_estudio(fk))
            cards_row.addWidget(bf)
        pklay.addLayout(cards_row)
        pklay.addStretch(1)
        self.study_inner_stack.addWidget(picker)

        # Sub-página B: diapositivas didácticas del tema elegido (o refuerzo visual del bot)
        deck = QFrame()
        deck.setObjectName("panelCard")
        dklay = QVBoxLayout(deck)
        dklay.setContentsMargins(12, 10, 12, 10)
        dklay.setSpacing(8)

        dk_top = QHBoxLayout()
        b_back_fam = QPushButton("← Familias")
        b_back_fam.clicked.connect(self._volver_a_familias_estudio)
        self.lbl_slide_topic = QLabel("Tema")
        self.lbl_slide_topic.setStyleSheet("font-size: 12pt; font-weight: 800;")
        self.lbl_slide_topic.setWordWrap(True)
        self.lbl_slide_num = QLabel("1 / 1")
        self.lbl_slide_num.setObjectName("chip")
        dk_top.addWidget(b_back_fam)
        dk_top.addWidget(self.lbl_slide_topic, 1)
        dk_top.addWidget(self.lbl_slide_num)
        dklay.addLayout(dk_top)

        self.study_slide_canvas = StudySlideCanvas()
        dklay.addWidget(self.study_slide_canvas)

        self.lbl_slide_heading = QLabel("")
        self.lbl_slide_heading.setStyleSheet("font-size: 11pt; font-weight: 800;")
        self.lbl_slide_heading.setWordWrap(True)
        dklay.addWidget(self.lbl_slide_heading)

        self.txt_slide_body = QTextBrowser()
        dklay.addWidget(self.txt_slide_body, 1)

        self.lbl_slide_example = QLabel("")
        self.lbl_slide_example.setObjectName("chip")
        self.lbl_slide_example.setWordWrap(True)
        dklay.addWidget(self.lbl_slide_example)

        dk_nav = QHBoxLayout()
        b_sl_prev = QPushButton("◀ Anterior")
        b_sl_prev.clicked.connect(self._estudio_prev_slide)
        b_sl_next = QPushButton("Siguiente ▶")
        b_sl_next.clicked.connect(self._estudio_next_slide)
        self.btn_study_open_mec = QPushButton("Abrir mecanismo animado")
        self.btn_study_open_mec.setObjectName("accentBtn")
        self.btn_study_open_mec.clicked.connect(self._abrir_mecanismo_estudio)
        dk_nav.addWidget(b_sl_prev)
        dk_nav.addWidget(b_sl_next)
        dk_nav.addStretch(1)
        dk_nav.addWidget(self.btn_study_open_mec)
        dklay.addLayout(dk_nav)
        self.study_inner_stack.addWidget(deck)

        stlay.addWidget(self.study_inner_stack, 1)
        self.center_stack.addWidget(study_page)
        return self.center_stack

    def _construir_panel_derecho(self) -> QWidget:
        card = QFrame()
        card.setObjectName("panelCard")
        card.setMinimumWidth(285)
        lay = QVBoxLayout(card)
        lay.setContentsMargins(6, 6, 6, 6)
        lay.setSpacing(6)

        tabs = QTabWidget()
        tabs.setUsesScrollButtons(True)
        self.right_tabs = tabs

        # Tab 1: Resumen RDKit
        tab_res = QWidget()
        rlay = QVBoxLayout(tab_res)
        self.lbl_validacion = QLabel("Listo")
        self.lbl_validacion.setWordWrap(True)
        self.lbl_props = QLabel()
        self.lbl_props.setWordWrap(True)
        self.lbl_grupos = QLabel()
        self.lbl_grupos.setWordWrap(True)
        self.tbl_atomos = QTableWidget(0, 5)
        self.tbl_atomos.setHorizontalHeaderLabels(["#", "El.", "Hibr.", "H", "Carga"])
        self.tbl_atomos.horizontalHeader().setStretchLastSection(True)
        self.tbl_atomos.verticalHeader().setVisible(False)
        rlay.addWidget(self._sec("Validación en vivo (RDKit)"))
        rlay.addWidget(self.lbl_validacion)
        rlay.addWidget(self._sec("Propiedades exactas"))
        rlay.addWidget(self.lbl_props)
        rlay.addWidget(self._sec("Grupos funcionales y quiralidad"))
        rlay.addWidget(self.lbl_grupos)
        rlay.addWidget(self._sec("Desglose de átomos"))
        rlay.addWidget(self.tbl_atomos, 1)
        tabs.addTab(tab_res, "Resumen")

        # Tab 2: Vista 3D interactiva (RDKit ETKDGv3 + MMFF)
        tab_3d = QWidget()
        l3d = QVBoxLayout(tab_3d)
        self.mol3d_widget = Molecule3DWidget()
        l3d.addWidget(self.mol3d_widget, 1)

        row_3d_style = QHBoxLayout()
        for lbl, mode in (("Bolas y varillas", "ball_stick"), ("Esferas", "spheres"), ("Varillas", "sticks")):
            b = QPushButton(lbl)
            b.clicked.connect(lambda _=False, m=mode: self._set_3d_style(m))
            row_3d_style.addWidget(b)
        l3d.addLayout(row_3d_style)

        row_3d_ctrl = QHBoxLayout()
        self.btn_3d_h = QPushButton("Mostrar H")
        self.btn_3d_h.setCheckable(True)
        self.btn_3d_h.setChecked(True)
        self.btn_3d_h.clicked.connect(self._toggle_3d_h)
        self.btn_3d_spin = QPushButton("Auto-girar")
        self.btn_3d_spin.setCheckable(True)
        self.btn_3d_spin.setChecked(True)
        self.btn_3d_spin.clicked.connect(self._toggle_3d_spin)
        b_3d_reset = QPushButton("Reset")
        b_3d_reset.clicked.connect(self.mol3d_widget.reset_view)
        row_3d_ctrl.addWidget(self.btn_3d_h)
        row_3d_ctrl.addWidget(self.btn_3d_spin)
        row_3d_ctrl.addWidget(b_3d_reset)
        l3d.addLayout(row_3d_ctrl)
        self.tab_3d_idx = tabs.addTab(tab_3d, "3D")

        # Tab 3: Proyecciones (Newman + Silla + Fischer + Caballete + Haworth)
        tab_proj = QWidget()
        lproj = QVBoxLayout(tab_proj)
        lproj.setContentsMargins(4, 4, 4, 4)
        sub_proj = QTabWidget()
        self.sub_proj = sub_proj

        # Sub-tab 3A: Newman & Silla
        tab_nw = QWidget()
        lnw = QVBoxLayout(tab_nw)
        row_nw_top = QHBoxLayout()
        self.cmb_nw_preset = QComboBox()
        for name in NewmanWidget.PRESETS.keys():
            self.cmb_nw_preset.addItem(name)
        self.cmb_nw_preset.setCurrentText("3-Fenilbutan-2-ol")
        self.cmb_nw_preset.currentTextChanged.connect(lambda t: self.newman_widget.set_preset(t))
        b_nw_det = QPushButton("🔍 Detectar estructura")
        b_nw_det.setObjectName("accentBtn")
        b_nw_det.clicked.connect(self._detectar_newman)
        row_nw_top.addWidget(self.cmb_nw_preset, 1)
        row_nw_top.addWidget(b_nw_det)
        lnw.addLayout(row_nw_top)

        self.cmb_nw_bond = QComboBox()
        self.cmb_nw_bond.setPlaceholderText("Enlace C–C detectado del dibujo…")
        self.cmb_nw_bond.currentIndexChanged.connect(self._on_nw_bond_changed)
        lnw.addWidget(self.cmb_nw_bond)

        self.newman_widget = NewmanWidget()
        self.newman_widget.angleChanged.connect(self._sync_newman_slider)
        lnw.addWidget(self.newman_widget, 1)

        self.slider_nw = QSlider(Qt.Horizontal)
        self.slider_nw.setRange(0, 360)
        self.slider_nw.setValue(180)
        self.slider_nw.valueChanged.connect(self._set_newman_angle)
        lnw.addWidget(self.slider_nw)

        snap_row = QHBoxLayout()
        for deg, lbl in ((0, "0° Eclip."), (60, "60° Gauche"), (120, "120° Eclip."), (180, "180° Anti")):
            b = QPushButton(lbl)
            b.clicked.connect(lambda _=False, d=deg: self._snap_newman(d))
            snap_row.addWidget(b)
        lnw.addLayout(snap_row)

        ctrl_nw = QHBoxLayout()
        self.btn_nw_anim = QPushButton("▶ Animar rotación")
        self.btn_nw_anim.setCheckable(True)
        self.btn_nw_anim.clicked.connect(self._toggle_newman_anim)
        self.btn_nw_chair = QPushButton("Silla ciclohexano")
        self.btn_nw_chair.setCheckable(True)
        self.btn_nw_chair.clicked.connect(self._toggle_newman_chair)
        ctrl_nw.addWidget(self.btn_nw_anim)
        ctrl_nw.addWidget(self.btn_nw_chair)
        lnw.addLayout(ctrl_nw)
        self.tab_nw_idx = sub_proj.addTab(tab_nw, "Newman / Silla")

        # Sub-tab 3B: Fischer / Caballete / Haworth
        tab_fi = QWidget()
        lfi = QVBoxLayout(tab_fi)
        row_fi_mode = QHBoxLayout()
        for lbl, md in (("Fischer", "fischer"), ("Caballete", "caballete"), ("Haworth", "haworth")):
            b = QPushButton(lbl)
            b.clicked.connect(lambda _=False, m=md: self._set_proj_mode(m))
            row_fi_mode.addWidget(b)
        lfi.addLayout(row_fi_mode)

        row_fi_top = QHBoxLayout()
        self.cmb_fischer = QComboBox()
        for name in ProjectionsWidget.FISCHER_PRESETS.keys():
            self.cmb_fischer.addItem(name)
        self.cmb_fischer.currentTextChanged.connect(lambda t: self.proj_widget.set_fischer_preset(t))
        self.cmb_fi_bond = QComboBox()
        self.cmb_fi_bond.setPlaceholderText("Enlace C–C detectado del dibujo…")
        self.cmb_fi_bond.currentIndexChanged.connect(self._on_fi_bond_changed)
        self.cmb_fi_bond.setVisible(False)
        b_fi_det = QPushButton("🔍 Detectar estructura")
        b_fi_det.setObjectName("accentBtn")
        b_fi_det.clicked.connect(self._detectar_proyeccion)
        row_fi_top.addWidget(self.cmb_fischer, 1)
        row_fi_top.addWidget(self.cmb_fi_bond, 1)
        row_fi_top.addWidget(b_fi_det)
        lfi.addLayout(row_fi_top)

        self.proj_widget = ProjectionsWidget()
        lfi.addWidget(self.proj_widget, 1)

        btn_inv = QPushButton("⇄ Invertir enantiómero / alternar confórmero / α ↔ β")
        btn_inv.setObjectName("accentBtn")
        btn_inv.clicked.connect(self.proj_widget.toggle_invert)
        lfi.addWidget(btn_inv)
        self.tab_fi_idx = sub_proj.addTab(tab_fi, "Fischer / Haworth")

        lproj.addWidget(sub_proj)
        self.tab_proj_idx = tabs.addTab(tab_proj, "Proyec.")

        # Tab 4: Espectros didácticos (IR, ¹H RMN, ¹³C RMN, EM, UV-Vis)
        tab_sp = QWidget()
        lsp = QVBoxLayout(tab_sp)
        row_sp_mode = QHBoxLayout()
        for lbl, md in (("IR", "ir"), ("¹H RMN", "hnmr"), ("¹³C RMN", "cnmr"), ("EM", "ms"), ("UV-Vis", "uv")):
            b = QPushButton(lbl)
            b.clicked.connect(lambda _=False, m=md: self._set_spectrum_mode(m))
            row_sp_mode.addWidget(b)
        b_sp_det = QPushButton("🔍 Detectar del dibujo")
        b_sp_det.setObjectName("accentBtn")
        b_sp_det.clicked.connect(self._detectar_espectros)
        lsp.addLayout(row_sp_mode)

        row_sp_diag = QHBoxLayout()
        self.lbl_sp_diag = QLabel("Simulación didáctica basada en reglas + RDKit (NO experimental).")
        self.lbl_sp_diag.setWordWrap(True)
        self.lbl_sp_diag.setObjectName("chip")
        row_sp_diag.addWidget(self.lbl_sp_diag, 1)
        row_sp_diag.addWidget(b_sp_det)
        lsp.addLayout(row_sp_diag)

        self.spectra_widget = SpectraWidget()
        lsp.addWidget(self.spectra_widget, 1)

        self.tbl_peaks = QTableWidget(0, 3)
        self.tbl_peaks.setHorizontalHeaderLabels(["Posición", "Señal / Asignación", "Detalle"])
        self.tbl_peaks.verticalHeader().setVisible(False)
        self.tbl_peaks.horizontalHeader().setStretchLastSection(True)
        self.tbl_peaks.setMaximumHeight(160)
        lsp.addWidget(self.tbl_peaks)

        b_sp_png = QPushButton("Exportar espectro como PNG")
        b_sp_png.clicked.connect(self._exportar_espectro_png)
        lsp.addWidget(b_sp_png)
        tabs.addTab(tab_sp, "Espectros")

        # Tab 5: Mecanismos animados con electrones, flechas curvas y paginación por etapas
        tab_mec = QWidget()
        mlay = QVBoxLayout(tab_mec)
        self.mecanismos = list(MECANISMOS_GRAFICOS) + cargar_mecanismos_extra(Path("lqo/data/mechanisms"))
        self.mec_step_idx = 0
        self._mec_auto_timer = QTimer(self)
        self._mec_auto_timer.setInterval(2600)
        self._mec_auto_timer.timeout.connect(self._mec_next_step)

        self._mec_sug_list: list[tuple[str, str]] = []
        self._mec_sug_pos: int = 0
        row_mec_top = QHBoxLayout()
        self.cmb_mec = QComboBox()
        for m in self.mecanismos:
            self.cmb_mec.addItem(f"[{m.get('categoria', 'Extra')}] {m.get('nombre', 'Sin título')}")
        self.cmb_mec.currentIndexChanged.connect(self._on_mec_changed)
        b_mec_det = QPushButton("🔍 Sugerir del dibujo")
        b_mec_det.setObjectName("accentBtn")
        b_mec_det.clicked.connect(self._sugerir_mecanismo_dibujo)
        row_mec_top.addWidget(self.cmb_mec, 1)
        row_mec_top.addWidget(b_mec_det)
        mlay.addLayout(row_mec_top)
        self.lbl_mec_sug = QLabel("Sugerencia del dibujo: —")
        self.lbl_mec_sug.setWordWrap(True)
        self.lbl_mec_sug.setObjectName("chip")
        mlay.addWidget(self.lbl_mec_sug)

        self.mec_widget = MechanismWidget()
        mlay.addWidget(self.mec_widget, 1)

        self.lbl_mec_page = QLabel("Página 1 / 1")
        self.lbl_mec_page.setObjectName("chip")
        self.slider_mec_step = QSlider(Qt.Horizontal)
        self.slider_mec_step.setRange(0, 0)
        self.slider_mec_step.valueChanged.connect(self._on_mec_slider_changed)
        row_mec_page = QHBoxLayout()
        row_mec_page.addWidget(self.lbl_mec_page)
        row_mec_page.addWidget(self.slider_mec_step, 1)
        mlay.addLayout(row_mec_page)

        nav_row = QHBoxLayout()
        b_prev = QPushButton("◀ Anterior")
        b_prev.clicked.connect(self._mec_prev_step)
        self.btn_mec_play = QPushButton("▶ Auto")
        self.btn_mec_play.setCheckable(True)
        self.btn_mec_play.clicked.connect(self._toggle_mec_play)
        b_next = QPushButton("Siguiente ▶")
        b_next.clicked.connect(self._mec_next_step)
        b_sne = QPushButton("Tabla SN/E")
        b_sne.clicked.connect(self._mostrar_tabla_sne)
        nav_row.addWidget(b_prev)
        nav_row.addWidget(self.btn_mec_play)
        nav_row.addWidget(b_next)
        nav_row.addWidget(b_sne)
        mlay.addLayout(nav_row)

        self.txt_mec = QTextBrowser()
        self.txt_mec.setMaximumHeight(160)
        mlay.addWidget(self.txt_mec)
        self._mostrar_mecanismo(0)
        self.tab_mec_idx = tabs.addTab(tab_mec, "Mecanismos")

        # Tab 6: Isómeros (constitucionales, espaciales, conformacionales, tautomería)
        tab_iso = QWidget()
        ilay = QVBoxLayout(tab_iso)
        ilay.addWidget(self._sec("Análisis automático de isómeros (RDKit)"))
        self.txt_isomeros = QTextBrowser()
        ilay.addWidget(self.txt_isomeros, 1)
        row_iso_jmp = QHBoxLayout()
        b_iso_nw = QPushButton("Ver Newman")
        b_iso_nw.clicked.connect(lambda: self._ir_a_proyeccion("newman"))
        b_iso_fi = QPushButton("Ver Fischer")
        b_iso_fi.clicked.connect(lambda: self._ir_a_proyeccion("fischer"))
        b_iso_3d = QPushButton("Ver 3D")
        b_iso_3d.clicked.connect(lambda: self.right_tabs.setCurrentIndex(self.tab_3d_idx))
        row_iso_jmp.addWidget(b_iso_nw)
        row_iso_jmp.addWidget(b_iso_fi)
        row_iso_jmp.addWidget(b_iso_3d)
        ilay.addLayout(row_iso_jmp)
        tabs.addTab(tab_iso, "Isómeros")

        # Tab 7: Reacciones (Predictor interactivo + Retos aleatorios de síntesis)
        tab_rxn = QWidget()
        rxn_outer = QVBoxLayout(tab_rxn)
        rxn_outer.setContentsMargins(4, 4, 4, 4)
        sub_rxn = QTabWidget()

        # Sub-tab 7A: Predictor / Síntesis guiada
        t_pred = QWidget()
        play = QVBoxLayout(t_pred)
        b_use_canvas = QPushButton("Usar molécula actual del lienzo como sustrato")
        b_use_canvas.clicked.connect(self._usar_lienzo_en_reaccion)
        play.addWidget(b_use_canvas)

        form_rxn = QFormLayout()
        self.cmb_rxn_sub = QComboBox()
        for label, sm in SUSTRATOS_REACCION:
            self.cmb_rxn_sub.addItem(label, sm)
        self.cmb_rxn_reag = QComboBox()
        for key, label in REACTIVOS_REACCION:
            self.cmb_rxn_reag.addItem(label, key)
        form_rxn.addRow("Sustrato:", self.cmb_rxn_sub)
        form_rxn.addRow("+ Reactivo / Solv.:", self.cmb_rxn_reag)
        play.addLayout(form_rxn)

        b_react = QPushButton("→ Predecir reacción")
        b_react.setObjectName("accentBtn")
        b_react.clicked.connect(self._ejecutar_prediccion_reaccion)
        play.addWidget(b_react)

        self.rxn_scheme_widget = ReactionSchemeWidget(compact=False)
        play.addWidget(self.rxn_scheme_widget)

        self.txt_rxn_res = QTextBrowser()
        self.txt_rxn_res.setMinimumHeight(95)
        play.addWidget(self.txt_rxn_res, 1)

        row_rxn_act = QHBoxLayout()
        b_rxn_load = QPushButton("Cargar producto en lienzo")
        b_rxn_load.clicked.connect(self._cargar_producto_reaccion)
        b_rxn_mec = QPushButton("Ver mecanismo animado")
        b_rxn_mec.clicked.connect(self._abrir_mecanismo_de_reaccion)
        row_rxn_act.addWidget(b_rxn_load)
        row_rxn_act.addWidget(b_rxn_mec)
        play.addLayout(row_rxn_act)
        self._ejecutar_prediccion_reaccion()
        sub_rxn.addTab(t_pred, "Predictor")

        # Sub-tab 7B: Retos aleatorios de Síntesis (mecanismo + reactivos + nombre)
        tab_syn = QWidget()
        slay = QVBoxLayout(tab_syn)
        top_syn = QHBoxLayout()
        self.cmb_syn_diff = QComboBox()
        self.cmb_syn_diff.addItems(["Todas", "Básico", "Intermedio", "Avanzado"])
        b_syn_rand = QPushButton("🎲 Nuevo reto al azar")
        b_syn_rand.setObjectName("accentBtn")
        b_syn_rand.clicked.connect(self._nuevo_reto_sintesis)
        self.lbl_syn_score = QLabel("Aciertos: 0/0 · Racha: 0")
        top_syn.addWidget(self.cmb_syn_diff)
        top_syn.addWidget(b_syn_rand, 1)
        slay.addLayout(top_syn)
        slay.addWidget(self.lbl_syn_score)

        self.lbl_syn_card = QLabel()
        self.lbl_syn_card.setWordWrap(True)
        self.lbl_syn_card.setObjectName("chip")
        slay.addWidget(self.lbl_syn_card)

        row_syn_load = QHBoxLayout()
        b_load_sub = QPushButton("Ver sustrato en lienzo")
        b_load_sub.clicked.connect(lambda: self._cargar_smiles_sintesis("sustrato"))
        b_load_prod = QPushButton("Ver producto en lienzo")
        b_load_prod.clicked.connect(lambda: self._cargar_smiles_sintesis("producto"))
        row_syn_load.addWidget(b_load_sub)
        row_syn_load.addWidget(b_load_prod)
        slay.addLayout(row_syn_load)

        form_syn = QFormLayout()
        self.cmb_syn_mec = QComboBox()
        self.cmb_syn_reag = QComboBox()
        self.input_syn_name = QLineEdit()
        self.input_syn_name.setPlaceholderText("Ej. etanol, but-2-eno, acetofenona…")
        form_syn.addRow("1) Mecanismo:", self.cmb_syn_mec)
        form_syn.addRow("2) Reactivos:", self.cmb_syn_reag)
        form_syn.addRow("3) Nombre prod.:", self.input_syn_name)
        slay.addLayout(form_syn)

        row_syn_act = QHBoxLayout()
        b_syn_check = QPushButton("Calificar reto")
        b_syn_check.setObjectName("accentBtn")
        b_syn_check.clicked.connect(self._calificar_reto_sintesis)
        b_syn_hint = QPushButton("Pista")
        b_syn_hint.clicked.connect(self._mostrar_pista_sintesis)
        b_syn_mec = QPushButton("Ver mecanismo animado")
        b_syn_mec.clicked.connect(self._abrir_mecanismo_del_reto)
        row_syn_act.addWidget(b_syn_check)
        row_syn_act.addWidget(b_syn_hint)
        row_syn_act.addWidget(b_syn_mec)
        slay.addLayout(row_syn_act)

        self.txt_syn_fb = QTextBrowser()
        self.txt_syn_fb.setMaximumHeight(165)
        slay.addWidget(self.txt_syn_fb, 1)
        self._nuevo_reto_sintesis()
        sub_rxn.addTab(tab_syn, "Retos al azar")

        rxn_outer.addWidget(sub_rxn)
        tabs.addTab(tab_rxn, "Reacciones")

        # Tab 7: Vista oficial 2D RDKit + Exportaciones
        tab_rd = QWidget()
        rdlay = QVBoxLayout(tab_rd)
        if TIENE_SVG_WIDGET:
            self.svg_widget = QSvgWidget()
            self.svg_widget.setMinimumHeight(230)
            rdlay.addWidget(self.svg_widget)
        else:
            self.svg_widget = None
            rdlay.addWidget(QLabel("Vista previa SVG no disponible en esta compilación."))
        btn_row = QHBoxLayout()
        b_png = QPushButton("Exportar PNG")
        b_png.clicked.connect(self.exportar_png)
        b_svg = QPushButton("Exportar SVG")
        b_svg.clicked.connect(self.exportar_svg)
        b_mol = QPushButton("Exportar .mol")
        b_mol.clicked.connect(self.exportar_mol)
        btn_row.addWidget(b_png)
        btn_row.addWidget(b_svg)
        btn_row.addWidget(b_mol)
        rdlay.addLayout(btn_row)
        self.txt_smiles_out = QTextBrowser()
        self.txt_smiles_out.setMaximumHeight(110)
        rdlay.addWidget(self._sec("SMILES canónico / InChIKey"))
        rdlay.addWidget(self.txt_smiles_out)
        rdlay.addStretch()
        tabs.addTab(tab_rd, "2D RDKit")

        # Tab 8: Extras (pKa, Prioridad IUPAC, Reactivos, Ref. IR, Flashcards, Calculadoras)
        tab_ext = QWidget()
        elay = QVBoxLayout(tab_ext)
        elay.setContentsMargins(4, 4, 4, 4)
        sub_ext = QTabWidget()
        sub_ext.setUsesScrollButtons(True)

        # 8A: pKa
        t_pka = QWidget()
        lpka = QVBoxLayout(t_pka)
        tbl_pka = QTableWidget(len(TABLA_PKA), 3)
        tbl_pka.setHorizontalHeaderLabels(["Grupo", "Clase", "pKa"])
        tbl_pka.verticalHeader().setVisible(False)
        for i, (g, c, v) in enumerate(TABLA_PKA):
            tbl_pka.setItem(i, 0, QTableWidgetItem(g))
            tbl_pka.setItem(i, 1, QTableWidgetItem(c))
            tbl_pka.setItem(i, 2, QTableWidgetItem(v))
        tbl_pka.resizeColumnsToContents()
        tbl_pka.horizontalHeader().setStretchLastSection(True)
        lpka.addWidget(tbl_pka)
        sub_ext.addTab(t_pka, "pKa")

        # 8B: Prioridad IUPAC
        t_pri = QWidget()
        lpri = QVBoxLayout(t_pri)
        tbl_pri = QTableWidget(len(TABLA_PRIORIDAD_IUPAC), 4)
        tbl_pri.setHorizontalHeaderLabels(["#", "Grupo", "Sufijo", "Prefijo"])
        tbl_pri.verticalHeader().setVisible(False)
        for i, (num, grp, suf, pre) in enumerate(TABLA_PRIORIDAD_IUPAC):
            tbl_pri.setItem(i, 0, QTableWidgetItem(num))
            tbl_pri.setItem(i, 1, QTableWidgetItem(grp))
            tbl_pri.setItem(i, 2, QTableWidgetItem(suf))
            tbl_pri.setItem(i, 3, QTableWidgetItem(pre))
        tbl_pri.resizeColumnsToContents()
        tbl_pri.horizontalHeader().setStretchLastSection(True)
        lpri.addWidget(tbl_pri)
        sub_ext.addTab(t_pri, "IUPAC")

        # 8C: Reactivos clave
        t_reag = QWidget()
        lreag = QVBoxLayout(t_reag)
        tbl_reag = QTableWidget(len(TABLA_REACTIVOS), 3)
        tbl_reag.setHorizontalHeaderLabels(["Reactivo", "Tipo", "Función / Selectividad"])
        tbl_reag.verticalHeader().setVisible(False)
        for i, (rg, tp, fn) in enumerate(TABLA_REACTIVOS):
            tbl_reag.setItem(i, 0, QTableWidgetItem(rg))
            tbl_reag.setItem(i, 1, QTableWidgetItem(tp))
            tbl_reag.setItem(i, 2, QTableWidgetItem(fn))
        tbl_reag.resizeColumnsToContents()
        tbl_reag.horizontalHeader().setStretchLastSection(True)
        lreag.addWidget(tbl_reag)
        sub_ext.addTab(t_reag, "Reactivos")

        # 8D: Referencia IR
        t_ir = QWidget()
        lir = QVBoxLayout(t_ir)
        tbl_ir = QTableWidget(len(TABLA_IR_REF), 3)
        tbl_ir.setHorizontalHeaderLabels(["cm⁻¹", "Enlace", "Aspecto"])
        tbl_ir.verticalHeader().setVisible(False)
        for i, (wn, bd, asp) in enumerate(TABLA_IR_REF):
            tbl_ir.setItem(i, 0, QTableWidgetItem(wn))
            tbl_ir.setItem(i, 1, QTableWidgetItem(bd))
            tbl_ir.setItem(i, 2, QTableWidgetItem(asp))
        tbl_ir.resizeColumnsToContents()
        tbl_ir.horizontalHeader().setStretchLastSection(True)
        lir.addWidget(tbl_ir)
        sub_ext.addTab(t_ir, "Ref. IR")

        # 8E: Flashcards & Calculadoras (IDH, Estereoisómeros 2^n, Rendimiento %)
        t_calc = QWidget()
        lcalc = QVBoxLayout(t_calc)
        lcalc.addWidget(self._sec("Tarjeta de estudio"))
        self.lbl_flash = QLabel()
        self.lbl_flash.setWordWrap(True)
        self.lbl_flash.setMinimumHeight(70)
        self.lbl_flash.setObjectName("chip")
        f_btns = QHBoxLayout()
        b_flip = QPushButton("Voltear")
        b_flip.clicked.connect(self._flip_flashcard)
        b_next = QPushButton("Siguiente →")
        b_next.clicked.connect(self._next_flashcard)
        f_btns.addWidget(b_flip)
        f_btns.addWidget(b_next)
        lcalc.addWidget(self.lbl_flash)
        lcalc.addLayout(f_btns)
        self._render_flashcard()

        lcalc.addWidget(self._sec("Calculadora IDH (grados de insaturación)"))
        calc_row = QHBoxLayout()
        self.sp_c = QSpinBox(); self.sp_c.setPrefix("C:"); self.sp_c.setValue(10); self.sp_c.setMaximum(200)
        self.sp_h = QSpinBox(); self.sp_h.setPrefix("H:"); self.sp_h.setValue(14); self.sp_h.setMaximum(400)
        self.sp_n = QSpinBox(); self.sp_n.setPrefix("N:"); self.sp_n.setValue(0); self.sp_n.setMaximum(50)
        self.sp_x = QSpinBox(); self.sp_x.setPrefix("X:"); self.sp_x.setValue(0); self.sp_x.setMaximum(50)
        for w in (self.sp_c, self.sp_h, self.sp_n, self.sp_x):
            calc_row.addWidget(w)
        lcalc.addLayout(calc_row)
        calc_row2 = QHBoxLayout()
        b_calc = QPushButton("Calcular IDH")
        b_calc.clicked.connect(self._calc_idh)
        self.lbl_idh_res = QLabel("IDH = 4.0")
        self.lbl_idh_res.setStyleSheet("font-weight: 800;")
        calc_row2.addWidget(b_calc)
        calc_row2.addWidget(self.lbl_idh_res)
        calc_row2.addStretch()
        lcalc.addLayout(calc_row2)

        lcalc.addWidget(self._sec("Estereoisómeros máximos (2ⁿ)"))
        iso_row = QHBoxLayout()
        self.sp_quiral = QSpinBox(); self.sp_quiral.setPrefix("n quirales: "); self.sp_quiral.setRange(0, 12); self.sp_quiral.setValue(2)
        self.sp_quiral.valueChanged.connect(self._calc_estereo)
        self.lbl_iso_res = QLabel("2² = 4 estereoisómeros máx.")
        self.lbl_iso_res.setStyleSheet("font-weight: 700;")
        iso_row.addWidget(self.sp_quiral)
        iso_row.addWidget(self.lbl_iso_res, 1)
        lcalc.addLayout(iso_row)

        lcalc.addWidget(self._sec("Rendimiento porcentual (%)"))
        yld_row = QHBoxLayout()
        self.sp_real = QDoubleSpinBox(); self.sp_real.setPrefix("Real g: "); self.sp_real.setRange(0, 99999); self.sp_real.setValue(7.5)
        self.sp_teo = QDoubleSpinBox(); self.sp_teo.setPrefix("Teó. g: "); self.sp_teo.setRange(0.01, 99999); self.sp_teo.setValue(10.0)
        b_yld = QPushButton("Calcular %")
        b_yld.clicked.connect(self._calc_yield)
        self.lbl_yld_res = QLabel("75.0%")
        self.lbl_yld_res.setStyleSheet("font-weight: 800;")
        yld_row.addWidget(self.sp_real)
        yld_row.addWidget(self.sp_teo)
        yld_row.addWidget(b_yld)
        yld_row.addWidget(self.lbl_yld_res)
        lcalc.addLayout(yld_row)
        lcalc.addStretch()
        sub_ext.addTab(t_calc, "Estudio y Calc.")

        elay.addWidget(sub_ext)
        tabs.addTab(tab_ext, "Extras")
        lay.addWidget(tabs, 1)

        # Panel inferior derecho: Bot "Dudas" (solo visible cuando estás en modo Estudio)
        self.dudas_dock = QFrame()
        self.dudas_dock.setObjectName("nomenclatureCard")
        dud_lay = QVBoxLayout(self.dudas_dock)
        dud_lay.setContentsMargins(8, 6, 8, 6)
        dud_lay.setSpacing(5)
        dud_head = QHBoxLayout()
        lbl_dud_t = QLabel("💬 DUDAS (Bot offline + PDFs)")
        lbl_dud_t.setObjectName("sectionTitle")
        btn_pdfs = QPushButton("📚 PDFs")
        btn_pdfs.setToolTip("Agregar o revisar libros PDF (McMurry, Yurkanis, Cuaderno, Manual) para que el bot los cite")
        btn_pdfs.clicked.connect(self._abrir_biblioteca_pdfs)
        dud_head.addWidget(lbl_dud_t, 1)
        dud_head.addWidget(btn_pdfs)
        dud_lay.addLayout(dud_head)

        self.dudas_reply_box = QWidget()
        dr_lay = QVBoxLayout(self.dudas_reply_box)
        dr_lay.setContentsMargins(0, 0, 0, 0)
        dr_lay.setSpacing(4)
        self.txt_dudas_resp = QTextBrowser()
        self.txt_dudas_resp.setMaximumHeight(195)
        self.txt_dudas_resp.setOpenExternalLinks(True)
        dr_lay.addWidget(self.txt_dudas_resp)
        fb_row = QHBoxLayout()
        lbl_fb = QLabel("¿Te respondí la pregunta?")
        lbl_fb.setStyleSheet("font-weight: 700;")
        btn_fb_si = QPushButton("Sí")
        btn_fb_si.clicked.connect(self._dudas_feedback_si)
        btn_fb_no = QPushButton("No (diapositivas)")
        btn_fb_no.setObjectName("accentBtn")
        btn_fb_no.clicked.connect(self._dudas_feedback_no)
        btn_fb_web = QPushButton("Google ↗")
        btn_fb_web.setToolTip("Abrir esta consulta en Google en tu navegador (opcional)")
        btn_fb_web.clicked.connect(self._abrir_google_duda)
        fb_row.addWidget(lbl_fb, 1)
        fb_row.addWidget(btn_fb_si)
        fb_row.addWidget(btn_fb_no)
        fb_row.addWidget(btn_fb_web)
        dr_lay.addLayout(fb_row)
        self.dudas_reply_box.setVisible(False)
        dud_lay.addWidget(self.dudas_reply_box)

        inp_row = QHBoxLayout()
        self.input_dudas = QLineEdit()
        self.input_dudas.setPlaceholderText("Ej: k es un alcano y un alqueno · pq el fenol no usa FeBr₃")
        self.input_dudas.returnPressed.connect(self._preguntar_duda_bot)
        btn_dud_ask = QPushButton("Preguntar")
        btn_dud_ask.setObjectName("accentBtn")
        btn_dud_ask.clicked.connect(self._preguntar_duda_bot)
        inp_row.addWidget(self.input_dudas, 1)
        inp_row.addWidget(btn_dud_ask)
        dud_lay.addLayout(inp_row)

        self.dudas_dock.setVisible(False)
        lay.addWidget(self.dudas_dock)
        return card

    # ---------------- Menús y atajos de Windows ----------------
    def _construir_menus(self) -> None:
        mb = self.menuBar()
        m_arch = mb.addMenu("Archivo")
        self._add_action(m_arch, "Nuevo", "Ctrl+N", self.canvas.clear_canvas)
        self._add_action(m_arch, "Abrir .lqo…", "Ctrl+O", self.dialogo_abrir)
        self._add_action(m_arch, "Guardar .lqo", "Ctrl+S", self.dialogo_guardar)
        self._add_action(m_arch, "Guardar como…", "Ctrl+Shift+S", lambda: self.dialogo_guardar(guardar_como=True))
        m_arch.addSeparator()
        self._add_action(m_arch, "Importar .mol…", None, self.importar_mol)
        self._add_action(m_arch, "Exportar .mol…", None, self.exportar_mol)
        self._add_action(m_arch, "Exportar PNG…", None, self.exportar_png)
        self._add_action(m_arch, "Exportar SVG…", None, self.exportar_svg)
        m_arch.addSeparator()
        self._add_action(m_arch, "Salir", "Alt+F4", self.close)

        m_edit = mb.addMenu("Editar")
        self._add_action(m_edit, "Deshacer", "Ctrl+Z", self.canvas.undo)
        self._add_action(m_edit, "Rehacer", "Ctrl+Y", self.canvas.redo)
        self._add_action(m_edit, "Limpiar estructura 2D (RDKit)", None, self.canvas.clean_2d_rdkit)
        self._add_action(m_edit, "Rotar 30°", None, lambda: self.canvas.rotate_molecule(30))
        self._add_action(m_edit, "Espejo horizontal", None, lambda: self.canvas.mirror_molecule(True))
        self._add_action(m_edit, "Espejo vertical", None, lambda: self.canvas.mirror_molecule(False))
        self._add_action(m_edit, "Limpiar lienzo", None, self.canvas.clear_canvas)

        m_ver = mb.addMenu("Ver")
        self._add_action(m_ver, "Zoom +", "Ctrl++", lambda: self.canvas.adjust_zoom(1.15))
        self._add_action(m_ver, "Zoom −", "Ctrl+-", lambda: self.canvas.adjust_zoom(0.85))
        self._add_action(m_ver, "Centrar molécula", "Ctrl+0", self.canvas.center_view)
        self._add_action(m_ver, "Mostrar / ocultar cuadrícula", None, self._toggle_grid)
        self._add_action(m_ver, "Mostrar / ocultar H en carbonos", None, self._toggle_all_h)

        m_temas = mb.addMenu("Temas")
        for key, data in TEMAS_LQO.items():
            self._add_action(m_temas, data["nombre"], None, lambda _=False, k=key: self._aplicar_tema(k))
        m_temas.addSeparator()
        self._add_action(m_temas, "Personalizar tema…", None, self._abrir_tema_personalizado)

        m_herr = mb.addMenu("Herramientas")
        self._add_action(m_herr, "Consultar nombre IUPAC en PubChem", None, self._consultar_pubchem)
        self._add_action(m_herr, "Tabla periódica rápida…", None, self._open_periodic_table)

        m_ayuda = mb.addMenu("Ayuda")
        self._add_action(m_ayuda, "Atajos de teclado", None, self._mostrar_atajos)
        self._add_action(m_ayuda, "Acerca de LQO", None, self._mostrar_acerca)

    def _add_action(self, menu, text: str, shortcut: Optional[str], slot) -> None:
        act = QAction(text, self)
        if shortcut:
            act.setShortcut(QKeySequence(shortcut))
        act.triggered.connect(slot)
        menu.addAction(act)

    # ---------------- Helpers de UI ----------------
    def _sec(self, text: str) -> QLabel:
        lbl = QLabel(text)
        lbl.setObjectName("sectionTitle")
        return lbl

    def _make_tool_btn(self, label: str, checked: bool = False) -> QPushButton:
        b = QPushButton(label)
        b.setCheckable(True)
        b.setChecked(checked)
        self.tool_btn_group.addButton(b)
        return b

    def _set_tool(self, tool: str) -> None:
        self.canvas.tool = tool
        self.statusBar().showMessage(f"Herramienta activa: {tool}", 2500)

    def _set_element(self, symbol: str) -> None:
        self.canvas.active_element = symbol
        self.canvas.tool = "draw"
        self.statusBar().showMessage(f"Átomo seleccionado: {symbol}", 2500)

    def _set_bond(self, order: int, stereo: str) -> None:
        self.canvas.active_bond_order = order
        self.canvas.active_bond_stereo = stereo
        self.canvas.tool = "draw"
        self.statusBar().showMessage(f"Enlace activo: orden {order} {stereo}", 2500)

    def _set_ring(self, ring: str) -> None:
        self.canvas.active_ring = ring
        self.canvas.tool = "ring"
        self.statusBar().showMessage(f"Haz clic en el lienzo o sobre un átomo para añadir {ring}.", 3000)

    def _set_group(self, grp: str) -> None:
        self.canvas.active_group = grp
        self.canvas.tool = "group"
        self.statusBar().showMessage(f"Haz clic en el lienzo o sobre un átomo para añadir {grp}.", 3000)

    def _open_periodic_table(self) -> None:
        dlg = PeriodicTableDialog(self)
        if dlg.exec() and dlg.selected_symbol:
            self._set_element(dlg.selected_symbol)

    def _toggle_grid(self) -> None:
        self.canvas.show_grid = not self.canvas.show_grid
        self.canvas.update()

    def _toggle_all_h(self) -> None:
        self.canvas.show_all_h = not self.canvas.show_all_h
        self.canvas.update()

    # ---------------- Temas ----------------
    def _on_tema_combo(self, idx: int) -> None:
        key = self.cmb_tema.itemData(idx)
        if key:
            self._aplicar_tema(key)

    def _aplicar_tema(self, key: str) -> None:
        if key not in TEMAS_LQO:
            return
        self.theme_key = key
        self.tema_actual = dict(TEMAS_LQO[key])
        self.settings.setValue("theme_key", key)
        self.setStyleSheet(generar_qss(self.tema_actual, self.font_size))
        for w_name in ("canvas", "mol3d_widget", "newman_widget", "proj_widget", "spectra_widget", "mec_widget", "rxn_scheme_widget", "rxn_canvas_scheme", "study_slide_canvas"):
            w = getattr(self, w_name, None)
            if w is not None and hasattr(w, "set_theme"):
                w.set_theme(self.tema_actual)
        self.actualizar_analisis()

    def _abrir_tema_personalizado(self) -> None:
        dlg = CustomThemeDialog(self)
        if dlg.exec():
            self.tema_actual["accent"] = dlg.accent_hex
            self.tema_actual["accent_text"] = dlg.accent_hex
            self.custom_bg_path = dlg.bg_path
            self.font_size = dlg.spin_font.value()
            self.canvas.show_grid = dlg.chk_grid.isChecked()
            self.canvas.set_background_image(dlg.bg_path, dlg.slider_op.value() / 100.0)
            self.settings.setValue("custom_bg_path", dlg.bg_path or "")
            self.settings.setValue("bg_opacity", dlg.slider_op.value() / 100.0)
            self.settings.setValue("font_size", self.font_size)
            self.setStyleSheet(generar_qss(self.tema_actual, self.font_size))
            for w_name in ("canvas", "mol3d_widget", "newman_widget", "proj_widget", "spectra_widget", "mec_widget", "rxn_scheme_widget", "rxn_canvas_scheme", "study_slide_canvas"):
                w = getattr(self, w_name, None)
                if w is not None and hasattr(w, "set_theme"):
                    w.set_theme(self.tema_actual)

    # ---------------- Modos: Explora / Practica / Examen / Estudio ----------------
    def cambiar_modo(self, modo: str) -> None:
        self.modo = modo
        self._pista_visible = False
        self._respuesta_revelada = False
        for k, b in self.mode_buttons.items():
            b.setChecked(k == modo)
        en_estudio = (modo == "estudio")
        self.center_stack.setCurrentIndex(1 if en_estudio else 0)
        self.left_stack.setCurrentIndex(1 if (en_estudio and bool(self._study_family)) else 0)
        self.dudas_dock.setVisible(en_estudio)
        self.exam_box.setVisible(modo == "examen")
        self.btn_hint.setVisible(modo == "practica")
        self.btn_reveal.setVisible(modo == "practica")
        if not en_estudio:
            self.actualizar_analisis()

    def _toggle_pista(self) -> None:
        self._pista_visible = not self._pista_visible
        self.actualizar_analisis()

    def _reveal_answer(self) -> None:
        self._respuesta_revelada = True
        self.actualizar_analisis()

    def _nombre_es_actual(self) -> str:
        if self._last_curated:
            return str(self._last_curated["iupac"])
        if self._last_auto_name_es:
            return self._last_auto_name_es.capitalize()
        if self._last_summary and self._last_summary.valido:
            return formatear_formula_unicode(self._last_summary.formula)
        return "—"

    def _verificar_examen(self) -> None:
        if not self._last_summary or not self._last_summary.valido:
            return
        resp = self._normalizar_texto(self.input_exam.text())
        if not resp:
            return
        self.intentos_examen += 1
        correctas: set[str] = {self._normalizar_texto(self._last_summary.formula)}
        nombre_es = self._nombre_es_actual()
        if nombre_es and nombre_es != "—":
            correctas.add(self._normalizar_texto(nombre_es))
            # Permitir versión sin paréntesis ej. "tolueno" o "acetona"
            if "(" in nombre_es:
                base_n, extra_n = nombre_es.split("(", 1)
                correctas.add(self._normalizar_texto(base_n))
                correctas.add(self._normalizar_texto(extra_n.rstrip(")")))
        if self._last_curated:
            correctas.add(self._normalizar_texto(self._last_curated["iupac"]))
            correctas.add(self._normalizar_texto(self._last_curated["comun"]))
        # También aceptar equivalentes comunes inglés-español para compuestos básicos
        aliases_en = {
            "metano": "methane", "etano": "ethane", "propano": "propane", "butano": "butane",
            "eteno": "ethene", "propeno": "propene", "etino": "ethyne", "propino": "propyne",
            "benceno": "benzene", "fenol": "phenol", "tolueno": "toluene", "etanol": "ethanol",
            "metanol": "methanol", "acetona": "acetone", "anilina": "aniline",
        }
        for es_k, en_v in aliases_en.items():
            if es_k in correctas:
                correctas.add(en_v)
        if resp in correctas:
            self.aciertos_examen += 1
            self.statusBar().showMessage(f"¡Correcto! ({nombre_es})", 5000)
            self.lbl_comun.setText(f"✅ ¡Correcto! {nombre_es} ({formatear_formula_unicode(self._last_summary.formula)})")
        else:
            self.statusBar().showMessage(f"Incorrecto. Esperado: {nombre_es}", 6000)
            self.lbl_comun.setText(f"❌ Incorrecto. Nombre en español: {nombre_es} ({formatear_formula_unicode(self._last_summary.formula)})")
        self.lbl_exam_score.setText(f"{self.aciertos_examen} / {self.intentos_examen}")
        self.input_exam.clear()

    def _nueva_pregunta_mixta(self) -> None:
        pool = [q for q in PREGUNTAS_EXAMEN_MIXTO if self._mix_q_actual is None or q["enunciado"] != self._mix_q_actual["enunciado"]]
        q = random.choice(pool or PREGUNTAS_EXAMEN_MIXTO)
        self._mix_q_actual = q
        if q.get("smiles"):
            self.canvas.load_from_smiles(q["smiles"])
        self.exam_mix_frame.setVisible(True)
        self.lbl_mix_q.setText(f"[{q['tipo']}]  {q['enunciado']}")
        opciones = list(q["opciones"])
        random.shuffle(opciones)
        for i, btn in enumerate(self.mix_opt_btns):
            btn.setText(opciones[i])
            btn.setEnabled(True)
        self.lbl_mix_fb.setText("")

    def _responder_mixta(self, idx: int) -> None:
        if not self._mix_q_actual:
            return
        q = self._mix_q_actual
        elegida = self.mix_opt_btns[idx].text()
        self.intentos_examen += 1
        self._mix_total += 1
        if elegida == q["correcta"]:
            self.aciertos_examen += 1
            self._mix_score += 1
            self.lbl_mix_fb.setText(f"✅ ¡Correcto! {q['explicacion']}")
        else:
            self.lbl_mix_fb.setText(f"❌ Era: {q['correcta']}. {q['explicacion']}")
        for btn in self.mix_opt_btns:
            btn.setEnabled(False)
        self.lbl_exam_score.setText(f"{self.aciertos_examen} / {self.intentos_examen}")

    # ---------------- Módulo Estudio + Bot de Dudas offline ----------------
    def _seleccionar_familia_estudio(self, fam_key: str) -> None:
        fam = ESTUDIO_TEMAS.get(fam_key)
        if not fam:
            return
        self._study_family = fam_key
        self._study_slides_override = None
        self._study_anim_override = ""
        self.lbl_study_side_hdr.setText(fam["titulo"].upper())

        # Reconstruir tarjetas de temas en barra lateral izquierda
        while self.study_topics_lay.count() > 1:
            it = self.study_topics_lay.takeAt(1)
            w = it.widget()
            if w is not None:
                w.deleteLater()

        btn_home = QPushButton("← Elegir Alcanos / Alquenos / Alquinos")
        btn_home.clicked.connect(self._volver_a_familias_estudio)
        self.study_topics_lay.addWidget(btn_home)

        for tema in fam["temas"]:
            bt = QPushButton(f"{tema['titulo']}\n[{tema['badge']}]")
            bt.setStyleSheet(f"text-align: left; padding: 7px; border-left: 3px solid {fam['color']};")
            bt.setToolTip(tema["resumen"])
            bt.clicked.connect(lambda _=False, t=tema: self._abrir_tema_estudio(t))
            self.study_topics_lay.addWidget(bt)
        self.study_topics_lay.addStretch(1)

        self.left_stack.setCurrentIndex(1)
        self.study_inner_stack.setCurrentIndex(1)
        self._abrir_tema_estudio(fam["temas"][0])

    def _volver_a_familias_estudio(self) -> None:
        self._study_family = ""
        self._study_slides_override = None
        self.left_stack.setCurrentIndex(0)
        self.study_inner_stack.setCurrentIndex(0)

    def _abrir_tema_estudio(self, tema: dict[str, Any]) -> None:
        self._study_topic = tema
        self._study_slides_override = None
        self._study_anim_override = ""
        self._study_slide_idx = 0
        self.study_inner_stack.setCurrentIndex(1)
        self._render_estudio_slide()

    def _slides_activos(self) -> list[dict[str, Any]]:
        if self._study_slides_override is not None:
            return self._study_slides_override
        if self._study_topic:
            return list(self._study_topic.get("diapositivas", []))
        return []

    def _render_estudio_slide(self) -> None:
        slides = self._slides_activos()
        if not slides:
            return
        self._study_slide_idx = max(0, min(self._study_slide_idx, len(slides) - 1))
        sl = slides[self._study_slide_idx]
        if self._study_slides_override is not None:
            self.lbl_slide_topic.setText("Guía visual simplificada (refuerzo Dudas)")
            anim_t = self._study_anim_override or "alcano_nom"
            self.btn_study_open_mec.setVisible(False)
        else:
            self.lbl_slide_topic.setText(self._study_topic["titulo"] if self._study_topic else "Estudio")
            anim_t = sl.get("anim_tipo") or (self._study_topic.get("anim_tipo", "alcano_nom") if self._study_topic else "alcano_nom")
            self.btn_study_open_mec.setVisible(bool(self._study_topic and self._study_topic.get("mec_id")))
        self.lbl_slide_num.setText(f"{self._study_slide_idx + 1} / {len(slides)}")
        self.lbl_slide_heading.setText(sl.get("titulo", ""))
        self.txt_slide_body.setHtml(sl.get("cuerpo", ""))
        ej = sl.get("ejemplo", "")
        self.lbl_slide_example.setText(f"Ejemplo: {ej}" if ej else sl.get("solvente", ""))
        self.study_slide_canvas.set_content(anim_t, sl.get("reaccion", ""), sl.get("solvente", ""))

    def _estudio_prev_slide(self) -> None:
        slides = self._slides_activos()
        if slides:
            self._study_slide_idx = (self._study_slide_idx - 1) % len(slides)
            self._render_estudio_slide()

    def _estudio_next_slide(self) -> None:
        slides = self._slides_activos()
        if slides:
            self._study_slide_idx = (self._study_slide_idx + 1) % len(slides)
            self._render_estudio_slide()

    def _abrir_mecanismo_estudio(self) -> None:
        if not self._study_topic or not self._study_topic.get("mec_id"):
            return
        target = self._study_topic["mec_id"]
        for i, m in enumerate(self.mecanismos):
            if m.get("id") == target:
                self.cmb_mec.setCurrentIndex(i)
                self.right_tabs.setCurrentIndex(self.tab_mec_idx)
                return

    def _preguntar_duda_bot(self) -> None:
        q = self.input_dudas.text().strip()
        if not q:
            return
        datos_app = {
            "moleculas": MOLECULAS_CURADAS,
            "pka": TABLA_PKA,
            "reactivos": TABLA_REACTIVOS,
            "ir": TABLA_IR_REF,
            "mecanismos": MECANISMOS_GRAFICOS,
        }
        rep = responder_duda_bot(q, contexto_familia=self._study_family, datos_app=datos_app)
        self._last_bot_reply = rep
        sugs = rep.get("sugerencias") or []
        sug_html = ""
        if sugs:
            sug_html = "<br><br><span style='color:#94a3b8; font-size:11px;'>Prueba también: " + " · ".join(f"<i>{s}</i>" for s in sugs) + "</span>"
        self.txt_dudas_resp.setHtml(f"<b>{rep['titulo']}</b><br><br>{rep['respuesta_html']}{sug_html}")
        self.dudas_reply_box.setVisible(True)
        self.input_dudas.clear()

    def _abrir_google_duda(self) -> None:
        if self._last_bot_reply and self._last_bot_reply.get("consulta_google"):
            webbrowser.open(str(self._last_bot_reply["consulta_google"]))

    def _abrir_biblioteca_pdfs(self) -> None:
        dlg = QDialog(self)
        dlg.setWindowTitle("Biblioteca de PDFs — Guía del Bot Dudas")
        dlg.resize(540, 380)
        lay = QVBoxLayout(dlg)
        info_txt = QTextBrowser()
        lay.addWidget(info_txt, 1)

        def _refrescar() -> None:
            res = resumen_biblioteca_pdf()
            carpeta = res["carpeta"]
            archivos = res["archivos"]
            tiene_py = res["tiene_pypdf"]
            estado_py = "✅ pypdf listo" if tiene_py else "⚠️ Instala pypdf (pip install pypdf)"
            filas = ""
            if archivos:
                for a in archivos:
                    nota = f" — <span style='color:#f87171'>{a['error']}</span>" if a.get("error") else f" — <b>{a['paginas']}</b> págs. con texto"
                    filas += f"<li><code>{a['nombre']}</code>{nota}</li>"
                lista_html = f"<ul>{filas}</ul><p>Total buscable: <b>{res['total_paginas']}</b> páginas.</p>"
            else:
                sug_li = "".join(f"<li>{s['nombre']}</li>" for s in res.get("sugeridos", []))
                lista_html = (
                    "<p><i>Aún no hay PDFs en <code>libros_pdf/</code>.</i></p>"
                    f"<p>Puedes agregar aquí tus libros de referencia:</p><ul>{sug_li}</ul>"
                )
            info_txt.setHtml(
                f"<b>Carpeta local:</b> <code>{carpeta}</code><br>"
                f"<b>Motor PDF:</b> {estado_py}<br><br>"
                f"{lista_html}"
                "<p style='font-size:11px; opacity:0.8'>Cuando preguntas en <b>Dudas</b>, el bot corrige tu ortografía, "
                "responde con su base + datos de LQO y busca automáticamente citas por página dentro de tus PDFs.</p>"
            )

        btn_row = QHBoxLayout()
        btn_add = QPushButton("Agregar PDF(s)…")
        btn_add.setObjectName("accentBtn")
        btn_re = QPushButton("Re-indexar")
        btn_dir = QPushButton("Abrir carpeta")
        btn_close = QPushButton("Cerrar")

        def _agregar() -> None:
            rutas, _ = QFileDialog.getOpenFileNames(dlg, "Seleccionar libros PDF", "", "Archivos PDF (*.pdf)")
            if not rutas:
                return
            agregados = 0
            ultimo_msg = ""
            for r in rutas:
                ok, msg = agregar_pdf_a_biblioteca(r)
                ultimo_msg = msg
                if ok:
                    agregados += 1
            _refrescar()
            QMessageBox.information(dlg, "Biblioteca PDF", f"Se agregaron {agregados} archivo(s).\n{ultimo_msg}")

        def _reindexar() -> None:
            info = indexar_biblioteca_pdf(forzar=True)
            _refrescar()
            QMessageBox.information(dlg, "Índice actualizado", f"Páginas indexadas: {info['total_paginas']}")

        def _abrir_carpeta() -> None:
            carp_path = obtener_carpeta_pdfs(crear=True)
            try:
                carp_path.mkdir(parents=True, exist_ok=True)
                carp = str(carp_path.resolve())
                if not os.path.isdir(carp):
                    raise FileNotFoundError(carp)
                if os.name == "nt":
                    os.startfile(carp)  # type: ignore[attr-defined]
                else:
                    webbrowser.open(carp_path.resolve().as_uri())
            except Exception as exc:
                QMessageBox.information(
                    dlg,
                    "Carpeta libros_pdf",
                    f"No se pudo abrir automáticamente.\nRuta: {carp_path}\nDetalle: {exc}",
                )

        btn_add.clicked.connect(_agregar)
        btn_re.clicked.connect(_reindexar)
        btn_dir.clicked.connect(_abrir_carpeta)
        btn_close.clicked.connect(dlg.accept)
        btn_row.addWidget(btn_add)
        btn_row.addWidget(btn_re)
        btn_row.addWidget(btn_dir)
        btn_row.addStretch(1)
        btn_row.addWidget(btn_close)
        lay.addLayout(btn_row)
        _refrescar()
        dlg.exec()

    def _dudas_feedback_si(self) -> None:
        self.dudas_reply_box.setVisible(False)
        self._last_bot_reply = None

    def _dudas_feedback_no(self) -> None:
        if not self._last_bot_reply:
            return
        # Genera diapositivas didácticas visuales simplificadas en el centro
        self._study_slides_override = list(self._last_bot_reply.get("slides", []))
        self._study_anim_override = str(self._last_bot_reply.get("anim_tipo", "alcano_nom"))
        self._study_slide_idx = 0
        self.study_inner_stack.setCurrentIndex(1)
        self._render_estudio_slide()
        self.dudas_reply_box.setVisible(False)
        self.statusBar().showMessage("Diapositivas didácticas animadas generadas para explicar el tema.", 5000)

    # ---------------- Actualización química en vivo (RDKit) ----------------
    def _cargar_smiles_desde_barra(self) -> None:
        sm = self.input_smiles.text().strip()
        if sm:
            if not self.canvas.load_from_smiles(sm):
                QMessageBox.warning(self, "SMILES inválido", "No se pudo interpretar la cadena SMILES ingresada.")

    def actualizar_analisis(self) -> None:
        mol = self.canvas.to_rdkit_mol()
        res = analizar_mol(mol)
        self._last_summary = res
        curada = buscar_curada_por_smiles(res.smiles_canonico) if res.valido else None
        self._last_curated = curada
        auto_es = nombrar_iupac_es(mol) if res.valido else None
        subcadenas_es = describir_subcadenas_es(mol) if res.valido else []
        sub_line = f"\nSubcadenas: {' · '.join(subcadenas_es)}" if subcadenas_es else ""
        self._last_auto_name_es = auto_es

        if res.valido:
            f_uni = formatear_formula_unicode(res.formula)
            f_html = formatear_formula_html(res.formula)
            nombre_es = curada["iupac"] if curada else (auto_es.capitalize() if auto_es else f_html)
            self.canvas.set_badge(f"{f_uni} · {res.masa_molar} g/mol")
            if self.input_smiles.text().strip() != res.smiles_canonico and not self.input_smiles.hasFocus():
                self.input_smiles.setText(res.smiles_canonico)
            self.lbl_validacion.setText(f"✅ {res.mensaje}")
            self.lbl_status_chem.setText(f"{nombre_es if curada or auto_es else f_uni}  ·  {f_uni}  ·  {res.masa_molar} g/mol  ·  IDH {res.idh}")
            self.chip_formula.setText(f"Fórmula: <b>{f_html}</b>")
            self.chip_mass.setText(f"Masa: {res.masa_molar} g/mol")
            self.chip_idh.setText(f"IDH: {res.idh}")
            self.chip_rings.setText(f"Anillos: {res.anillos}{' (arom.)' if res.aromatico else ''}")
            self.chip_pol.setText(f"Don/Acep H: {res.donadores_h}/{res.aceptores_h}")

            if self.modo == "practica" and not self._respuesta_revelada:
                self.lbl_iupac.setText("Respuesta oculta (Modo Practica)")
                pista = curada["pista"] if curada else f"Fórmula {f_uni}: cuenta la cadena principal y el grupo funcional prioritario."
                self.lbl_comun.setText(f"💡 Pista: {pista}" if self._pista_visible else "Pulsa 'Mostrar pista' o 'Revelar respuesta'.")
            elif self.modo == "examen":
                self.lbl_iupac.setText("Modo Examen activo")
                self.lbl_comun.setText("Escribe el nombre en español (IUPAC o común) o la fórmula abajo, o pulsa 'Quiz mixto'.")
            elif curada:
                self.lbl_iupac.setText(curada["iupac"])
                self.lbl_comun.setText(f"Común: {curada['comun']}  ·  {curada['familia']}  ·  Eb.: {curada['ebullicion']}{sub_line}\n{curada['nota']}")
            elif auto_es:
                self.lbl_iupac.setText(auto_es.capitalize())
                self.lbl_comun.setText(f"Nombre IUPAC en español (cálculo local RDKit) · Fórmula: {f_uni}.{sub_line}")
            else:
                self.lbl_iupac.setText(f_html)
                self.lbl_comun.setText(f"Estructura compleja verificada con RDKit. Pulsa 'PubChem (ES)' para obtener y traducir el nombre oficial.{sub_line}")

            self.lbl_props.setText(
                f"Fórmula: {f_uni}\n"
                f"Masa molar: {res.masa_molar} g/mol\n"
                f"Masa exacta: {res.masa_exacta} u\n"
                f"Átomos pesados: {res.atomos_pesados} · Anillos: {res.anillos}\n"
                f"Donadores H: {res.donadores_h} · Aceptores H: {res.aceptores_h}\n"
                f"LogP (RDKit): {res.logp}"
            )
            grupos_txt = ", ".join(res.grupos) if res.grupos else "Ninguno destacado (alcano/simple)"
            quir_txt = ", ".join([f"C{i+1} ({r})" for i, r in res.centros_quirales]) if res.centros_quirales else "Sin centros quirales detectados"
            self.lbl_grupos.setText(f"Grupos: {grupos_txt}\nQuiralidad: {quir_txt}")
            self.txt_smiles_out.setPlainText(f"SMILES: {res.smiles_canonico}\nInChIKey: {res.inchi_key}")

            self.tbl_atomos.setRowCount(len(res.atomos))
            for row, a in enumerate(res.atomos):
                self.tbl_atomos.setItem(row, 0, QTableWidgetItem(str(a.idx)))
                self.tbl_atomos.setItem(row, 1, QTableWidgetItem(a.simbolo))
                self.tbl_atomos.setItem(row, 2, QTableWidgetItem(a.hibridacion))
                self.tbl_atomos.setItem(row, 3, QTableWidgetItem(str(a.hidrogenos)))
                self.tbl_atomos.setItem(row, 4, QTableWidgetItem(str(a.carga)))
            self.tbl_atomos.resizeColumnsToContents()

            if self.svg_widget is not None and mol is not None:
                try:
                    svg = renderizar_svg_rdkit(mol, oscuro=bool(self.tema_actual.get("dark", True)))
                    self.svg_widget.load(QByteArray(svg.encode("utf-8")))
                except Exception:
                    pass
            self.mol3d_widget.set_molecule(mol)
            self.spectra_widget.set_molecule(mol)
            self.lbl_sp_diag.setText(resumen_diagnostico_espectros(mol))
            self._refrescar_tabla_picos()
            self._actualizar_lista_newman(mol)
            self._autodetectar_proyecciones_silencioso(mol)
            self._actualizar_sugerencias_mecanismo(mol)
            self._actualizar_panel_isomeros(mol)
        else:
            self.mol3d_widget.set_molecule(None)
            self.spectra_widget.set_molecule(None)
            self.lbl_sp_diag.setText("Dibuja una estructura válida para detectar sus señales.")
            self._refrescar_tabla_picos()
            self._actualizar_lista_newman(None)
            self._actualizar_sugerencias_mecanismo(None)
            self.proj_widget.detected_fischer = None
            self.proj_widget.detected_sawhorse = None
            self.proj_widget.detected_haworth = None
            self.proj_widget.update()
            self.newman_widget.detected_title = ""
            self.newman_widget.chair_detected_title = ""
            self.newman_widget.update()
            self._actualizar_panel_isomeros(None)
            self.canvas.set_badge("Estructura incompleta")
            self.lbl_validacion.setText(f"⚠️ {res.mensaje}")
            self.lbl_status_chem.setText(res.mensaje)
            self.lbl_iupac.setText("—")
            self.lbl_comun.setText(res.mensaje)
            self.chip_formula.setText("Fórmula: —")
            self.chip_mass.setText("Masa: —")
            self.chip_idh.setText("IDH: —")
            self.chip_rings.setText("Anillos: —")
            self.chip_pol.setText("Don/Acep H: —")

    # ---------------- Controles 3D, Newman y Mecanismos Animados ----------------
    def _set_3d_style(self, mode: str) -> None:
        self.mol3d_widget.style_mode = mode
        self.mol3d_widget.update()

    def _toggle_3d_h(self) -> None:
        self.mol3d_widget.show_h = self.btn_3d_h.isChecked()
        self.mol3d_widget.update()

    def _toggle_3d_spin(self) -> None:
        self.mol3d_widget.auto_rotate = self.btn_3d_spin.isChecked()

    def _set_newman_angle(self, deg: int) -> None:
        self.newman_widget.angle_deg = float(deg)
        self.newman_widget.update()

    def _sync_newman_slider(self, deg: int) -> None:
        self.slider_nw.blockSignals(True)
        self.slider_nw.setValue(deg % 361)
        self.slider_nw.blockSignals(False)

    def _snap_newman(self, deg: int) -> None:
        self.newman_widget.chair_mode = False
        self.btn_nw_chair.setChecked(False)
        self.slider_nw.setValue(deg)
        self.newman_widget.angle_deg = float(deg)
        self.newman_widget.update()

    def _toggle_newman_anim(self) -> None:
        self.newman_widget.animating = self.btn_nw_anim.isChecked()

    def _toggle_newman_chair(self) -> None:
        activar = self.btn_nw_chair.isChecked()
        self.newman_widget.chair_mode = activar
        if activar:
            mol = self.canvas.to_rdkit_mol()
            ok, msg = self.newman_widget.detect_chair_from_mol(mol)
            if ok:
                self.statusBar().showMessage(f"Silla detectada del dibujo — {msg}", 4500)
        self.newman_widget.update()

    def _set_proj_mode(self, mode: str) -> None:
        self.proj_widget.set_mode(mode)
        self.cmb_fischer.setVisible(mode == "fischer")
        self.cmb_fi_bond.setVisible(mode == "caballete")

    def _set_spectrum_mode(self, mode: str) -> None:
        self.spectra_widget.set_mode(mode)
        self._refrescar_tabla_picos()

    def _actualizar_lista_newman(self, mol) -> None:
        bonds = list_newman_bonds(mol)
        for combo in (self.cmb_nw_bond, self.cmb_fi_bond):
            combo.blockSignals(True)
            combo.clear()
            if bonds:
                for b_idx, lbl in bonds:
                    combo.addItem(lbl, b_idx)
            else:
                combo.addItem("Sin enlace C(sp³)–C(sp³) acíclico", -1)
            combo.blockSignals(False)

    def _autodetectar_proyecciones_silencioso(self, mol) -> None:
        if mol is None:
            return
        if self.newman_widget.chair_mode:
            if not self.newman_widget.detect_chair_from_mol(mol)[0]:
                self.newman_widget.chair_detected_title = ""
                self.newman_widget.chair_sub_label = "CH₃"
                self.newman_widget.chair_extra_subs = []
                self.newman_widget.update()
        else:
            b_idx = self.cmb_nw_bond.currentData()
            if not self.newman_widget.detect_from_mol(mol, b_idx if isinstance(b_idx, int) and b_idx >= 0 else None)[0]:
                self.newman_widget.detected_title = ""
                self.newman_widget.update()
        if not self.proj_widget.detect_fischer_from_mol(mol)[0]:
            self.proj_widget.detected_fischer = None
        fb_idx = self.cmb_fi_bond.currentData()
        if not self.proj_widget.detect_caballete_from_mol(mol, fb_idx if isinstance(fb_idx, int) and fb_idx >= 0 else None)[0]:
            self.proj_widget.detected_sawhorse = None
        if not self.proj_widget.detect_haworth_from_mol(mol)[0]:
            self.proj_widget.detected_haworth = None
        self.proj_widget.update()

    def _detectar_newman(self) -> None:
        mol = self.canvas.to_rdkit_mol()
        if self.newman_widget.chair_mode:
            ok, msg = self.newman_widget.detect_chair_from_mol(mol)
            if ok:
                self.statusBar().showMessage(f"Silla actualizada — {msg}", 4500)
            else:
                QMessageBox.information(self, "Conformación Silla", msg)
            return
        b_idx = self.cmb_nw_bond.currentData()
        ok, msg = self.newman_widget.detect_from_mol(mol, b_idx if isinstance(b_idx, int) and b_idx >= 0 else None)
        if ok:
            self.btn_nw_chair.setChecked(False)
            self.statusBar().showMessage(f"Newman actualizado — {msg}", 4500)
        else:
            QMessageBox.information(self, "Proyección de Newman", msg)

    def _on_nw_bond_changed(self, _idx: int) -> None:
        b_idx = self.cmb_nw_bond.currentData()
        if isinstance(b_idx, int) and b_idx >= 0:
            self.newman_widget.detect_from_mol(self.canvas.to_rdkit_mol(), b_idx)

    def _on_fi_bond_changed(self, _idx: int) -> None:
        b_idx = self.cmb_fi_bond.currentData()
        if isinstance(b_idx, int) and b_idx >= 0:
            self.proj_widget.detect_caballete_from_mol(self.canvas.to_rdkit_mol(), b_idx)

    def _detectar_proyeccion(self) -> None:
        mol = self.canvas.to_rdkit_mol()
        b_idx = self.cmb_fi_bond.currentData()
        ok, msg = self.proj_widget.detect_current_mode(mol, b_idx if isinstance(b_idx, int) and b_idx >= 0 else None)
        if ok:
            self.statusBar().showMessage(msg, 4500)
        else:
            QMessageBox.information(self, f"Proyección ({self.proj_widget.mode.title()})", msg)

    def _actualizar_sugerencias_mecanismo(self, mol) -> None:
        self._mec_sug_list = sugerir_mecanismos_para_mol(mol)
        self._mec_sug_pos = 0
        if self._mec_sug_list:
            top = ", ".join(why.split(":")[0] if ":" in why else why for _, why in self._mec_sug_list[:2])
            self.lbl_mec_sug.setText(f"Sugeridos del dibujo ({len(self._mec_sug_list)}): {top} · pulsa 'Sugerir del dibujo' para recorrerlos.")
        else:
            self.lbl_mec_sug.setText("Dibuja una estructura válida para sugerir mecanismos.")

    def _sugerir_mecanismo_dibujo(self) -> None:
        mol = self.canvas.to_rdkit_mol()
        if not self._mec_sug_list:
            self._actualizar_sugerencias_mecanismo(mol)
        if not self._mec_sug_list:
            QMessageBox.information(self, "Mecanismos", "Primero dibuja una estructura válida en el lienzo.")
            return
        mid, why = self._mec_sug_list[self._mec_sug_pos % len(self._mec_sug_list)]
        self._mec_sug_pos = (self._mec_sug_pos + 1) % len(self._mec_sug_list)
        for i, m in enumerate(self.mecanismos):
            if m.get("id") == mid:
                self.cmb_mec.setCurrentIndex(i)
                self.statusBar().showMessage(f"Mecanismo sugerido: {why}", 5000)
                return

    def _detectar_espectros(self) -> None:
        mol = self.canvas.to_rdkit_mol()
        self.spectra_widget.set_molecule(mol)
        diag = resumen_diagnostico_espectros(mol)
        self.lbl_sp_diag.setText(diag)
        self._refrescar_tabla_picos()
        self.statusBar().showMessage(diag, 4500)

    def _actualizar_panel_isomeros(self, mol) -> None:
        info = analizar_isomeros(mol)
        if not info.get("valido"):
            self.txt_isomeros.setHtml(f"<i>{info.get('resumen', '')}</i>")
            return
        def _li(items):
            return "".join(f"<li>{x}</li>" for x in items)
        self.txt_isomeros.setHtml(
            f"<p><b>Resumen:</b> {info['resumen']}</p>"
            f"<p><b>1. Isómeros constitucionales (estructurales):</b></p><ul>{_li(info['constitucionales'])}</ul>"
            f"<p><b>2. Isómeros espaciales (estereoisómeros R/S, E/Z, cis/trans):</b></p><ul>{_li(info['espaciales'])}</ul>"
            f"<p><b>3. Isómeros conformacionales (Newman / Silla):</b></p><ul>{_li(info['conformacionales'])}</ul>"
            f"<p><b>4. Tautomería:</b></p><ul>{_li(info['tautomeria'])}</ul>"
        )

    def _ir_a_proyeccion(self, cual: str) -> None:
        self.right_tabs.setCurrentIndex(self.tab_proj_idx)
        if cual == "newman":
            self.sub_proj.setCurrentIndex(self.tab_nw_idx)
        else:
            self.sub_proj.setCurrentIndex(self.tab_fi_idx)
            self._set_proj_mode("fischer")

    def _usar_lienzo_en_reaccion(self) -> None:
        if not self._last_summary or not self._last_summary.valido:
            QMessageBox.information(self, "Reacciones", "Primero dibuja una estructura válida en el lienzo.")
            return
        sm = self._last_summary.smiles_canonico
        nombre = self._nombre_es_actual()
        etq = f"[Lienzo] {nombre}"
        idx = self.cmb_rxn_sub.findData(sm)
        if idx >= 0:
            self.cmb_rxn_sub.setCurrentIndex(idx)
        else:
            self.cmb_rxn_sub.insertItem(0, etq, sm)
            self.cmb_rxn_sub.setCurrentIndex(0)
        self._ejecutar_prediccion_reaccion()

    def _ejecutar_prediccion_reaccion(self) -> None:
        sub_sm = self.cmb_rxn_sub.currentData() or ""
        reag_k = self.cmb_rxn_reag.currentData() or ""
        res = predecir_reaccion(sub_sm, reag_k)
        sustrato_nom = self.cmb_rxn_sub.currentText().replace("[Lienzo] ", "")
        res["sustrato_nombre"] = sustrato_nom
        self._last_rxn_result = res
        self.rxn_scheme_widget.set_reaction(res)
        estado = "ℹ️ Sin reacción directa" if res.get("sin_reaccion") else "✅ Reacción prevista"
        self.txt_rxn_res.setHtml(
            f"<p><b>{estado}</b> — {res.get('mecanismo', '—')}</p>"
            f"<p><b>Reactante:</b> {sustrato_nom}<br>"
            f"<b>Reactivo (sobre flecha):</b> {res.get('reactivo_arriba', '—')}<br>"
            f"<b>Solvente / condiciones (bajo flecha):</b> {res.get('solvente_abajo', '—')} · {res.get('condiciones', '')}<br>"
            f"<b>Producto:</b> {res.get('producto_nombre', '—')}<br>"
            f"<b>Subproducto(s):</b> {res.get('subproductos', '—')}</p>"
            f"<p><b>Explicación:</b> {res.get('explicacion', '')}</p>"
        )

    def _cargar_producto_reaccion(self) -> None:
        if self._last_rxn_result and self._last_rxn_result.get("producto_smiles"):
            self.rxn_canvas_scheme.set_reaction(self._last_rxn_result)
            self.rxn_banner_frame.setVisible(True)
            self.canvas.load_from_smiles(self._last_rxn_result["producto_smiles"])
            self.statusBar().showMessage(
                f"Reacción cargada: {self._last_rxn_result.get('sustrato_nombre', '')} → "
                f"{self._last_rxn_result.get('producto_nombre', '')} ({self._last_rxn_result.get('solvente_abajo', '')})",
                6000,
            )

    def _abrir_mecanismo_de_reaccion(self) -> None:
        if not self._last_rxn_result:
            return
        target_id = self._last_rxn_result.get("mec_id")
        if not target_id:
            QMessageBox.information(self, "Mecanismo", "Esta combinación no tiene un mecanismo animado asociado (ej. solvente inerte o incompatible).")
            return
        for i, m in enumerate(self.mecanismos):
            if m.get("id") == target_id:
                self.cmb_mec.setCurrentIndex(i)
                self.right_tabs.setCurrentIndex(self.tab_mec_idx)
                return

    def _refrescar_tabla_picos(self) -> None:
        md = self.spectra_widget.mode
        peaks = self.spectra_widget.data.get(md, [])
        self.tbl_peaks.setRowCount(len(peaks))
        for r, pk in enumerate(peaks):
            if md == "ir":
                pos = f"{pk['x']} cm⁻¹"
                det = pk.get("desc", "")
            elif md == "hnmr":
                pos = f"{pk['x']:.2f} ppm"
                det = f"{pk.get('mult', '')} · {pk.get('h', 1)}H"
            elif md == "cnmr":
                pos = f"{pk['x']:.1f} ppm"
                det = f"Int. rel. {int(pk.get('int', 0.5) * 100)}%"
            elif md == "ms":
                pos = f"m/z {pk['x']}"
                det = f"Abund. {int(pk.get('int', 0) * 100)}%"
            else:
                pos = f"{pk['x']} nm"
                det = pk.get("desc", "")
            self.tbl_peaks.setItem(r, 0, QTableWidgetItem(pos))
            self.tbl_peaks.setItem(r, 1, QTableWidgetItem(str(pk.get("lbl", ""))))
            self.tbl_peaks.setItem(r, 2, QTableWidgetItem(det))
        self.tbl_peaks.resizeColumnsToContents()

    def _exportar_espectro_png(self) -> None:
        ruta, _ = QFileDialog.getSaveFileName(self, "Exportar espectro PNG", f"espectro_{self.spectra_widget.mode}.png", "Imagen PNG (*.png)")
        if ruta and self.spectra_widget.export_png(ruta):
            self.statusBar().showMessage(f"Espectro exportado: {Path(ruta).name}", 4000)

    # ---------------- Retos aleatorios de Síntesis ----------------
    def _normalizar_texto(self, txt: str) -> str:
        sin_acentos = "".join(c for c in unicodedata.normalize("NFD", txt.lower().strip()) if unicodedata.category(c) != "Mn")
        return sin_acentos.replace("  ", " ")

    def _nuevo_reto_sintesis(self) -> None:
        filtro = self.cmb_syn_diff.currentText()
        pool = [r for r in RETOS_SINTESIS if filtro == "Todas" or r["dificultad"] == filtro]
        if not pool:
            pool = list(RETOS_SINTESIS)
        candidatos = [r for r in pool if self._syn_actual is None or r["id"] != self._syn_actual["id"]]
        reto = random.choice(candidatos or pool)
        self._syn_actual = reto
        self.lbl_syn_card.setText(
            f"[{reto['dificultad']}] {reto['titulo']}\n"
            f"Sustrato: {reto['sustrato_nombre']}  ({reto['sustrato_smiles']})\n"
            f"Objetivo: sintetizar un producto de fórmula/estructura cargable abajo →"
        )
        self.cmb_syn_mec.clear()
        ops_mec = list(reto["opciones_mecanismo"])
        random.shuffle(ops_mec)
        self.cmb_syn_mec.addItems(ops_mec)

        self.cmb_syn_reag.clear()
        ops_rg = list(reto["opciones_reactivos"])
        random.shuffle(ops_rg)
        self.cmb_syn_reag.addItems(ops_rg)

        self.input_syn_name.clear()
        self.txt_syn_fb.setHtml(
            "<i>Elige el mecanismo, los reactivos y escribe el nombre del producto esperado. "
            "Puedes cargar el sustrato o el producto en el lienzo para ver su 3D y espectros.</i>"
        )

    def _cargar_smiles_sintesis(self, cual: str) -> None:
        if not self._syn_actual:
            return
        sm = self._syn_actual["sustrato_smiles"] if cual == "sustrato" else self._syn_actual["producto_smiles"]
        self.canvas.load_from_smiles(sm)

    def _mostrar_pista_sintesis(self) -> None:
        if self._syn_actual:
            self.txt_syn_fb.setHtml(f"<b>Pista:</b> {self._syn_actual['pista']}")

    def _calificar_reto_sintesis(self) -> None:
        if not self._syn_actual:
            return
        r = self._syn_actual
        ok_mec = self.cmb_syn_mec.currentText() == r["mecanismo_correcto"]
        ok_rg = self.cmb_syn_reag.currentText() == r["reactivos_correctos"]
        resp_nom = self._normalizar_texto(self.input_syn_name.text())
        aceptados = {self._normalizar_texto(x) for x in r["nombres_aceptados"]}
        ok_nom = bool(resp_nom) and resp_nom in aceptados

        self.syn_total += 1
        todo_ok = ok_mec and ok_rg and ok_nom
        if todo_ok:
            self.syn_score += 1
            self.syn_streak += 1
        else:
            self.syn_streak = 0
        self.lbl_syn_score.setText(f"Aciertos: {self.syn_score}/{self.syn_total} · Racha: {self.syn_streak}")

        m_ic = "✅" if ok_mec else "❌"
        r_ic = "✅" if ok_rg else "❌"
        n_ic = "✅" if ok_nom else "❌"
        self.txt_syn_fb.setHtml(
            f"<p><b>{'¡Excelente, síntesis perfecta!' if todo_ok else 'Revisa tus respuestas:'}</b></p>"
            f"<p>{m_ic} <b>Mecanismo:</b> {r['mecanismo_correcto']}<br>"
            f"{r_ic} <b>Reactivos:</b> {r['reactivos_correctos']}<br>"
            f"{n_ic} <b>Producto:</b> {r['producto_nombre']}</p>"
            f"<p><b>Explicación:</b> {r['explicacion']}</p>"
        )

    def _abrir_mecanismo_del_reto(self) -> None:
        if not self._syn_actual:
            return
        target_id = self._syn_actual.get("mec_id")
        for i, m in enumerate(self.mecanismos):
            if m.get("id") == target_id:
                self.cmb_mec.setCurrentIndex(i)
                self.right_tabs.setCurrentIndex(self.tab_mec_idx)
                return

    def _calc_estereo(self, n: int) -> None:
        self.lbl_iso_res.setText(f"2^{n} = {2 ** n} estereoisómeros máx.")

    def _calc_yield(self) -> None:
        teo = self.sp_teo.value()
        pct = (self.sp_real.value() / teo) * 100.0 if teo > 0 else 0.0
        self.lbl_yld_res.setText(f"{pct:.1f}%")

    def _on_mec_changed(self, idx: int) -> None:
        self.mec_step_idx = 0
        self._mostrar_mecanismo(idx)

    def _mec_prev_step(self) -> None:
        idx = self.cmb_mec.currentIndex()
        if 0 <= idx < len(self.mecanismos):
            pasos = self.mecanismos[idx].get("pasos", [])
            if pasos:
                self.mec_step_idx = (self.mec_step_idx - 1) % len(pasos)
                self._mostrar_mecanismo(idx)

    def _mec_next_step(self) -> None:
        idx = self.cmb_mec.currentIndex()
        if 0 <= idx < len(self.mecanismos):
            pasos = self.mecanismos[idx].get("pasos", [])
            if pasos:
                self.mec_step_idx = (self.mec_step_idx + 1) % len(pasos)
                self._mostrar_mecanismo(idx)

    def _toggle_mec_play(self) -> None:
        if self.btn_mec_play.isChecked():
            self._mec_auto_timer.start()
        else:
            self._mec_auto_timer.stop()

    def _on_mec_slider_changed(self, val: int) -> None:
        idx = self.cmb_mec.currentIndex()
        if 0 <= idx < len(self.mecanismos):
            self.mec_step_idx = val
            self._mostrar_mecanismo(idx)

    def _mostrar_mecanismo(self, idx: int) -> None:
        if 0 <= idx < len(self.mecanismos):
            m = self.mecanismos[idx]
            pasos = m.get("pasos", [])
            step_html = ""
            if pasos and isinstance(pasos[0], dict):
                self.mec_step_idx = max(0, min(self.mec_step_idx, len(pasos) - 1))
                st = pasos[self.mec_step_idx]
                self.mec_widget.set_step(st)
                self.slider_mec_step.blockSignals(True)
                self.slider_mec_step.setRange(0, max(0, len(pasos) - 1))
                self.slider_mec_step.setValue(self.mec_step_idx)
                self.slider_mec_step.blockSignals(False)
                rol = st.get("rol", "")
                rol_txt = f" · {rol}" if rol else ""
                self.lbl_mec_page.setText(f"Página {self.mec_step_idx + 1} / {len(pasos)}{rol_txt}")
                step_html = (
                    f"<p style='margin:4px 0'><b>Paso {self.mec_step_idx + 1}/{len(pasos)}: "
                    f"{st.get('titulo', '')}</b>"
                    f"{(' <i>[' + rol + ']</i>') if rol else ''}<br>{st.get('texto', '')}</p>"
                )
            else:
                self.mec_widget.set_step({})
                self.slider_mec_step.blockSignals(True)
                self.slider_mec_step.setRange(0, 0)
                self.slider_mec_step.setValue(0)
                self.slider_mec_step.blockSignals(False)
                self.lbl_mec_page.setText("Página 1 / 1")
                step_html = "<p>" + "<br>".join(str(p) for p in pasos) + "</p>"
            self.txt_mec.setHtml(
                f"<b>{m.get('nombre', '')}</b>"
                f"{step_html}"
                f"<p style='margin:2px 0'><b>Cinética:</b> {m.get('cinetica', '—')} · "
                f"<b>Estéreo:</b> {m.get('estereo', '—')}</p>"
                f"<p style='margin:2px 0'><b>Condiciones:</b> {m.get('condiciones', '—')}</p>"
                f"<p style='margin:2px 0'><b>Ejemplo:</b> <code>{m.get('ejemplo', '')}</code></p>"
            )

    def _mostrar_tabla_sne(self) -> None:
        dlg = QDialog(self)
        dlg.setWindowTitle("Tabla comparativa rápida: SN1 vs SN2 vs E1 vs E2")
        dlg.resize(620, 260)
        lay = QVBoxLayout(dlg)
        tbl = QTableWidget(4, 5)
        tbl.setHorizontalHeaderLabels(["Sustrato", "Nu⁻ débil / prótico", "Nu⁻ fuerte / aprótico", "Base fuerte pequeña", "Base voluminosa"])
        filas = [
            ("Metílico (CH₃–X)", "No reacciona", "SN2", "SN2", "SN2"),
            ("Primario (1°)", "Muy lenta", "SN2", "SN2 (E2 con Δ)", "E2 (Hofmann)"),
            ("Secundario (2°)", "SN1 / E1 (lenta)", "SN2", "E2 (Zaitsev)", "E2 (Hofmann)"),
            ("Terciario (3°)", "SN1 / E1", "E2 (no SN2)", "E2 (Zaitsev)", "E2 (Hofmann)"),
        ]
        for r, vals in enumerate(filas):
            for c, v in enumerate(vals):
                tbl.setItem(r, c, QTableWidgetItem(v))
        tbl.resizeColumnsToContents()
        tbl.horizontalHeader().setStretchLastSection(True)
        lay.addWidget(tbl)
        dlg.exec()

    def _render_flashcard(self) -> None:
        q, a = FLASHCARDS[self.flash_idx]
        self.lbl_flash.setText(f"Respuesta: {a}" if self.flash_show_back else f"Pregunta ({self.flash_idx+1}/{len(FLASHCARDS)}): {q}")

    def _flip_flashcard(self) -> None:
        self.flash_show_back = not self.flash_show_back
        self._render_flashcard()

    def _next_flashcard(self) -> None:
        self.flash_idx = (self.flash_idx + 1) % len(FLASHCARDS)
        self.flash_show_back = False
        self._render_flashcard()

    def _calc_idh(self) -> None:
        idh = calcular_idh_desde_formula(self.sp_c.value(), self.sp_h.value(), self.sp_n.value(), self.sp_x.value())
        self.lbl_idh_res.setText(f"IDH = {idh:.1f}")

    # ---------------- PubChem & Archivos ----------------
    def _consultar_pubchem(self) -> None:
        if not self._last_summary or not self._last_summary.valido:
            QMessageBox.information(self, "PubChem", "Primero dibuja una estructura válida.")
            return
        nombre_es, nombre_en, err = consultar_pubchem_es(self._last_summary.smiles_canonico)
        if err:
            QMessageBox.warning(self, "PubChem (en línea)", err)
        else:
            local_es = self._nombre_es_actual()
            QMessageBox.information(
                self,
                "PubChem IUPAC (Español)",
                f"Español: {nombre_es.capitalize()}\n"
                f"Inglés (PubChem): {nombre_en}\n"
                f"Cálculo local LQO: {local_es}",
            )

    def dialogo_abrir(self) -> None:
        ruta, _ = QFileDialog.getOpenFileName(self, "Abrir proyecto LQO", "", "Proyectos LQO (*.lqo)")
        if ruta:
            self.abrir_lqo(Path(ruta))

    def abrir_lqo(self, ruta: Path) -> None:
        try:
            datos = json.loads(ruta.read_text(encoding="utf-8"))
            if "atoms" in datos:
                self.canvas.load_dict(datos)
            elif datos.get("smiles"):
                self.canvas.load_from_smiles(datos["smiles"])
            self.archivo_actual = ruta
            self.statusBar().showMessage(f"Abierto: {ruta.name}", 4000)
        except Exception as exc:
            QMessageBox.warning(self, "Error al abrir", f"No se pudo leer {ruta.name}: {exc}")

    def dialogo_guardar(self, guardar_como: bool = False) -> None:
        ruta = None if guardar_como else self.archivo_actual
        if ruta is None:
            sel, _ = QFileDialog.getSaveFileName(self, "Guardar proyecto LQO", "molecula.lqo", "Proyectos LQO (*.lqo)")
            if not sel:
                return
            ruta = Path(sel)
        datos = {
            "app": "LQO",
            "version": 2,
            "smiles": self._last_summary.smiles_canonico if self._last_summary else "",
            **self.canvas.to_dict(),
        }
        ruta.write_text(json.dumps(datos, indent=2, ensure_ascii=False), encoding="utf-8")
        self.archivo_actual = ruta
        self.statusBar().showMessage(f"Guardado: {ruta.name}", 4000)

    def importar_mol(self) -> None:
        ruta, _ = QFileDialog.getOpenFileName(self, "Importar archivo .mol", "", "MDL Molfile (*.mol)")
        if ruta:
            mol = importar_mol_file(ruta)
            if mol is not None:
                self.canvas.load_from_rdkit_mol(mol)
            else:
                QMessageBox.warning(self, "Error .mol", "No se pudo leer el archivo .mol.")

    def exportar_mol(self) -> None:
        mol = self.canvas.to_rdkit_mol()
        if mol is None:
            return
        ruta, _ = QFileDialog.getSaveFileName(self, "Exportar .mol", "molecula.mol", "MDL Molfile (*.mol)")
        if ruta:
            try:
                exportar_mol_file(mol, ruta)
                self.statusBar().showMessage(f"Exportado: {Path(ruta).name}", 4000)
            except Exception as exc:
                QMessageBox.warning(self, "Error al exportar .mol", str(exc))

    def exportar_png(self) -> None:
        ruta, _ = QFileDialog.getSaveFileName(self, "Exportar PNG", "estructura.png", "Imagen PNG (*.png)")
        if ruta and self.canvas.export_png(ruta):
            self.statusBar().showMessage(f"PNG exportado: {Path(ruta).name}", 4000)

    def exportar_svg(self) -> None:
        ruta, _ = QFileDialog.getSaveFileName(self, "Exportar SVG", "estructura.svg", "Gráfico SVG (*.svg)")
        if ruta:
            if self.canvas.export_svg(ruta):
                self.statusBar().showMessage(f"SVG exportado: {Path(ruta).name}", 4000)
            else:
                QMessageBox.warning(self, "SVG", "Exportación SVG no disponible en este entorno.")

    def _mostrar_atajos(self) -> None:
        QMessageBox.information(
            self,
            "Atajos de Windows",
            "Ctrl+N: Nuevo lienzo\nCtrl+O: Abrir .lqo\nCtrl+S: Guardar .lqo\n"
            "Ctrl+Shift+S: Guardar como\nCtrl+Z / Ctrl+Y: Deshacer / Rehacer\n"
            "Supr: Borrar átomo seleccionado\nRueda del ratón: Zoom\nClic derecho/medio + arrastrar: Mover vista",
        )

    def _mostrar_acerca(self) -> None:
        QMessageBox.information(
            self,
            "Acerca de LQO",
            "LQO - Little- Química Orgánica\nESIQIE · IPN\n\n"
            "Software gratuito, didáctico y en español.\n"
            "Motor químico: RDKit (sin datos inventados por IA).\n"
            "Creado por: kevin ramirez",
        )

    def closeEvent(self, event) -> None:
        for attr in ("_mec_auto_timer",):
            t = getattr(self, attr, None)
            if t is not None:
                t.stop()
        for w_name in ("mec_widget", "mol3d_widget", "newman_widget", "study_slide_canvas"):
            w = getattr(self, w_name, None)
            if w is not None and hasattr(w, "_timer"):
                w._timer.stop()
        super().closeEvent(event)
