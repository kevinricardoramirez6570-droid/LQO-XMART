"""
LQO - Little- Química Orgánica (Windows 10/11, versión todo-en-uno de 1 solo archivo)
ESIQIE · IPN · Creado por: Kevin Ricardo Ramírez
Tecnologías: Python 3.11+, PySide6, RDKit, Pillow.
Sin registro · 100% gratuito · Offline-first (solo PubChem usa internet).
"""
import copy
import ctypes
import difflib
import html as _html
import json
import math
import os
import random
import re
import shutil
import sys
import unicodedata
import webbrowser
from collections import deque
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional
from urllib.parse import quote_plus

try:
    from pypdf import PdfReader as _PdfReader
    TIENE_PYPDF = True
except Exception:
    _PdfReader = None
    TIENE_PYPDF = False

import requests
from PySide6.QtCore import (
    QByteArray, QEasingCurve, QPointF, QPropertyAnimation,
    QRect, QRectF, QSettings, Qt, QTimer, Signal,
)
from PySide6.QtGui import (
    QAction, QBrush, QColor, QFont, QFontMetricsF, QIcon, QKeySequence,
    QLinearGradient, QPainter, QPainterPath, QPen, QPixmap,
    QPolygonF, QRadialGradient,
)
from PySide6.QtWidgets import (
    QApplication, QButtonGroup, QCheckBox, QColorDialog, QComboBox, QDialog,
    QDoubleSpinBox, QFileDialog, QFormLayout, QFrame, QGridLayout,
    QHBoxLayout, QLabel, QLineEdit, QMainWindow, QMessageBox,
    QPushButton, QScrollArea, QSizePolicy, QSlider, QSpinBox, QSplitter,
    QStackedWidget, QStatusBar, QTableWidget, QTableWidgetItem, QTabWidget,
    QTextBrowser, QVBoxLayout, QWidget,
)
from rdkit import Chem
from rdkit.Chem import AllChem, Descriptors, Draw, rdMolDescriptors


def cargar_mecanismos_extra(carpeta: Path) -> list[dict[str, Any]]:
    """Permite añadir mecanismos extra con archivos .json en lqo/data/mechanisms/."""
    resultados: list[dict[str, Any]] = []
    if not carpeta.exists():
        return resultados
    for archivo in sorted(carpeta.glob("*.json")):
        try:
            contenido = json.loads(archivo.read_text(encoding="utf-8"))
            if isinstance(contenido, list):
                resultados.extend(contenido)
            elif isinstance(contenido, dict):
                resultados.append(contenido)
        except Exception as exc:
            print(f"Aviso: se omitió {archivo.name} ({exc})")
    return resultados


# ==================== 1. TEMAS VISUALES ====================

"""12 temas visuales modernos para LQO en PySide6 (clásicos, pastel y metálicos)."""
from typing import Any

TEMAS_LQO: dict[str, dict[str, Any]] = {
    "pizarron": {
        "nombre": "Pizarrón oscuro",
        "bg": "#0e1a19", "panel": "#132422", "panel2": "#182e2c", "canvas": "#122120",
        "grid": "#213c39", "border": "#284945", "text": "#ecfdf5", "muted": "#94b5b0",
        "accent": "#10b981", "accent_text": "#6ee7b7", "bond": "#e6f2ef", "dark": True,
    },
    "laboratorio": {
        "nombre": "Laboratorio claro",
        "bg": "#f1f5f9", "panel": "#ffffff", "panel2": "#f8fafc", "canvas": "#fdfefe",
        "grid": "#e2e8f0", "border": "#cbd5e1", "text": "#0f172a", "muted": "#475569",
        "accent": "#0284c7", "accent_text": "#0369a1", "bond": "#0f172a", "dark": False,
    },
    "neon": {
        "nombre": "Neón oscuro",
        "bg": "#090414", "panel": "#120926", "panel2": "#1a0e36", "canvas": "#07040e",
        "grid": "#24134a", "border": "#3b1d70", "text": "#f3e8ff", "muted": "#b497d6",
        "accent": "#22c55e", "accent_text": "#4ade80", "bond": "#f0fdf4", "dark": True,
    },
    "cuaderno": {
        "nombre": "Papel de cuaderno",
        "bg": "#f5f0e1", "panel": "#fffdf7", "panel2": "#faf5e6", "canvas": "#fffdf6",
        "grid": "#d8e3e0", "border": "#d6ccb4", "text": "#1f2937", "muted": "#5b6470",
        "accent": "#0f766e", "accent_text": "#0f766e", "bond": "#1f2937", "dark": False,
    },
    "cristal": {
        "nombre": "Cristal pastel",
        "bg": "#eef2ff", "panel": "#ffffff", "panel2": "#f5f7ff", "canvas": "#f8fafc",
        "grid": "#e0e7ff", "border": "#c7d2fe", "text": "#1e1b4b", "muted": "#4f46e5",
        "accent": "#6366f1", "accent_text": "#4338ca", "bond": "#1e1b4b", "dark": False,
    },
    "rosa": {
        "nombre": "Rosa pastel",
        "bg": "#fdf2f8", "panel": "#ffffff", "panel2": "#fff5fa", "canvas": "#fff8fb",
        "grid": "#fce7f3", "border": "#f9a8d4", "text": "#500724", "muted": "#9d174d",
        "accent": "#db2777", "accent_text": "#be185d", "bond": "#4a0422", "dark": False,
    },
    "beige-metalico": {
        "nombre": "Beige metálico",
        "bg": "#18120e", "panel": "#231b15", "panel2": "#2c221a", "canvas": "#1e1712",
        "grid": "#382b22", "border": "#523d2e", "text": "#f5ebe1", "muted": "#cbb29c",
        "accent": "#c08552", "accent_text": "#e2b88f", "bond": "#f5ebe1", "dark": True,
    },
    "azul-metalico": {
        "nombre": "Azul metálico",
        "bg": "#060d18", "panel": "#0b1729", "panel2": "#10213a", "canvas": "#081221",
        "grid": "#173054", "border": "#214375", "text": "#e0f2fe", "muted": "#7dd3fc",
        "accent": "#38bdf8", "accent_text": "#7dd3fc", "bond": "#e0f2fe", "dark": True,
    },
    "rojo-carmesi": {
        "nombre": "Rojo carmesí",
        "bg": "#110408", "panel": "#1d080f", "panel2": "#280b15", "canvas": "#16060b",
        "grid": "#3a101e", "border": "#58162c", "text": "#fff1f2", "muted": "#fda4af",
        "accent": "#fb7185", "accent_text": "#fda4af", "bond": "#ffe4e6", "dark": True,
    },
    "verde-jade": {
        "nombre": "Verde jade",
        "bg": "#04100e", "panel": "#081d1a", "panel2": "#0d2925", "canvas": "#061412",
        "grid": "#133d36", "border": "#1b544b", "text": "#ecfdf5", "muted": "#6ee7b7",
        "accent": "#34d399", "accent_text": "#6ee7b7", "bond": "#ecfdf5", "dark": True,
    },
    "negro-metalico": {
        "nombre": "Negro metálico",
        "bg": "#07080a", "panel": "#101216", "panel2": "#171a20", "canvas": "#0b0c0f",
        "grid": "#1f232b", "border": "#2e3440", "text": "#f3f4f6", "muted": "#9ca3af",
        "accent": "#10b981", "accent_text": "#34d399", "bond": "#f3f4f6", "dark": True,
    },
    "blanco-metalico": {
        "nombre": "Blanco metálico",
        "bg": "#e5e7eb", "panel": "#f9fafb", "panel2": "#f3f4f6", "canvas": "#fdfdfe",
        "grid": "#e2e8f0", "border": "#cbd5e1", "text": "#111827", "muted": "#4b5563",
        "accent": "#475569", "accent_text": "#334155", "bond": "#111827", "dark": False,
    },
}


def generar_qss(tema: dict[str, Any], font_size: int = 10) -> str:
    """Genera la hoja de estilo QSS moderna y legible para toda la app."""
    return f"""
    QMainWindow, QWidget {{
        background-color: {tema['bg']};
        color: {tema['text']};
        font-family: "Segoe UI", "Inter", sans-serif;
        font-size: {font_size}pt;
    }}
    QMenuBar {{
        background-color: {tema['panel']};
        color: {tema['text']};
        border-bottom: 1px solid {tema['border']};
        padding: 2px 6px;
    }}
    QMenuBar::item {{
        background: transparent;
        padding: 5px 10px;
        border-radius: 6px;
    }}
    QMenuBar::item:selected {{
        background-color: {tema['accent']};
        color: #ffffff;
    }}
    QMenu {{
        background-color: {tema['panel']};
        color: {tema['text']};
        border: 1px solid {tema['border']};
        padding: 4px;
    }}
    QMenu::item {{
        padding: 6px 20px 6px 12px;
        border-radius: 5px;
    }}
    QMenu::item:selected {{
        background-color: {tema['accent']};
        color: #ffffff;
    }}
    QFrame#panelCard, QFrame#headerBar, QFrame#nomenclatureCard {{
        background-color: {tema['panel']};
        border: 1px solid {tema['border']};
        border-radius: 12px;
    }}
    QFrame#headerBar {{
        border-radius: 0px;
        border-top: none;
        border-left: none;
        border-right: none;
    }}
    QScrollArea {{
        background: transparent;
        border: none;
    }}
    QPushButton {{
        background-color: {tema['panel2']};
        color: {tema['text']};
        border: 1px solid {tema['border']};
        border-radius: 7px;
        padding: 4px 7px;
        font-weight: 600;
    }}
    QPushButton:hover {{
        border-color: {tema['accent']};
        background-color: {tema['panel']};
    }}
    QPushButton:checked, QPushButton#accentBtn {{
        background-color: {tema['accent']};
        color: #ffffff;
        border-color: {tema['accent']};
    }}
    QLineEdit, QComboBox, QSpinBox, QTextEdit {{
        background-color: {tema['panel2']};
        color: {tema['text']};
        border: 1px solid {tema['border']};
        border-radius: 7px;
        padding: 4px 6px;
        selection-background-color: {tema['accent']};
    }}
    QLineEdit:focus, QComboBox:focus {{
        border: 1px solid {tema['accent']};
    }}
    QComboBox QAbstractItemView {{
        background-color: {tema['panel']};
        color: {tema['text']};
        selection-background-color: {tema['accent']};
        border: 1px solid {tema['border']};
    }}
    QTabWidget::pane {{
        background-color: {tema['panel']};
        border: 1px solid {tema['border']};
        border-radius: 10px;
        top: -1px;
    }}
    QTabBar::tab {{
        background-color: {tema['panel2']};
        color: {tema['muted']};
        border: 1px solid {tema['border']};
        border-bottom: none;
        padding: 5px 8px;
        border-top-left-radius: 7px;
        border-top-right-radius: 7px;
        margin-right: 1px;
        font-weight: 600;
    }}
    QTabBar::tab:selected {{
        background-color: {tema['panel']};
        color: {tema['accent_text']};
        border-color: {tema['accent']};
    }}
    QTableWidget {{
        background-color: {tema['panel2']};
        color: {tema['text']};
        gridline-color: {tema['border']};
        border: 1px solid {tema['border']};
        border-radius: 8px;
    }}
    QHeaderView::section {{
        background-color: {tema['panel']};
        color: {tema['muted']};
        border: none;
        border-bottom: 1px solid {tema['border']};
        padding: 5px;
        font-weight: 700;
    }}
    QStatusBar {{
        background-color: {tema['panel']};
        color: {tema['text']};
        border-top: 1px solid {tema['border']};
        padding: 2px 8px;
    }}
    QLabel#sectionTitle {{
        color: {tema['muted']};
        font-size: {max(font_size - 2, 7)}pt;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.6px;
    }}
    QLabel#iupacTitle {{
        color: {tema['text']};
        font-size: {font_size + 7}pt;
        font-weight: 800;
    }}
    QLabel#chip {{
        background-color: {tema['panel2']};
        border: 1px solid {tema['border']};
        border-radius: 7px;
        padding: 3px 8px;
        font-weight: 600;
    }}
    QScrollBar:vertical {{
        background: transparent;
        width: 8px;
        margin: 2px;
    }}
    QScrollBar::handle:vertical {{
        background: {tema['border']};
        border-radius: 4px;
        min-height: 24px;
    }}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
        height: 0px;
    }}
    """

# ==================== 2. MOTOR QUÍMICO RDKIT ====================

"""Núcleo químico real basado en RDKit (sin inventar datos con IA)."""
from dataclasses import dataclass, field
from typing import Optional
import requests
from rdkit import Chem
from rdkit.Chem import AllChem, Descriptors, Draw, rdMolDescriptors

try:
    from rdkit.Chem import inchi as rd_inchi
    TIENE_INCHI = True
except Exception:
    TIENE_INCHI = False

try:
    from rdkit.Chem.Draw import rdMolDraw2D
    TIENE_DRAW2D = True
except Exception:
    rdMolDraw2D = None
    TIENE_DRAW2D = False


# Patrones SMARTS verificados para identificar grupos funcionales reales (sin IA)
PATRONES_GRUPOS: list[tuple[str, str, str]] = [
    ("Ácido carboxílico", "[CX3](=O)[OX2H1]", "-COOH"),
    ("Éster", "[#6][CX3](=O)[OX2H0][#6]", "-COO-"),
    ("Amida", "[NX3][CX3](=[OX1])[#6]", "-CONH-"),
    ("Aldehído", "[CX3H1](=O)[#6,#1]", "-CHO"),
    ("Cetona", "[#6][CX3](=O)[#6]", "C=O"),
    ("Nitrilo", "[NX1]#[CX2]", "-CN"),
    ("Nitro", "[$([NX3](=O)=O),$([NX3+](=O)[O-])][!#8]", "-NO2"),
    ("Ácido sulfónico", "[SX4](=O)(=O)[OX2H1]", "-SO3H"),
    ("Alcohol", "[OX2H][CX4;!$(C([OX2H])[O,S,#7,#15])]", "-OH"),
    ("Fenol", "[OX2H][cX3]:[c]", "Ar-OH"),
    ("Amina", "[NX3;H2,H1;!$(NC=O)]", "-NH2/-NH-"),
    ("Éter", "[OD2]([#6])[#6]", "-O-"),
    ("Tiol", "[SX2H]", "-SH"),
    ("Haluro de alquilo/arilo", "[#6][F,Cl,Br,I]", "-X"),
    ("Alqueno", "[CX3]=[CX3]", "C=C"),
    ("Alquino", "[CX2]#[CX2]", "C≡C"),
    ("Anillo aromático", "a1aaaaa1", "Ar"),
]


@dataclass
class AtomReport:
    idx: int
    simbolo: str
    hibridacion: str
    hidrogenos: int
    carga: int
    aromatico: bool


@dataclass
class ChemSummary:
    valido: bool
    formula: str
    masa_molar: float
    masa_exacta: float
    smiles_canonico: str
    inchi_key: str
    idh: float
    anillos: int
    aromatico: bool
    atomos_pesados: int
    donadores_h: int
    aceptores_h: int
    logp: float
    grupos: list[str] = field(default_factory=list)
    centros_quirales: list[tuple[int, str]] = field(default_factory=list)
    atomos: list[AtomReport] = field(default_factory=list)
    advertencias: list[str] = field(default_factory=list)
    mensaje: str = ""


def _contar_formula(mol: Chem.Mol) -> dict[str, int]:
    conteo: dict[str, int] = {}
    mol_h = Chem.AddHs(mol)
    for a in mol_h.GetAtoms():
        s = a.GetSymbol()
        conteo[s] = conteo.get(s, 0) + 1
    return conteo


def calcular_idh_desde_formula(c: int, h: int, n: int = 0, x: int = 0) -> float:
    return (2 * c + 2 + n - h - x) / 2.0


def calcular_idh_mol(mol: Chem.Mol) -> float:
    conteo = _contar_formula(mol)
    c = conteo.get("C", 0)
    h = conteo.get("H", 0)
    n = conteo.get("N", 0) + conteo.get("P", 0)
    x = conteo.get("F", 0) + conteo.get("Cl", 0) + conteo.get("Br", 0) + conteo.get("I", 0)
    return round(calcular_idh_desde_formula(c, h, n, x), 1)


def _detectar_grupos(mol: Chem.Mol) -> list[str]:
    encontrados: list[str] = []
    for nombre, smarts, etiqueta in PATRONES_GRUPOS:
        patron = Chem.MolFromSmarts(smarts)
        if patron is not None and mol.HasSubstructMatch(patron):
            encontrados.append(f"{nombre} ({etiqueta})")
    return encontrados


def analizar_mol(mol: Optional[Chem.Mol]) -> ChemSummary:
    """Valida un objeto RDKit Mol (sin borrar lo que dibujó el usuario)."""
    if mol is None or mol.GetNumAtoms() == 0:
        return ChemSummary(
            valido=False, formula="—", masa_molar=0.0, masa_exacta=0.0,
            smiles_canonico="", inchi_key="—", idh=0.0, anillos=0,
            aromatico=False, atomos_pesados=0, donadores_h=0, aceptores_h=0,
            logp=0.0, mensaje="Lienzo vacío. Dibuja átomos, enlaces o elige un ejemplo.",
        )

    copia = Chem.Mol(mol)
    advertencias: list[str] = []
    problemas = Chem.DetectChemistryProblems(copia)
    if problemas:
        for p in problemas:
            advertencias.append(f"RDKit: {p.Message()}")
        return ChemSummary(
            valido=False, formula="—", masa_molar=0.0, masa_exacta=0.0,
            smiles_canonico=Chem.MolToSmiles(copia, canonical=False),
            inchi_key="—", idh=0.0, anillos=0, aromatico=False,
            atomos_pesados=copia.GetNumAtoms(), donadores_h=0, aceptores_h=0,
            logp=0.0, advertencias=advertencias,
            mensaje=advertencias[0],
        )

    try:
        Chem.SanitizeMol(copia)
    except Exception as exc:
        msg = f"Error de valencia/estructura: {exc}"
        return ChemSummary(
            valido=False, formula="—", masa_molar=0.0, masa_exacta=0.0,
            smiles_canonico="", inchi_key="—", idh=0.0, anillos=0,
            aromatico=False, atomos_pesados=copia.GetNumAtoms(), donadores_h=0,
            aceptores_h=0, logp=0.0, advertencias=[msg], mensaje=msg,
        )

    try:
        Chem.AssignStereochemistry(copia, cleanIt=True, force=True)
        quirales = Chem.FindMolChiralCenters(copia, includeUnassigned=True)
    except Exception:
        quirales = []

    inchi_key = "—"
    if TIENE_INCHI:
        try:
            inchi_key = rd_inchi.MolToInchiKey(copia)
        except Exception:
            inchi_key = "—"

    anillos = copia.GetRingInfo().NumRings()
    aromatico = any(a.GetIsAromatic() for a in copia.GetAtoms())
    atomos_info = [
        AtomReport(
            idx=a.GetIdx() + 1,
            simbolo=a.GetSymbol(),
            hibridacion=str(a.GetHybridization()).replace("UNSPECIFIED", "—"),
            hidrogenos=a.GetTotalNumHs(),
            carga=a.GetFormalCharge(),
            aromatico=a.GetIsAromatic(),
        )
        for a in copia.GetAtoms()
    ]

    return ChemSummary(
        valido=True,
        formula=rdMolDescriptors.CalcMolFormula(copia),
        masa_molar=round(Descriptors.MolWt(copia), 2),
        masa_exacta=round(Descriptors.ExactMolWt(copia), 4),
        smiles_canonico=Chem.MolToSmiles(copia, canonical=True, isomericSmiles=True),
        inchi_key=inchi_key,
        idh=calcular_idh_mol(copia),
        anillos=anillos,
        aromatico=aromatico,
        atomos_pesados=copia.GetNumHeavyAtoms(),
        donadores_h=rdMolDescriptors.CalcNumHBD(copia),
        aceptores_h=rdMolDescriptors.CalcNumHBA(copia),
        logp=round(Descriptors.MolLogP(copia), 2),
        grupos=_detectar_grupos(copia),
        centros_quirales=quirales,
        atomos=atomos_info,
        advertencias=advertencias,
        mensaje=f"Estructura válida verificada con RDKit ({copia.GetNumHeavyAtoms()} átomos pesados).",
    )


def analizar_smiles(smiles: str) -> ChemSummary:
    if not smiles.strip():
        return analizar_mol(None)
    mol = Chem.MolFromSmiles(smiles.strip(), sanitize=False)
    if mol is None:
        return ChemSummary(
            valido=False, formula="—", masa_molar=0.0, masa_exacta=0.0,
            smiles_canonico=smiles, inchi_key="—", idh=0.0, anillos=0,
            aromatico=False, atomos_pesados=0, donadores_h=0, aceptores_h=0,
            logp=0.0, advertencias=["SMILES inválido."],
            mensaje="No se pudo interpretar la cadena SMILES.",
        )
    return analizar_mol(mol)


def generar_coords_2d(smiles: str) -> Optional[Chem.Mol]:
    """Devuelve una molécula RDKit con coordenadas 2D limpias para dibujar en el lienzo."""
    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        return None
    AllChem.Compute2DCoords(mol)
    return mol


def renderizar_svg_rdkit(mol: Chem.Mol, ancho: int = 380, alto: int = 240, oscuro: bool = True) -> str:
    """Genera un SVG nítido con RDKit para la vista previa oficial."""
    if not TIENE_DRAW2D or rdMolDraw2D is None:
        return ""
    copia = Chem.Mol(mol)
    try:
        Chem.SanitizeMol(copia)
        AllChem.Compute2DCoords(copia)
    except Exception:
        pass
    drawer = rdMolDraw2D.MolDraw2DSVG(ancho, alto)
    opts = drawer.drawOptions()
    opts.addStereoAnnotation = True
    if oscuro:
        try:
            opts.setBackgroundColour((0.06, 0.09, 0.12, 1.0))
            opts.updateAtomPalette({
                6: (0.92, 0.96, 0.95),
                7: (0.38, 0.65, 0.98),
                8: (0.97, 0.44, 0.44),
                9: (0.52, 0.94, 0.67),
                15: (0.98, 0.57, 0.24),
                16: (0.98, 0.80, 0.08),
                17: (0.29, 0.87, 0.50),
                35: (0.85, 0.47, 0.16),
                53: (0.75, 0.52, 0.99),
            })
        except Exception:
            pass
    drawer.DrawMolecule(copia)
    drawer.FinishDrawing()
    return drawer.GetDrawingText()


def consultar_pubchem_por_smiles(smiles: str, timeout: float = 5.0) -> tuple[Optional[str], Optional[str]]:
    """Consulta opcional en línea del nombre IUPAC en PubChem. Falla claro si no hay internet."""
    try:
        url = (
            "https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/smiles/"
            f"{requests.utils.quote(smiles, safe='')}/property/IUPACName/JSON"
        )
        r = requests.get(url, timeout=timeout)
        if r.status_code != 200:
            return None, f"PubChem no encontró el compuesto (HTTP {r.status_code})."
        data = r.json()
        nombre = data["PropertyTable"]["Properties"][0].get("IUPACName")
        return nombre, None
    except requests.RequestException:
        return None, "Sin conexión a internet: la consulta a PubChem requiere red."


def exportar_mol_file(mol: Chem.Mol, ruta_salida: str) -> None:
    copia = Chem.Mol(mol)
    Chem.SanitizeMol(copia)
    if copia.GetNumConformers() == 0:
        AllChem.Compute2DCoords(copia)
    Chem.MolToMolFile(copia, ruta_salida)


def importar_mol_file(ruta: str) -> Optional[Chem.Mol]:
    return Chem.MolFromMolFile(ruta, sanitize=False)


_SUB_MAP = str.maketrans("0123456789", "₀₁₂₃₄₅₆₇₈₉")


def formatear_formula_unicode(formula: str) -> str:
    """Convierte 'C10H14O' -> 'C₁₀H₁₄O' respetando coeficientes iniciales (ej. '2 H2O' -> '2 H₂O')."""
    if not formula or formula == "—":
        return formula
    out: list[str] = []
    prev_was_elem = False
    for ch in formula:
        if ch.isdigit() and prev_was_elem:
            out.append(ch.translate(_SUB_MAP))
        else:
            out.append(ch)
            if ch.isalpha():
                prev_was_elem = True
            elif ch in (" ", "+", "→", "−", "("):
                prev_was_elem = False
    return "".join(out)


def formatear_formula_html(formula: str) -> str:
    """Convierte 'C10H14O' -> 'C<sub>10</sub>H<sub>14</sub>O' para QLabel / QTextBrowser."""
    if not formula or formula == "—":
        return formula
    res: list[str] = []
    i = 0
    prev_was_elem = False
    while i < len(formula):
        ch = formula[i]
        if ch.isdigit() and prev_was_elem:
            j = i
            while j < len(formula) and formula[j].isdigit():
                j += 1
            res.append(f"<sub>{formula[i:j]}</sub>")
            i = j
            continue
        res.append(ch)
        if ch.isalpha():
            prev_was_elem = True
        elif ch in (" ", "+", "→", "−", "("):
            prev_was_elem = False
        i += 1
    return "".join(res)


def analizar_isomeros(mol: Optional[Chem.Mol]) -> dict[str, object]:
    """Determina de forma determinista con RDKit todos los tipos de isómeros posibles."""
    if mol is None or mol.GetNumAtoms() == 0:
        return {
            "valido": False, "n_quirales": 0, "max_estereo": 0, "n_ez": 0,
            "constitucionales": [], "espaciales": [], "conformacionales": [],
            "tautomeria": [], "resumen": "Dibuja una estructura válida para analizar sus isómeros.",
        }
    try:
        m = Chem.Mol(mol)
        Chem.SanitizeMol(m)
    except Exception:
        return {
            "valido": False, "n_quirales": 0, "max_estereo": 0, "n_ez": 0,
            "constitucionales": [], "espaciales": [], "conformacionales": [],
            "tautomeria": [], "resumen": "Estructura aún incompleta (revisa valencias).",
        }

    formula = rdMolDescriptors.CalcMolFormula(m)
    conteo = _contar_formula(m)
    c_cnt = conteo.get("C", 0)
    o_cnt = conteo.get("O", 0)
    n_cnt = conteo.get("N", 0)
    has_sm = lambda sm: m.HasSubstructMatch(Chem.MolFromSmarts(sm))

    # 1. Isómeros constitucionales (estructurales)
    constitucionales: list[str] = []
    if c_cnt >= 4:
        constitucionales.append("De cadena: es posible reorganizar el esqueleto carbonado (ramificaciones).")
    if c_cnt >= 3 and (has_sm("[OH,Cl,Br,F,I,NH2]") or has_sm("[CX3]=[CX3]") or has_sm("[CX2]#[CX2]")):
        constitucionales.append("De posición: el grupo funcional o insaturación puede ubicarse en otro carbono.")
    if has_sm("[OX2H][CX4]") and c_cnt >= 2:
        constitucionales.append("De función (Alcohol ↔ Éter): misma fórmula molecular, distinto grupo funcional.")
    if has_sm("[CX3](=O)") and c_cnt >= 3:
        constitucionales.append("De función (Aldehído ↔ Cetona): comparten la fórmula CₙH₂ₙO (o equivalente).")
    if has_sm("[CX3](=O)[OX2H1]") and c_cnt >= 2:
        constitucionales.append("De función (Ácido carboxílico ↔ Éster): isómeros funcionales clásicos.")
    if has_sm("c1ccccc1") and len([a for a in m.GetAtoms() if a.GetIsAromatic() and any(nb.GetSymbol() != "C" or not nb.GetIsAromatic() for nb in a.GetNeighbors())]) >= 2:
        constitucionales.append("De posición aromática: isómeros orto (1,2), meta (1,3) y para (1,4).")
    if not constitucionales:
        constitucionales.append(f"Con fórmula {formatear_formula_unicode(formula)} hay conectividad muy limitada para isómeros estructurales.")

    # 2. Isómeros espaciales (estereoisómeros: ópticos R/S y geométricos E/Z o cis/trans)
    espaciales: list[str] = []
    try:
        quirales = Chem.FindMolChiralCenters(m, includeUnassigned=True, useLegacyImplementation=False)
    except Exception:
        quirales = []
    n_q = len(quirales)

    # Dobles enlaces capaces de E/Z (cada C sp² con 2 sustituyentes distintos)
    n_ez = 0
    ri = m.GetRingInfo()
    for b in m.GetBonds():
        if b.GetBondType() == Chem.BondType.DOUBLE and not b.IsInRing():
            a1, a2 = b.GetBeginAtom(), b.GetEndAtom()
            if a1.GetSymbol() == "C" and a2.GetSymbol() == "C":
                # Aproximación determinista con rangos canónicos de sus vecinos (incluyendo H implícitos)
                ranks = list(Chem.CanonicalRankAtoms(m, breakTies=False))
                def _sig(atom, other_idx):
                    sigs = [ranks[nb.GetIdx()] for nb in atom.GetNeighbors() if nb.GetIdx() != other_idx]
                    sigs.extend([-1] * atom.GetTotalNumHs())
                    return sigs
                s1 = _sig(a1, a2.GetIdx())
                s2 = _sig(a2, a1.GetIdx())
                if len(s1) == 2 and len(s2) == 2 and s1[0] != s1[1] and s2[0] != s2[1]:
                    n_ez += 1

    max_est = 2 ** (n_q + n_ez)
    if n_q > 0:
        etq = ", ".join(f"C{idx+1} ({cfg})" for idx, cfg in quirales)
        espaciales.append(f"Isomería óptica (R/S): {n_q} centro(s) quiral(es) detectado(s) [{etq}].")
        espaciales.append(f"Máximo teórico de estereoisómeros ópticos: 2^{n_q} = {2**n_q} ({2**(n_q-1)} par(es) de enantiómeros).")
        if n_q >= 2:
            espaciales.append("Si existe un plano de simetría interno, alguno puede ser compuesto MESO (aquiral).")
    else:
        espaciales.append("Sin centros quirales sp³ detectados (aquiral respecto a R/S).")

    if n_ez > 0:
        espaciales.append(f"Isomería geométrica E/Z: {n_ez} doble(s) enlace(s) C=C capaz(ces) de isomería cis/trans (E/Z).")

    # Ciclos saturados con ≥2 sustituyentes distintos
    for ring in ri.AtomRings():
        if len(ring) >= 3 and all(not m.GetAtomWithIdx(i).GetIsAromatic() for i in ring):
            sub_atoms = [i for i in ring if m.GetAtomWithIdx(i).GetDegree() >= 3]
            if len(sub_atoms) >= 2:
                espaciales.append(f"Isomería cis/trans en ciclo de {len(ring)} miembros ({len(sub_atoms)} vértices sustituidos).")
                break

    # 3. Isómeros conformacionales (rotámeros / silla)
    conformacionales: list[str] = []
    cc_rotables = 0
    for b in m.GetBonds():
        if (b.GetBondType() == Chem.BondType.SINGLE and not b.IsInRing()
                and b.GetBeginAtom().GetSymbol() == "C" and b.GetEndAtom().GetSymbol() == "C"):
            cc_rotables += 1
    if cc_rotables > 0:
        conformacionales.append(f"Rotámeros (Newman): {cc_rotables} enlace(s) simple(s) C–C acíclico(s) con rotación libre (alternada, gauche, anti, eclipsada).")
    if any(len(r) == 6 and all(not m.GetAtomWithIdx(i).GetIsAromatic() for i in r) for r in ri.AtomRings()):
        conformacionales.append("Conformación de ciclohexano: equilibrio silla ↔ bote retorcido ↔ silla invertida (axial ↔ ecuatorial).")
    if not conformacionales:
        conformacionales.append("Estructura rígida (anillo plano o pocos enlaces simples C–C acíclicos).")

    # 4. Tautomería
    tautomeria: list[str] = []
    if has_sm("[CX3](=O)[CX4H1,CX4H2,CX4H3]"):
        tautomeria.append("Tautomería ceto-enólica: posee protón α junto al carbonilo C=O (equilibrio rápido).")
    if has_sm("[CX3](=O)[NX3H1,NX3H2]"):
        tautomeria.append("Tautomería amida ↔ ácido imídico.")
    if not tautomeria:
        tautomeria.append("No se detecta tautomería ceto-enólica ni imínica típica.")

    resumen = (
        f"{formatear_formula_unicode(formula)} · {n_q} quiral(es), {n_ez} E/Z → "
        f"hasta {max_est} estereoisómero(s) espacial(es) · {cc_rotables} enlace(s) C–C rotable(s)."
    )
    return {
        "valido": True, "n_quirales": n_q, "max_estereo": max_est, "n_ez": n_ez,
        "constitucionales": constitucionales, "espaciales": espaciales,
        "conformacionales": conformacionales, "tautomeria": tautomeria,
        "resumen": resumen, "cc_rotables": cc_rotables,
    }


def _limpiar_ascii_lower(txt: str) -> str:
    import unicodedata
    s = "".join(c for c in unicodedata.normalize("NFD", (txt or "").lower().strip()) if unicodedata.category(c) != "Mn")
    return " ".join(s.split())


_PUBCHEM_EXACT_ES: dict[str, str] = {
    "methane": "metano", "ethane": "etano", "propane": "propano", "butane": "butano",
    "pentane": "pentano", "hexane": "hexano", "heptane": "heptano", "octane": "octano",
    "nonane": "nonano", "decane": "decano",
    "ethene": "eteno", "ethylene": "eteno", "propene": "propeno", "propylene": "propeno",
    "but-1-ene": "but-1-eno", "1-butene": "but-1-eno", "but-2-ene": "but-2-eno", "2-butene": "but-2-eno",
    "ethyne": "etino", "acetylene": "etino", "propyne": "propino", "but-1-yne": "but-1-ino", "but-2-yne": "but-2-ino",
    "benzene": "benceno", "toluene": "tolueno", "methylbenzene": "tolueno (metilbenceno)",
    "phenol": "fenol", "aniline": "anilina", "benzoic acid": "ácido benzoico",
    "benzaldehyde": "benzaldehído", "acetophenone": "acetofenona", "styrene": "estireno",
    "chlorobenzene": "clorobenceno", "bromobenzene": "bromobenceno", "iodobenzene": "yodobenceno",
    "fluorobenzene": "fluorobenceno", "nitrobenzene": "nitrobenceno", "anisole": "anisol",
    "1,2-dibromobenzene": "1,2-dibromobenceno", "1,3-dibromobenzene": "1,3-dibromobenceno",
    "1,4-dibromobenzene": "1,4-dibromobenceno", "1,3,5-tribromobenzene": "1,3,5-tribromobenceno",
    "1,2,4-tribromobenzene": "1,2,4-tribromobenceno", "2,4,6-tribromophenol": "2,4,6-tribromofenol",
    "1,2-dichlorobenzene": "1,2-diclorobenceno", "1,3-dichlorobenzene": "1,3-diclorobenceno",
    "1,4-dichlorobenzene": "1,4-diclorobenceno", "1,3,5-trichlorobenzene": "1,3,5-triclorobenceno",
    "1,2-diiodobenzene": "1,2-diyodobenceno", "1,3-diiodobenzene": "1,3-diyodobenceno",
    "1,4-diiodobenzene": "1,4-diyodobenceno", "1,4-difluorobenzene": "1,4-difluorobenceno",
    "1,2-dibromoethane": "1,2-dibromoetano", "1,1-dibromoethane": "1,1-dibromoetano",
    "1,1,2-tribromoethane": "1,1,2-tribromoetano", "1,1,2,2-tetrabromoethane": "1,1,2,2-tetrabromoetano",
    "1,2-dibromopropane": "1,2-dibromopropano", "1,3-dibromopropane": "1,3-dibromopropano",
    "2,2-dibromopropane": "2,2-dibromopropano", "1,2,3-tribromopropane": "1,2,3-tribromopropano",
    "1,2-dibromobutane": "1,2-dibromobutano", "1,3-dibromobutane": "1,3-dibromobutano",
    "1,4-dibromobutane": "1,4-dibromobutano", "2,3-dibromobutane": "2,3-dibromobutano",
    "1,2-dibromocyclohexane": "1,2-dibromociclohexano", "1,3-dibromocyclohexane": "1,3-dibromociclohexano",
    "1,4-dibromocyclohexane": "1,4-dibromociclohexano", "1,2-dibromocyclopentane": "1,2-dibromociclopentano",
    "dibromomethane": "dibromometano", "tribromomethane": "tribromometano (bromoformo)",
    "bromoform": "bromoformo (tribromometano)", "tetrabromomethane": "tetrabromometano",
    "1,2-dichloroethane": "1,2-dicloroetano", "1,1-dichloroethane": "1,1-dicloroetano",
    "1,2-dichloropropane": "1,2-dicloropropano", "1,3-dichloropropane": "1,3-dicloropropano",
    "naphthalene": "naftaleno", "pyridine": "piridina", "pyrrole": "pirrol",
    "furan": "furano", "thiophene": "tiofeno", "cyclohexane": "ciclohexano",
    "cyclohexene": "ciclohexeno", "cyclopentane": "ciclopentano", "cyclobutane": "ciclobutano",
    "cyclopropane": "ciclopropano", "cycloheptane": "cicloheptano",
    "methanol": "metanol", "ethanol": "etanol", "propan-1-ol": "propan-1-ol", "propan-2-ol": "propan-2-ol",
    "2-propanol": "propan-2-ol", "1-propanol": "propan-1-ol", "butan-1-ol": "butan-1-ol", "butan-2-ol": "butan-2-ol",
    "2-methylpropan-2-ol": "2-metilpropan-2-ol", "benzyl alcohol": "alcohol bencílico",
    "methanal": "metanal (formaldehído)", "formaldehyde": "metanal (formaldehído)",
    "ethanal": "etanal (acetaldehído)", "acetaldehyde": "etanal (acetaldehído)",
    "propanal": "propanal", "butanal": "butanal",
    "propanone": "propan-2-ona (acetona)", "propan-2-one": "propan-2-ona (acetona)", "acetone": "acetona (propan-2-ona)",
    "butan-2-one": "butan-2-ona", "butanone": "butan-2-ona", "2-butanone": "butan-2-ona",
    "formic acid": "ácido metanoico (fórmico)", "methanoic acid": "ácido metanoico (fórmico)",
    "acetic acid": "ácido etanoico (acético)", "ethanoic acid": "ácido etanoico (acético)",
    "propanoic acid": "ácido propanoico", "butanoic acid": "ácido butanoico",
    "ethyl acetate": "etanoato de etilo (acetato de etilo)", "methyl acetate": "etanoato de metilo",
    "diethyl ether": "éter dietílico", "ethoxyethane": "etoxietano (éter dietílico)",
    "dimethyl ether": "éter dimetílico", "methoxymethane": "metoximetano",
    "oxolane": "tetrahidrofurano (THF)", "tetrahydrofuran": "tetrahidrofurano (THF)",
    "dimethyl sulfoxide": "dimetilsulfóxido (DMSO)", "methylsulfinylmethane": "dimetilsulfóxido (DMSO)",
    "dichloromethane": "diclorometano", "chloroform": "cloroformo (triclorometano)",
    "trichloromethane": "triclorometano (cloroformo)", "tetrachloromethane": "tetracloruro de carbono",
    "chloromethane": "clorometano", "bromomethane": "bromometano", "bromoethane": "bromoetano",
    "chloroethane": "cloroetano", "2-bromopropane": "2-bromopropano", "1-bromopropane": "1-bromopropano",
    "2-bromobutane": "2-bromobutano", "2-bromo-2-methylpropane": "2-bromo-2-metilpropano",
    "methylamine": "metanamina", "methanamine": "metanamina", "ethylamine": "etanamina", "ethanamine": "etanamina",
    "acetonitrile": "etanonitrilo (acetonitrilo)", "urea": "urea", "aspirin": "aspirina (ácido acetilsalicílico)",
}

_EN_TO_ES_TOKENS: list[tuple[str, str]] = [
    ("oic acid", "oico"),
    ("carboxylic acid", "carboxílico"),
    ("sulfonic acid", "sulfónico"),
    ("yl acetate", "ilo acetato"),
    ("yl formate", "ilo metanoato"),
    ("tert-butyl", "terc-butil"),
    ("sec-butyl", "sec-butil"),
    ("isobutyl", "isobutil"),
    ("isopropyl", "isopropil"),
    ("neopentyl", "neopentil"),
    ("cyclohexyl", "ciclohexil"),
    ("cyclopentyl", "ciclopentil"),
    ("cyclobutyl", "ciclobutil"),
    ("cyclopropyl", "ciclopropil"),
    ("bromoethyl", "bromoetil"),
    ("bromopropyl", "bromopropil"),
    ("bromobutyl", "bromobutil"),
    ("bromopentyl", "bromopentil"),
    ("chloroethyl", "cloroetil"),
    ("chloropropyl", "cloropropil"),
    ("chlorobutyl", "clorobutil"),
    ("fluoroethyl", "fluoroetil"),
    ("iodoethyl", "yodoetil"),
    ("dibromo", "dibromo"),
    ("tribromo", "tribromo"),
    ("tetrabromo", "tetrabromo"),
    ("pentabromo", "pentabromo"),
    ("hexabromo", "hexabromo"),
    ("dichloro", "dicloro"),
    ("trichloro", "tricloro"),
    ("tetrachloro", "tetracloro"),
    ("difluoro", "difluoro"),
    ("trifluoro", "trifluoro"),
    ("tetrafluoro", "tetrafluoro"),
    ("diiodo", "diyodo"),
    ("triiodo", "triyodo"),
    ("tetraiodo", "tetrayodo"),
    ("hydroxy", "hidroxi"),
    ("methoxy", "metoxi"),
    ("ethoxy", "etoxi"),
    ("propoxy", "propoxi"),
    ("butoxy", "butoxi"),
    ("methyl", "metil"),
    ("ethyl", "etil"),
    ("propyl", "propil"),
    ("butyl", "butil"),
    ("pentyl", "pentil"),
    ("hexyl", "hexil"),
    ("heptyl", "heptil"),
    ("octyl", "octil"),
    ("nonyl", "nonil"),
    ("decyl", "decil"),
    ("ethenyl", "etenil"),
    ("ethynyl", "etinil"),
    ("phenyl", "fenil"),
    ("benzyl", "bencil"),
    ("fluoro", "fluoro"),
    ("chloro", "cloro"),
    ("bromo", "bromo"),
    ("iodo", "yodo"),
    ("cyano", "ciano"),
    ("amino", "amino"),
    ("nitro", "nitro"),
    ("oxo", "oxo"),
    ("cyclo", "ciclo"),
    ("benzene", "benceno"),
    ("benzonitrile", "benzonitrilo"),
    ("benzaldehyde", "benzaldehído"),
    ("acetophenone", "acetofenona"),
    ("phenol", "fenol"),
    ("toluene", "tolueno"),
    ("aniline", "anilina"),
    ("pyridine", "piridina"),
    ("pyrrole", "pirrol"),
    ("furan", "furano"),
    ("thiophene", "tiofeno"),
    ("naphthalene", "naftaleno"),
    ("anthracene", "antraceno"),
    ("styrene", "estireno"),
    ("anisole", "anisol"),
    ("ethanoate", "etanoato"),
    ("methanoate", "metanoato"),
    ("propanoate", "propanoato"),
    ("butanoate", "butanoato"),
    ("benzoate", "benzoato"),
    ("acetate", "acetato"),
    ("undecane", "undecano"),
    ("dodecane", "dodecano"),
    ("ethane", "etano"),
    ("methane", "metano"),
    ("propane", "propano"),
    ("butane", "butano"),
    ("pentane", "pentano"),
    ("hexane", "hexano"),
    ("heptane", "heptano"),
    ("octane", "octano"),
    ("nonane", "nonano"),
    ("decane", "decano"),
    ("ethene", "eteno"),
    ("propene", "propeno"),
    ("butene", "buteno"),
    ("pentene", "penteno"),
    ("hexene", "hexeno"),
    ("ethyne", "etino"),
    ("propyne", "propino"),
    ("butyne", "butino"),
    ("nitrile", "nitrilo"),
    ("amine", "amina"),
    ("amide", "amida"),
    ("aldehyde", "aldehído"),
    ("ketone", "cetona"),
    ("ether", "éter"),
    ("thiol", "tiol"),
    ("oxide", "óxido"),
    ("acid", "ácido"),
    ("anone", "anona"),
    ("enone", "enona"),
    ("ynone", "inona"),
    ("anol", "anol"),
    ("enol", "enol"),
    ("ynol", "inol"),
    ("anal", "anal"),
    ("ane", "ano"),
    ("ene", "eno"),
    ("yne", "ino"),
    ("one", "ona"),
    ("ate", "ato"),
    ("ite", "ito"),
    ("tetra", "tetra"),
    ("penta", "penta"),
    ("hexa", "hexa"),
    ("hepta", "hepta"),
    ("octa", "octa"),
    ("yl", "il"),
]


def traducir_iupac_es(nombre_en: str) -> str:
    """Traduce un nombre IUPAC de inglés (PubChem) a español legible."""
    if not nombre_en:
        return ""
    import re
    raw = nombre_en.strip()
    low = raw.lower()
    if low in _PUBCHEM_EXACT_ES:
        return _PUBCHEM_EXACT_ES[low]

    es = low
    es_acido = es.endswith("oic acid") or es.endswith("carboxylic acid") or es.endswith("sulfonic acid")

    # Ésteres simples "ethyl propanoate" -> "propanoato de etilo"
    m_ester = re.match(r"^([a-z0-9,()\[\]-]+yl)\s+([a-z0-9,()\[\]-]+(?:oate|ate))$", es)
    if m_ester:
        alk_en, ac_en = m_ester.group(1), m_ester.group(2)
        alk_es = traducir_iupac_es(alk_en)
        if alk_es.endswith("yl"):
            alk_es = alk_es[:-2] + "il"
        if alk_es.endswith("il"):
            alk_es = alk_es + "o"
        ac_es = ac_en
        for en_t, es_t in _EN_TO_ES_TOKENS:
            ac_es = ac_es.replace(en_t, es_t)
        return f"{ac_es} de {alk_es}"

    # Reemplazo ordenado de morfemas IUPAC (más largos primero ya están arriba)
    for en_t, es_t in _EN_TO_ES_TOKENS:
        if en_t == "yl":
            es = re.sub(r"yl(?=[)\]\s,-]|$)", "il", es)
        else:
            es = es.replace(en_t, es_t)

    # Ajustes finos frecuentes en español
    es = es.replace("ph", "f").replace("th", "t")
    es = es.replace("metan-1-", "metan-")
    es = es.replace("1-buteno", "but-1-eno").replace("2-buteno", "but-2-eno")
    es = es.replace("1-penteno", "pent-1-eno").replace("2-penteno", "pent-2-eno")
    es = es.replace("1-hexeno", "hex-1-eno").replace("2-hexeno", "hex-2-eno")
    es = es.replace("1-butino", "but-1-ino").replace("2-butino", "but-2-ino")
    es = es.replace("1-propanol", "propan-1-ol").replace("2-propanol", "propan-2-ol")
    es = es.replace("1-butanol", "butan-1-ol").replace("2-butanol", "butan-2-ol")
    es = es.replace("2-butanona", "butan-2-ona").replace("2-pentanona", "pentan-2-ona")
    es = es.replace("3-pentanona", "pentan-3-ona").replace("2-hexanona", "hexan-2-ona")
    if es_acido and not es.startswith("ácido "):
        es = "ácido " + es
    return es.strip()


def consultar_pubchem_es(smiles: str, timeout: float = 5.0) -> tuple[Optional[str], Optional[str], Optional[str]]:
    """Consulta PubChem y devuelve (nombre_es, nombre_en, error)."""
    nombre_en, err = consultar_pubchem_por_smiles(smiles, timeout=timeout)
    if err or not nombre_en:
        return None, None, err
    return traducir_iupac_es(nombre_en), nombre_en, None


# ==================== NOMENCLADOR IUPAC OFFLINE EN ESPAÑOL ====================
_RAICES_C = {
    1: "met", 2: "et", 3: "prop", 4: "but", 5: "pent",
    6: "hex", 7: "hept", 8: "oct", 9: "non", 10: "dec",
    11: "undec", 12: "dodec", 13: "tridec", 14: "tetradec", 15: "pentadec",
    16: "hexadec", 17: "heptadec", 18: "octadec", 19: "nonadec", 20: "icos",
}
_MULTI_PREF = {
    1: "", 2: "di", 3: "tri", 4: "tetra", 5: "penta",
    6: "hexa", 7: "hepta", 8: "octa", 9: "nona", 10: "deca",
}
_BIS_PREF = {
    1: "", 2: "bis", 3: "tris", 4: "tetrakis", 5: "pentakis", 6: "hexakis",
}

_EXACTOS_SMILES_ES: dict[str, str] = {
    "C": "metano", "CC": "etano", "CCC": "propano", "CCCC": "butano",
    "CCCCC": "pentano", "CCCCCC": "hexano", "CCCCCCC": "heptano", "CCCCCCCC": "octano",
    "CCCCCCCCC": "nonano", "CCCCCCCCCC": "decano",
    "C=C": "eteno", "CC=C": "propeno", "CCC=C": "but-1-eno", "CC=CC": "but-2-eno",
    "CC(=C)C": "2-metilpropeno", "C=CC=C": "buta-1,3-dieno",
    "C#C": "etino", "CC#C": "propino", "CCC#C": "but-1-ino", "CC#CC": "but-2-ino",
    "c1ccccc1": "benceno", "Cc1ccccc1": "tolueno (metilbenceno)", "Oc1ccccc1": "fenol",
    "Nc1ccccc1": "anilina", "O=C(O)c1ccccc1": "ácido benzoico", "O=Cc1ccccc1": "benzaldehído",
    "CC(=O)c1ccccc1": "acetofenona", "C=Cc1ccccc1": "estireno", "COc1ccccc1": "anisol",
    "N#Cc1ccccc1": "benzonitrilo", "Brc1ccccc1": "bromobenceno", "Clc1ccccc1": "clorobenceno",
    "Fc1ccccc1": "fluorobenceno", "Ic1ccccc1": "yodobenceno", "O=[N+]([O-])c1ccccc1": "nitrobenceno",
    "Brc1ccccc1Br": "1,2-dibromobenceno", "Brc1cccc(Br)c1": "1,3-dibromobenceno",
    "Brc1ccc(Br)cc1": "1,4-dibromobenceno", "Brc1cc(Br)cc(Br)c1": "1,3,5-tribromobenceno",
    "Brc1ccc(Br)c(Br)c1": "1,2,4-tribromobenceno",
    "Clc1ccccc1Cl": "1,2-diclorobenceno", "Clc1cccc(Cl)c1": "1,3-diclorobenceno",
    "Clc1ccc(Cl)cc1": "1,4-diclorobenceno", "Clc1cc(Cl)cc(Cl)c1": "1,3,5-triclorobenceno",
    "Fc1ccc(F)cc1": "1,4-difluorobenceno", "Ic1ccc(I)cc1": "1,4-diyodobenceno",
    "c1ccc2ccccc2c1": "naftaleno", "c1ccncc1": "piridina", "c1cc[nH]c1": "pirrol",
    "c1ccoc1": "furano", "c1ccsc1": "tiofeno",
    "C1CC1": "ciclopropano", "C1CCC1": "ciclobutano", "C1CCCC1": "ciclopentano",
    "C1CCCCC1": "ciclohexano", "C1CCCCCC1": "cicloheptano", "C1=CCCCC1": "ciclohexeno",
    "C1=CCCC1": "ciclopenteno", "C1CCO1": "tetrahidrofurano (THF)",
    "CO": "metanol", "CCO": "etanol", "CCCO": "propan-1-ol", "CC(C)O": "propan-2-ol",
    "CCCCO": "butan-1-ol", "CCC(C)O": "butan-2-ol", "CC(C)(C)O": "2-metilpropan-2-ol",
    "OCc1ccccc1": "alcohol bencílico", "CC(O)C(C)c1ccccc1": "3-fenilbutan-2-ol",
    "C=O": "metanal (formaldehído)", "CC=O": "etanal (acetaldehído)", "CCC=O": "propanal",
    "CCCC=O": "butanal", "CC(=O)C": "propan-2-ona (acetona)", "CCC(=O)C": "butan-2-ona",
    "CCCC(=O)C": "pentan-2-ona", "CCC(=O)CC": "pentan-3-ona",
    "O=CO": "ácido metanoico (fórmico)", "CC(=O)O": "ácido etanoico (acético)",
    "CCC(=O)O": "ácido propanoico", "CCCC(=O)O": "ácido butanoico",
    "CCOC(C)=O": "etanoato de etilo", "COC(C)=O": "etanoato de metilo",
    "CCOC=O": "metanoato de etilo", "CC(=O)OCC": "etanoato de etilo",
    "CCOCC": "etoxietano (éter dietílico)", "COC": "metoximetano (éter dimetílico)",
    "CN": "metanamina", "CCN": "etanamina", "CCCN": "propan-1-amina",
    "CC#N": "etanonitrilo (acetonitrilo)", "C#N": "ácido cianhídrico (metanonitrilo)",
    "CCl": "clorometano", "CBr": "bromometano", "CF": "fluorometano", "CI": "yodometano",
    "BrCBr": "dibromometano", "BrC(Br)Br": "tribromometano (bromoformo)", "BrC(Br)(Br)Br": "tetrabromometano",
    "CCCl": "cloroetano", "CCBr": "bromoetano", "CCCBr": "1-bromopropano", "CC(C)Br": "2-bromopropano",
    "BrCCBr": "1,2-dibromoetano", "CC(Br)Br": "1,1-dibromoetano", "BrCC(Br)Br": "1,1,2-tribromoetano",
    "BrC(Br)C(Br)Br": "1,1,2,2-tetrabromoetano", "ClCCCl": "1,2-dicloroetano",
    "CCCCl": "1-cloropropano", "CC(C)Cl": "2-cloropropano", "CCC(C)Br": "2-bromobutano",
    "CC(C)(C)Br": "2-bromo-2-metilpropano", "ClCCl": "diclorometano", "ClC(Cl)Cl": "triclorometano (cloroformo)",
    "ClC(Cl)(Cl)Cl": "tetraclorometano", "CC(Br)CBr": "1,2-dibromopropano",
    "BrCCCBr": "1,3-dibromopropano", "CC(Br)(Br)C": "2,2-dibromopropano",
    "BrCC(Br)CBr": "1,2,3-tribromopropano", "CC(Br)C(C)Br": "2,3-dibromobutano",
    "BrCCCCBr": "1,4-dibromobutano", "CCC(Br)CBr": "1,2-dibromobutano",
    "CC(Br)CCBr": "1,3-dibromobutano", "BrC1CCCCC1Br": "1,2-dibromociclohexano",
    "BrC1CCCC(Br)C1": "1,3-dibromociclohexano", "BrC1CCC(Br)CC1": "1,4-dibromociclohexano",
    "BrC1CCCC1Br": "1,2-dibromociclopentano", "OC1CCCCC1O": "ciclohexano-1,2-diol",
    "O=CCCCCC=O": "hexanodial", "CC1CO1": "óxido de propileno (metiloxirano)",
    "C1CCC2OC2C1": "óxido de ciclohexeno", "CC(O)CC=O": "3-hidroxibutanal",
    "CCOC(=O)CC(C)=O": "3-oxobutanoato de etilo", "Oc1c(Br)cc(Br)cc1Br": "2,4,6-tribromofenol",
    "Oc1ccc(Br)cc1": "4-bromofenol (p-bromofenol)", "Oc1ccc([N+](=O)[O-])cc1": "4-nitrofenol (p-nitrofenol)",
    "O=[N+]([O-])c1ccc(O)cc1": "4-nitrofenol (p-nitrofenol)", "Cc1ccc(Br)cc1": "4-bromotolueno (p-bromotolueno)",
    "Cc1ccc([N+](=O)[O-])cc1": "4-nitrotolueno (p-nitrotolueno)",
    "O=S(=O)(O)c1ccccc1": "ácido bencenosulfónico",
    "O=[N+]([O-])c1ccc(Cl)cc1": "1-cloro-4-nitrobenceno",
    "[O-]c1ccccc1.[Na+]": "fenóxido de sodio",
    "CS(=O)C": "dimetilsulfóxido (DMSO)",
}


def _raiz_c(n: int) -> str:
    return _RAICES_C.get(n, f"C{n}-")


def _enclose_iupac(inner: str) -> str:
    """Envuelve un sustituyente complejo siguiendo la jerarquía IUPAC P-16.5.1: ( ) -> [ ] -> { }."""
    if "(" not in inner and "[" not in inner and "{" not in inner:
        return f"({inner})"
    if "[" not in inner and "{" not in inner:
        return f"[{inner}]"
    if "{" not in inner:
        return f"{{{inner}}}"
    return f"({inner})"


def _esta_entre_signos(nm: str) -> bool:
    return bool(nm) and nm[0] in "([{"


def _clave_alfabetica_iupac(nm: str) -> str:
    """Devuelve la clave alfabética IUPAC ignorando signos (), [], {}, localizadores y prefijos simples."""
    import re
    s = nm.strip().lower()
    s = re.sub(r"[()\[\]{}]", "", s)
    s = re.sub(r"^(?:\d+(?:,\d+)*-)+", "", s)
    for p in ("sec-", "terc-", "tert-", "n-"):
        if s.startswith(p):
            s = s[len(p):]
    s = re.sub(r"^(?:\d+(?:,\d+)*-)+", "", s)
    s = re.sub(r"[\d,-]", "", s)
    return s


def _unir_prefijos(subs: list[tuple[int, str]], omit_loc: bool = False) -> str:
    """Agrupa sustituyentes idénticos -> '1,3-dibromo-5-cloro' o '1-[2-(2,5-dibromociclopentil)etil]-3-(pent-3-en-1-il)'."""
    if not subs:
        return ""
    by_name: dict[str, list[int]] = {}
    for pos, nm in subs:
        by_name.setdefault(nm, []).append(pos)
    parts: list[tuple[str, str]] = []
    for nm, locs in by_name.items():
        locs.sort()
        loc_str = ",".join(str(x) for x in locs)
        if _esta_entre_signos(nm):
            mult = _BIS_PREF.get(len(locs), f"{len(locs)}x-")
        else:
            mult = _MULTI_PREF.get(len(locs), f"{len(locs)}x-")
        if omit_loc:
            parts.append((_clave_alfabetica_iupac(nm), f"{mult}{nm}"))
        else:
            parts.append((_clave_alfabetica_iupac(nm), f"{loc_str}-{mult}{nm}"))
    parts.sort(key=lambda t: (t[0], t[1]))
    if omit_loc and all(not p[1][0].isdigit() and not any(ch in p[1] for ch in "()[]{}") for p in parts):
        return "".join(p[1] for p in parts)
    return "-".join(p[1] for p in parts)


def _camino_mas_largo_desde(mol: Chem.Mol, start: int, forbid: set[int]) -> list[int]:
    """Devuelve la cadena acíclica de carbonos más larga que inicia en start (C-1 del sustituyente)."""
    best: list[int] = [start]
    best_sc: tuple[int, int, int] = (0, 0, 1)

    def _evaluar_camino(path: list[int]) -> tuple[int, int, int]:
        unsat = 0
        subs_cnt = 0
        p_set = set(path)
        for i in range(len(path)):
            ai = path[i]
            if i + 1 < len(path):
                bt = mol.GetBondBetweenAtoms(ai, path[i + 1]).GetBondType()
                if bt in (Chem.BondType.DOUBLE, Chem.BondType.TRIPLE):
                    unsat += 1
            for nb in mol.GetAtomWithIdx(ai).GetNeighbors():
                ni = nb.GetIdx()
                if ni not in forbid and ni not in p_set:
                    subs_cnt += 1
        return (len(path), unsat, subs_cnt)

    def dfs(path: list[int], seen: set[int]) -> None:
        nonlocal best, best_sc
        sc = _evaluar_camino(path)
        if sc > best_sc:
            best_sc = sc
            best = list(path)
        if len(path) >= 16:
            return
        cur = path[-1]
        for nb in mol.GetAtomWithIdx(cur).GetNeighbors():
            ni = nb.GetIdx()
            if ni not in seen and nb.GetSymbol() == "C" and not nb.IsInRing():
                seen.add(ni)
                path.append(ni)
                dfs(path, seen)
                path.pop()
                seen.remove(ni)

    dfs([start], set(forbid) | {start})
    return best


def _nombrar_sustituyente_alquilo(mol: Chem.Mol, start: int, forbid: set[int], _depth: int = 0) -> str:
    """Nombra sustituyentes simples y complejos (incluye halógenos, OH, NO2, ramas e insaturaciones)."""
    at = mol.GetAtomWithIdx(start)
    sym = at.GetSymbol()
    if sym == "F":
        return "fluoro"
    if sym == "Cl":
        return "cloro"
    if sym == "Br":
        return "bromo"
    if sym == "I":
        return "yodo"
    if sym == "O":
        nbs = [nb for nb in at.GetNeighbors() if nb.GetIdx() not in forbid]
        if not nbs:
            return "hidroxi" if at.GetTotalNumHs() >= 1 else "oxi"
        if len(nbs) == 1 and nbs[0].GetSymbol() == "C":
            sub_alk = _nombrar_sustituyente_alquilo(mol, nbs[0].GetIdx(), forbid | {start}, _depth + 1)
            if sub_alk in ("metil", "etil", "propil", "butil", "pentil", "hexil"):
                return sub_alk[:-2] + "oxi"
            if sub_alk == "fenil":
                return "fenoxi"
            return _enclose_iupac(f"{sub_alk}oxi")
        return "oxi"
    if sym == "N":
        nbs = [nb for nb in at.GetNeighbors() if nb.GetIdx() not in forbid]
        if len(nbs) == 2 and all(nb.GetSymbol() == "O" for nb in nbs):
            return "nitro"
        return "amino"
    if sym == "S":
        nbs = [nb for nb in at.GetNeighbors() if nb.GetIdx() not in forbid]
        if sum(1 for nb in nbs if nb.GetSymbol() == "O") >= 2:
            return "sulfo"
        return "mercapto"
    if sym == "C":
        # Anillos aromáticos o alifáticos unidos como sustituyentes (con todos sus sustituyentes propios)
        if at.IsInRing():
            for r in mol.GetRingInfo().AtomRings():
                r_list = list(r)
                if start in r_list and all(mol.GetAtomWithIdx(idx).GetSymbol() == "C" for idx in r_list):
                    return _nombrar_anillo_sustituyente(mol, r_list, start, forbid, _depth)
        if at.GetIsAromatic():
            return "fenil"

        # Revisar ciano (-C#N)
        nbs_ext = [nb for nb in at.GetNeighbors() if nb.GetIdx() not in forbid]
        if any(nb.GetSymbol() == "N" and mol.GetBondBetweenAtoms(start, nb.GetIdx()).GetBondType() == Chem.BondType.TRIPLE for nb in nbs_ext):
            if len(nbs_ext) == 1:
                return "ciano"

        # Cadena más larga desde el punto de unión (start es siempre C-1 del sustituyente)
        chain = _camino_mas_largo_desde(mol, start, forbid)
        chain_set = set(chain)
        n_c = len(chain)

        # Recolectar TODOS los sustituyentes (Br, Cl, F, I, OH, NH2, NO2, ramas alquilo, anillos y subcadenas anidadas)
        sub_list: list[tuple[int, str]] = []
        if _depth < 8:
            for pos, ai in enumerate(chain, start=1):
                for nb in mol.GetAtomWithIdx(ai).GetNeighbors():
                    ni = nb.GetIdx()
                    if ni in forbid or ni in chain_set:
                        continue
                    bt = mol.GetBondBetweenAtoms(ai, ni).GetBondType()
                    if nb.GetSymbol() == "O" and bt == Chem.BondType.DOUBLE:
                        sub_list.append((pos, "oxo"))
                    else:
                        sub_list.append((pos, _nombrar_sustituyente_alquilo(mol, ni, forbid | chain_set, _depth + 1)))

        dbl_locs: list[int] = []
        trp_locs: list[int] = []
        for i in range(n_c - 1):
            bt = mol.GetBondBetweenAtoms(chain[i], chain[i + 1]).GetBondType()
            if bt == Chem.BondType.DOUBLE:
                dbl_locs.append(i + 1)
            elif bt == Chem.BondType.TRIPLE:
                trp_locs.append(i + 1)

        # Si NO hay sustituyentes ni insaturaciones: nombres comunes simples
        if not sub_list and not dbl_locs and not trp_locs:
            # Contar carbonos totales del fragmento conectado
            vis = set(forbid) | {start}
            stack = [start]
            tot_c = 1
            while stack:
                cur = stack.pop()
                for nb in mol.GetAtomWithIdx(cur).GetNeighbors():
                    ni = nb.GetIdx()
                    if ni not in vis and nb.GetSymbol() == "C":
                        vis.add(ni)
                        tot_c += 1
                        stack.append(ni)
            if tot_c == n_c:
                return f"{_raiz_c(n_c)}il"

        # Detectar isopropil, sec-butil, isobutil, terc-butil, neopentil cuando solo hay ramas metil
        if not dbl_locs and not trp_locs and all(nm == "metil" for _, nm in sub_list):
            locs = sorted(p for p, _ in sub_list)
            if n_c == 2 and locs == [1]:
                return "isopropil"
            if n_c == 2 and locs == [1, 1]:
                return "terc-butil"
            if n_c == 3 and locs == [1]:
                return "sec-butil"
            if n_c == 3 and locs == [2]:
                return "isobutil"
            if n_c == 3 and locs == [2, 2]:
                return "neopentil"

        # Caso especial: -CH2-Ph -> bencil
        if n_c == 1 and not dbl_locs and not trp_locs and len(sub_list) == 1 and sub_list[0][1] == "fenil":
            return "bencil"

        # Sustituyente complejo IUPAC con paréntesis (ej. (1-bromoetil), (3-bromobutil), (1,2-dibromoetil))
        raiz = _raiz_c(n_c)
        if not dbl_locs and not trp_locs:
            suf = "il"
        elif dbl_locs and not trp_locs:
            if n_c == 2:
                suf = "enil"
            elif len(dbl_locs) == 1:
                suf = f"-{dbl_locs[0]}-en-1-il"
            else:
                suf = f"a-{','.join(str(x) for x in dbl_locs)}-{_MULTI_PREF.get(len(dbl_locs), '')}en-1-il"
        elif trp_locs and not dbl_locs:
            if n_c == 2:
                suf = "inil"
            elif len(trp_locs) == 1:
                suf = f"-{trp_locs[0]}-in-1-il"
            else:
                suf = f"a-{','.join(str(x) for x in trp_locs)}-{_MULTI_PREF.get(len(trp_locs), '')}in-1-il"
        else:
            suf = f"-{','.join(str(x) for x in dbl_locs)}-en-{','.join(str(x) for x in trp_locs)}-in-1-il"

        pref = _unir_prefijos(sub_list, omit_loc=(n_c == 1 and not dbl_locs and not trp_locs))
        has_loc_in_suf = "-" in suf
        if not pref and not has_loc_in_suf:
            return f"{raiz}{suf}"
        return _enclose_iupac(f"{pref}{raiz}{suf}")
    return sym.lower()


def _nombrar_anillo_sustituyente(mol: Chem.Mol, ring: list[int], attach_idx: int, forbid: set[int], _depth: int = 0) -> str:
    """Nombra anillos como sustituyentes conservando sus propios sustituyentes/dobles enlaces y signos IUPAC."""
    n = len(ring)
    is_bz = n == 6 and all(mol.GetAtomWithIdx(i).GetIsAromatic() for i in ring)
    ring_set = set(ring)
    sub_forbid = forbid | ring_set

    idx = ring.index(attach_idx)
    rot = ring[idx:] + ring[:idx]
    rev = [rot[0]] + list(reversed(rot[1:]))

    best_k = None
    best_dbl: list[int] = []
    best_subs: list[tuple[int, str]] = []

    for orden in (rot, rev):
        dbl_l: list[int] = []
        if not is_bz:
            for i in range(n):
                if mol.GetBondBetweenAtoms(orden[i], orden[(i + 1) % n]).GetBondType() == Chem.BondType.DOUBLE:
                    dbl_l.append(i + 1)
        sub_l: list[tuple[int, str]] = []
        if _depth < 8:
            for pos, aidx in enumerate(orden, start=1):
                for nb in mol.GetAtomWithIdx(aidx).GetNeighbors():
                    ni = nb.GetIdx()
                    if ni in ring_set or ni in forbid:
                        continue
                    bt = mol.GetBondBetweenAtoms(aidx, ni).GetBondType()
                    if nb.GetSymbol() == "O" and bt == Chem.BondType.DOUBLE:
                        sub_l.append((pos, "oxo"))
                    else:
                        sub_l.append((pos, _nombrar_sustituyente_alquilo(mol, ni, sub_forbid, _depth + 1)))
        k = (
            tuple(sorted(dbl_l)) if dbl_l else (999,),
            tuple(sorted(p for p, _ in sub_l)) if sub_l else (999,),
            tuple(sorted((p, _clave_alfabetica_iupac(nm), nm) for p, nm in sub_l)),
        )
        if best_k is None or k < best_k:
            best_k, best_dbl, best_subs = k, dbl_l, sub_l

    if is_bz:
        if not best_subs:
            return "fenil"
        return _enclose_iupac(f"{_unir_prefijos(best_subs)}fenil")

    raiz = f"ciclo{_raiz_c(n)}"
    if not best_dbl:
        suf = "il"
    elif len(best_dbl) == 1:
        suf = f"-{best_dbl[0]}-en-1-il"
    else:
        suf = f"a-{','.join(str(x) for x in best_dbl)}-{_MULTI_PREF.get(len(best_dbl), '')}en-1-il"
    pref = _unir_prefijos(best_subs)
    if not pref and not best_dbl:
        return f"{raiz}{suf}"
    return _enclose_iupac(f"{pref}{raiz}{suf}")


def _anillos_disjuntos(rings: list[list[int]]) -> bool:
    used: set[int] = set()
    for r in rings:
        for i in r:
            if i in used:
                return False
            used.add(i)
    return True


def _seleccionar_anillo_principal(mol: Chem.Mol, rings: list[list[int]]) -> Optional[list[int]]:
    """Elige el anillo principal cuando existen varios anillos aislados (sin fusionar)."""
    if not rings or not _anillos_disjuntos(rings):
        return None
    carb_rings = [r for r in rings if all(mol.GetAtomWithIdx(i).GetSymbol() == "C" for i in r)]
    if not carb_rings:
        return None

    def _score_ring(ring: list[int]) -> tuple[int, int, int, int, int]:
        r_set = set(ring)
        princ = 0
        ext_cnt = 0
        unsat = 0
        is_bz = 1 if (len(ring) == 6 and all(mol.GetAtomWithIdx(i).GetIsAromatic() for i in ring)) else 0
        for i in range(len(ring)):
            bt = mol.GetBondBetweenAtoms(ring[i], ring[(i + 1) % len(ring)]).GetBondType()
            if bt != Chem.BondType.SINGLE:
                unsat += 1
            for nb in mol.GetAtomWithIdx(ring[i]).GetNeighbors():
                if nb.GetIdx() in r_set:
                    continue
                ext_cnt += 1
                sym = nb.GetSymbol()
                if sym == "C":
                    nbs2 = [x for x in nb.GetNeighbors() if x.GetIdx() != ring[i]]
                    has_dbl_o = any(x.GetSymbol() == "O" and mol.GetBondBetweenAtoms(nb.GetIdx(), x.GetIdx()).GetBondType() == Chem.BondType.DOUBLE for x in nbs2)
                    has_oh = any(x.GetSymbol() == "O" and x.GetTotalNumHs() >= 1 for x in nbs2)
                    has_trp_n = any(x.GetSymbol() == "N" and mol.GetBondBetweenAtoms(nb.GetIdx(), x.GetIdx()).GetBondType() == Chem.BondType.TRIPLE for x in nbs2)
                    if has_dbl_o and has_oh:
                        princ = max(princ, 6)
                    elif has_dbl_o and nb.GetTotalNumHs() >= 1:
                        princ = max(princ, 4)
                    elif has_trp_n:
                        princ = max(princ, 3)
                elif sym == "S":
                    nbs2 = [x for x in nb.GetNeighbors() if x.GetIdx() != ring[i]]
                    if sum(1 for x in nbs2 if x.GetSymbol() == "O") >= 3:
                        princ = max(princ, 5)
                elif sym == "O" and nb.GetTotalNumHs() >= 1:
                    princ = max(princ, 2)
                elif sym == "N" and nb.GetTotalNumHs() >= 1:
                    princ = max(princ, 1)
        return (princ, is_bz, unsat, len(ring), ext_cnt)

    return max(carb_rings, key=_score_ring)


def _mejor_cadena_carbonos(mol: Chem.Mol, requeridos: set[int]) -> list[int]:
    """Encuentra la cadena acíclica más larga de carbonos (priorizando grupo principal, insaturaciones y longitud)."""
    c_idxs = [a.GetIdx() for a in mol.GetAtoms() if a.GetSymbol() == "C" and not a.IsInRing()]
    if not c_idxs:
        return []
    adj: dict[int, list[int]] = {i: [] for i in c_idxs}
    c_set = set(c_idxs)
    for b in mol.GetBonds():
        u, v = b.GetBeginAtomIdx(), b.GetEndAtomIdx()
        if u in c_set and v in c_set:
            adj[u].append(v)
            adj[v].append(u)

    def _score(path: list[int]) -> tuple[int, int, int, int]:
        req_hit = sum(1 for x in path if x in requeridos)
        unsat = 0
        subs_cnt = 0
        p_set = set(path)
        for i in range(len(path)):
            if i + 1 < len(path):
                bt = mol.GetBondBetweenAtoms(path[i], path[i + 1]).GetBondType()
                if bt in (Chem.BondType.DOUBLE, Chem.BondType.TRIPLE):
                    unsat += 1
            for nb in mol.GetAtomWithIdx(path[i]).GetNeighbors():
                if nb.GetIdx() not in p_set:
                    subs_cnt += 1
        return (req_hit, unsat, len(path), subs_cnt)

    best: list[int] = [c_idxs[0]]
    best_sc = _score(best)
    starts = [i for i in c_idxs if len(adj[i]) <= 1] or c_idxs
    if len(c_idxs) <= 18:
        def dfs(path: list[int], seen: set[int]) -> None:
            nonlocal best, best_sc
            sc = _score(path)
            if sc > best_sc:
                best_sc = sc
                best = list(path)
            cur = path[-1]
            for nxt in adj[cur]:
                if nxt not in seen:
                    seen.add(nxt)
                    path.append(nxt)
                    dfs(path, seen)
                    path.pop()
                    seen.remove(nxt)
        for s in starts:
            dfs([s], {s})
    else:
        from collections import deque
        def farthest(src: int) -> list[int]:
            q = deque([[src]])
            vis = {src}
            last = [src]
            while q:
                p = q.popleft()
                last = p
                for nxt in adj[p[-1]]:
                    if nxt not in vis:
                        vis.add(nxt)
                        q.append(p + [nxt])
            return last
        p1 = farthest(starts[0])
        best = farthest(p1[-1])
    return best


def _formatear_lista_subcadenas(subs: list[tuple[int, str]]) -> list[str]:
    """Devuelve la lista legible de sustituyentes/subcadenas ordenados por posición."""
    if not subs:
        return []
    return [f"{pos}-{nm}" for pos, nm in sorted(subs, key=lambda t: (t[0], _clave_alfabetica_iupac(t[1]), t[1]))]


def _analizar_benceno_sustituido(mol: Chem.Mol, ring: list[int]) -> tuple[Optional[str], list[tuple[int, str]]]:
    """Analiza bencenos mono-, di- y polisustituidos probando las 6 rotaciones y 2 sentidos."""
    ring_set = set(ring)
    n = len(ring)
    base = "benceno"
    base_pos: Optional[int] = None

    # Detectar grupo principal que da nombre común prioritario
    for i, aidx in enumerate(ring):
        for nb in mol.GetAtomWithIdx(aidx).GetNeighbors():
            if nb.GetIdx() in ring_set:
                continue
            sym = nb.GetSymbol()
            if sym == "C":
                nbs2 = [x for x in nb.GetNeighbors() if x.GetIdx() != aidx]
                has_dbl_o = any(x.GetSymbol() == "O" and mol.GetBondBetweenAtoms(nb.GetIdx(), x.GetIdx()).GetBondType() == Chem.BondType.DOUBLE for x in nbs2)
                has_oh = any(x.GetSymbol() == "O" and x.GetTotalNumHs() >= 1 for x in nbs2)
                has_trp_n = any(x.GetSymbol() == "N" and mol.GetBondBetweenAtoms(nb.GetIdx(), x.GetIdx()).GetBondType() == Chem.BondType.TRIPLE for x in nbs2)
                if has_dbl_o and has_oh:
                    base, base_pos = "ácido benzoico", i
                    continue
                if has_dbl_o and nb.GetTotalNumHs() >= 1 and base != "ácido benzoico":
                    base, base_pos = "benzaldehído", i
                    continue
                if has_trp_n and base not in ("ácido benzoico", "benzaldehído"):
                    base, base_pos = "benzonitrilo", i
                    continue
            elif sym == "S":
                nbs2 = [x for x in nb.GetNeighbors() if x.GetIdx() != aidx]
                if sum(1 for x in nbs2 if x.GetSymbol() == "O") >= 3 and base != "ácido benzoico":
                    base, base_pos = "ácido bencenosulfónico", i
            elif sym == "O" and nb.GetTotalNumHs() >= 1 and base not in ("ácido benzoico", "ácido bencenosulfónico", "benzaldehído", "benzonitrilo"):
                base, base_pos = "fenol", i
            elif sym == "N" and nb.GetTotalNumHs() >= 1 and base in ("benceno",):
                base, base_pos = "anilina", i

    def _colectar(orden: list[int], skip_first: bool) -> list[tuple[int, str]]:
        out: list[tuple[int, str]] = []
        for idx_p, aidx in enumerate(orden):
            pos = idx_p + 1
            for nb in mol.GetAtomWithIdx(aidx).GetNeighbors():
                if nb.GetIdx() in ring_set:
                    continue
                if skip_first and idx_p == 0:
                    nm_tmp = _nombrar_sustituyente_alquilo(mol, nb.GetIdx(), ring_set)
                    if (
                        (base == "fenol" and nm_tmp == "hidroxi")
                        or (base == "anilina" and nm_tmp == "amino")
                        or (base == "ácido bencenosulfónico" and nm_tmp == "sulfo")
                        or (base == "benzonitrilo" and nm_tmp == "ciano")
                        or base in ("ácido benzoico", "benzaldehído")
                    ):
                        continue
                out.append((pos, _nombrar_sustituyente_alquilo(mol, nb.GetIdx(), ring_set)))
        return out

    candidates: list[list[tuple[int, str]]] = []
    if base_pos is not None:
        rot = ring[base_pos:] + ring[:base_pos]
        rev = [rot[0]] + list(reversed(rot[1:]))
        candidates.append(_colectar(rot, True))
        candidates.append(_colectar(rev, True))
    else:
        for shift in range(n):
            rot = ring[shift:] + ring[:shift]
            rev = [rot[0]] + list(reversed(rot[1:]))
            candidates.append(_colectar(rot, False))
            candidates.append(_colectar(rev, False))

    def _rank(s: list[tuple[int, str]]) -> tuple:
        locs = tuple(sorted(p for p, _ in s))
        alpha_at_locs = tuple(sorted((p, _clave_alfabetica_iupac(nm), nm) for p, nm in s))
        return (locs, alpha_at_locs)

    subs = min(candidates, key=_rank) if candidates else []
    if not subs:
        return base, []
    if base == "benceno" and len(subs) == 1:
        nm = subs[0][1]
        if nm == "metil":
            return "tolueno (metilbenceno)", subs
        return f"{nm}benceno", subs
    pref = _unir_prefijos(subs)
    if base == "ácido benzoico":
        return f"ácido {pref}benzoico", subs
    if base == "ácido bencenosulfónico":
        return f"ácido {pref}bencenosulfónico", subs
    return f"{pref}{base}", subs


def _nombrar_benceno_sustituido(mol: Chem.Mol, ring: list[int]) -> Optional[str]:
    nom, _ = _analizar_benceno_sustituido(mol, ring)
    return nom


def _analizar_iupac_es(mol: Optional[Chem.Mol]) -> tuple[Optional[str], list[tuple[int, str]]]:
    """Determina nombre IUPAC en español y lista de sustituyentes/subcadenas detectadas."""
    if mol is None or mol.GetNumAtoms() == 0:
        return None, []
    try:
        m = Chem.Mol(mol)
        Chem.SanitizeMol(m)
    except Exception:
        return None, []

    canon = Chem.MolToSmiles(m, canonical=True, isomericSmiles=False)
    exact_name = _EXACTOS_SMILES_ES.get(canon)

    # Anillo principal (soporta 1 o varios anillos aislados con corchetes [ ] y llaves { })
    rings = [list(r) for r in m.GetRingInfo().AtomRings()]
    if len(rings) >= 1:
        r = _seleccionar_anillo_principal(m, rings)
        if r is not None:
            if len(r) == 6 and all(m.GetAtomWithIdx(i).GetIsAromatic() and m.GetAtomWithIdx(i).GetSymbol() == "C" for i in r):
                nom_ar, subs_ar = _analizar_benceno_sustituido(m, r)
                if exact_name:
                    return exact_name, subs_ar
                if nom_ar:
                    return nom_ar, subs_ar
            if all(m.GetAtomWithIdx(i).GetSymbol() == "C" and not m.GetAtomWithIdx(i).GetIsAromatic() for i in r):
                r_set = set(r)
                n = len(r)

                def _eval_ring(orden: list[int]) -> tuple[tuple, list[int], list[tuple[int, str]]]:
                    dbl_l = [
                        i + 1
                        for i in range(n)
                        if m.GetBondBetweenAtoms(orden[i], orden[(i + 1) % n]).GetBondType() == Chem.BondType.DOUBLE
                    ]
                    sub_l: list[tuple[int, str]] = []
                    for pos, aidx in enumerate(orden, start=1):
                        for nb in m.GetAtomWithIdx(aidx).GetNeighbors():
                            if nb.GetIdx() not in r_set:
                                sub_l.append((pos, _nombrar_sustituyente_alquilo(m, nb.GetIdx(), r_set)))
                    key = (
                        tuple(sorted(dbl_l)) if dbl_l else (999,),
                        tuple(sorted(p for p, _ in sub_l)) if sub_l else (999,),
                        tuple(sorted((p, _clave_alfabetica_iupac(nm)) for p, nm in sub_l)),
                    )
                    return key, dbl_l, sub_l

                best_k = None
                best_dbl: list[int] = []
                best_subs: list[tuple[int, str]] = []
                for shift in range(n):
                    rot = r[shift:] + r[:shift]
                    for orden in (rot, [rot[0]] + list(reversed(rot[1:]))):
                        k, dl, sl = _eval_ring(orden)
                        if best_k is None or k < best_k:
                            best_k, best_dbl, best_subs = k, dl, sl

                pref = _unir_prefijos(best_subs)
                if not best_dbl:
                    suf = "ano"
                elif len(best_dbl) == 1:
                    suf = "eno" if not best_subs else f"-{best_dbl[0]}-eno"
                else:
                    suf = f"a-{','.join(str(x) for x in best_dbl)}-{_MULTI_PREF.get(len(best_dbl), '')}eno"
                if exact_name:
                    return exact_name, best_subs
                return f"{pref}ciclo{_raiz_c(n)}{suf}", best_subs

    # Cadenas acíclicas principales (alcanos, alquenos, alquinos, alcoholes, aldehídos, cetonas, ácidos, haluros)
    if len(rings) > 0:
        return exact_name, []

    # Detectar grupo funcional principal por prioridad
    princ_type = ""
    princ_atoms: set[int] = set()
    for a in m.GetAtoms():
        if a.GetSymbol() != "C":
            continue
        ai = a.GetIdx()
        nbs = a.GetNeighbors()
        has_dbl_o = any(nb.GetSymbol() == "O" and m.GetBondBetweenAtoms(ai, nb.GetIdx()).GetBondType() == Chem.BondType.DOUBLE for nb in nbs)
        has_oh = any(nb.GetSymbol() == "O" and nb.GetTotalNumHs() >= 1 and m.GetBondBetweenAtoms(ai, nb.GetIdx()).GetBondType() == Chem.BondType.SINGLE for nb in nbs)
        if has_dbl_o and has_oh:
            princ_type = "acid"
            princ_atoms.add(ai)
    if not princ_type:
        for a in m.GetAtoms():
            if a.GetSymbol() == "C":
                ai = a.GetIdx()
                has_dbl_o = any(nb.GetSymbol() == "O" and m.GetBondBetweenAtoms(ai, nb.GetIdx()).GetBondType() == Chem.BondType.DOUBLE for nb in a.GetNeighbors())
                if has_dbl_o and a.GetTotalNumHs() >= 1:
                    princ_type = "aldehyde"
                    princ_atoms.add(ai)
    if not princ_type:
        for a in m.GetAtoms():
            if a.GetSymbol() == "C":
                ai = a.GetIdx()
                has_dbl_o = any(nb.GetSymbol() == "O" and m.GetBondBetweenAtoms(ai, nb.GetIdx()).GetBondType() == Chem.BondType.DOUBLE for nb in a.GetNeighbors())
                if has_dbl_o and sum(1 for nb in a.GetNeighbors() if nb.GetSymbol() == "C") >= 2:
                    princ_type = "ketone"
                    princ_atoms.add(ai)
    if not princ_type:
        for a in m.GetAtoms():
            if a.GetSymbol() == "O" and a.GetTotalNumHs() >= 1:
                for nb in a.GetNeighbors():
                    if nb.GetSymbol() == "C":
                        princ_type = "alcohol"
                        princ_atoms.add(nb.GetIdx())
    if not princ_type:
        for a in m.GetAtoms():
            if a.GetSymbol() == "N" and a.GetTotalNumHs() >= 1:
                for nb in a.GetNeighbors():
                    if nb.GetSymbol() == "C":
                        princ_type = "amine"
                        princ_atoms.add(nb.GetIdx())

    # También incluir carbonos con doble/triple enlace
    unsat_c: set[int] = set()
    for b in m.GetBonds():
        if b.GetBondType() in (Chem.BondType.DOUBLE, Chem.BondType.TRIPLE):
            if b.GetBeginAtom().GetSymbol() == "C" and b.GetEndAtom().GetSymbol() == "C":
                unsat_c.add(b.GetBeginAtomIdx())
                unsat_c.add(b.GetEndAtomIdx())

    req = princ_atoms if princ_atoms else unsat_c
    chain = _mejor_cadena_carbonos(m, req)
    if not chain:
        return exact_name, []

    # Evaluar ambos sentidos de numeración para minimizar grupo principal -> insaturación -> sustituyentes -> orden alfabético
    def _evaluar(ord_c: list[int]) -> tuple[tuple, list[tuple[int, str]], list[int], list[int]]:
        c_set = set(ord_c)
        princ_locs = [i + 1 for i, ai in enumerate(ord_c) if ai in princ_atoms]
        dbl_locs: list[int] = []
        trp_locs: list[int] = []
        for i in range(len(ord_c) - 1):
            bt = m.GetBondBetweenAtoms(ord_c[i], ord_c[i + 1]).GetBondType()
            if bt == Chem.BondType.DOUBLE:
                dbl_locs.append(i + 1)
            elif bt == Chem.BondType.TRIPLE:
                trp_locs.append(i + 1)
        subs: list[tuple[int, str]] = []
        for i, ai in enumerate(ord_c):
            for nb in m.GetAtomWithIdx(ai).GetNeighbors():
                ni = nb.GetIdx()
                if ni in c_set:
                    continue
                if princ_type in ("acid", "aldehyde", "ketone") and nb.GetSymbol() == "O":
                    continue
                if princ_type == "alcohol" and nb.GetSymbol() == "O" and nb.GetTotalNumHs() >= 1:
                    continue
                if princ_type == "amine" and nb.GetSymbol() == "N" and nb.GetTotalNumHs() >= 1:
                    continue
                subs.append((i + 1, _nombrar_sustituyente_alquilo(m, ni, c_set)))
        key = (
            tuple(sorted(princ_locs)) if princ_locs else (999,),
            tuple(sorted(dbl_locs + trp_locs)) if (dbl_locs or trp_locs) else (999,),
            tuple(sorted(p for p, _ in subs)) if subs else (999,),
            tuple(sorted((p, _clave_alfabetica_iupac(nm)) for p, nm in subs)),
        )
        return key, subs, dbl_locs, trp_locs

    k1, sub1, d1, t1 = _evaluar(chain)
    k2, sub2, d2, t2 = _evaluar(list(reversed(chain)))
    if k2 < k1:
        chain = list(reversed(chain))
        subs, dbl_locs, trp_locs = sub2, d2, t2
    else:
        subs, dbl_locs, trp_locs = sub1, d1, t1

    n_c = len(chain)
    raiz = _raiz_c(n_c)
    pref = _unir_prefijos(subs)

    # Infijo de insaturación
    if dbl_locs and not trp_locs:
        if n_c <= 3 and len(dbl_locs) == 1:
            inf = "en"
        elif len(dbl_locs) == 1:
            inf = f"-{dbl_locs[0]}-en"
        else:
            inf = f"a-{','.join(str(x) for x in dbl_locs)}-{_MULTI_PREF.get(len(dbl_locs), '')}en"
    elif trp_locs and not dbl_locs:
        if n_c <= 3 and len(trp_locs) == 1:
            inf = "in"
        elif len(trp_locs) == 1:
            inf = f"-{trp_locs[0]}-in"
        else:
            inf = f"a-{','.join(str(x) for x in trp_locs)}-{_MULTI_PREF.get(len(trp_locs), '')}in"
    elif dbl_locs and trp_locs:
        inf = f"-{','.join(str(x) for x in dbl_locs)}-en-{','.join(str(x) for x in trp_locs)}-in"
    else:
        inf = "an"

    princ_locs = [i + 1 for i, ai in enumerate(chain) if ai in princ_atoms]
    if exact_name:
        return exact_name, subs
    if princ_type == "acid":
        if len(princ_locs) >= 2:
            return f"ácido {pref}{raiz}{inf}odioico", subs
        return f"ácido {pref}{raiz}{inf}oico", subs
    if princ_type == "aldehyde":
        if len(princ_locs) >= 2:
            return f"{pref}{raiz}{inf}odial", subs
        return f"{pref}{raiz}{inf}al", subs
    if princ_type == "ketone":
        locs = ",".join(str(x) for x in princ_locs)
        mult = _MULTI_PREF.get(len(princ_locs), "")
        if n_c == 3 and len(princ_locs) == 1:
            return f"{pref}{raiz}{inf}-2-ona", subs
        return f"{pref}{raiz}{inf}-{locs}-{mult}ona", subs
    if princ_type == "alcohol":
        locs = ",".join(str(x) for x in princ_locs)
        mult = _MULTI_PREF.get(len(princ_locs), "")
        if n_c <= 2 and len(princ_locs) == 1 and not dbl_locs and not trp_locs:
            return f"{pref}{raiz}{inf}ol", subs
        return f"{pref}{raiz}{inf}-{locs}-{mult}ol", subs
    if princ_type == "amine":
        locs = ",".join(str(x) for x in princ_locs)
        if n_c <= 2 and len(princ_locs) == 1:
            return f"{pref}{raiz}{inf}amina", subs
        return f"{pref}{raiz}{inf}-{locs}-amina", subs
    # Hidrocarburo (alcano/alqueno/alquino) o haluro/nitro
    return f"{pref}{raiz}{inf}o", subs


def nombrar_iupac_es(mol: Optional[Chem.Mol]) -> Optional[str]:
    """Determina un nombre IUPAC en español 100% offline usando RDKit."""
    nom, _ = _analizar_iupac_es(mol)
    return nom


def describir_subcadenas_es(mol: Optional[Chem.Mol]) -> list[str]:
    """Devuelve las subcadenas/ramas y sustituyentes detectados en español (ej. '1-(3-bromobutil)')."""
    _, subs = _analizar_iupac_es(mol)
    return _formatear_lista_subcadenas(subs)

# ==================== 3. BASE CURADA EN ESPAÑOL ====================

"""Datos didácticos curados en español para LQO (sin inventar datos con IA)."""
from typing import Any

# Ejemplos precargados (clave -> dict)
MOLECULAS_CURADAS: list[dict[str, Any]] = [
    {
        "iupac": "3-fenilbutan-2-ol",
        "comun": "Alcohol α-metilbencil metílico",
        "smiles": "CC(O)C(C)c1ccccc1",
        "familia": "Alcohol secundario aromático",
        "pista": "Cadena principal de 4 carbonos con -OH en C2 (mayor prioridad que el fenilo en C3).",
        "nota": "Tiene 2 centros quirales (C2 y C3): presenta 4 estereoisómeros posibles (2 pares de enantiómeros).",
        "ebullicion": "≈ 214 °C",
    },
    {
        "iupac": "propan-2-ona",
        "comun": "Acetona",
        "smiles": "CC(=O)C",
        "familia": "Cetona",
        "pista": "Cadena de 3 carbonos con grupo carbonilo C=O interno.",
        "nota": "Solvente polar aprótico clásico en reacciones SN2.",
        "ebullicion": "56.1 °C",
    },
    {
        "iupac": "metilbenceno",
        "comun": "Tolueno",
        "smiles": "Cc1ccccc1",
        "familia": "Hidrocarburo aromático",
        "pista": "Anillo de benceno con un único sustituyente metilo (-CH3).",
        "nota": "El metilo es activante y orientador orto/para en sustitución electrofílica aromática.",
        "ebullicion": "110.6 °C",
    },
    {
        "iupac": "ácido etanoico",
        "comun": "Ácido acético",
        "smiles": "CC(=O)O",
        "familia": "Ácido carboxílico",
        "pista": "2 carbonos con grupo carboxilo -COOH terminal.",
        "nota": "Forma dímeros por puentes de hidrógeno; pKa ≈ 4.76.",
        "ebullicion": "117.9 °C",
    },
    {
        "iupac": "etanol",
        "comun": "Alcohol etílico",
        "smiles": "CCO",
        "familia": "Alcohol primario",
        "pista": "2 carbonos con un grupo -OH.",
        "nota": "Solvente polar prótico; miscible con agua por puentes de hidrógeno.",
        "ebullicion": "78.4 °C",
    },
    {
        "iupac": "benceno",
        "comun": "Benceno",
        "smiles": "c1ccccc1",
        "familia": "Aromático",
        "pista": "Anillo plano de 6 carbonos conjugados (6 electrones π, regla de Hückel).",
        "nota": "IDH = 4 (1 anillo + 3 enlaces π conjugados).",
        "ebullicion": "80.1 °C",
    },
    {
        "iupac": "fenol",
        "comun": "Ácido fénico / Hidroxibenceno",
        "smiles": "Oc1ccccc1",
        "familia": "Fenol",
        "pista": "Grupo -OH unido directamente a un anillo aromático.",
        "nota": "Mucho más ácido que un alcohol alifático (pKa ≈ 10.0) por resonancia del ion fenóxido.",
        "ebullicion": "181.7 °C",
    },
    {
        "iupac": "anilina",
        "comun": "Fenilamina / Bencenamina",
        "smiles": "Nc1ccccc1",
        "familia": "Amina aromática",
        "pista": "Grupo -NH2 unido directamente al anillo de benceno.",
        "nota": "Menos básica que las aminas alifáticas porque el par libre del N se deslocaliza en el anillo.",
        "ebullicion": "184.1 °C",
    },
    {
        "iupac": "benzaldehído",
        "comun": "Aldehído benzoico",
        "smiles": "O=Cc1ccccc1",
        "familia": "Aldehído aromático",
        "pista": "Grupo -CHO unido a un anillo de benceno.",
        "nota": "Responsable del aroma a almendras amargas; no tiene hidrógenos α.",
        "ebullicion": "178.1 °C",
    },
    {
        "iupac": "ácido benzoico",
        "comun": "Ácido bencenocarboxílico",
        "smiles": "O=C(O)c1ccccc1",
        "familia": "Ácido carboxílico aromático",
        "pista": "Grupo -COOH unido a un anillo de benceno.",
        "nota": "Conservador alimentario común; pKa ≈ 4.20.",
        "ebullicion": "249.2 °C",
    },
    {
        "iupac": "etenilbenceno",
        "comun": "Estireno",
        "smiles": "C=Cc1ccccc1",
        "familia": "Alqueno aromático",
        "pista": "Grupo vinilo (-CH=CH2) conjugado con un anillo de benceno.",
        "nota": "Monómero industrial del poliestireno (PS).",
        "ebullicion": "145.2 °C",
    },
    {
        "iupac": "nitrobenceno",
        "comun": "Esencia de mirbana",
        "smiles": "O=[N+]([O-])c1ccccc1",
        "familia": "Nitrocompuesto aromático",
        "pista": "Grupo -NO2 fuertemente electroatractor sobre benceno.",
        "nota": "Desactivante y orientador meta en SEA.",
        "ebullicion": "210.8 °C",
    },
    {
        "iupac": "ciclohexano",
        "comun": "Hexahidrobenceno",
        "smiles": "C1CCCCC1",
        "familia": "Cicloalcano",
        "pista": "Anillo saturado de 6 carbonos sp³ (sin enlaces dobles).",
        "nota": "Su conformación de silla elimina la tensión angular y torsional.",
        "ebullicion": "80.7 °C",
    },
    {
        "iupac": "piridina",
        "comun": "Azina",
        "smiles": "c1ccncc1",
        "familia": "Heterociclo aromático",
        "pista": "Anillo aromático de 6 miembros con 1 átomo de nitrógeno.",
        "nota": "Base débil (pKa del ácido conjugado ≈ 5.2); su par libre no participa en el sexteto π.",
        "ebullicion": "115.2 °C",
    },
    {
        "iupac": "etanoato de etilo",
        "comun": "Acetato de etilo",
        "smiles": "CCOC(C)=O",
        "familia": "Éster",
        "pista": "Éster derivado de ácido etanoico + etanol.",
        "nota": "Solvente orgánico de baja toxicidad muy usado en extracciones.",
        "ebullicion": "77.1 °C",
    },
    {
        "iupac": "clorobenceno",
        "comun": "Cloruro de fenilo",
        "smiles": "Clc1ccccc1",
        "familia": "Haluro de arilo",
        "pista": "Átomo de cloro unido directamente a benceno.",
        "nota": "Desactivante por efecto inductivo pero orientador orto/para por resonancia.",
        "ebullicion": "131.7 °C",
    },
]

# Índice rápido por SMILES canónico (se completa en tiempo de ejecución con RDKit)
_INDICE_SMILES: dict[str, dict[str, Any]] = {}


def buscar_curada_por_smiles(smiles_canonico: str) -> dict[str, Any] | None:
    if not _INDICE_SMILES:
        try:
            from rdkit import Chem
            for item in MOLECULAS_CURADAS:
                m = Chem.MolFromSmiles(item["smiles"])
                if m is not None:
                    _INDICE_SMILES[Chem.MolToSmiles(m, canonical=True, isomericSmiles=True)] = item
        except Exception:
            for item in MOLECULAS_CURADAS:
                _INDICE_SMILES[item["smiles"]] = item
    return _INDICE_SMILES.get(smiles_canonico)


# Mecanismos didácticos base (extensible vía JSON en lqo/data/mechanisms/)
MECANISMOS_BASE: list[dict[str, Any]] = [
    {
        "nombre": "Sustitución Nucleofílica Bimolecular (SN2)",
        "categoria": "Sustitución",
        "cinetica": "v = k [Sustrato][Nucleófilo]",
        "pasos": [
            "1. El nucleófilo ataca el carbono electrófilo por la cara opuesta (180°) al grupo saliente.",
            "2. Estado de transición concertado trigonal bipiramidal (pentacoordinado).",
            "3. Salida del grupo saliente con inversión total de configuración (Walden).",
        ],
        "condiciones": "Sustrato metílico o 1° · Nucleófilo fuerte · Solvente polar aprótico (DMSO, acetona, DMF).",
        "ejemplo": "CH3CH2Br + HO⁻ → CH3CH2OH + Br⁻",
    },
    {
        "nombre": "Sustitución Nucleofílica Unimolecular (SN1)",
        "categoria": "Sustitución",
        "cinetica": "v = k [Sustrato]",
        "pasos": [
            "1. Ionización lenta: salida del grupo saliente formando un carbocatión plano sp².",
            "2. Posible transposición de hidruro o metilo si genera un carbocatión más estable.",
            "3. Ataque del nucleófilo por ambas caras → mezcla racémica.",
        ],
        "condiciones": "Sustrato 3°, alílico o bencílico · Solvente polar prótico (H2O, MeOH, EtOH).",
        "ejemplo": "(CH3)3CBr + H2O → (CH3)3COH + HBr",
    },
    {
        "nombre": "Eliminación Bimolecular (E2)",
        "categoria": "Eliminación",
        "cinetica": "v = k [Sustrato][Base]",
        "pasos": [
            "1. La base fuerte abstrae un protón β en conformación anti-periplanar (180°) respecto al grupo saliente.",
            "2. Formación concertada del doble enlace π mientras sale el grupo saliente.",
            "3. Base pequeña → producto Zaitsev (más sustituido); base voluminosa (t-BuOK) → Hofmann.",
        ],
        "condiciones": "Base fuerte · Calentamiento · Geometría anti-periplanar obligatoria.",
        "ejemplo": "2-bromobutano + EtO⁻ → but-2-eno (mayoritario)",
    },
    {
        "nombre": "Eliminación Unimolecular (E1)",
        "categoria": "Eliminación",
        "cinetica": "v = k [Sustrato]",
        "pasos": [
            "1. Formación lenta del carbocatión (igual que SN1).",
            "2. Desprotonación de un carbono β por una base débil o solvente.",
            "3. Se favorece el alqueno más sustituido y estable (Zaitsev).",
        ],
        "condiciones": "Sustrato 3° · Base débil · Alta temperatura · Solvente polar prótico.",
        "ejemplo": "(CH3)3COH + H2SO4 (Δ) → isobuteno + H2O",
    },
    {
        "nombre": "Sustitución Electrofílica Aromática (SEA)",
        "categoria": "Aromáticos",
        "cinetica": "2 etapas (complejo σ / arenio)",
        "pasos": [
            "1. Generación del electrófilo fuerte (ej. NO2⁺, Br⁺, RCO⁺).",
            "2. Ataque del anillo aromático al electrófilo (etapa lenta, pierde aromaticidad) → ion arenio.",
            "3. Desprotonación rápida que restaura la aromaticidad del anillo.",
        ],
        "condiciones": "Ácido de Lewis (FeBr3, AlCl3) o mezcla sulfonítrica (HNO3/H2SO4).",
        "ejemplo": "Benceno + HNO3/H2SO4 → Nitrobenceno + H2O",
    },
    {
        "nombre": "Adición Nucleofílica a Carbonilos",
        "categoria": "Carbonilos",
        "cinetica": "Depende de nucleófilo y catálisis",
        "pasos": [
            "1. El nucleófilo ataca al carbono carbonílico electrófilo (δ+) según ángulo de Bürgi-Dunitz (~107°).",
            "2. El enlace π C=O se rompe formando un alcóxido tetraédrico.",
            "3. Protonación del oxígeno para generar el alcohol correspondiente.",
        ],
        "condiciones": "Aldehídos más reactivos que cetonas (menos impedimento estérico y menor donación inductiva).",
        "ejemplo": "Acetona + NaBH4 / H3O⁺ → propan-2-ol",
    },
]

# Tabla de referencia pKa (valores aproximados clásicos de Bruice / Wade)
TABLA_PKA: list[tuple[str, str, str]] = [
    ("HI / HCl / H2SO4", "Ácidos minerales fuertes", "−10 a −7"),
    ("R-SO3H", "Ácidos sulfónicos", "≈ −6.5"),
    ("R-COOH", "Ácidos carboxílicos", "3.8 – 5.0"),
    ("NH4⁺ / R-NH3⁺", "Iones amonio", "9.2 – 11.0"),
    ("Ar-OH", "Fenoles", "≈ 10.0"),
    ("R-SH", "Tioles", "≈ 10.5"),
    ("H2O", "Agua", "15.7"),
    ("R-OH", "Alcoholes", "16 – 18"),
    ("R-CO-CH3", "Cetonas (protón α)", "≈ 20"),
    ("R-C≡C-H", "Alquinos terminales", "≈ 25"),
    ("NH3 / R-NH2", "Amoníaco / Aminas", "36 – 40"),
    ("H2C=CH2", "Alquenos", "≈ 44"),
    ("R-CH3", "Alcanos", "≈ 50"),
]

# Tarjetas didácticas para repaso rápido
FLASHCARDS: list[tuple[str, str]] = [
    ("¿Qué es la regla de Hückel para aromaticidad?", "Anillo cíclico, plano, completamente conjugado y con 4n + 2 electrones π (2, 6, 10, 14…)."),
    ("¿Cuándo gana SN2 frente a SN1?", "Con sustrato metílico o primario, nucleófilo fuerte y solvente polar aprótico (acetona, DMSO, DMF)."),
    ("¿Qué es la inversión de Walden?", "Inversión tridimensional del centro quiral en una reacción SN2 porque el nucleófilo entra a 180° del grupo saliente."),
    ("¿Regla de Zaitsev vs Hofmann en E2?", "Zaitsev da el alqueno más sustituido (base pequeña). Hofmann da el menos sustituido (base voluminosa como t-BuOK)."),
    ("¿Cómo calcular el IDH rápidamente?", "IDH = (2C + 2 + N − H − X) / 2. Cada anillo o enlace π aporta 1 unidad de insaturación."),
    ("¿Por qué el fenol es más ácido que el etanol?", "Porque la base conjugada (fenóxido) estabiliza la carga negativa por resonancia en el anillo aromático."),
    ("¿Banda típica de -OH en IR?", "Banda ancha e intensa alrededor de 3200–3600 cm⁻¹ (estiramiento O–H por puentes de hidrógeno)."),
    ("¿Banda típica de C=O en IR?", "Pico muy intenso y agudo cerca de 1680–1750 cm⁻¹."),
]

# ==================== 3B. 30 MECANISMOS GRÁFICOS ANIMADOS ====================

"""Base gráfica extensa de mecanismos orgánicos con electrones y flechas curvas animadas."""
from typing import Any

# Cada paso tiene:
#  titulo, texto, tipo (reactivos | ts | intermedio | producto)
#  nodos: list[{id, label, x, y, color?, charge?, lp?, rad?, ring?}]  (x,y en espacio 0..100 x 0..100)
#  enlaces: list[{a, b, order (1,2,3,0=parcial), dash?}]
#  flechas: list[{from:[x,y], to:[x,y], ctrl:[x,y], e (2 o 1), color?}]
MECANISMOS_GRAFICOS: list[dict[str, Any]] = [
    {
        "id": "sn2",
        "nombre": "SN2 — Sustitución Nucleofílica Bimolecular",
        "categoria": "Sustitución",
        "cinetica": "v = k [Sustrato][Nu⁻]",
        "condiciones": "Sustrato metílico o 1° · Nucleófilo fuerte · Solvente polar aprótico (acetona, DMSO, DMF).",
        "estereo": "Inversión total de configuración (Walden).",
        "ejemplo": "HO⁻ + CH₃–Br → HO–CH₃ + Br⁻",
        "pasos": [
            {
                "titulo": "1. Ataque dorsal del nucleófilo (concertado)",
                "texto": "El par libre del HO⁻ ataca el C electrófilo (δ+) a 180° del Br mientras el enlace C–Br se rompe.",
                "nodos": [
                    {"id": "nu", "label": "HO", "x": 16, "y": 50, "color": "#ef4444", "charge": "−", "lp": "top,bottom,left"},
                    {"id": "c", "label": "C", "x": 48, "y": 50, "charge": "δ+"},
                    {"id": "h1", "label": "H", "x": 42, "y": 24},
                    {"id": "h2", "label": "H", "x": 42, "y": 76},
                    {"id": "h3", "label": "CH₃", "x": 62, "y": 24},
                    {"id": "lg", "label": "Br", "x": 82, "y": 50, "color": "#b45309", "charge": "δ−", "lp": "top,bottom,right"},
                ],
                "enlaces": [
                    {"a": "c", "b": "h1", "order": 1}, {"a": "c", "b": "h2", "order": 1},
                    {"a": "c", "b": "h3", "order": 1}, {"a": "c", "b": "lg", "order": 1},
                ],
                "flechas": [
                    {"from": [24, 46], "ctrl": [34, 24], "to": [45, 44], "e": 2, "color": "#38bdf8"},
                    {"from": [62, 47], "ctrl": [70, 28], "to": [78, 42], "e": 2, "color": "#fb7185"},
                ],
            },
            {
                "titulo": "2. Estado de transición [‡] (pentacoordinado)",
                "texto": "Los sustituyentes quedan en un plano trigonal; los enlaces O···C y C···Br son parciales (50%).",
                "nodos": [
                    {"id": "nu", "label": "HO", "x": 20, "y": 50, "color": "#ef4444", "charge": "δ−"},
                    {"id": "c", "label": "C", "x": 50, "y": 50},
                    {"id": "h1", "label": "H", "x": 50, "y": 22},
                    {"id": "h2", "label": "H", "x": 50, "y": 78},
                    {"id": "lg", "label": "Br", "x": 80, "y": 50, "color": "#b45309", "charge": "δ−"},
                ],
                "enlaces": [
                    {"a": "nu", "b": "c", "order": 0}, {"a": "c", "b": "lg", "order": 0},
                    {"a": "c", "b": "h1", "order": 1}, {"a": "c", "b": "h2", "order": 1},
                ],
                "flechas": [],
            },
            {
                "titulo": "3. Producto con inversión de Walden",
                "texto": "El alcohol se forma con geometría invertida y el ion Br⁻ sale llevándose el par de electrones.",
                "nodos": [
                    {"id": "nu", "label": "HO", "x": 20, "y": 50, "color": "#ef4444", "lp": "top,bottom"},
                    {"id": "c", "label": "C", "x": 46, "y": 50},
                    {"id": "h1", "label": "H", "x": 58, "y": 24},
                    {"id": "h2", "label": "H", "x": 58, "y": 76},
                    {"id": "lg", "label": "Br", "x": 84, "y": 50, "color": "#b45309", "charge": "−", "lp": "top,bottom,left,right"},
                ],
                "enlaces": [
                    {"a": "nu", "b": "c", "order": 1}, {"a": "c", "b": "h1", "order": 1}, {"a": "c", "b": "h2", "order": 1},
                ],
                "flechas": [],
            },
        ],
    },
    {
        "id": "sn1",
        "nombre": "SN1 — Sustitución Nucleofílica Unimolecular",
        "categoria": "Sustitución",
        "cinetica": "v = k [Sustrato]",
        "condiciones": "Sustrato 3°, alílico o bencílico · Solvente polar prótico (H₂O, MeOH, EtOH).",
        "estereo": "Mezcla racémica (ataque por ambas caras del carbocatión plano).",
        "ejemplo": "(CH₃)₃C–Br + H₂O → (CH₃)₃C–OH + HBr",
        "pasos": [
            {
                "titulo": "1. Ionización lenta (heterólisis)",
                "texto": "El enlace C–Br se rompe hacia el bromo formando un carbocatión terciario estable.",
                "nodos": [
                    {"id": "m1", "label": "CH₃", "x": 22, "y": 26}, {"id": "m2", "label": "CH₃", "x": 22, "y": 74},
                    {"id": "c", "label": "C", "x": 46, "y": 50}, {"id": "m3", "label": "CH₃", "x": 46, "y": 18},
                    {"id": "lg", "label": "Br", "x": 78, "y": 50, "color": "#b45309", "lp": "top,bottom,right"},
                ],
                "enlaces": [
                    {"a": "c", "b": "m1", "order": 1}, {"a": "c", "b": "m2", "order": 1},
                    {"a": "c", "b": "m3", "order": 1}, {"a": "c", "b": "lg", "order": 1},
                ],
                "flechas": [
                    {"from": [60, 48], "ctrl": [67, 26], "to": [75, 42], "e": 2, "color": "#fb7185"},
                ],
            },
            {
                "titulo": "2. Ataque nucleofílico al carbocatión sp²",
                "texto": "El agua (H₂O) dona un par libre al orbital p vacío del carbocatión plano por delante o por detrás.",
                "nodos": [
                    {"id": "nu", "label": "H₂O", "x": 18, "y": 50, "color": "#ef4444", "lp": "top,bottom"},
                    {"id": "c", "label": "C", "x": 52, "y": 50, "charge": "+"},
                    {"id": "m1", "label": "CH₃", "x": 72, "y": 24}, {"id": "m2", "label": "CH₃", "x": 72, "y": 76},
                    {"id": "m3", "label": "CH₃", "x": 82, "y": 50},
                ],
                "enlaces": [
                    {"a": "c", "b": "m1", "order": 1}, {"a": "c", "b": "m2", "order": 1}, {"a": "c", "b": "m3", "order": 1},
                ],
                "flechas": [
                    {"from": [26, 44], "ctrl": [37, 20], "to": [49, 44], "e": 2, "color": "#38bdf8"},
                ],
            },
            {
                "titulo": "3. Desprotonación rápida → alcohol",
                "texto": "Otra molécula de H₂O retira un H⁺ del ion oxonio formando el alcohol terciario neutro.",
                "nodos": [
                    {"id": "b", "label": "H₂O", "x": 14, "y": 28, "color": "#ef4444", "lp": "right"},
                    {"id": "h", "label": "H", "x": 32, "y": 32},
                    {"id": "o", "label": "O", "x": 42, "y": 52, "color": "#ef4444", "charge": "+"},
                    {"id": "c", "label": "C(CH₃)₃", "x": 74, "y": 52},
                ],
                "enlaces": [{"a": "h", "b": "o", "order": 1}, {"a": "o", "b": "c", "order": 1}],
                "flechas": [
                    {"from": [22, 26], "ctrl": [26, 12], "to": [30, 26], "e": 2, "color": "#38bdf8"},
                    {"from": [36, 41], "ctrl": [45, 30], "to": [44, 45], "e": 2, "color": "#fb7185"},
                ],
            },
        ],
    },
    {
        "id": "e2",
        "nombre": "E2 — Eliminación Bimolecular (Zaitsev / Hofmann)",
        "categoria": "Eliminación",
        "cinetica": "v = k [Sustrato][Base]",
        "condiciones": "Base fuerte (EtO⁻ o t-BuOK) · Calor · H β anti-periplanar (180°) al grupo saliente.",
        "estereo": "Estereoespecífica (anti-periplanar). Base pequeña → Zaitsev; voluminosa → Hofmann.",
        "ejemplo": "CH₃–CH(Br)–CH₂–CH₃ + EtO⁻ → CH₃–CH=CH–CH₃ + EtOH + Br⁻",
        "pasos": [
            {
                "titulo": "1. Abstracción concertada del protón β",
                "texto": "3 flechas simultáneas: la base toma H β, los electrones C–H forman el enlace π y Br⁻ sale.",
                "nodos": [
                    {"id": "b", "label": "RO", "x": 14, "y": 24, "color": "#ef4444", "charge": "−", "lp": "bottom,right"},
                    {"id": "h", "label": "H", "x": 36, "y": 24},
                    {"id": "cb", "label": "Cβ", "x": 36, "y": 52},
                    {"id": "ca", "label": "Cα", "x": 64, "y": 52},
                    {"id": "lg", "label": "Br", "x": 64, "y": 80, "color": "#b45309", "lp": "left,right,bottom"},
                ],
                "enlaces": [
                    {"a": "h", "b": "cb", "order": 1}, {"a": "cb", "b": "ca", "order": 1}, {"a": "ca", "b": "lg", "order": 1},
                ],
                "flechas": [
                    {"from": [22, 23], "ctrl": [28, 10], "to": [33, 21], "e": 2, "color": "#38bdf8"},
                    {"from": [36, 36], "ctrl": [50, 32], "to": [50, 48], "e": 2, "color": "#10b981"},
                    {"from": [64, 65], "ctrl": [78, 66], "to": [70, 78], "e": 2, "color": "#fb7185"},
                ],
            },
            {
                "titulo": "2. Alqueno formado + ROH + Br⁻",
                "texto": "Se obtiene el doble enlace C=C en un solo paso sin formar carbocatión.",
                "nodos": [
                    {"id": "cb", "label": "RCH", "x": 28, "y": 50},
                    {"id": "ca", "label": "CHR'", "x": 58, "y": 50},
                    {"id": "lg", "label": "Br", "x": 84, "y": 50, "color": "#b45309", "charge": "−", "lp": "top,bottom,left,right"},
                ],
                "enlaces": [{"a": "cb", "b": "ca", "order": 2}],
                "flechas": [],
            },
        ],
    },
    {
        "id": "e1",
        "nombre": "E1 — Eliminación Unimolecular",
        "categoria": "Eliminación",
        "cinetica": "v = k [Sustrato]",
        "condiciones": "Sustrato 3° · Base débil · Alta temperatura · Solvente polar prótico.",
        "estereo": "Regla de Zaitsev (alqueno más sustituido y estable).",
        "ejemplo": "(CH₃)₃C–OH + H₂SO₄ (Δ) → (CH₃)₂C=CH₂ + H₂O",
        "pasos": [
            {
                "titulo": "1. Formación del carbocatión terciario",
                "texto": "Sale el grupo saliente (ej. H₂O tras protonar -OH) dejando un carbocatión plano sp².",
                "nodos": [
                    {"id": "c", "label": "C", "x": 38, "y": 50},
                    {"id": "m", "label": "(CH₃)₂", "x": 16, "y": 50},
                    {"id": "ch3", "label": "CH₃", "x": 38, "y": 22},
                    {"id": "lg", "label": "OH₂", "x": 76, "y": 50, "color": "#ef4444", "charge": "+"},
                ],
                "enlaces": [
                    {"a": "c", "b": "m", "order": 1}, {"a": "c", "b": "ch3", "order": 1}, {"a": "c", "b": "lg", "order": 1},
                ],
                "flechas": [
                    {"from": [54, 48], "ctrl": [62, 26], "to": [72, 42], "e": 2, "color": "#fb7185"},
                ],
            },
            {
                "titulo": "2. Pérdida de H⁺ β → alqueno Zaitsev",
                "texto": "Una base débil (H₂O o HSO₄⁻) desprotona un carbono vecino formando el doble enlace.",
                "nodos": [
                    {"id": "b", "label": "H₂O", "x": 14, "y": 24, "color": "#ef4444", "lp": "right"},
                    {"id": "h", "label": "H", "x": 36, "y": 24},
                    {"id": "cb", "label": "CH₂", "x": 36, "y": 54},
                    {"id": "ca", "label": "C(CH₃)₂", "x": 68, "y": 54, "charge": "+"},
                ],
                "enlaces": [{"a": "h", "b": "cb", "order": 1}, {"a": "cb", "b": "ca", "order": 1}],
                "flechas": [
                    {"from": [22, 23], "ctrl": [28, 10], "to": [33, 21], "e": 2, "color": "#38bdf8"},
                    {"from": [36, 38], "ctrl": [50, 34], "to": [52, 50], "e": 2, "color": "#10b981"},
                ],
            },
        ],
    },
    {
        "id": "e1cb",
        "nombre": "E1cB — Eliminación por Base Conjugada",
        "categoria": "Eliminación",
        "cinetica": "v = k [Sustrato][Base] (reversible)",
        "condiciones": "Grupo atractor (C=O, NO₂, CN) en posición β · Mal grupo saliente (-OH, -OR).",
        "estereo": "Intermedio carbanión / enolato estabilizado por resonancia.",
        "ejemplo": "β-hidroxicetona + HO⁻ → enona α,β-insaturada + H₂O",
        "pasos": [
            {
                "titulo": "1. Formación del enolato (carbanión estabilizado)",
                "texto": "La base arranca el protón ácido α al carbonilo formando un enolato estabilizado.",
                "nodos": [
                    {"id": "b", "label": "HO", "x": 14, "y": 26, "color": "#ef4444", "charge": "−", "lp": "right"},
                    {"id": "h", "label": "H", "x": 32, "y": 26},
                    {"id": "ca", "label": "CH", "x": 32, "y": 56},
                    {"id": "co", "label": "C=O", "x": 32, "y": 82, "color": "#ef4444"},
                    {"id": "cb", "label": "CH₂", "x": 62, "y": 56},
                    {"id": "oh", "label": "OH", "x": 84, "y": 56, "color": "#ef4444"},
                ],
                "enlaces": [
                    {"a": "h", "b": "ca", "order": 1}, {"a": "ca", "b": "co", "order": 1},
                    {"a": "ca", "b": "cb", "order": 1}, {"a": "cb", "b": "oh", "order": 1},
                ],
                "flechas": [
                    {"from": [20, 26], "ctrl": [25, 14], "to": [29, 23], "e": 2, "color": "#38bdf8"},
                    {"from": [32, 38], "ctrl": [44, 42], "to": [38, 50], "e": 2, "color": "#10b981"},
                ],
            },
            {
                "titulo": "2. Expulsión del grupo saliente (-OH)",
                "texto": "El par libre del carbanión empuja hacia el doble enlace expulsando HO⁻.",
                "nodos": [
                    {"id": "ca", "label": "CH", "x": 28, "y": 52, "charge": "−", "lp": "top"},
                    {"id": "co", "label": "C=O", "x": 28, "y": 80, "color": "#ef4444"},
                    {"id": "cb", "label": "CH₂", "x": 58, "y": 52},
                    {"id": "oh", "label": "OH", "x": 84, "y": 52, "color": "#ef4444"},
                ],
                "enlaces": [
                    {"a": "ca", "b": "co", "order": 1}, {"a": "ca", "b": "cb", "order": 1}, {"a": "cb", "b": "oh", "order": 1},
                ],
                "flechas": [
                    {"from": [28, 42], "ctrl": [43, 28], "to": [45, 48], "e": 2, "color": "#38bdf8"},
                    {"from": [69, 49], "ctrl": [75, 30], "to": [80, 44], "e": 2, "color": "#fb7185"},
                ],
            },
        ],
    },
    {
        "id": "add_hbr",
        "nombre": "Adición de HBr a Alquenos (Markovnikov)",
        "categoria": "Alquenos",
        "cinetica": "2 etapas vía carbocatión más estable",
        "condiciones": "HBr anhidro o acuoso (sin peróxidos).",
        "estereo": "Regioselectiva Markovnikov (H al C menos sustituido, Br al más sustituido).",
        "ejemplo": "CH₃–CH=CH₂ + H–Br → CH₃–CH(Br)–CH₃",
        "pasos": [
            {
                "titulo": "1. Protonación del enlace π",
                "texto": "Los electrones π atacan al H⁺ de H–Br formando el carbocatión más sustituido (secundario).",
                "nodos": [
                    {"id": "c1", "label": "CH₃CH", "x": 24, "y": 56},
                    {"id": "c2", "label": "CH₂", "x": 54, "y": 56},
                    {"id": "h", "label": "H", "x": 44, "y": 24},
                    {"id": "br", "label": "Br", "x": 76, "y": 24, "color": "#b45309"},
                ],
                "enlaces": [{"a": "c1", "b": "c2", "order": 2}, {"a": "h", "b": "br", "order": 1}],
                "flechas": [
                    {"from": [39, 50], "ctrl": [34, 30], "to": [41, 25], "e": 2, "color": "#10b981"},
                    {"from": [59, 23], "ctrl": [65, 10], "to": [73, 19], "e": 2, "color": "#fb7185"},
                ],
            },
            {
                "titulo": "2. Captura por el ion bromuro (Br⁻)",
                "texto": "El Br⁻ ataca al carbocatión formando el 2-bromopropano.",
                "nodos": [
                    {"id": "c1", "label": "CH₃CH", "x": 32, "y": 58, "charge": "+"},
                    {"id": "c2", "label": "CH₃", "x": 68, "y": 58},
                    {"id": "br", "label": "Br", "x": 32, "y": 22, "color": "#b45309", "charge": "−", "lp": "top,left,right"},
                ],
                "enlaces": [{"a": "c1", "b": "c2", "order": 1}],
                "flechas": [
                    {"from": [32, 31], "ctrl": [18, 40], "to": [28, 52], "e": 2, "color": "#38bdf8"},
                ],
            },
        ],
    },
    {
        "id": "bromination",
        "nombre": "Bromación de Alquenos (Ion Bromonio)",
        "categoria": "Alquenos",
        "cinetica": "Estereoespecífica vía ion bromonio cíclico",
        "condiciones": "Br₂ en CH₂Cl₂ o CCl₄ (oscuridad).",
        "estereo": "Adición ANTI estricta (trans en cicloalquenos).",
        "ejemplo": "C=C + Br₂ → dibromuro vecinal (anti)",
        "pasos": [
            {
                "titulo": "1. Formación del ion bromonio cíclico",
                "texto": "El alqueno ataca a Br₂ mientras un par libre del bromo cierra el puente de 3 miembros.",
                "nodos": [
                    {"id": "c1", "label": "C", "x": 30, "y": 60},
                    {"id": "c2", "label": "C", "x": 62, "y": 60},
                    {"id": "b1", "label": "Br", "x": 46, "y": 30, "color": "#b45309", "lp": "left"},
                    {"id": "b2", "label": "Br", "x": 82, "y": 30, "color": "#b45309"},
                ],
                "enlaces": [{"a": "c1", "b": "c2", "order": 2}, {"a": "b1", "b": "b2", "order": 1}],
                "flechas": [
                    {"from": [46, 54], "ctrl": [40, 42], "to": [44, 35], "e": 2, "color": "#10b981"},
                    {"from": [62, 29], "ctrl": [69, 14], "to": [78, 25], "e": 2, "color": "#fb7185"},
                    {"from": [39, 32], "ctrl": [24, 42], "to": [28, 54], "e": 2, "color": "#38bdf8"},
                ],
            },
            {
                "titulo": "2. Apertura ANTI por Br⁻",
                "texto": "El Br⁻ ataca por la cara opuesta al puente bromonio generando el producto anti-dibromado.",
                "nodos": [
                    {"id": "c1", "label": "C", "x": 30, "y": 54},
                    {"id": "c2", "label": "C", "x": 62, "y": 54},
                    {"id": "b1", "label": "Br", "x": 46, "y": 24, "color": "#b45309", "charge": "+"},
                    {"id": "b2", "label": "Br", "x": 76, "y": 82, "color": "#b45309", "charge": "−", "lp": "right,bottom"},
                ],
                "enlaces": [
                    {"a": "c1", "b": "c2", "order": 1}, {"a": "c1", "b": "b1", "order": 1}, {"a": "c2", "b": "b1", "order": 1},
                ],
                "flechas": [
                    {"from": [72, 74], "ctrl": [68, 66], "to": [64, 59], "e": 2, "color": "#38bdf8"},
                    {"from": [54, 36], "ctrl": [42, 42], "to": [44, 29], "e": 2, "color": "#fb7185"},
                ],
            },
        ],
    },
    {
        "id": "hydroboration",
        "nombre": "Hidroboración-Oxidación (Anti-Markovnikov)",
        "categoria": "Alquenos",
        "cinetica": "Concertada syn (BH₃) + oxidación básica",
        "condiciones": "1) BH₃·THF  2) H₂O₂, NaOH / H₂O.",
        "estereo": "Regioselectiva Anti-Markovnikov · Adición SYN.",
        "ejemplo": "CH₃CH=CH₂ → CH₃CH₂CH₂OH",
        "pasos": [
            {
                "titulo": "1. Adición concertada SYN de BH₃",
                "texto": "El boro entra en el C menos impedido y el H en el C más sustituido simultáneamente por la misma cara.",
                "nodos": [
                    {"id": "c1", "label": "RCH", "x": 28, "y": 62},
                    {"id": "c2", "label": "CH₂", "x": 62, "y": 62},
                    {"id": "h", "label": "H", "x": 28, "y": 28},
                    {"id": "b", "label": "BH₂", "x": 62, "y": 28, "color": "#f472b6"},
                ],
                "enlaces": [{"a": "c1", "b": "c2", "order": 2}, {"a": "h", "b": "b", "order": 1}],
                "flechas": [
                    {"from": [50, 56], "ctrl": [56, 44], "to": [60, 35], "e": 2, "color": "#10b981"},
                    {"from": [44, 28], "ctrl": [34, 42], "to": [30, 54], "e": 2, "color": "#38bdf8"},
                ],
            },
            {
                "titulo": "2. Oxidación con H₂O₂ / HO⁻ → alcohol",
                "texto": "El grupo -BH₂ se sustituye por -OH con retención total de configuración.",
                "nodos": [
                    {"id": "c1", "label": "RCH₂", "x": 26, "y": 54},
                    {"id": "c2", "label": "CH₂", "x": 54, "y": 54},
                    {"id": "oh", "label": "OH", "x": 80, "y": 54, "color": "#ef4444", "lp": "top,bottom"},
                ],
                "enlaces": [{"a": "c1", "b": "c2", "order": 1}, {"a": "c2", "b": "oh", "order": 1}],
                "flechas": [],
            },
        ],
    },
    {
        "id": "alkyne_hydration",
        "nombre": "Hidratación de Alquinos (Tautomería Ceto-Enólica)",
        "categoria": "Alquinos",
        "cinetica": "Vía catión vinílico / enol",
        "condiciones": "H₂O, H₂SO₄, HgSO₄.",
        "estereo": "El enol tautomeriza rápidamente a la cetona más estable (Markovnikov).",
        "ejemplo": "R–C≡CH + H₂O → R–CO–CH₃",
        "pasos": [
            {
                "titulo": "1. Formación del enol",
                "texto": "El alquino terminal se hidrata siguiendo Markovnikov generando un alcohol vinílico (enol).",
                "nodos": [
                    {"id": "r", "label": "R–C", "x": 28, "y": 58},
                    {"id": "c2", "label": "CH₂", "x": 62, "y": 58},
                    {"id": "oh", "label": "OH", "x": 28, "y": 24, "color": "#ef4444", "lp": "left,top"},
                ],
                "enlaces": [{"a": "r", "b": "c2", "order": 2}, {"a": "r", "b": "oh", "order": 1}],
                "flechas": [
                    {"from": [28, 34], "ctrl": [18, 42], "to": [26, 49], "e": 2, "color": "#38bdf8"},
                    {"from": [45, 52], "ctrl": [56, 36], "to": [62, 50], "e": 2, "color": "#10b981"},
                ],
            },
            {
                "titulo": "2. Tautomería hacia la cetona",
                "texto": "La cetona es mucho más estable termodinámicamente que el enol (enlace C=O más fuerte).",
                "nodos": [
                    {"id": "r", "label": "R–C", "x": 30, "y": 58},
                    {"id": "c2", "label": "CH₃", "x": 66, "y": 58},
                    {"id": "o", "label": "O", "x": 30, "y": 24, "color": "#ef4444", "lp": "left,right"},
                ],
                "enlaces": [{"a": "r", "b": "c2", "order": 1}, {"a": "r", "b": "o", "order": 2}],
                "flechas": [],
            },
        ],
    },
    {
        "id": "radical_hal",
        "nombre": "Halogenación Radicalaria (1 e⁻ / Flecha Anzuelo)",
        "categoria": "Radicales",
        "cinetica": "Cadena radicalaria (iniciación, propagación, terminación)",
        "condiciones": "Cl₂ o Br₂ con luz UV (hν) o calor (Δ).",
        "estereo": "Br₂ es mucho más selectivo hacia carbonos 3° que Cl₂.",
        "ejemplo": "CH₄ + Cl₂ (hν) → CH₃Cl + HCl",
        "pasos": [
            {
                "titulo": "1. Iniciación (ruptura homolítica)",
                "texto": "Cada átomo de cloro se queda con 1 electrón (flechas de media punta / 1 e⁻).",
                "nodos": [
                    {"id": "c1", "label": "Cl", "x": 28, "y": 50, "color": "#22c55e"},
                    {"id": "c2", "label": "Cl", "x": 72, "y": 50, "color": "#22c55e"},
                ],
                "enlaces": [{"a": "c1", "b": "c2", "order": 1}],
                "flechas": [
                    {"from": [46, 48], "ctrl": [38, 28], "to": [32, 42], "e": 1, "color": "#facc15"},
                    {"from": [54, 48], "ctrl": [62, 28], "to": [68, 42], "e": 1, "color": "#facc15"},
                ],
            },
            {
                "titulo": "2. Propagación (abstracción de H•)",
                "texto": "El radical Cl• abstrae un átomo de hidrógeno formando HCl y el radical alquilo CH₃•.",
                "nodos": [
                    {"id": "cl", "label": "Cl", "x": 18, "y": 50, "color": "#22c55e", "rad": True},
                    {"id": "h", "label": "H", "x": 48, "y": 50},
                    {"id": "ch3", "label": "CH₃", "x": 78, "y": 50},
                ],
                "enlaces": [{"a": "h", "b": "ch3", "order": 1}],
                "flechas": [
                    {"from": [24, 46], "ctrl": [32, 28], "to": [36, 46], "e": 1, "color": "#facc15"},
                    {"from": [58, 46], "ctrl": [48, 28], "to": [41, 46], "e": 1, "color": "#facc15"},
                    {"from": [66, 52], "ctrl": [72, 68], "to": [76, 58], "e": 1, "color": "#fb923c"},
                ],
            },
            {
                "titulo": "3. Terminación (recombinación)",
                "texto": "Dos radicales se encuentran y forman un enlace covalente extinguiendo la cadena.",
                "nodos": [
                    {"id": "m", "label": "CH₃", "x": 28, "y": 50, "rad": True},
                    {"id": "cl", "label": "Cl", "x": 72, "y": 50, "color": "#22c55e", "rad": True},
                ],
                "enlaces": [],
                "flechas": [
                    {"from": [36, 46], "ctrl": [44, 30], "to": [49, 46], "e": 1, "color": "#10b981"},
                    {"from": [64, 46], "ctrl": [56, 30], "to": [51, 46], "e": 1, "color": "#10b981"},
                ],
            },
        ],
    },
    {
        "id": "sea_nitration",
        "nombre": "Sustitución Electrofílica Aromática (Nitración)",
        "categoria": "Aromáticos",
        "cinetica": "2 etapas (complejo σ / ion arenio)",
        "condiciones": "HNO₃ + H₂SO₄ concentrados (genera NO₂⁺).",
        "estereo": "Los activantes orientan orto/para; los desactivantes (salvo halógenos) orientan meta.",
        "ejemplo": "C₆H₆ + NO₂⁺ → C₆H₅NO₂ + H⁺",
        "pasos": [
            {
                "titulo": "1. Ataque del benceno al electrófilo NO₂⁺",
                "texto": "Un par de electrones π del anillo ataca al N de NO₂⁺ formando el ion arenio (pierde aromaticidad).",
                "nodos": [
                    {"id": "ar", "label": "C₆H₆", "x": 30, "y": 54, "color": "#34d399"},
                    {"id": "no2", "label": "NO₂", "x": 72, "y": 32, "color": "#3b82f6", "charge": "+"},
                ],
                "enlaces": [],
                "flechas": [
                    {"from": [40, 48], "ctrl": [52, 24], "to": [64, 31], "e": 2, "color": "#10b981"},
                ],
            },
            {
                "titulo": "2. Desprotonación y recuperación aromática",
                "texto": "La base (HSO₄⁻) retira el protón del carbono sp³; el par de electrones restaura el sexteto aromático.",
                "nodos": [
                    {"id": "b", "label": "HSO₄", "x": 16, "y": 24, "color": "#eab308", "charge": "−", "lp": "right"},
                    {"id": "h", "label": "H", "x": 40, "y": 28},
                    {"id": "ar", "label": "Arenio", "x": 48, "y": 60, "charge": "+"},
                    {"id": "no2", "label": "NO₂", "x": 78, "y": 42, "color": "#3b82f6"},
                ],
                "enlaces": [{"a": "h", "b": "ar", "order": 1}, {"a": "ar", "b": "no2", "order": 1}],
                "flechas": [
                    {"from": [24, 24], "ctrl": [30, 12], "to": [36, 23], "e": 2, "color": "#38bdf8"},
                    {"from": [44, 42], "ctrl": [58, 42], "to": [52, 54], "e": 2, "color": "#10b981"},
                ],
            },
        ],
    },
    {
        "id": "sea_fc",
        "nombre": "Acilación de Friedel-Crafts",
        "categoria": "Aromáticos",
        "cinetica": "Vía catión acilio (R–C≡O⁺) sin transposiciones",
        "condiciones": "RCOCl + AlCl₃ anhidro (1.1 eq).",
        "estereo": "Desactiva el anillo producto, evitando poliacilación.",
        "ejemplo": "Benceno + CH₃COCl / AlCl₃ → Acetofenona",
        "pasos": [
            {
                "titulo": "1. Generación y ataque al ion acilio",
                "texto": "AlCl₃ arranca Cl⁻ produciendo el ion acilio estabilizado por resonancia, atacado por el anillo.",
                "nodos": [
                    {"id": "ar", "label": "Ph", "x": 24, "y": 56, "color": "#34d399"},
                    {"id": "c", "label": "C", "x": 58, "y": 38, "charge": "+"},
                    {"id": "o", "label": "O", "x": 82, "y": 38, "color": "#ef4444"},
                    {"id": "r", "label": "CH₃", "x": 58, "y": 68},
                ],
                "enlaces": [{"a": "c", "b": "o", "order": 3}, {"a": "c", "b": "r", "order": 1}],
                "flechas": [
                    {"from": [34, 50], "ctrl": [44, 26], "to": [54, 34], "e": 2, "color": "#10b981"},
                    {"from": [70, 35], "ctrl": [76, 18], "to": [82, 30], "e": 2, "color": "#fb7185"},
                ],
            },
            {
                "titulo": "2. Arilcetona obtenida (acetofenona)",
                "texto": "Tras desprotonar el complejo σ y agregar H₂O se aísla la cetona aromática.",
                "nodos": [
                    {"id": "ar", "label": "Ph", "x": 26, "y": 56, "color": "#34d399"},
                    {"id": "c", "label": "C", "x": 54, "y": 56},
                    {"id": "o", "label": "O", "x": 54, "y": 24, "color": "#ef4444", "lp": "left,right"},
                    {"id": "r", "label": "CH₃", "x": 82, "y": 56},
                ],
                "enlaces": [{"a": "ar", "b": "c", "order": 1}, {"a": "c", "b": "o", "order": 2}, {"a": "c", "b": "r", "order": 1}],
                "flechas": [],
            },
        ],
    },
    {
        "id": "carbonyl_add",
        "nombre": "Adición Nucleofílica a Carbonilos (NaBH₄ / RMgBr)",
        "categoria": "Carbonilos",
        "cinetica": "Ángulo de ataque Bürgi-Dunitz (~107°)",
        "condiciones": "Aldehídos > cetonas en reactividad (menor impedimento estérico).",
        "estereo": "Genera un alcohol nuevo (si los grupos R₁≠R₂, mezcla racémica).",
        "ejemplo": "R₂C=O + H⁻ (NaBH₄) → R₂CH–OH",
        "pasos": [
            {
                "titulo": "1. Ataque nucleofílico al carbono C=O",
                "texto": "El nucleófilo (H⁻ o R⁻) entra a 107° sobre C=O rompiendo el enlace π hacia el oxígeno.",
                "nodos": [
                    {"id": "nu", "label": "Nu", "x": 18, "y": 64, "color": "#38bdf8", "charge": "−", "lp": "top,left"},
                    {"id": "c", "label": "C", "x": 50, "y": 54, "charge": "δ+"},
                    {"id": "o", "label": "O", "x": 50, "y": 20, "color": "#ef4444", "charge": "δ−", "lp": "left,right"},
                    {"id": "r", "label": "R₁,R₂", "x": 80, "y": 64},
                ],
                "enlaces": [{"a": "c", "b": "o", "order": 2}, {"a": "c", "b": "r", "order": 1}],
                "flechas": [
                    {"from": [26, 58], "ctrl": [34, 42], "to": [46, 52], "e": 2, "color": "#38bdf8"},
                    {"from": [54, 38], "ctrl": [66, 28], "to": [56, 20], "e": 2, "color": "#fb7185"},
                ],
            },
            {
                "titulo": "2. Alcóxido tetraédrico → protonación",
                "texto": "El oxígeno negativo captura un protón del solvente / H₃O⁺ formando el alcohol.",
                "nodos": [
                    {"id": "nu", "label": "Nu", "x": 24, "y": 62, "color": "#38bdf8"},
                    {"id": "c", "label": "C", "x": 50, "y": 54},
                    {"id": "o", "label": "O", "x": 50, "y": 22, "color": "#ef4444", "charge": "−", "lp": "top,left,right"},
                    {"id": "h", "label": "H–OH", "x": 80, "y": 22},
                ],
                "enlaces": [{"a": "nu", "b": "c", "order": 1}, {"a": "c", "b": "o", "order": 1}],
                "flechas": [
                    {"from": [58, 22], "ctrl": [66, 8], "to": [73, 18], "e": 2, "color": "#38bdf8"},
                ],
            },
        ],
    },
    {
        "id": "fischer",
        "nombre": "Esterificación de Fischer (Ácido + Alcohol)",
        "categoria": "Ácidos y Derivados",
        "cinetica": "Equilibrio reversible catalizado por H⁺",
        "condiciones": "RCOOH + R'OH + H₂SO₄ cat. (retirar H₂O desplaza a producto).",
        "estereo": "Mecanismo de adición-eliminación tetraédrico.",
        "ejemplo": "CH₃COOH + EtOH ⇌ CH₃COOEt + H₂O",
        "pasos": [
            {
                "titulo": "1. Activación ácida y ataque del alcohol",
                "texto": "El ácido protona el carbonilo para hacerlo mucho más electrófilo y permite el ataque de R'OH.",
                "nodos": [
                    {"id": "al", "label": "R'OH", "x": 18, "y": 58, "color": "#38bdf8", "lp": "top"},
                    {"id": "c", "label": "C", "x": 52, "y": 52},
                    {"id": "o", "label": "OH", "x": 52, "y": 20, "color": "#ef4444", "charge": "+"},
                    {"id": "oh", "label": "OH", "x": 82, "y": 58, "color": "#ef4444"},
                ],
                "enlaces": [{"a": "c", "b": "o", "order": 2}, {"a": "c", "b": "oh", "order": 1}],
                "flechas": [
                    {"from": [27, 50], "ctrl": [37, 36], "to": [48, 48], "e": 2, "color": "#38bdf8"},
                    {"from": [56, 36], "ctrl": [68, 28], "to": [59, 20], "e": 2, "color": "#fb7185"},
                ],
            },
            {
                "titulo": "2. Expulsión de agua y formación del éster",
                "texto": "Un par libre del -OH regenera el doble enlace C=O expulsando H₂O como buen grupo saliente.",
                "nodos": [
                    {"id": "c", "label": "C", "x": 46, "y": 50},
                    {"id": "o", "label": "OH", "x": 46, "y": 20, "color": "#ef4444", "lp": "left,top"},
                    {"id": "or", "label": "OR'", "x": 20, "y": 64, "color": "#38bdf8"},
                    {"id": "w", "label": "OH₂", "x": 78, "y": 64, "color": "#ef4444", "charge": "+"},
                ],
                "enlaces": [{"a": "c", "b": "o", "order": 1}, {"a": "c", "b": "or", "order": 1}, {"a": "c", "b": "w", "order": 1}],
                "flechas": [
                    {"from": [46, 30], "ctrl": [34, 38], "to": [42, 46], "e": 2, "color": "#10b981"},
                    {"from": [60, 56], "ctrl": [68, 42], "to": [73, 56], "e": 2, "color": "#fb7185"},
                ],
            },
        ],
    },
    {
        "id": "aldol",
        "nombre": "Condensación Aldólica (Enolato)",
        "categoria": "Carbonilos",
        "cinetica": "Formación de nuevo enlace C–C",
        "condiciones": "Base (NaOH / H₂O) · Aldehído o cetona con H α · Calor para deshidratar.",
        "estereo": "Da β-hidroxicarbonilo (aldol) y al calentar, enona α,β-insaturada (E).",
        "ejemplo": "2 CH₃CHO → CH₃CH(OH)CH₂CHO → CH₃CH=CHCHO + H₂O",
        "pasos": [
            {
                "titulo": "1. Ataque del enolato a otro carbonilo",
                "texto": "El carbono α nucleofílico del enolato forma un nuevo enlace C–C atacando al C=O electrófilo.",
                "nodos": [
                    {"id": "en", "label": "CH₂", "x": 24, "y": 54, "charge": "−", "lp": "top"},
                    {"id": "co1", "label": "CHO", "x": 24, "y": 82, "color": "#ef4444"},
                    {"id": "c2", "label": "C", "x": 62, "y": 54, "charge": "δ+"},
                    {"id": "o2", "label": "O", "x": 62, "y": 20, "color": "#ef4444", "lp": "left,right"},
                    {"id": "r2", "label": "R", "x": 84, "y": 64},
                ],
                "enlaces": [{"a": "en", "b": "co1", "order": 1}, {"a": "c2", "b": "o2", "order": 2}, {"a": "c2", "b": "r2", "order": 1}],
                "flechas": [
                    {"from": [32, 48], "ctrl": [46, 30], "to": [58, 48], "e": 2, "color": "#38bdf8"},
                    {"from": [66, 36], "ctrl": [78, 28], "to": [69, 20], "e": 2, "color": "#fb7185"},
                ],
            },
            {
                "titulo": "2. Aldol formado (β-hidroxialdehído)",
                "texto": "Al protonar el alcóxido resulta el aldol; con calor pierde H₂O (vía E1cB) dando la enona.",
                "nodos": [
                    {"id": "c1", "label": "CH₂", "x": 30, "y": 58},
                    {"id": "co1", "label": "CHO", "x": 30, "y": 84, "color": "#ef4444"},
                    {"id": "c2", "label": "CH", "x": 62, "y": 58},
                    {"id": "oh", "label": "OH", "x": 62, "y": 24, "color": "#ef4444", "lp": "left,right"},
                ],
                "enlaces": [{"a": "c1", "b": "co1", "order": 1}, {"a": "c1", "b": "c2", "order": 1}, {"a": "c2", "b": "oh", "order": 1}],
                "flechas": [],
            },
        ],
    },
    {
        "id": "diels_alder",
        "nombre": "Reacción de Diels-Alder [4+2] (Pericíclica)",
        "categoria": "Pericíclicas",
        "cinetica": "Concertada en 1 solo paso (6 e⁻ π aromáticos en el TS)",
        "condiciones": "Dieno conjugado (s-cis) + Dienófilo (con grupos atractores C=O, CN).",
        "estereo": "Estereoespecífica SYN · Regla ENDO preferida.",
        "ejemplo": "1,3-butadieno + eteno → ciclohexeno",
        "pasos": [
            {
                "titulo": "1. Reorganización concertada de 3 pares π",
                "texto": "Las 3 flechas curvas giran simultáneamente formando 2 enlaces σ nuevos y 1 enlace π desplazado.",
                "nodos": [
                    {"id": "d1", "label": "C1", "x": 30, "y": 24},
                    {"id": "d2", "label": "C2", "x": 18, "y": 50},
                    {"id": "d3", "label": "C3", "x": 30, "y": 76},
                    {"id": "e1", "label": "C5", "x": 76, "y": 28, "color": "#38bdf8"},
                    {"id": "e2", "label": "C6", "x": 76, "y": 72, "color": "#38bdf8"},
                ],
                "enlaces": [
                    {"a": "d1", "b": "d2", "order": 2}, {"a": "d2", "b": "d3", "order": 1},
                    {"a": "e1", "b": "e2", "order": 2},
                ],
                "flechas": [
                    {"from": [24, 34], "ctrl": [12, 50], "to": [24, 66], "e": 2, "color": "#10b981"},
                    {"from": [36, 76], "ctrl": [54, 88], "to": [68, 74], "e": 2, "color": "#38bdf8"},
                    {"from": [74, 42], "ctrl": [56, 12], "to": [38, 24], "e": 2, "color": "#fb7185"},
                ],
            },
            {
                "titulo": "2. Ciclohexeno formado (anillo de 6)",
                "texto": "El producto siempre contiene un anillo de ciclohexeno con conservación estereoquímica syn.",
                "nodos": [
                    {"id": "d1", "label": "C1", "x": 36, "y": 22},
                    {"id": "d2", "label": "C2", "x": 20, "y": 50},
                    {"id": "d3", "label": "C3", "x": 36, "y": 78},
                    {"id": "e1", "label": "C5", "x": 70, "y": 22, "color": "#38bdf8"},
                    {"id": "e2", "label": "C6", "x": 70, "y": 78, "color": "#38bdf8"},
                ],
                "enlaces": [
                    {"a": "d1", "b": "d2", "order": 1}, {"a": "d2", "b": "d3", "order": 2},
                    {"a": "d3", "b": "e2", "order": 1}, {"a": "e2", "b": "e1", "order": 1},
                    {"a": "e1", "b": "d1", "order": 1},
                ],
                "flechas": [],
            },
        ],
    },
    {
        "id": "sea_bromacion",
        "nombre": "SEA — Bromación del benceno (Br₂/FeBr₃)",
        "categoria": "Aromáticos",
        "cinetica": "v = k [Benceno][Br₂][FeBr₃]",
        "condiciones": "Br₂ + ácido de Lewis FeBr₃ (o AlBr₃). El benceno NO reacciona con Br₂ solo.",
        "estereo": "Sustitución electrofílica: conserva la aromaticidad al final.",
        "ejemplo": "C₆H₆ + Br₂ —[FeBr₃]→ C₆H₅Br + HBr",
        "pasos": [
            {
                "rol": "Activación del electrófilo",
                "titulo": "1. Polarización de Br₂ por FeBr₃",
                "texto": "FeBr₃ coordina un par libre del bromo, polarizando el enlace Br–Br para generar un fuerte electrófilo.",
                "nodos": [
                    {"id": "b1", "label": "Br", "x": 22, "y": 50, "color": "#b45309", "charge": "δ+", "lp": "top,bottom"},
                    {"id": "b2", "label": "Br", "x": 50, "y": 50, "color": "#b45309", "charge": "+", "lp": "top,bottom"},
                    {"id": "fe", "label": "FeBr₃", "x": 80, "y": 50, "color": "#f59e0b", "charge": "−"},
                ],
                "enlaces": [{"a": "b1", "b": "b2", "order": 1}, {"a": "b2", "b": "fe", "order": 1}],
                "flechas": [{"from": [34, 48], "ctrl": [40, 26], "to": [48, 42], "e": 2, "color": "#fb7185"}],
            },
            {
                "rol": "Etapa lenta (determinante)",
                "titulo": "2. Ataque π al bromo electrófilo → Ion arenio",
                "texto": "Un par π del benceno ataca al Br terminal; se pierde temporalmente la aromaticidad formando el complejo σ (carbocatión arenio).",
                "nodos": [
                    {"id": "c1", "label": "C", "x": 28, "y": 32}, {"id": "c2", "label": "C", "x": 16, "y": 52},
                    {"id": "c3", "label": "C", "x": 28, "y": 72}, {"id": "c4", "label": "C", "x": 48, "y": 72},
                    {"id": "c5", "label": "C", "x": 58, "y": 52}, {"id": "c6", "label": "C", "x": 48, "y": 32},
                    {"id": "b1", "label": "Br⁺", "x": 80, "y": 46, "color": "#b45309"},
                ],
                "enlaces": [
                    {"a": "c1", "b": "c2", "order": 2}, {"a": "c2", "b": "c3", "order": 1},
                    {"a": "c3", "b": "c4", "order": 2}, {"a": "c4", "b": "c5", "order": 1},
                    {"a": "c5", "b": "c6", "order": 2}, {"a": "c6", "b": "c1", "order": 1},
                ],
                "flechas": [{"from": [54, 42], "ctrl": [66, 22], "to": [75, 40], "e": 2, "color": "#38bdf8"}],
            },
            {
                "rol": "Intermedio prioritario (complejo σ)",
                "titulo": "3. Desprotonación y recuperación de aromaticidad",
                "texto": "El ion [FeBr₄]⁻ abstrae el protón del carbono sp³; el par del enlace C–H regenera el sexteto aromático.",
                "nodos": [
                    {"id": "c1", "label": "C", "x": 26, "y": 32}, {"id": "c2", "label": "C", "x": 14, "y": 52},
                    {"id": "c3", "label": "C", "x": 26, "y": 72}, {"id": "c4", "label": "C", "x": 46, "y": 72, "charge": "+"},
                    {"id": "c5", "label": "C", "x": 56, "y": 52}, {"id": "c6", "label": "C", "x": 46, "y": 32},
                    {"id": "br", "label": "Br", "x": 74, "y": 34, "color": "#b45309"},
                    {"id": "h", "label": "H", "x": 72, "y": 66},
                    {"id": "base", "label": "BrFeBr₃⁻", "x": 88, "y": 80, "color": "#f59e0b", "lp": "left"},
                ],
                "enlaces": [
                    {"a": "c1", "b": "c2", "order": 2}, {"a": "c2", "b": "c3", "order": 1},
                    {"a": "c3", "b": "c4", "order": 1}, {"a": "c4", "b": "c5", "order": 1},
                    {"a": "c5", "b": "c6", "order": 1}, {"a": "c6", "b": "c1", "order": 1},
                    {"a": "c5", "b": "br", "order": 1}, {"a": "c5", "b": "h", "order": 1},
                ],
                "flechas": [
                    {"from": [82, 76], "ctrl": [78, 66], "to": [74, 68], "e": 2, "color": "#10b981"},
                    {"from": [64, 59], "ctrl": [56, 72], "to": [50, 62], "e": 2, "color": "#38bdf8"},
                ],
            },
            {
                "rol": "Producto final",
                "titulo": "4. Bromobenceno + HBr + FeBr₃ regenerado",
                "texto": "El catalizador FeBr₃ se recupera intacto. Producto principal aromático estable: bromobenceno.",
                "nodos": [
                    {"id": "c1", "label": "C", "x": 30, "y": 30}, {"id": "c2", "label": "C", "x": 18, "y": 50},
                    {"id": "c3", "label": "C", "x": 30, "y": 70}, {"id": "c4", "label": "C", "x": 50, "y": 70},
                    {"id": "c5", "label": "C", "x": 62, "y": 50}, {"id": "c6", "label": "C", "x": 50, "y": 30},
                    {"id": "br", "label": "Br", "x": 82, "y": 50, "color": "#b45309", "lp": "top,bottom,right"},
                ],
                "enlaces": [
                    {"a": "c1", "b": "c2", "order": 2}, {"a": "c2", "b": "c3", "order": 1},
                    {"a": "c3", "b": "c4", "order": 2}, {"a": "c4", "b": "c5", "order": 1},
                    {"a": "c5", "b": "c6", "order": 2}, {"a": "c6", "b": "c1", "order": 1},
                    {"a": "c5", "b": "br", "order": 1},
                ],
                "flechas": [],
            },
        ],
    },
    {
        "id": "sea_sulfonacion",
        "nombre": "SEA — Sulfonación del benceno (SO₃/H₂SO₄)",
        "categoria": "Aromáticos",
        "cinetica": "Reversible (desulfonación con vapor ácido)",
        "condiciones": "Ácido sulfúrico fumante (óleum: SO₃ en H₂SO₄).",
        "estereo": "Útil como grupo protector bloqueante en síntesis aromática.",
        "ejemplo": "C₆H₆ + SO₃ —[H₂SO₄]→ C₆H₅SO₃H",
        "pasos": [
            {
                "rol": "Etapa lenta",
                "titulo": "1. Ataque del anillo π al azufre de SO₃",
                "texto": "El SO₃ es un electrófilo neutro muy fuerte por el efecto atractor de sus 3 oxígenos.",
                "nodos": [
                    {"id": "ar", "label": "Ph", "x": 22, "y": 50},
                    {"id": "s", "label": "S", "x": 58, "y": 50, "color": "#eab308", "charge": "δ+"},
                    {"id": "o1", "label": "O", "x": 58, "y": 22, "color": "#ef4444"},
                    {"id": "o2", "label": "O", "x": 82, "y": 40, "color": "#ef4444"},
                    {"id": "o3", "label": "O", "x": 82, "y": 66, "color": "#ef4444"},
                ],
                "enlaces": [
                    {"a": "s", "b": "o1", "order": 2}, {"a": "s", "b": "o2", "order": 2}, {"a": "s", "b": "o3", "order": 2},
                ],
                "flechas": [
                    {"from": [30, 48], "ctrl": [42, 26], "to": [52, 44], "e": 2, "color": "#38bdf8"},
                    {"from": [60, 36], "ctrl": [68, 22], "to": [62, 22], "e": 2, "color": "#fb7185"},
                ],
            },
            {
                "rol": "Intermedio prioritario",
                "titulo": "2. Desprotonación y protonación del sulfonato",
                "texto": "HSO₄⁻ recupera el protón aromático y luego el oxígeno del sulfonato se protona a ácido bencenosulfónico.",
                "nodos": [
                    {"id": "ar", "label": "Ar", "x": 24, "y": 52, "charge": "+"},
                    {"id": "h", "label": "H", "x": 24, "y": 78},
                    {"id": "s", "label": "SO₃", "x": 56, "y": 52, "color": "#eab308", "charge": "−"},
                    {"id": "b", "label": "HSO₄⁻", "x": 82, "y": 76, "color": "#38bdf8", "lp": "left"},
                ],
                "enlaces": [{"a": "ar", "b": "s", "order": 1}, {"a": "ar", "b": "h", "order": 1}],
                "flechas": [
                    {"from": [74, 76], "ctrl": [50, 90], "to": [30, 78], "e": 2, "color": "#10b981"},
                    {"from": [24, 68], "ctrl": [12, 60], "to": [20, 56], "e": 2, "color": "#38bdf8"},
                ],
            },
            {
                "rol": "Producto final",
                "titulo": "3. Ácido bencenosulfónico (reversible)",
                "texto": "Al calentar con H₂SO₄ acuoso diluido ocurre la desulfonación inversa regresando a benceno.",
                "nodos": [
                    {"id": "ar", "label": "C₆H₅", "x": 34, "y": 50},
                    {"id": "sg", "label": "SO₃H", "x": 66, "y": 50, "color": "#eab308"},
                ],
                "enlaces": [{"a": "ar", "b": "sg", "order": 1}],
                "flechas": [],
            },
        ],
    },
    {
        "id": "sea_fc_alquilacion",
        "nombre": "SEA — Alquilación de Friedel-Crafts (R–Cl/AlCl₃)",
        "categoria": "Aromáticos",
        "cinetica": "Pasa por carbocatión (posibles transposiciones)",
        "condiciones": "Haluro de alquilo (R–Cl) + AlCl₃. Falla con anillos muy desactivados (–NO₂).",
        "estereo": "Riesgo de polialquilación y transposición 1,2-H o 1,2-CH₃.",
        "ejemplo": "C₆H₆ + (CH₃)₂CHCl —[AlCl₃]→ Cumeno + HCl",
        "pasos": [
            {
                "rol": "Formación del electrófilo",
                "titulo": "1. Generación del carbocatión R⁺",
                "texto": "AlCl₃ arranca el Cl⁻ formando el electrófilo R⁺ (puede transponerse hacia un carbocatión más estable).",
                "nodos": [
                    {"id": "r", "label": "i-Pr", "x": 24, "y": 50, "charge": "δ+"},
                    {"id": "cl", "label": "Cl", "x": 52, "y": 50, "color": "#22c55e", "lp": "top,bottom"},
                    {"id": "al", "label": "AlCl₃", "x": 80, "y": 50, "color": "#f59e0b"},
                ],
                "enlaces": [{"a": "r", "b": "cl", "order": 1}],
                "flechas": [
                    {"from": [60, 48], "ctrl": [68, 28], "to": [75, 44], "e": 2, "color": "#38bdf8"},
                    {"from": [36, 48], "ctrl": [44, 68], "to": [50, 56], "e": 2, "color": "#fb7185"},
                ],
            },
            {
                "rol": "Etapa lenta (intermedio prioritario)",
                "titulo": "2. Ataque del benceno al carbocatión más estable",
                "texto": "En n-propilcloruro ocurre transposición 1,2-hidruro hacia isopropil⁺, por eso el cumeno es el producto mayoritario.",
                "nodos": [
                    {"id": "ph", "label": "C₆H₆", "x": 26, "y": 50},
                    {"id": "r", "label": "CH(CH₃)₂", "x": 66, "y": 50, "charge": "+"},
                ],
                "enlaces": [],
                "flechas": [{"from": [36, 46], "ctrl": [48, 24], "to": [58, 44], "e": 2, "color": "#38bdf8"}],
            },
            {
                "rol": "Producto final",
                "titulo": "3. Pérdida de H⁺ → Alquilbenceno",
                "texto": "AlCl₄⁻ abstrae H⁺ restaurando el anillo aromático y liberando HCl + AlCl₃.",
                "nodos": [
                    {"id": "ph", "label": "C₆H₅", "x": 34, "y": 50},
                    {"id": "r", "label": "CH(CH₃)₂", "x": 68, "y": 50, "color": "#10b981"},
                ],
                "enlaces": [{"a": "ph", "b": "r", "order": 1}],
                "flechas": [],
            },
        ],
    },
    {
        "id": "sea_orientacion",
        "nombre": "SEA — Orientación orto/para vs meta (Resonancia)",
        "categoria": "Aromáticos",
        "cinetica": "Estabilidad comparativa de complejos σ",
        "condiciones": "Grupos donadores (–OH, –NH₂, –OR, –R) → orto/para · Atractores (–NO₂, –CN, –COR) → meta.",
        "estereo": "En orto/para existe una 4ª estructura resonante extra con octeto completo (para –OH/–NH₂).",
        "ejemplo": "Fenol + E⁺ → p- y o-sustituido (producto prioritario)",
        "pasos": [
            {
                "rol": "Intermedio prioritario (orto/para)",
                "titulo": "1. Ataque en posición PARA (estabilizado por –OH)",
                "texto": "La carga + queda directamente sobre el C unido al –OH: el par libre del oxígeno la estabiliza por resonancia (octeto lleno).",
                "nodos": [
                    {"id": "oh", "label": "HO", "x": 18, "y": 50, "color": "#ef4444", "lp": "top,bottom"},
                    {"id": "c1", "label": "C", "x": 36, "y": 50, "charge": "+"},
                    {"id": "c2", "label": "C", "x": 52, "y": 28},
                    {"id": "c3", "label": "C", "x": 52, "y": 72},
                    {"id": "e", "label": "E", "x": 82, "y": 50, "color": "#38bdf8"},
                    {"id": "c4", "label": "C", "x": 68, "y": 50},
                ],
                "enlaces": [
                    {"a": "oh", "b": "c1", "order": 1}, {"a": "c1", "b": "c2", "order": 1},
                    {"a": "c1", "b": "c3", "order": 1}, {"a": "c2", "b": "c4", "order": 2},
                    {"a": "c3", "b": "c4", "order": 1}, {"a": "c4", "b": "e", "order": 1},
                ],
                "flechas": [{"from": [24, 42], "ctrl": [28, 28], "to": [32, 42], "e": 2, "color": "#10b981"}],
            },
            {
                "rol": "Intermedio secundario (meta)",
                "titulo": "2. Ataque en posición META (sin octeto extra)",
                "texto": "Al atacar en meta la carga + NUNCA cae sobre el carbono unido al –OH; energía mucho mayor (producto minoritario).",
                "nodos": [
                    {"id": "oh", "label": "HO", "x": 18, "y": 50, "color": "#ef4444", "lp": "top,bottom"},
                    {"id": "c1", "label": "C", "x": 36, "y": 50},
                    {"id": "c2", "label": "C", "x": 52, "y": 28, "charge": "+"},
                    {"id": "c3", "label": "C", "x": 52, "y": 72},
                    {"id": "e", "label": "E", "x": 76, "y": 28, "color": "#fb7185"},
                ],
                "enlaces": [
                    {"a": "oh", "b": "c1", "order": 1}, {"a": "c1", "b": "c2", "order": 1},
                    {"a": "c1", "b": "c3", "order": 2}, {"a": "c2", "b": "e", "order": 1},
                ],
                "flechas": [],
            },
        ],
    },
    {
        "id": "snar",
        "nombre": "SNA — Sustitución Nucleofílica Aromática (Meisenheimer)",
        "categoria": "Aromáticos",
        "cinetica": "v = k [ArX][Nu⁻] (adición-eliminación)",
        "condiciones": "Anillo con grupo atractor fuerte (–NO₂) en orto o para respecto al halógeno (Cl, F).",
        "estereo": "El fluoruro (F) reacciona más rápido porque estabiliza el ataque inicial (etapa lenta).",
        "ejemplo": "p-cloronitrobenceno + HO⁻ → p-nitrofenol + Cl⁻",
        "pasos": [
            {
                "rol": "Etapa lenta",
                "titulo": "1. Adición del nucleófilo → Complejo de Meisenheimer",
                "texto": "El nucleófilo ataca al carbono con Cl; la carga negativa se deslocaliza hasta el grupo –NO₂ en posición para.",
                "nodos": [
                    {"id": "no2", "label": "NO₂", "x": 14, "y": 50, "color": "#f59e0b"},
                    {"id": "ar", "label": "Ar", "x": 42, "y": 50, "charge": "δ+"},
                    {"id": "cl", "label": "Cl", "x": 66, "y": 26, "color": "#22c55e"},
                    {"id": "oh", "label": "HO⁻", "x": 82, "y": 68, "color": "#ef4444", "lp": "top,left"},
                ],
                "enlaces": [{"a": "no2", "b": "ar", "order": 1}, {"a": "ar", "b": "cl", "order": 1}],
                "flechas": [
                    {"from": [74, 62], "ctrl": [62, 56], "to": [50, 52], "e": 2, "color": "#38bdf8"},
                    {"from": [36, 48], "ctrl": [26, 26], "to": [20, 42], "e": 2, "color": "#fb7185"},
                ],
            },
            {
                "rol": "Intermedio prioritario (Meisenheimer)",
                "titulo": "2. Complejo aniónico estabilizado por resonancia",
                "texto": "El grupo –NO₂ absorbe densidad electrónica en la forma resonante de nitronato.",
                "nodos": [
                    {"id": "no2", "label": "O₂N⁻", "x": 16, "y": 50, "color": "#f59e0b"},
                    {"id": "ar", "label": "Ar", "x": 48, "y": 50},
                    {"id": "cl", "label": "Cl", "x": 74, "y": 26, "color": "#22c55e"},
                    {"id": "oh", "label": "OH", "x": 74, "y": 74, "color": "#ef4444"},
                ],
                "enlaces": [{"a": "no2", "b": "ar", "order": 2}, {"a": "ar", "b": "cl", "order": 1}, {"a": "ar", "b": "oh", "order": 1}],
                "flechas": [
                    {"from": [24, 46], "ctrl": [34, 24], "to": [44, 42], "e": 2, "color": "#10b981"},
                    {"from": [60, 38], "ctrl": [66, 22], "to": [70, 26], "e": 2, "color": "#fb7185"},
                ],
            },
            {
                "rol": "Producto final",
                "titulo": "3. Expulsión de Cl⁻ → p-nitrofenol",
                "texto": "Al restaurarse la aromaticidad el buen grupo saliente (Cl⁻) abandona el anillo.",
                "nodos": [
                    {"id": "no2", "label": "NO₂", "x": 20, "y": 50, "color": "#f59e0b"},
                    {"id": "ar", "label": "Ar", "x": 50, "y": 50},
                    {"id": "oh", "label": "OH", "x": 80, "y": 50, "color": "#ef4444"},
                ],
                "enlaces": [{"a": "no2", "b": "ar", "order": 1}, {"a": "ar", "b": "oh", "order": 1}],
                "flechas": [],
            },
        ],
    },
    {
        "id": "bencino",
        "nombre": "Bencino — Eliminación-Adición aromática",
        "categoria": "Aromáticos",
        "cinetica": "Intermedio arino (triple enlace tenso)",
        "condiciones": "Haluro de arilo sin grupos atractores + base muy fuerte (NaNH₂ / NH₃ líq.).",
        "estereo": "Da mezcla de regioisómeros si el anillo tiene un sustituyente adicional.",
        "ejemplo": "Clorobenceno + NaNH₂/NH₃ → Anilina",
        "pasos": [
            {
                "rol": "Etapa lenta (eliminación)",
                "titulo": "1. Eliminación de HCl → Intermedio bencino",
                "texto": "El amiduro (NH₂⁻) arranca un protón orto al Cl; el par de electrones expulsa Cl⁻ formando un triple enlace en el anillo.",
                "nodos": [
                    {"id": "nh", "label": "NH₂⁻", "x": 16, "y": 32, "color": "#3b82f6", "lp": "right"},
                    {"id": "h", "label": "H", "x": 38, "y": 30},
                    {"id": "c1", "label": "C1", "x": 46, "y": 50},
                    {"id": "c2", "label": "C2", "x": 66, "y": 50},
                    {"id": "cl", "label": "Cl", "x": 84, "y": 50, "color": "#22c55e"},
                ],
                "enlaces": [{"a": "c1", "b": "h", "order": 1}, {"a": "c1", "b": "c2", "order": 2}, {"a": "c2", "b": "cl", "order": 1}],
                "flechas": [
                    {"from": [24, 30], "ctrl": [30, 18], "to": [34, 28], "e": 2, "color": "#10b981"},
                    {"from": [42, 38], "ctrl": [52, 24], "to": [56, 46], "e": 2, "color": "#38bdf8"},
                    {"from": [74, 48], "ctrl": [78, 30], "to": [82, 42], "e": 2, "color": "#fb7185"},
                ],
            },
            {
                "rol": "Intermedio reactivo",
                "titulo": "2. Adición de NH₂⁻ al triple enlace del bencino",
                "texto": "El orbital π perpendicular del bencino es muy reactivo y sufre ataque rápido en C1 o C2.",
                "nodos": [
                    {"id": "nh", "label": "H₂N⁻", "x": 20, "y": 50, "color": "#3b82f6", "lp": "right"},
                    {"id": "c1", "label": "C1", "x": 48, "y": 50},
                    {"id": "c2", "label": "C2", "x": 74, "y": 50},
                ],
                "enlaces": [{"a": "c1", "b": "c2", "order": 3}],
                "flechas": [{"from": [28, 48], "ctrl": [36, 26], "to": [46, 44], "e": 2, "color": "#38bdf8"}],
            },
            {
                "rol": "Producto final",
                "titulo": "3. Protonación con NH₃ → Anilina",
                "texto": "El carbanión arilo abstrae H⁺ del amoníaco regenerando NH₂⁻ y produciendo anilina.",
                "nodos": [
                    {"id": "ph", "label": "C₆H₅", "x": 36, "y": 50},
                    {"id": "nh2", "label": "NH₂", "x": 68, "y": 50, "color": "#3b82f6", "lp": "top"},
                ],
                "enlaces": [{"a": "ph", "b": "nh2", "order": 1}],
                "flechas": [],
            },
        ],
    },
    {
        "id": "radical_hbr",
        "nombre": "Adición radicalaria de HBr (Efecto Kharash)",
        "categoria": "Radicales",
        "cinetica": "Reacción en cadena (iniciación, propagación, terminación)",
        "condiciones": "HBr + peróxidos (ROOR) + calor o luz UV. NO funciona con HCl ni HI.",
        "estereo": "Regioselectividad ANTI-Markovnikov (se forma el radical más estable).",
        "ejemplo": "CH₃CH=CH₂ + HBr —[ROOR]→ CH₃CH₂CH₂Br",
        "pasos": [
            {
                "rol": "Iniciación (1 e⁻)",
                "titulo": "1. Ruptura homolítica del peróxido y generación de Br•",
                "texto": "El enlace débil O–O se rompe con flechas de anzuelo (1 electrón) generando RO• que abstrae H• de HBr.",
                "nodos": [
                    {"id": "ro1", "label": "RO", "x": 24, "y": 50, "color": "#ef4444"},
                    {"id": "ro2", "label": "OR", "x": 54, "y": 50, "color": "#ef4444"},
                    {"id": "br", "label": "Br", "x": 82, "y": 50, "color": "#b45309", "rad": True},
                ],
                "enlaces": [{"a": "ro1", "b": "ro2", "order": 1}],
                "flechas": [
                    {"from": [36, 48], "ctrl": [30, 26], "to": [26, 42], "e": 1, "color": "#fb923c"},
                    {"from": [42, 48], "ctrl": [48, 26], "to": [52, 42], "e": 1, "color": "#fb923c"},
                ],
            },
            {
                "rol": "Intermedio prioritario (propagación)",
                "titulo": "2. Adición de Br• → Radical secundario más estable",
                "texto": "Br• se une al C terminal (C1) para que el electrón desapareado quede en C2 (radical 2° más estable que 1°).",
                "nodos": [
                    {"id": "br", "label": "Br", "x": 18, "y": 50, "color": "#b45309", "rad": True},
                    {"id": "c1", "label": "CH₂", "x": 46, "y": 50},
                    {"id": "c2", "label": "CH", "x": 70, "y": 50, "rad": True},
                    {"id": "r", "label": "CH₃", "x": 88, "y": 32},
                ],
                "enlaces": [{"a": "c1", "b": "c2", "order": 2}, {"a": "c2", "b": "r", "order": 1}],
                "flechas": [
                    {"from": [24, 46], "ctrl": [34, 24], "to": [40, 44], "e": 1, "color": "#fb923c"},
                    {"from": [54, 46], "ctrl": [62, 24], "to": [68, 42], "e": 1, "color": "#38bdf8"},
                ],
            },
            {
                "rol": "Producto final (anti-Markovnikov)",
                "titulo": "3. Abstracción de H• de otra molécula de HBr",
                "texto": "El radical 2° captura un H• formando 1-bromopropano y regenerando Br• para continuar la cadena.",
                "nodos": [
                    {"id": "br", "label": "Br", "x": 20, "y": 50, "color": "#b45309"},
                    {"id": "c1", "label": "CH₂", "x": 44, "y": 50},
                    {"id": "c2", "label": "CH₂", "x": 66, "y": 50},
                    {"id": "c3", "label": "CH₃", "x": 86, "y": 50},
                ],
                "enlaces": [{"a": "br", "b": "c1", "order": 1}, {"a": "c1", "b": "c2", "order": 1}, {"a": "c2", "b": "c3", "order": 1}],
                "flechas": [],
            },
        ],
    },
    {
        "id": "ozonolisis",
        "nombre": "Ozonólisis reductora de alquenos (O₃; Me₂S)",
        "categoria": "Oxidación",
        "cinetica": "Cicloadición 1,3-dipolar → Molozónido → Ozónido",
        "condiciones": "1) O₃ a −78 °C   2) Me₂S (o Zn/H₂O) como reductor suave.",
        "estereo": "Rompe completamente el doble enlace C=C en dos grupos C=O.",
        "ejemplo": "RCH=CHR' —[O₃; Me₂S]→ RCHO + R'CHO",
        "pasos": [
            {
                "rol": "Cicloadición",
                "titulo": "1. Adición de ozono (O₃) al doble enlace",
                "texto": "El ozono forma un anillo inestable de 5 miembros llamado molozónido.",
                "nodos": [
                    {"id": "c1", "label": "C", "x": 32, "y": 64}, {"id": "c2", "label": "C", "x": 68, "y": 64},
                    {"id": "o1", "label": "O⁻", "x": 26, "y": 32, "color": "#ef4444"},
                    {"id": "o2", "label": "O⁺", "x": 50, "y": 20, "color": "#ef4444"},
                    {"id": "o3", "label": "O", "x": 74, "y": 32, "color": "#ef4444"},
                ],
                "enlaces": [{"a": "c1", "b": "c2", "order": 2}, {"a": "o1", "b": "o2", "order": 1}, {"a": "o2", "b": "o3", "order": 2}],
                "flechas": [
                    {"from": [26, 40], "ctrl": [18, 52], "to": [28, 58], "e": 2, "color": "#38bdf8"},
                    {"from": [68, 56], "ctrl": [80, 48], "to": [74, 38], "e": 2, "color": "#10b981"},
                ],
            },
            {
                "rol": "Intermedio (ozónido)",
                "titulo": "2. Reordenamiento a ozónido y ruptura con Me₂S",
                "texto": "El molozónido se reorganiza a ozónido; luego Me₂S reduce el enlace O–O generando dos carbonilos (y DMSO).",
                "nodos": [
                    {"id": "c1", "label": "RCH=O", "x": 26, "y": 50, "color": "#ef4444"},
                    {"id": "c2", "label": "O=CHR'", "x": 74, "y": 50, "color": "#ef4444"},
                    {"id": "s", "label": "Me₂S", "x": 50, "y": 78, "color": "#eab308"},
                ],
                "enlaces": [],
                "flechas": [],
            },
        ],
    },
    {
        "id": "dihidroxilacion_syn",
        "nombre": "Dihidroxilación syn (OsO₄ / H₂O₂)",
        "categoria": "Oxidación",
        "cinetica": "Cicloadición concertada → Éster ósmico cíclico",
        "condiciones": "OsO₄ catalítico + NMO o H₂O₂ (evita exceso de osmio tóxico).",
        "estereo": "Adición estrictamente SYN: produce cis-1,2-dioles en ciclos.",
        "ejemplo": "Ciclohexeno —[OsO₄ / H₂O₂]→ cis-ciclohexano-1,2-diol",
        "pasos": [
            {
                "rol": "Cicloadición syn",
                "titulo": "1. Formación concertada del éster ósmico",
                "texto": "Dos oxígenos del OsO₄ se unen simultáneamente por la MISMA cara del doble enlace C=C.",
                "nodos": [
                    {"id": "c1", "label": "C", "x": 30, "y": 66}, {"id": "c2", "label": "C", "x": 70, "y": 66},
                    {"id": "o1", "label": "O", "x": 30, "y": 36, "color": "#ef4444"},
                    {"id": "o2", "label": "O", "x": 70, "y": 36, "color": "#ef4444"},
                    {"id": "os", "label": "Os", "x": 50, "y": 20, "color": "#a78bfa"},
                ],
                "enlaces": [
                    {"a": "c1", "b": "c2", "order": 2}, {"a": "o1", "b": "os", "order": 2}, {"a": "o2", "b": "os", "order": 2},
                ],
                "flechas": [
                    {"from": [44, 62], "ctrl": [22, 54], "to": [28, 42], "e": 2, "color": "#38bdf8"},
                    {"from": [68, 42], "ctrl": [78, 52], "to": [70, 58], "e": 2, "color": "#10b981"},
                ],
            },
            {
                "rol": "Producto final (cis-diol)",
                "titulo": "2. Hidrólisis del éster ósmico → cis-1,2-diol",
                "texto": "Ambos grupos –OH quedan en el mismo lado (syn / cis) sin romperse los enlaces C–O recién formados.",
                "nodos": [
                    {"id": "c1", "label": "C", "x": 34, "y": 60}, {"id": "c2", "label": "C", "x": 66, "y": 60},
                    {"id": "o1", "label": "OH", "x": 34, "y": 30, "color": "#ef4444"},
                    {"id": "o2", "label": "OH", "x": 66, "y": 30, "color": "#ef4444"},
                ],
                "enlaces": [{"a": "c1", "b": "c2", "order": 1}, {"a": "c1", "b": "o1", "order": 1}, {"a": "c2", "b": "o2", "order": 1}],
                "flechas": [],
            },
        ],
    },
    {
        "id": "epoxidacion",
        "nombre": "Epoxidación de alquenos (mCPBA)",
        "categoria": "Oxidación",
        "cinetica": "Un solo paso concertado (sin carbocatión)",
        "condiciones": "Peroxiácido (mCPBA o ácido peracético) en CH₂Cl₂.",
        "estereo": "Estereoespecífica syn: alqueno cis → epóxido cis.",
        "ejemplo": "Alqueno + mCPBA → Epóxido (oxirano) + ácido m-clorobenzoico",
        "pasos": [
            {
                "rol": "Estado de transición (concertado)",
                "titulo": "1. Transferencia de oxígeno en un solo paso",
                "texto": "El oxígeno terminal electrofílico del peroxiácido se añade simultáneamente a ambos carbonos del doble enlace.",
                "nodos": [
                    {"id": "c1", "label": "C", "x": 28, "y": 66}, {"id": "c2", "label": "C", "x": 72, "y": 66},
                    {"id": "ox", "label": "O", "x": 50, "y": 32, "color": "#ef4444"},
                    {"id": "ac", "label": "ArCOO⁻", "x": 80, "y": 24, "color": "#38bdf8"},
                ],
                "enlaces": [{"a": "c1", "b": "c2", "order": 2}, {"a": "ox", "b": "ac", "order": 0}],
                "flechas": [
                    {"from": [50, 62], "ctrl": [34, 48], "to": [46, 36], "e": 2, "color": "#10b981"},
                    {"from": [56, 34], "ctrl": [66, 48], "to": [68, 58], "e": 2, "color": "#38bdf8"},
                ],
            },
            {
                "rol": "Producto final",
                "titulo": "2. Epóxido (anillo tenso de 3 miembros)",
                "texto": "Excelente sustrato para abrir con nucleófilos (en medio básico o ácido) y obtener alcoholes trans-1,2-sustituidos.",
                "nodos": [
                    {"id": "c1", "label": "C", "x": 32, "y": 64}, {"id": "c2", "label": "C", "x": 68, "y": 64},
                    {"id": "ox", "label": "O", "x": 50, "y": 30, "color": "#ef4444", "lp": "top"},
                ],
                "enlaces": [{"a": "c1", "b": "c2", "order": 1}, {"a": "c1", "b": "ox", "order": 1}, {"a": "c2", "b": "ox", "order": 1}],
                "flechas": [],
            },
        ],
    },
    {
        "id": "saponificacion",
        "nombre": "Hidrólisis básica de éster (Saponificación)",
        "categoria": "Carbonilos",
        "cinetica": "v = k [Éster][OH⁻] (irreversible)",
        "condiciones": "NaOH / H₂O, Δ. La etapa final ácida da el carboxilato estable.",
        "estereo": "Sustitución nucleofílica en grupo acilo (adición–eliminación).",
        "ejemplo": "RCOOR' + NaOH → RCOO⁻Na⁺ + R'OH",
        "pasos": [
            {
                "rol": "Adición nucleofílica",
                "titulo": "1. Ataque de HO⁻ al carbonilo del éster",
                "texto": "El ion hidróxido ataca al carbono C=O formando un intermedio tetraédrico.",
                "nodos": [
                    {"id": "oh", "label": "HO⁻", "x": 18, "y": 64, "color": "#ef4444", "lp": "top,left"},
                    {"id": "c", "label": "C", "x": 48, "y": 54, "charge": "δ+"},
                    {"id": "o", "label": "O", "x": 48, "y": 24, "color": "#ef4444"},
                    {"id": "or", "label": "OR'", "x": 78, "y": 64, "color": "#38bdf8"},
                ],
                "enlaces": [{"a": "c", "b": "o", "order": 2}, {"a": "c", "b": "or", "order": 1}],
                "flechas": [
                    {"from": [26, 62], "ctrl": [34, 46], "to": [44, 54], "e": 2, "color": "#38bdf8"},
                    {"from": [50, 40], "ctrl": [62, 30], "to": [54, 24], "e": 2, "color": "#fb7185"},
                ],
            },
            {
                "rol": "Intermedio tetraédrico → eliminación",
                "titulo": "2. Reconstrucción de C=O y salida de R'O⁻",
                "texto": "El alcóxido (R'O⁻) sale; inmediatamente desprotona al ácido carboxílico formado (fuerza impulsora irreversible).",
                "nodos": [
                    {"id": "oh", "label": "HO", "x": 22, "y": 66, "color": "#ef4444"},
                    {"id": "c", "label": "C", "x": 50, "y": 52},
                    {"id": "o", "label": "O⁻", "x": 50, "y": 22, "color": "#ef4444", "lp": "left,right"},
                    {"id": "or", "label": "OR'", "x": 80, "y": 66, "color": "#38bdf8"},
                ],
                "enlaces": [{"a": "c", "b": "oh", "order": 1}, {"a": "c", "b": "o", "order": 1}, {"a": "c", "b": "or", "order": 1}],
                "flechas": [
                    {"from": [44, 26], "ctrl": [36, 38], "to": [44, 46], "e": 2, "color": "#10b981"},
                    {"from": [60, 58], "ctrl": [68, 42], "to": [74, 58], "e": 2, "color": "#fb7185"},
                ],
            },
            {
                "rol": "Producto final (irreversible)",
                "titulo": "3. Carboxilato estabilizado por resonancia + alcohol",
                "texto": "La desprotonación ácido-base desplaza totalmente el equilibrio hacia los productos.",
                "nodos": [
                    {"id": "coo", "label": "RCOO⁻", "x": 32, "y": 50, "color": "#ef4444"},
                    {"id": "roh", "label": "R'OH", "x": 72, "y": 50, "color": "#38bdf8"},
                ],
                "enlaces": [],
                "flechas": [],
            },
        ],
    },
    {
        "id": "claisen",
        "nombre": "Condensación de Claisen (β-cetoéster)",
        "categoria": "Carbonilos",
        "cinetica": "Enolato de éster + segundo éster → β-cetoéster",
        "condiciones": "1) NaOEt (1 equiv. estequiométrico) en EtOH   2) H₃O⁺.",
        "estereo": "Requiere al menos 2 hidrógenos α en el éster inicial.",
        "ejemplo": "2 EtOAc —[NaOEt; H₃O⁺]→ Acetoacetato de etilo + EtOH",
        "pasos": [
            {
                "rol": "Formación del enolato",
                "titulo": "1. Ataque del enolato de éster al segundo éster",
                "texto": "EtO⁻ forma el enolato nucleofílico, que ataca al carbonilo de otra molécula de éster.",
                "nodos": [
                    {"id": "en", "label": "⁻CH₂CO₂Et", "x": 22, "y": 56, "color": "#38bdf8"},
                    {"id": "c", "label": "C", "x": 62, "y": 52, "charge": "δ+"},
                    {"id": "o", "label": "O", "x": 62, "y": 22, "color": "#ef4444"},
                    {"id": "et", "label": "OEt", "x": 84, "y": 60, "color": "#10b981"},
                ],
                "enlaces": [{"a": "c", "b": "o", "order": 2}, {"a": "c", "b": "et", "order": 1}],
                "flechas": [
                    {"from": [34, 54], "ctrl": [46, 36], "to": [56, 50], "e": 2, "color": "#38bdf8"},
                    {"from": [64, 40], "ctrl": [72, 26], "to": [66, 22], "e": 2, "color": "#fb7185"},
                ],
            },
            {
                "rol": "Producto final",
                "titulo": "2. Expulsión de EtO⁻ y acidificación → β-cetoéster",
                "texto": "La desprotonación del β-cetoéster (pKa ≈ 11) impulsa la reacción; al final se agrega H₃O⁺.",
                "nodos": [
                    {"id": "c1", "label": "CH₃CO", "x": 26, "y": 50, "color": "#ef4444"},
                    {"id": "c2", "label": "CH₂", "x": 52, "y": 50},
                    {"id": "c3", "label": "CO₂Et", "x": 78, "y": 50, "color": "#38bdf8"},
                ],
                "enlaces": [{"a": "c1", "b": "c2", "order": 1}, {"a": "c2", "b": "c3", "order": 1}],
                "flechas": [],
            },
        ],
    },
    {
        "id": "wittig",
        "nombre": "Reacción de Wittig (Alqueno desde C=O)",
        "categoria": "Carbonilos",
        "cinetica": "Cicloadición [2+2] → Oxafosfetano → Alqueno",
        "condiciones": "Aldehído o cetona + iluro de fósforo (Ph₃P=CHR) en THF/éter anhidro.",
        "estereo": "Coloca el doble enlace C=C en la posición EXACTA del carbonilo.",
        "ejemplo": "R₂C=O + Ph₃P⁺–⁻CHR' → R₂C=CHR' + Ph₃P=O",
        "pasos": [
            {
                "rol": "Inicio (iluro nucleofílico)",
                "titulo": "1. Ataque del iluro de fósforo al carbonilo",
                "texto": "El carbono carbaniónico del iluro ataca al C=O formando el anillo tenso de 4 miembros (oxafosfetano).",
                "nodos": [
                    {"id": "c1", "label": "R₂C", "x": 28, "y": 66, "charge": "δ+"},
                    {"id": "o", "label": "O", "x": 28, "y": 30, "color": "#ef4444", "charge": "δ−"},
                    {"id": "c2", "label": "CHR'", "x": 72, "y": 66, "color": "#38bdf8", "charge": "−"},
                    {"id": "p", "label": "Ph₃P⁺", "x": 72, "y": 30, "color": "#f97316"},
                ],
                "enlaces": [{"a": "c1", "b": "o", "order": 2}, {"a": "c2", "b": "p", "order": 1}],
                "flechas": [
                    {"from": [62, 66], "ctrl": [50, 82], "to": [38, 66], "e": 2, "color": "#38bdf8"},
                    {"from": [36, 30], "ctrl": [50, 14], "to": [62, 30], "e": 2, "color": "#fb7185"},
                ],
            },
            {
                "rol": "Producto final (fuerza motriz: Ph₃P=O)",
                "titulo": "2. Descomposición del oxafosfetano → Alqueno",
                "texto": "La enorme estabilidad del enlace P=O impulsa la ruptura hacia el alqueno deseado + óxido de trifenilfosfina.",
                "nodos": [
                    {"id": "c1", "label": "R₂C", "x": 26, "y": 66},
                    {"id": "c2", "label": "CHR'", "x": 74, "y": 66, "color": "#10b981"},
                    {"id": "po", "label": "Ph₃P=O", "x": 50, "y": 28, "color": "#f97316"},
                ],
                "enlaces": [{"a": "c1", "b": "c2", "order": 2}],
                "flechas": [],
            },
        ],
    },
    {
        "id": "reduccion_nabh4",
        "nombre": "Reducción de carbonilo con NaBH₄ / LiAlH₄",
        "categoria": "Carbonilos",
        "cinetica": "Adición nucleofílica de hidruro (Bürgi-Dunitz ~107°)",
        "condiciones": "NaBH₄ (suave, aldehídos/cetonas en MeOH) · LiAlH₄ (fuerte, ésteres/ácidos en THF anhidro).",
        "estereo": "Convierte aldehído → alcohol 1°; cetona → alcohol 2°.",
        "ejemplo": "Acetona + NaBH₄ / MeOH → Propan-2-ol",
        "pasos": [
            {
                "rol": "Etapa lenta",
                "titulo": "1. Transferencia de ion hidruro (H⁻) a 107°",
                "texto": "El enlace B–H dona un par de electrones y un hidrógeno al carbono carbonílico δ+, abriendo el enlace π C=O.",
                "nodos": [
                    {"id": "h", "label": "H⁻", "x": 18, "y": 68, "color": "#38bdf8"},
                    {"id": "bh", "label": "(BH₃)", "x": 18, "y": 42, "color": "#f472b6"},
                    {"id": "c", "label": "C", "x": 52, "y": 54, "charge": "δ+"},
                    {"id": "o", "label": "O", "x": 52, "y": 22, "color": "#ef4444", "charge": "δ−"},
                    {"id": "r1", "label": "R", "x": 78, "y": 66},
                ],
                "enlaces": [{"a": "h", "b": "bh", "order": 1}, {"a": "c", "b": "o", "order": 2}, {"a": "c", "b": "r1", "order": 1}],
                "flechas": [
                    {"from": [26, 66], "ctrl": [36, 48], "to": [46, 56], "e": 2, "color": "#38bdf8"},
                    {"from": [54, 40], "ctrl": [66, 28], "to": [58, 22], "e": 2, "color": "#fb7185"},
                ],
            },
            {
                "rol": "Producto final",
                "titulo": "2. Protonación del alcóxido → Alcohol",
                "texto": "El solvente prótico (MeOH / H₂O) protona el oxígeno negativo generando el alcohol final.",
                "nodos": [
                    {"id": "c", "label": "R₂CH", "x": 38, "y": 52},
                    {"id": "oh", "label": "OH", "x": 68, "y": 52, "color": "#ef4444"},
                ],
                "enlaces": [{"a": "c", "b": "oh", "order": 1}],
                "flechas": [],
            },
        ],
    },
]

# ==================== 3C. PREDICTOR, RETOS DE SÍNTESIS Y TABLAS DE REFERENCIA ====================

"""Retos de síntesis orgánica, prioridad IUPAC, reactivos clave y referencia IR."""
from typing import Any

# 18 retos de síntesis basados en química orgánica clásica (Wade / Bruice / McMurry)
RETOS_SINTESIS: list[dict[str, Any]] = [
    {
        "id": "syn_sn2_etanol",
        "titulo": "De haluro primario a alcohol",
        "dificultad": "Básico",
        "sustrato_nombre": "bromoetano",
        "sustrato_smiles": "CCBr",
        "producto_nombre": "etanol",
        "producto_smiles": "CCO",
        "nombres_aceptados": ["etanol", "alcohol etilico", "alcohol etílico"],
        "mecanismo_correcto": "SN2",
        "opciones_mecanismo": ["SN2", "SN1", "E2", "SEA"],
        "reactivos_correctos": "NaOH / DMSO (polar aprótico)",
        "opciones_reactivos": [
            "NaOH / DMSO (polar aprótico)",
            "t-BuOK / Δ",
            "HNO3 / H2SO4",
            "Br2 / FeBr3",
        ],
        "pista": "Sustrato primario con nucleófilo fuerte en solvente aprótico: ocurre en un solo paso con inversión de configuración.",
        "explicacion": "El ion HO⁻ ataca al C1 por la cara opuesta al bromo (180°) desplazando Br⁻ en un solo estado de transición concertado (SN2).",
        "mec_id": "sn2",
    },
    {
        "id": "syn_sn1_tbuoh",
        "titulo": "Solvólisis de haluro terciario",
        "dificultad": "Básico",
        "sustrato_nombre": "2-bromo-2-metilpropano",
        "sustrato_smiles": "CC(C)(C)Br",
        "producto_nombre": "2-metilpropan-2-ol",
        "producto_smiles": "CC(C)(C)O",
        "nombres_aceptados": ["2-metilpropan-2-ol", "tert-butanol", "terc-butanol", "alcohol terc-butilico", "alcohol terc-butílico"],
        "mecanismo_correcto": "SN1",
        "opciones_mecanismo": ["SN1", "SN2", "E2", "Diels-Alder"],
        "reactivos_correctos": "H2O (solvente polar prótico)",
        "opciones_reactivos": [
            "H2O (solvente polar prótico)",
            "NaBH4 / MeOH",
            "BH3·THF; H2O2/NaOH",
            "AlCl3 / CH3COCl",
        ],
        "pista": "Un sustrato terciario impide el ataque trasero; primero debe salir el grupo saliente formando un carbocatión estable.",
        "explicacion": "En SN1 el bromo se va formando el carbocatión terc-butilo (3°), luego el agua ataca y finalmente se desprotona.",
        "mec_id": "sn1",
    },
    {
        "id": "syn_e2_zaitsev",
        "titulo": "Eliminación hacia el alqueno más sustituido",
        "dificultad": "Intermedio",
        "sustrato_nombre": "2-bromobutano",
        "sustrato_smiles": "CCC(C)Br",
        "producto_nombre": "but-2-eno",
        "producto_smiles": "CC=CC",
        "nombres_aceptados": ["but-2-eno", "2-buteno", "trans-but-2-eno", "cis-but-2-eno"],
        "mecanismo_correcto": "E2",
        "opciones_mecanismo": ["E2", "SN1", "Adición HBr", "SEA"],
        "reactivos_correctos": "NaOEt / EtOH, Δ (base pequeña)",
        "opciones_reactivos": [
            "NaOEt / EtOH, Δ (base pequeña)",
            "t-BuOK / Δ (base voluminosa)",
            "HBr (sin peróxidos)",
            "H2O / H2SO4 frío",
        ],
        "pista": "Una base fuerte y pequeña favorece el alqueno interno más estable (regla de Zaitsev).",
        "explicacion": "El etóxido abstrae un Hβ anti-periplanar en C3 para dar mayoritariamente but-2-eno (más sustituido y termodinámicamente estable).",
        "mec_id": "e2",
    },
    {
        "id": "syn_e2_hofmann",
        "titulo": "Eliminación hacia el alqueno terminal",
        "dificultad": "Intermedio",
        "sustrato_nombre": "2-bromobutano",
        "sustrato_smiles": "CCC(C)Br",
        "producto_nombre": "but-1-eno",
        "producto_smiles": "CCC=C",
        "nombres_aceptados": ["but-1-eno", "1-buteno"],
        "mecanismo_correcto": "E2",
        "opciones_mecanismo": ["E2", "E1", "SN2", "Aldólica"],
        "reactivos_correctos": "t-BuOK / Δ (base voluminosa)",
        "opciones_reactivos": [
            "t-BuOK / Δ (base voluminosa)",
            "NaOEt / EtOH, Δ",
            "HBr / ROOR",
            "NaBH4",
        ],
        "pista": "Cuando la base es muy grande, prefiere abstraer el protón menos impedido (regla de Hofmann).",
        "explicacion": "El terc-butóxido sufre impedimento estérico y toma un protón de C1, formando el alqueno terminal but-1-eno.",
        "mec_id": "e2",
    },
    {
        "id": "syn_markovnikov_hbr",
        "titulo": "Hidrohalogenación regioselectiva",
        "dificultad": "Básico",
        "sustrato_nombre": "propeno",
        "sustrato_smiles": "CC=C",
        "producto_nombre": "2-bromopropano",
        "producto_smiles": "CC(C)Br",
        "nombres_aceptados": ["2-bromopropano", "bromuro de isopropilo"],
        "mecanismo_correcto": "Adición electrofílica (Markovnikov)",
        "opciones_mecanismo": [
            "Adición electrofílica (Markovnikov)",
            "Hidroboración-oxidación",
            "SN2",
            "SEA",
        ],
        "reactivos_correctos": "HBr (sin peróxidos)",
        "opciones_reactivos": [
            "HBr (sin peróxidos)",
            "BH3·THF; H2O2/NaOH",
            "Br2 / CCl4",
            "NaOH / H2O",
        ],
        "pista": "El protón H⁺ se adiciona al carbono menos sustituido para formar el carbocatión secundario más estable.",
        "explicacion": "Regla de Markovnikov: el enlace π ataca a HBr formando el carbocatión isopropilo (2°) que luego captura Br⁻.",
        "mec_id": "add_hbr",
    },
    {
        "id": "syn_hidroboracion",
        "titulo": "Hidratación anti-Markovnikov de alqueno",
        "dificultad": "Intermedio",
        "sustrato_nombre": "propeno",
        "sustrato_smiles": "CC=C",
        "producto_nombre": "propan-1-ol",
        "producto_smiles": "CCCO",
        "nombres_aceptados": ["propan-1-ol", "1-propanol", "alcohol n-propilico", "alcohol propílico", "propanol"],
        "mecanismo_correcto": "Hidroboración-oxidación",
        "opciones_mecanismo": [
            "Hidroboración-oxidación",
            "Adición electrofílica (Markovnikov)",
            "E2",
            "Esterificación de Fischer",
        ],
        "reactivos_correctos": "1) BH3·THF  2) H2O2 / NaOH",
        "opciones_reactivos": [
            "1) BH3·THF  2) H2O2 / NaOH",
            "H2O / H2SO4 (aq)",
            "HBr / CH2Cl2",
            "PCC / CH2Cl2",
        ],
        "pista": "Necesitas colocar el -OH en el carbono terminal (menos sustituido) con adición syn concertada.",
        "explicacion": "El boro se une al carbono menos impedido (C1) sin carbocatión; la oxidación con H2O2/NaOH reemplaza B por OH conservando la posición.",
        "mec_id": "hydroboration",
    },
    {
        "id": "syn_bromacion_trans",
        "titulo": "Dibromación anti de un cicloalqueno",
        "dificultad": "Intermedio",
        "sustrato_nombre": "ciclohexeno",
        "sustrato_smiles": "C1=CCCCC1",
        "producto_nombre": "1,2-dibromociclohexano",
        "producto_smiles": "BrC1CCCCC1Br",
        "nombres_aceptados": ["1,2-dibromociclohexano", "trans-1,2-dibromociclohexano"],
        "mecanismo_correcto": "Bromación (ion bromonio)",
        "opciones_mecanismo": [
            "Bromación (ion bromonio)",
            "Halogenación radicalaria",
            "SN1",
            "SEA",
        ],
        "reactivos_correctos": "Br2 / CH2Cl2 (oscuridad)",
        "opciones_reactivos": [
            "Br2 / CH2Cl2 (oscuridad)",
            "HBr / Et2O",
            "Br2 / FeBr3",
            "NBS / hν",
        ],
        "pista": "Pasa por un intermedio cíclico puenteado de bromo de 3 miembros que obliga a la apertura por el lado opuesto (anti).",
        "explicacion": "El alqueno forma el ion bromonio cíclico; Br⁻ ataca por la cara trasera generando exclusivamente el producto trans-1,2-dibromado.",
        "mec_id": "bromination",
    },
    {
        "id": "syn_sea_nitracion",
        "titulo": "Nitración del anillo aromático",
        "dificultad": "Básico",
        "sustrato_nombre": "benceno",
        "sustrato_smiles": "c1ccccc1",
        "producto_nombre": "nitrobenceno",
        "producto_smiles": "O=[N+]([O-])c1ccccc1",
        "nombres_aceptados": ["nitrobenceno", "esencia de mirbana"],
        "mecanismo_correcto": "SEA (Nitración)",
        "opciones_mecanismo": [
            "SEA (Nitración)",
            "SN2",
            "Adición nucleofílica",
            "E2",
        ],
        "reactivos_correctos": "HNO3 / H2SO4 (mezcla sulfonítrica)",
        "opciones_reactivos": [
            "HNO3 / H2SO4 (mezcla sulfonítrica)",
            "NaNO2 / HCl",
            "CH3COCl / AlCl3",
            "KMnO4 / Δ",
        ],
        "pista": "El ácido sulfúrico protona al nítrico para generar el electrófilo lineal nitronio (NO2⁺).",
        "explicacion": "Sustitución electrofílica aromática: el benceno ataca a NO2⁺ formando el complejo σ (arenio) y luego se desprotona recuperando aromaticidad.",
        "mec_id": "sea_nitration",
    },
    {
        "id": "syn_sea_fc",
        "titulo": "Acilación aromática",
        "dificultad": "Intermedio",
        "sustrato_nombre": "benceno",
        "sustrato_smiles": "c1ccccc1",
        "producto_nombre": "acetofenona",
        "producto_smiles": "CC(=O)c1ccccc1",
        "nombres_aceptados": ["acetofenona", "1-feniletanona", "metil fenil cetona", "feniletanona"],
        "mecanismo_correcto": "Acilación de Friedel-Crafts",
        "opciones_mecanismo": [
            "Acilación de Friedel-Crafts",
            "Esterificación de Fischer",
            "Condensación aldólica",
            "Diels-Alder",
        ],
        "reactivos_correctos": "CH3COCl / AlCl3",
        "opciones_reactivos": [
            "CH3COCl / AlCl3",
            "CH3COOH / H2SO4",
            "HNO3 / H2SO4",
            "NaBH4 / EtOH",
        ],
        "pista": "Un ácido de Lewis abstrae Cl⁻ del cloruro de acilo generando el ion acilio (CH3-C≡O⁺) sin transposiciones.",
        "explicacion": "El ion acilio estabilizado por resonancia es atacado por el benceno y la pérdida de H⁺ devuelve la aromaticidad para dar acetofenona.",
        "mec_id": "sea_fc",
    },
    {
        "id": "syn_fischer",
        "titulo": "Síntesis de un éster aromático/alimentario",
        "dificultad": "Básico",
        "sustrato_nombre": "ácido etanoico",
        "sustrato_smiles": "CC(=O)O",
        "producto_nombre": "etanoato de etilo",
        "producto_smiles": "CCOC(C)=O",
        "nombres_aceptados": ["etanoato de etilo", "acetato de etilo"],
        "mecanismo_correcto": "Esterificación de Fischer",
        "opciones_mecanismo": [
            "Esterificación de Fischer",
            "SN2",
            "Hidroboración-oxidación",
            "Bromación (ion bromonio)",
        ],
        "reactivos_correctos": "EtOH / H2SO4 (cat.), Δ",
        "opciones_reactivos": [
            "EtOH / H2SO4 (cat.), Δ",
            "NaBH4 / H2O",
            "t-BuOK / Δ",
            "Br2 / hν",
        ],
        "pista": "Un ácido carboxílico reacciona con un alcohol en catálisis ácida liberando agua en equilibrio.",
        "explicacion": "La protonación del C=O activa el ácido; el etanol ataca formando un intermedio tetraédrico que tras transferencia de H⁺ pierde H2O y da el éster.",
        "mec_id": "fischer",
    },
    {
        "id": "syn_reduccion_cetona",
        "titulo": "Reducción selectiva de una cetona",
        "dificultad": "Básico",
        "sustrato_nombre": "propan-2-ona",
        "sustrato_smiles": "CC(=O)C",
        "producto_nombre": "propan-2-ol",
        "producto_smiles": "CC(C)O",
        "nombres_aceptados": ["propan-2-ol", "2-propanol", "isopropanol", "alcohol isopropilico", "alcohol isopropílico"],
        "mecanismo_correcto": "Adición nucleofílica a carbonilo",
        "opciones_mecanismo": [
            "Adición nucleofílica a carbonilo",
            "E2",
            "SEA (Nitración)",
            "Halogenación radicalaria",
        ],
        "reactivos_correctos": "NaBH4 / MeOH",
        "opciones_reactivos": [
            "NaBH4 / MeOH",
            "PCC / CH2Cl2",
            "KMnO4 / H2SO4",
            "Br2 / FeBr3",
        ],
        "pista": "Se requiere una fuente suave de ion hidruro (H⁻) que ataque el carbono carbonílico δ+.",
        "explicacion": "El hidruro de NaBH4 ataca al carbono de la acetona (~107°, ángulo de Bürgi-Dunitz) generando un alcóxido que se protona a alcohol secundario.",
        "mec_id": "carbonyl_add",
    },
    {
        "id": "syn_hidratacion_alquino",
        "titulo": "De alquino terminal a cetona",
        "dificultad": "Avanzado",
        "sustrato_nombre": "but-1-ino",
        "sustrato_smiles": "CCC#C",
        "producto_nombre": "butan-2-ona",
        "producto_smiles": "CCC(=O)C",
        "nombres_aceptados": ["butan-2-ona", "2-butanona", "metil etil cetona", "mek"],
        "mecanismo_correcto": "Hidratación de alquino (ceto-enol)",
        "opciones_mecanismo": [
            "Hidratación de alquino (ceto-enol)",
            "Hidroboración-oxidación",
            "E1",
            "Diels-Alder",
        ],
        "reactivos_correctos": "H2O / H2SO4 / HgSO4",
        "opciones_reactivos": [
            "H2O / H2SO4 / HgSO4",
            "NaOH / DMSO",
            "Br2 / CH2Cl2",
            "EtOH / H2SO4",
        ],
        "pista": "Forma primero un enol Markovnikov que se isomeriza rápidamente a la cetona más estable.",
        "explicacion": "La hidratación catalizada por Hg²⁺ genera but-1-en-2-ol (enol), el cual tautomeriza inmediatamente a butan-2-ona.",
        "mec_id": "alkyne_hydration",
    },
    {
        "id": "syn_radicalaria",
        "titulo": "Halogenación de un alcano",
        "dificultad": "Intermedio",
        "sustrato_nombre": "metano",
        "sustrato_smiles": "C",
        "producto_nombre": "clorometano",
        "producto_smiles": "CCl",
        "nombres_aceptados": ["clorometano", "cloruro de metilo"],
        "mecanismo_correcto": "Halogenación radicalaria",
        "opciones_mecanismo": [
            "Halogenación radicalaria",
            "SN2",
            "SEA (Nitración)",
            "E2",
        ],
        "reactivos_correctos": "Cl2 / hν (luz UV o calor)",
        "opciones_reactivos": [
            "Cl2 / hν (luz UV o calor)",
            "HCl / H2O",
            "NaCl / DMSO",
            "Cl2 / FeCl3",
        ],
        "pista": "Los alcanos no tienen grupos funcionales polares; se requiere ruptura homolítica con flechas de anzuelo (1 e⁻).",
        "explicacion": "Consta de iniciación (Cl2 → 2 Cl• con luz UV), propagación en cadena (abstracción de H y captura de Cl) y terminación.",
        "mec_id": "radical_hal",
    },
    {
        "id": "syn_aldolica",
        "titulo": "Formación de enlace C–C entre aldehídos",
        "dificultad": "Avanzado",
        "sustrato_nombre": "etanal",
        "sustrato_smiles": "CC=O",
        "producto_nombre": "3-hidroxibutanal",
        "producto_smiles": "CC(O)CC=O",
        "nombres_aceptados": ["3-hidroxibutanal", "aldol", "beta-hidroxibutanal", "β-hidroxibutanal"],
        "mecanismo_correcto": "Condensación aldólica",
        "opciones_mecanismo": [
            "Condensación aldólica",
            "Diels-Alder",
            "SN1",
            "Esterificación de Fischer",
        ],
        "reactivos_correctos": "NaOH diluido / H2O (frío)",
        "opciones_reactivos": [
            "NaOH diluido / H2O (frío)",
            "H2SO4 / HNO3",
            "NaBH4 / MeOH",
            "Br2 / FeBr3",
        ],
        "pista": "La base desprotona el carbono α formando un enolato nucleofílico que ataca a una segunda molécula de etanal.",
        "explicacion": "El ion enolato de una molécula de etanal ataca al carbonilo de otra para producir el β-hidroxialdehído (aldol).",
        "mec_id": "aldol",
    },
    {
        "id": "syn_diels_alder",
        "titulo": "Cicloadición concertada [4+2]",
        "dificultad": "Avanzado",
        "sustrato_nombre": "1,3-butadieno",
        "sustrato_smiles": "C=CC=C",
        "producto_nombre": "ciclohexeno",
        "producto_smiles": "C1=CCCCC1",
        "nombres_aceptados": ["ciclohexeno"],
        "mecanismo_correcto": "Diels-Alder [4+2]",
        "opciones_mecanismo": [
            "Diels-Alder [4+2]",
            "E2",
            "Adición electrofílica (Markovnikov)",
            "SN2",
        ],
        "reactivos_correctos": "Eteno (CH2=CH2) / Δ (calor)",
        "opciones_reactivos": [
            "Eteno (CH2=CH2) / Δ (calor)",
            "Br2 / CH2Cl2",
            "H2O / H2SO4",
            "NaOH / DMSO",
        ],
        "pista": "Un dieno conjugado s-cis y un dienófilo forman un anillo de 6 miembros en un solo paso pericíclico.",
        "explicacion": "Tres pares de electrones π se reorganizan simultáneamente: se crean 2 enlaces σ nuevos y 1 enlace π desplazado.",
        "mec_id": "diels_alder",
    },
    {
        "id": "syn_oxidacion_bencilica",
        "titulo": "Oxidación lateral de alquilbenceno",
        "dificultad": "Intermedio",
        "sustrato_nombre": "metilbenceno (tolueno)",
        "sustrato_smiles": "Cc1ccccc1",
        "producto_nombre": "ácido benzoico",
        "producto_smiles": "O=C(O)c1ccccc1",
        "nombres_aceptados": ["acido benzoico", "ácido benzoico", "acido bencenocarboxilico", "ácido bencenocarboxílico"],
        "mecanismo_correcto": "Oxidación bencílica",
        "opciones_mecanismo": [
            "Oxidación bencílica",
            "SEA (Nitración)",
            "Esterificación de Fischer",
            "SN1",
        ],
        "reactivos_correctos": "KMnO4 / H2O, Δ; luego H3O⁺",
        "opciones_reactivos": [
            "KMnO4 / H2O, Δ; luego H3O⁺",
            "NaBH4 / MeOH",
            "HBr / CCl4",
            "BH3·THF",
        ],
        "pista": "El carbono bencílico posee al menos un hidrógeno; un oxidante fuerte en caliente lo transforma en -COOH.",
        "explicacion": "KMnO4 en caliente rompe los enlaces C–H bencílicos y oxida la cadena lateral hasta el ion benzoato; la acidificación final da ácido benzoico.",
        "mec_id": "carbonyl_add",
    },
    {
        "id": "syn_oxidacion_alcohol",
        "titulo": "Oxidación suave de alcohol primario a aldehído",
        "dificultad": "Intermedio",
        "sustrato_nombre": "alcohol bencílico",
        "sustrato_smiles": "OCc1ccccc1",
        "producto_nombre": "benzaldehído",
        "producto_smiles": "O=Cc1ccccc1",
        "nombres_aceptados": ["benzaldehido", "benzaldehído", "aldehido benzoico", "aldehído benzoico"],
        "mecanismo_correcto": "Oxidación controlada (anhidra)",
        "opciones_mecanismo": [
            "Oxidación controlada (anhidra)",
            "SN2",
            "E2",
            "Adición de HBr",
        ],
        "reactivos_correctos": "PCC / CH2Cl2 (anhidro)",
        "opciones_reactivos": [
            "PCC / CH2Cl2 (anhidro)",
            "KMnO4 / H2O, Δ",
            "NaBH4 / EtOH",
            "HNO3 / H2SO4",
        ],
        "pista": "En ausencia de agua la oxidación se detiene en el aldehído y no llega a ácido carboxílico.",
        "explicacion": "El clorocromato de piridinio (PCC) en diclorometano anhidro oxida el alcohol primario selectivamente a benzaldehído.",
        "mec_id": "e1cb",
    },
    {
        "id": "syn_e1_deshidratacion",
        "titulo": "Deshidratación ácida de un alcohol terciario",
        "dificultad": "Básico",
        "sustrato_nombre": "2-metilpropan-2-ol",
        "sustrato_smiles": "CC(C)(C)O",
        "producto_nombre": "2-metilpropeno",
        "producto_smiles": "CC(=C)C",
        "nombres_aceptados": ["2-metilpropeno", "isobuteno", "isobutileno"],
        "mecanismo_correcto": "E1",
        "opciones_mecanismo": ["E1", "SN2", "Diels-Alder", "SEA (Nitración)"],
        "reactivos_correctos": "H2SO4 conc. / Δ (calor)",
        "opciones_reactivos": [
            "H2SO4 conc. / Δ (calor)",
            "NaBH4 / MeOH",
            "Cl2 / FeCl3",
            "NaOH / frío",
        ],
        "pista": "El -OH se protona a buen grupo saliente (H2O), sale dando un carbocatión 3° y luego se pierde H⁺.",
        "explicacion": "En medio ácido caliente la eliminación unimolecular E1 convierte el alcohol terciario en el alqueno 2-metilpropeno (isobuteno).",
        "mec_id": "e1",
    },
]

# Prioridad oficial IUPAC (de mayor a menor)
TABLA_PRIORIDAD_IUPAC: list[tuple[str, str, str, str]] = [
    ("1", "Ácido carboxílico", "ácido …-oico", "carboxi-"),
    ("2", "Anhídrido de ácido", "anhídrido …-oico", "—"),
    ("3", "Éster", "…-oato de …-ilo", "alcoxicarbonil-"),
    ("4", "Haluro de acilo", "haluro de …-oílo", "halocarbonil-"),
    ("5", "Amida", "…-amida", "carbamoil-"),
    ("6", "Nitrilo", "…-nitrilo", "ciano-"),
    ("7", "Aldehído", "…-al", "formil- / oxo-"),
    ("8", "Cetona", "…-ona", "oxo-"),
    ("9", "Alcohol", "…-ol", "hidroxi-"),
    ("10", "Tiol", "…-tiol", "mercapto-"),
    ("11", "Amina", "…-amina", "amino-"),
    ("12", "Alqueno / Alquino", "…-eno / …-ino", "—"),
    ("13", "Halogenuros / Nitro / Éter", "(siempre prefijo)", "halo-, nitro-, alcoxi-"),
]

# Reactivos clave de Química Orgánica
TABLA_REACTIVOS: list[tuple[str, str, str]] = [
    ("NaBH4", "Reductor suave", "Reduce aldehídos y cetonas a alcoholes (no afecta ésteres ni ácidos)."),
    ("LiAlH4", "Reductor fuerte", "Reduce aldehídos, cetonas, ésteres, ácidos y amidas (anhidro)."),
    ("PCC / CH2Cl2", "Oxidante selectivo", "Alcohol 1° → aldehído (sin sobreoxidar a ácido)."),
    ("KMnO4 / Δ", "Oxidante enérgico", "Alcohol 1° → ácido carboxílico; alquilbenceno → ácido benzoico."),
    ("BH3·THF; H2O2/NaOH", "Hidroboración", "Alqueno → alcohol anti-Markovnikov con adición syn."),
    ("HBr (sin ROOR)", "Hidrohalogenación", "Alqueno → bromuro de alquilo Markovnikov."),
    ("Br2 / CH2Cl2", "Bromación anti", "Alqueno → dibromuro vecinal trans vía ion bromonio."),
    ("t-BuOK / Δ", "Base voluminosa", "Promueve eliminación E2 hacia el alqueno Hofmann."),
    ("NaOEt / EtOH", "Base fuerte pequeña", "Promueve eliminación E2 hacia el alqueno Zaitsev."),
    ("DMSO / DMF / Acetona", "Solvente aprótico", "Acelera reacciones SN2 al no solvatar al nucleófilo aniónico."),
    ("HNO3 / H2SO4", "Mezcla sulfonítrica", "Genera NO2⁺ para nitración aromática (SEA)."),
    ("RCOCl / AlCl3", "Friedel-Crafts", "Acilación aromática sin transposición de carbocatión."),
    ("OsO4 / H2O2", "Dihidroxilación syn", "Alqueno → cis-1,2-diol."),
    ("O3; Me2S", "Ozonólisis reductora", "Rompe C=C en dos compuestos carbonílicos (aldehído/cetona)."),
    ("mCPBA", "Epoxidación", "Alqueno → epóxido con retención estereoquímica."),
]

# Tabla de referencia rápida IR (cm⁻¹)
TABLA_IR_REF: list[tuple[str, str, str]] = [
    ("3200 – 3600", "O–H (alcohol/fenol)", "Banda ancha y muy intensa (puente de H)."),
    ("2500 – 3300", "O–H (ácido carbox.)", "Muy ancha; se superpone al estiramiento C–H."),
    ("3300 – 3500", "N–H (amina/amida)", "1 banda (2°) o 2 bandas (1°) media/aguda."),
    ("3300 (aguda)", "≡C–H (alquino term.)", "Pico agudo característico."),
    ("3000 – 3100", "=C–H (alqueno/arom.)", "Justo arriba de 3000 cm⁻¹."),
    ("2850 – 2960", "C–H (sp³ alcano)", "Justo debajo de 3000 cm⁻¹."),
    ("2720 y 2820", "C–H (aldehído)", "Doblete de Fermi característico."),
    ("2210 – 2260", "C≡N (nitrilo)", "Aguda e intensa."),
    ("2100 – 2260", "C≡C (alquino)", "Débil o media (ausente si es simétrico)."),
    ("1680 – 1750", "C=O (carbonilo)", "Muy intensa y aguda (diagnóstico principal)."),
    ("1600 y 1475", "C=C aromático", "Par de bandas típicas de anillo bencénico."),
    ("1520 y 1350", "N–O (grupo –NO2)", "Dos bandas intensas (asim. y sim.)."),
    ("1000 – 1300", "C–O (alcohol/éter/éster)", "Estiramiento intenso en zona dactilar."),
]

# Catálogo de sustratos frecuentes para el laboratorio "Reacciones"
SUSTRATOS_REACCION: list[tuple[str, str]] = [
    ("Fenol (bencenol)", "Oc1ccccc1"),
    ("Benceno", "c1ccccc1"),
    ("Tolueno (metilbenceno)", "Cc1ccccc1"),
    ("Anilina", "Nc1ccccc1"),
    ("Clorobenceno", "Clc1ccccc1"),
    ("Nitrobenceno", "O=[N+]([O-])c1ccccc1"),
    ("p-Cloronitrobenceno", "O=[N+]([O-])c1ccc(Cl)cc1"),
    ("Bromoetano", "CCBr"),
    ("2-Bromobutano", "CCC(C)Br"),
    ("2-Bromo-2-metilpropano", "CC(C)(C)Br"),
    ("Propeno", "CC=C"),
    ("Ciclohexeno", "C1=CCCCC1"),
    ("1,3-Butadieno", "C=CC=C"),
    ("But-1-ino", "CCC#C"),
    ("Etanol", "CCO"),
    ("Propan-2-ol", "CC(C)O"),
    ("2-Metilpropan-2-ol", "CC(C)(C)O"),
    ("Alcohol bencílico", "OCc1ccccc1"),
    ("Propan-2-ona (acetona)", "CC(=O)C"),
    ("Etanal (acetaldehído)", "CC=O"),
    ("Benzaldehído", "O=Cc1ccccc1"),
    ("Ácido etanoico (acético)", "CC(=O)O"),
    ("Etanoato de etilo (éster)", "CCOC(C)=O"),
    ("Metano", "C"),
]

# Reactivos y solventes (incluyendo THF explícito como solicitó el usuario)
REACTIVOS_REACCION: list[tuple[str, str]] = [
    ("thf", "THF (tetrahidrofurano — solvente)"),
    ("br2_febr3", "Br₂ / FeBr₃"),
    ("hno3_h2so4", "HNO₃ / H₂SO₄ (nitración)"),
    ("so3_h2so4", "SO₃ / H₂SO₄ (sulfonación)"),
    ("ch3cocl_alcl3", "CH₃COCl / AlCl₃ (Friedel-Crafts)"),
    ("ch3cl_alcl3", "CH₃Cl / AlCl₃ (alquilación F-C)"),
    ("naoh_dmso", "NaOH / DMSO"),
    ("naoh_h2o", "NaOH / H₂O, Δ"),
    ("naoh_dil", "NaOH diluido (frío)"),
    ("h2o", "H₂O (polar prótico)"),
    ("naoet", "NaOEt / EtOH, Δ"),
    ("tbuok", "t-BuOK / Δ (base voluminosa)"),
    ("nanh2", "NaNH₂ / NH₃ (líq.)"),
    ("hbr", "HBr (sin peróxidos)"),
    ("hbr_roor", "HBr / ROOR (peróxidos)"),
    ("br2_dcm", "Br₂ / CH₂Cl₂"),
    ("bh3_thf", "1) BH₃·THF  2) H₂O₂ / NaOH"),
    ("o3_me2s", "1) O₃  2) Me₂S"),
    ("oso4", "OsO₄ / H₂O₂"),
    ("mcpba", "mCPBA / CH₂Cl₂"),
    ("nabh4", "NaBH₄ / MeOH"),
    ("lialh4", "1) LiAlH₄ / THF  2) H₃O⁺"),
    ("pcc", "PCC / CH₂Cl₂ (anhidro)"),
    ("kmno4", "KMnO₄ / H₂O, Δ; H₃O⁺"),
    ("etoh_h2so4", "EtOH / H₂SO₄ (cat.), Δ"),
    ("h2so4_calor", "H₂SO₄ conc. / Δ"),
    ("hgso4", "H₂O / H₂SO₄ / HgSO₄"),
    ("cl2_hv", "Cl₂ / hν (luz UV)"),
    ("eteno_calor", "Eteno (CH₂=CH₂) / Δ"),
    ("wittig", "Ph₃P=CH₂ / THF (Wittig)"),
]

# Mapa exacto curado (smiles_sustrato_canonico, reactivo_key) -> resultado
# Cada entrada: (producto_nombre, producto_smiles, subproductos, mecanismo_nombre, mec_id, explicacion)
_REACCIONES_EXACTAS: dict[tuple[str, str], tuple[str, str, str, str, str, str]] = {
    ("Oc1ccccc1", "naoh_h2o"): ("Fenóxido de sodio (sal)", "[O-]c1ccccc1.[Na+]", "H₂O", "Reacción ácido-base (no sustitución)", "sea_orientacion", "El fenol (pKa ≈ 10) se desprotona fácilmente con NaOH generando ion fenóxido soluble en agua: C₆H₅O⁻Na⁺ + H₂O."),
    ("Oc1ccccc1", "br2_dcm"): ("2,4,6-Tribromofenol", "Oc1c(Br)cc(Br)cc1Br", "3 HBr", "SEA activada (no requiere FeBr₃)", "sea_orientacion", "El –OH es un activante tan fuerte que el fenol reacciona instantáneamente con Br₂ incluso sin ácido de Lewis en posiciones orto y para."),
    ("Oc1ccccc1", "hno3_h2so4"): ("o- y p-Nitrofenol (mayoritario: para)", "O=[N+]([O-])c1ccc(O)cc1", "H₂O", "SEA (Nitración orto/para)", "sea_orientacion", "El grupo –OH orienta orto/para gracias a la 4ª estructura resonante con octeto completo en el complejo σ."),
    ("Oc1ccccc1", "br2_febr3"): ("p-Bromofenol (+ o-bromofenol)", "Oc1ccc(Br)cc1", "HBr", "SEA (Bromación orto/para)", "sea_bromacion", "El –OH es activante y orientador orto/para; el producto para es el prioritario por menor impedimento estérico."),
    ("c1ccccc1", "br2_febr3"): ("Bromobenceno", "Brc1ccccc1", "HBr", "SEA — Bromación", "sea_bromacion", "FeBr₃ polariza Br₂ generando el electrófilo fuerte; luego se restaura la aromaticidad perdiendo H⁺."),
    ("c1ccccc1", "hno3_h2so4"): ("Nitrobenceno", "O=[N+]([O-])c1ccccc1", "H₂O", "SEA — Nitración", "sea_nitration", "La mezcla sulfonítrica genera el ion nitronio (NO₂⁺), atacado por el anillo aromático."),
    ("c1ccccc1", "so3_h2so4"): ("Ácido bencenosulfónico", "O=S(=O)(O)c1ccccc1", "—", "SEA — Sulfonación", "sea_sulfonacion", "SO₃ actúa como electrófilo neutro; reacción reversible útil para bloquear posiciones para."),
    ("c1ccccc1", "ch3cocl_alcl3"): ("Acetofenona (1-feniletanona)", "CC(=O)c1ccccc1", "HCl", "Acilación de Friedel-Crafts", "sea_fc", "AlCl₃ genera el ion acilio (CH₃–C≡O⁺) sin transposiciones; da la cetona aromática."),
    ("c1ccccc1", "ch3cl_alcl3"): ("Tolueno (metilbenceno)", "Cc1ccccc1", "HCl", "Alquilación de Friedel-Crafts", "sea_fc_alquilacion", "Introducción de un grupo metilo; cuidar evitar polialquilación."),
    ("Cc1ccccc1", "kmno4"): ("Ácido benzoico", "O=C(O)c1ccccc1", "MnO₂ + KOH", "Oxidación bencílica lateral", "carbonyl_add", "El carbono bencílico posee H; KMnO₄ en caliente oxida la cadena lateral completa a –COOH."),
    ("Cc1ccccc1", "hno3_h2so4"): ("p-Nitrotolueno (+ orto)", "Cc1ccc([N+](=O)[O-])cc1", "H₂O", "SEA — Nitración orto/para", "sea_orientacion", "El grupo metilo (–CH₃) es activante débil y orientador orto/para por efecto inductivo e hiperconjugación."),
    ("Cc1ccccc1", "br2_febr3"): ("p-Bromotolueno (+ orto)", "Cc1ccc(Br)cc1", "HBr", "SEA — Bromación orto/para", "sea_bromacion", "La sustitución ocurre preferentemente en las posiciones orto y para respecto al metilo."),
    ("Clc1ccccc1", "nanh2"): ("Anilina (vía bencino)", "Nc1ccccc1", "NaCl + NH₃", "Bencino (Eliminación-Adición)", "bencino", "NH₂⁻ abstrae un H orto y expulsa Cl⁻ formando el intermedio bencino, que adiciona NH₂⁻."),
    ("O=[N+]([O-])c1ccc(Cl)cc1", "naoh_h2o"): ("p-Nitrofenol", "Oc1ccc([N+](=O)[O-])cc1", "NaCl", "SNA (complejo de Meisenheimer)", "snar", "El grupo –NO₂ en para estabiliza el anión intermedio permitiendo desplazar Cl⁻."),
    ("CCBr", "naoh_dmso"): ("Etanol", "CCO", "NaBr", "SN2", "sn2", "Sustrato primario + nucleófilo fuerte + solvente polar aprótico (DMSO) = SN2 concertada con inversión."),
    ("CCBr", "naoet"): ("Éter dietílico (principal, SN2)", "CCOCC", "NaBr", "SN2 (Williamson) / E2 menor", "sn2", "Sustrato primario con etóxido da mayoritariamente síntesis de éter de Williamson."),
    ("CCC(C)Br", "naoet"): ("But-2-eno (Zaitsev)", "CC=CC", "NaBr + EtOH", "E2 (Zaitsev)", "e2", "Base fuerte pequeña abstrae Hβ anti-periplanar en C3 formando el alqueno interno más estable."),
    ("CCC(C)Br", "tbuok"): ("But-1-eno (Hofmann)", "CCC=C", "KBr + t-BuOH", "E2 (Hofmann)", "e2", "Base muy voluminosa prefiere el Hβ menos impedido en C1 (alqueno terminal)."),
    ("CC(C)(C)Br", "h2o"): ("2-Metilpropan-2-ol", "CC(C)(C)O", "HBr", "SN1 (solvólisis)", "sn1", "Carbocatión terciario estable atrapado por H₂O."),
    ("CC=C", "hbr"): ("2-Bromopropano (Markovnikov)", "CC(C)Br", "—", "Adición electrofílica (Markovnikov)", "add_hbr", "H⁺ se une a C1 generando el carbocatión 2°, que captura Br⁻."),
    ("CC=C", "hbr_roor"): ("1-Bromopropano (anti-Markovnikov)", "CCCBr", "—", "Adición radicalaria (Kharash)", "radical_hbr", "En presencia de peróxidos el Br• se une a C1 dando el radical secundario más estable."),
    ("CC=C", "bh3_thf"): ("Propan-1-ol (anti-Markovnikov)", "CCCO", "H₃BO₃", "Hidroboración-oxidación", "hydroboration", "Adición syn concertada de B–H seguida de oxidación con H₂O₂/NaOH."),
    ("CC=C", "br2_dcm"): ("1,2-Dibromopropano", "CC(Br)CBr", "—", "Bromación (ion bromonio)", "bromination", "Apertura anti del ion bromonio cíclico."),
    ("CC=C", "mcpba"): ("Óxido de propileno (epóxido)", "CC1CO1", "Ácido m-clorobenzoico", "Epoxidación (Prilezhaev)", "epoxidacion", "Transferencia concertada de oxígeno desde mCPBA."),
    ("C1=CCCCC1", "br2_dcm"): ("trans-1,2-Dibromociclohexano", "BrC1CCCCC1Br", "—", "Bromación anti (ion bromonio)", "bromination", "El ion bromonio bloquea una cara; Br⁻ abre por el lado opuesto (trans)."),
    ("C1=CCCCC1", "oso4"): ("cis-Ciclohexano-1,2-diol", "OC1CCCCC1O", "—", "Dihidroxilación syn", "dihidroxilacion_syn", "Ambos –OH se adicionan por la misma cara vía éster ósmico cíclico."),
    ("C1=CCCCC1", "mcpba"): ("Óxido de ciclohexeno (epóxido)", "C1CCC2OC2C1", "Ácido m-clorobenzoico", "Epoxidación concertada", "epoxidacion", "Forma un anillo oxirano tenso de 3 miembros con retención estereoquímica."),
    ("C1=CCCCC1", "o3_me2s"): ("Hexanodial", "O=CCCCCC=O", "DMSO", "Ozonólisis reductora", "ozonolisis", "El anillo de ciclohexeno se abre generando un dialdehído lineal de 6 carbonos."),
    ("C=CC=C", "eteno_calor"): ("Ciclohexeno", "C1=CCCCC1", "—", "Diels-Alder [4+2]", "diels_alder", "Cicloadición pericíclica concertada entre un dieno s-cis y eteno."),
    ("CCC#C", "hgso4"): ("Butan-2-ona", "CCC(=O)C", "—", "Hidratación de alquino (ceto-enol)", "alkyne_hydration", "Enol Markovnikov que tautomeriza rápidamente a la cetona más estable."),
    ("CC(C)(C)O", "h2so4_calor"): ("2-Metilpropeno (isobuteno)", "CC(=C)C", "H₂O", "E1 (deshidratación ácida)", "e1", "Protonación del –OH, salida de agua → carbocatión 3° → eliminación de H⁺."),
    ("OCc1ccccc1", "pcc"): ("Benzaldehído", "O=Cc1ccccc1", "Cr reducido", "Oxidación controlada (anhidra)", "e1cb", "PCC en CH₂Cl₂ detiene la oxidación en el aldehído sin formar ácido benzoico."),
    ("OCc1ccccc1", "kmno4"): ("Ácido benzoico", "O=C(O)c1ccccc1", "MnO₂", "Oxidación enérgica", "carbonyl_add", "Oxida el alcohol primario completamente hasta ácido carboxílico."),
    ("CCO", "pcc"): ("Etanal (acetaldehído)", "CC=O", "—", "Oxidación selectiva con PCC", "e1cb", "En medio anhidro el alcohol 1° se oxida solo hasta aldehído."),
    ("CCO", "kmno4"): ("Ácido etanoico (acético)", "CC(=O)O", "—", "Oxidación enérgica", "carbonyl_add", "En agua el aldehído intermedio se oxida rápidamente a ácido carboxílico."),
    ("CC(=O)C", "nabh4"): ("Propan-2-ol", "CC(C)O", "Sales de boro", "Reducción con hidruro (NaBH₄)", "reduccion_nabh4", "Ataque nucleofílico de H⁻ al carbono carbonílico seguido de protonación."),
    ("CC(=O)C", "lialh4"): ("Propan-2-ol", "CC(C)O", "Al(OH)₃", "Reducción fuerte con LiAlH₄/THF", "reduccion_nabh4", "LiAlH₄ en THF anhidro reduce la cetona a alcohol secundario."),
    ("CC(=O)C", "wittig"): ("2-Metilpropeno (isobuteno)", "CC(=C)C", "Ph₃P=O", "Reacción de Wittig", "wittig", "El iluro de fósforo reemplaza el oxígeno carbonílico por =CH₂."),
    ("CC=O", "naoh_dil"): ("3-Hidroxibutanal (aldol)", "CC(O)CC=O", "—", "Condensación aldólica", "aldol", "Un enolato α ataca al carbonilo de otra molécula de etanal formando un enlace C–C."),
    ("CC=O", "nabh4"): ("Etanol", "CCO", "—", "Reducción con NaBH₄", "reduccion_nabh4", "Reduce el aldehído a alcohol primario."),
    ("O=Cc1ccccc1", "nabh4"): ("Alcohol bencílico", "OCc1ccccc1", "—", "Reducción con NaBH₄", "reduccion_nabh4", "Ataque de hidruro al carbonilo del benzaldehído."),
    ("CC(=O)O", "etoh_h2so4"): ("Etanoato de etilo", "CCOC(C)=O", "H₂O", "Esterificación de Fischer", "fischer", "Catálisis ácida en equilibrio entre ácido acético y etanol."),
    ("CC(=O)O", "lialh4"): ("Etanol", "CCO", "Al(OH)₃", "Reducción fuerte con LiAlH₄/THF", "reduccion_nabh4", "LiAlH₄ (a diferencia de NaBH₄) sí reduce ácidos carboxílicos a alcoholes 1°."),
    ("CCOC(C)=O", "naoh_h2o"): ("Acetato de sodio + Etanol", "CCO", "CH₃COO⁻Na⁺", "Saponificación (hidrólisis básica)", "saponificacion", "Reacción irreversible de adición–eliminación en acilo."),
    ("CCOC(C)=O", "naoet"): ("Acetoacetato de etilo (β-cetoéster)", "CCOC(=O)CC(C)=O", "EtOH", "Condensación de Claisen", "claisen", "El enolato del éster ataca a un segundo éster seguido de acidificación."),
    ("C", "cl2_hv"): ("Clorometano", "CCl", "HCl", "Halogenación radicalaria", "radical_hal", "Reacción en cadena con flechas de anzuelo (1 e⁻) bajo luz UV."),
}


_REACTIVO_ESQUEMA: dict[str, tuple[str, str, str]] = {
    "thf": ("THF (sin reactivo)", "Solvente aprótico inerte", "Sin reacción"),
    "naoh_h2o": ("NaOH", "H₂O", "Ácido-base / SNA / Saponificación"),
    "br2_dcm": ("Br₂", "CH₂Cl₂ anhidro", "25 °C · oscuridad"),
    "br2_febr3": ("Br₂", "FeBr₃ (cat.)", "Anhidro · SEA"),
    "hno3_h2so4": ("HNO₃ conc.", "H₂SO₄ conc.", "50–60 °C · NO₂⁺"),
    "so3_h2so4": ("SO₃", "H₂SO₄ fumante", "Reversible · SEA"),
    "ch3cocl_alcl3": ("CH₃COCl", "AlCl₃ anhidro", "Acilación Friedel-Crafts"),
    "ch3cl_alcl3": ("CH₃Cl", "AlCl₃ anhidro", "Alquilación Friedel-Crafts"),
    "kmno4": ("KMnO₄", "H₂O / OH⁻, Δ", "Oxidación enérgica"),
    "nanh2": ("NaNH₂", "NH₃ (l)", "Base muy fuerte"),
    "naoh_dmso": ("NaOH", "DMSO (aprótico polar)", "SN2 concertada"),
    "naoet": ("NaOEt", "EtOH", "Base / nucleófilo fuerte"),
    "tbuok": ("t-BuOK", "t-BuOH", "Base voluminosa (Hofmann)"),
    "h2o": ("H₂O", "Solvólisis prótica", "SN1 (carbocatión)"),
    "hbr": ("HBr", "Sin peróxidos", "Adición Markovnikov"),
    "hbr_roor": ("HBr", "ROOR / hν", "Radicalaria anti-Markovnikov"),
    "bh3_thf": ("1) BH₃·THF", "2) H₂O₂ / NaOH, H₂O", "Hidroboración syn"),
    "mcpba": ("mCPBA", "CH₂Cl₂", "Epoxidación concertada"),
    "oso4": ("1) OsO₄", "2) NaHSO₃ / H₂O", "Dihidroxilación syn"),
    "o3_me2s": ("1) O₃ / CH₂Cl₂", "2) Me₂S (−78 °C)", "Ozonólisis reductora"),
    "pcc": ("PCC", "CH₂Cl₂ anhidro", "Oxidación controlada"),
    "nabh4": ("NaBH₄", "MeOH / EtOH", "Reducción suave C=O"),
    "lialh4": ("1) LiAlH₄", "2) H₃O⁺ · THF anhidro", "Reducción fuerte"),
    "naoh_dil": ("NaOH dil.", "H₂O / Δ", "Condensación aldólica"),
    "etoh_h2so4": ("EtOH", "H₂SO₄ (cat.), Δ", "Esterificación de Fischer"),
    "h2so4_calor": ("H₂SO₄ conc.", "Δ (calor)", "Deshidratación E1/E2"),
    "hgso4": ("H₂O / H₂SO₄", "HgSO₄ (cat.)", "Tautomería ceto-enólica"),
    "cl2_hv": ("Cl₂", "hν (luz UV)", "Halogenación radicalaria"),
    "eteno_calor": ("CH₂=CH₂", "Δ (calor)", "Diels-Alder [4+2]"),
    "wittig": ("Ph₃P=CH₂", "THF anhidro", "Reacción de Wittig"),
}


def predecir_reaccion(sustrato_smiles: str, reactivo_key: str) -> dict[str, Any]:
    """Predictor determinista de reacciones orgánicas con datos completos para esquema visual."""
    from rdkit import Chem
    mol = Chem.MolFromSmiles(sustrato_smiles) if sustrato_smiles else None
    canon = Chem.MolToSmiles(mol, canonical=True, isomericSmiles=False) if mol is not None else sustrato_smiles
    r_arr, s_ab, cond = _REACTIVO_ESQUEMA.get(reactivo_key, (reactivo_key, "Medio indicado", "Condiciones estándar"))

    def _pack(ok: bool, sin_rxn: bool, p_nom: str, p_smi: str, subp: str, mec: str, mec_id: str, exp: str) -> dict[str, Any]:
        return {
            "ok": ok, "sin_reaccion": sin_rxn,
            "sustrato_smiles": canon,
            "reactivo_arriba": r_arr,
            "solvente_abajo": s_ab,
            "condiciones": cond,
            "producto_nombre": p_nom,
            "producto_smiles": p_smi,
            "subproductos": subp,
            "mecanismo": mec,
            "mec_id": mec_id,
            "explicacion": exp,
        }

    # 1. Caso especial THF puro (solvente éter cíclico aprótico inerte)
    if reactivo_key == "thf":
        return _pack(
            True, True,
            "Sin reacción directa (THF es solvente inerte)", canon, "—",
            "Solvente éter cíclico aprótico", "",
            (
                "El tetrahidrofurano (THF, C₄H₈O) es un solvente polar aprótico estable que NO reacciona por sí solo "
                "con fenol (bencenol), benceno, alcoholes ni haluros. Se emplea como medio anhidro para disolver reactivos "
                "como LiAlH₄, BH₃·THF (hidroboración), reactivos de Grignard (RMgBr) o iluros de Wittig."
            ),
        )

    # 2. Búsqueda exacta curada
    clave = (canon, reactivo_key)
    if clave in _REACCIONES_EXACTAS:
        p_nom, p_smi, subp, mec_nom, mec_id, exp = _REACCIONES_EXACTAS[clave]
        return _pack(True, False, p_nom, p_smi, subp, mec_nom, mec_id, exp)

    # 3. Reglas generales basadas en grupos funcionales reales detectados por RDKit (SMARTS)
    if mol is not None:
        has_sm = lambda sm: mol.HasSubstructMatch(Chem.MolFromSmarts(sm))
        if reactivo_key == "hno3_h2so4" and has_sm("c1ccccc1"):
            orient = "meta" if has_sm("[$([NX3](=O)=O),[CX3](=O),[CX2]#N]") else "orto / para"
            return _pack(
                True, False,
                f"Derivado nitrado en posición {orient}", canon, "H₂O",
                f"SEA — Nitración ({orient})", "sea_nitration",
                f"El anillo aromático sufre sustitución electrofílica con NO₂⁺. Según los sustituyentes presentes, la orientación esperada es {orient}.",
            )
        if reactivo_key == "br2_febr3" and has_sm("c1ccccc1"):
            orient = "meta" if has_sm("[$([NX3](=O)=O),[CX3](=O),[CX2]#N]") else "orto / para"
            return _pack(
                True, False,
                f"Arilbromuro (orientación {orient})", canon, "HBr",
                f"SEA — Bromación ({orient})", "sea_bromacion",
                f"Br₂ activado por FeBr₃ broma el anillo aromático preferentemente en {orient}.",
            )
        if reactivo_key == "nabh4" and (has_sm("[CX3H1](=O)") or has_sm("[#6][CX3](=O)[#6]")):
            return _pack(
                True, False,
                "Alcohol correspondiente (reducción C=O → CH–OH)", canon, "Sales de boro",
                "Reducción nucleofílica con NaBH₄", "reduccion_nabh4",
                "El ion hidruro (H⁻) reduce aldehídos a alcoholes 1° y cetonas a alcoholes 2°.",
            )
        if reactivo_key == "br2_dcm" and has_sm("[CX3]=[CX3]"):
            return _pack(
                True, False,
                "Dibromuro vecinal (adición anti)", canon, "—",
                "Bromación vía ion bromonio", "bromination",
                "Los dos átomos de bromo se añaden por caras opuestas del doble enlace C=C.",
            )
        if reactivo_key == "mcpba" and has_sm("[CX3]=[CX3]"):
            return _pack(
                True, False,
                "Epóxido (oxirano) correspondiente", canon, "Ácido m-clorobenzoico",
                "Epoxidación concertada", "epoxidacion",
                "Adición estereoespecífica syn de oxígeno sobre el doble enlace C=C.",
            )
        if reactivo_key == "oso4" and has_sm("[CX3]=[CX3]"):
            return _pack(
                True, False,
                "cis-1,2-Diol (glicol syn)", canon, "—",
                "Dihidroxilación syn", "dihidroxilacion_syn",
                "Ambos grupos –OH se adicionan simultáneamente por la misma cara del alqueno.",
            )
        if reactivo_key == "cl2_hv" and not has_sm("c1ccccc1") and has_sm("[CX4H]"):
            return _pack(
                True, False,
                "Alquilcloruro (sustitución radicalaria)", canon, "HCl",
                "Halogenación radicalaria", "radical_hal",
                "Sustitución en cadena de un hidrógeno por cloro bajo luz UV (hν) con flechas de 1 e⁻ (anzuelo).",
            )

    return _pack(
        True, True,
        "No ocurre reacción clásica significativa (o no está tabulada)", canon, "—",
        "Incompatible / condiciones no suficientes", "",
        (
            "Con este par sustrato + reactivo no hay una transformación orgánica clásica directa en la tabla verificada "
            "(Wade / Yurkanis Bruice). Revisa si el sustrato tiene el grupo funcional requerido o prueba un reactivo compatible."
        ),
    )

# ==================== 3D. ESTUDIO (ALCANOS/ALQUENOS/ALQUINOS/BENCENOS/FENOLES), EXAMEN MIXTO Y BOT DUDAS ====================

"""Currículo Estudio (Alcanos/Alquenos/Alquinos), Examen Mixto y Bot de Dudas offline para LQO."""
import difflib
import html as _html
import json
import re
import shutil
import sys
import unicodedata
from pathlib import Path
from typing import Any, Optional
from urllib.parse import quote_plus

try:
    from pypdf import PdfReader as _PdfReader
    TIENE_PYPDF = True
except Exception:
    _PdfReader = None
    TIENE_PYPDF = False


def _norm_es(texto: str) -> str:
    s = "".join(c for c in unicodedata.normalize("NFD", (texto or "").lower().strip()) if unicodedata.category(c) != "Mn")
    for ch in ("?", "¿", "!", "¡", ",", ".", ";", ":", "(", ")", "[", "]", "{", "}", '"', "'", "«", "»"):
        s = s.replace(ch, " ")
    return " ".join(s.split())


# ==================== TEMARIO DE ESTUDIO ====================
# 3 familias: alcanos, alquenos, alquinos (incluye halogenación, mecanismos, bencenos y fenoles)
ESTUDIO_TEMAS: dict[str, dict[str, Any]] = {
    "alcanos": {
        "titulo": "Alcanos",
        "subtitulo": "Hidrocarburos saturados (C–C simples, sp³) · Desde nomenclatura hasta halogenación radicalaria",
        "color": "#10b981",
        "temas": [
            {
                "id": "alc_nom",
                "titulo": "1. Nomenclatura IUPAC",
                "badge": "Bases",
                "resumen": "Reglas para nombrar cadenas lineales, ramificadas y cicloalcanos.",
                "anim_tipo": "alcano_nom",
                "mec_id": "",
                "diapositivas": [
                    {
                        "titulo": "Fórmula general y raíces",
                        "cuerpo": (
                            "Los alcanos son hidrocarburos <b>saturados</b> (solo enlaces simples C–C y C–H) "
                            "con fórmula general <b>CₙH₂ₙ₊₂</b> y carbonos de hibridación <b>sp³</b> (109.5°).<br><br>"
                            "<b>Raíces obligatorias:</b><br>"
                            "C1 = met- (metano) · C2 = et- (etano) · C3 = prop- (propano) · C4 = but- (butano)<br>"
                            "C5 = pent- · C6 = hex- · C7 = hept- · C8 = oct- · C9 = non- · C10 = dec-"
                        ),
                        "reaccion": "CH₄ → C₂H₆ → C₃H₈ → C₄H₁₀",
                        "solvente": "Hibridación sp³ · tetraédrica",
                        "ejemplo": "CC → Etano · CCC → Propano · CCCC → Butano",
                        "anim_tipo": "alcano_nom",
                    },
                    {
                        "titulo": "Regla de cadena principal y ramificaciones",
                        "cuerpo": (
                            "<b>Paso 1:</b> Elige la cadena continua de carbonos <b>más larga</b> (si hay empate, la que tenga más sustituyentes).<br>"
                            "<b>Paso 2:</b> Numera desde el extremo más cercano a la <b>primera ramificación</b> (localizadores más bajos).<br>"
                            "<b>Paso 3:</b> Ordena sustituyentes alfabéticamente (<i>etil</i> antes de <i>metil</i>; los prefijos di-, tri- no alfabetizan)."
                        ),
                        "reaccion": "Cadena más larga + menor numeración + orden alfabético",
                        "solvente": "Sufijo final: -ano",
                        "ejemplo": "3-etil-2-metilhexano · 2,2-dimetilpropano (neopentano)",
                        "anim_tipo": "alcano_nom",
                    },
                    {
                        "titulo": "Cicloalcanos",
                        "cuerpo": (
                            "Cuando los carbonos forman un anillo cerrado saturado (<b>CₙH₂ₙ</b>), se añade el prefijo <b>ciclo-</b>. "
                            "Si hay un solo sustituyente, no lleva número (ej. <i>metilciclohexano</i>). "
                            "Con dos o más, numera para obtener la combinación más baja posible."
                        ),
                        "reaccion": "Anillo C₆H₁₂ → Ciclohexano (conformación silla)",
                        "solvente": "Tensión angular mínima en C₆",
                        "ejemplo": "1-bromo-3-metilciclohexano · ciclopropano (muy tenso, 60°)",
                        "anim_tipo": "alcano_conf",
                    },
                ],
            },
            {
                "id": "alc_prop",
                "titulo": "2. Propiedades e isomería",
                "badge": "Estructura",
                "resumen": "Polaridad, puntos de ebullición, conformaciones de Newman y silla.",
                "anim_tipo": "alcano_conf",
                "mec_id": "",
                "diapositivas": [
                    {
                        "titulo": "Propiedades físicas y solubilidad",
                        "cuerpo": (
                            "Los alcanos son <b>no polares</b> (solo fuerzas de dispersión de London). "
                            "Por eso son insolubles en agua pero solubles en solventes orgánicos apolares (hexano, éter, CH₂Cl₂).<br><br>"
                            "• A mayor longitud de cadena → mayor punto de ebullición.<br>"
                            "• A mayor ramificación (forma esférica) → menor área de contacto → menor punto de ebullición."
                        ),
                        "reaccion": "n-pentano (36 °C) > isopentano (28 °C) > neopentano (9.5 °C)",
                        "solvente": "Insolubles en H₂O · Solubles en hexano",
                        "ejemplo": "C1–C4 gases · C5–C17 líquidos · C18+ sólidos (parafinas)",
                        "anim_tipo": "alcano_nom",
                    },
                    {
                        "titulo": "Rotámeros de Newman y Silla",
                        "cuerpo": (
                            "Los enlaces simples C–C giran casi libremente. En <b>proyección de Newman</b>, la conformación "
                            "<b>alternada / anti (180°)</b> es la más estable (mínima repulsión), mientras la <b>eclipsada (0°)</b> es el máximo de energía.<br>"
                            "En el ciclohexano, la <b>silla</b> coloca los grupos grandes preferentemente en posición <b>ecuatorial</b> para evitar tensión 1,3-diaxial."
                        ),
                        "reaccion": "Anti (0 kJ/mol) < Gauche (3.8) < Eclipsada (16–19 kJ/mol)",
                        "solvente": "Usa la pestaña Proyec. → Newman / Silla",
                        "ejemplo": "Metilciclohexano: ~95% ecuatorial en equilibrio",
                        "anim_tipo": "alcano_conf",
                    },
                ],
            },
            {
                "id": "alc_sint",
                "titulo": "3. Síntesis de alcanos",
                "badge": "Síntesis",
                "resumen": "Hidrogenación catalítica, acoplamiento Wurtz/Gilman e hidrólisis de Grignard.",
                "anim_tipo": "alcano_sint",
                "mec_id": "",
                "diapositivas": [
                    {
                        "titulo": "Hidrogenación de alquenos y alquinos",
                        "cuerpo": (
                            "Es el método más limpio para obtener alcanos: adicionar <b>H₂</b> en presencia de un catalizador metálico "
                            "heterogéneo (<b>Pd/C, Pt o Ni</b>). Es una adición <b>syn</b> sobre la superficie del metal."
                        ),
                        "reaccion": "R–CH=CH–R'  +  H₂  →  R–CH₂–CH₂–R'",
                        "solvente": "Pd/C (o PtO₂) · EtOH o AcOEt, 1–3 atm",
                        "ejemplo": "Propeno + H₂ (Pd/C) → Propano",
                        "anim_tipo": "alcano_sint",
                    },
                    {
                        "titulo": "Reacción de Wurtz e hidrólisis de Grignard",
                        "cuerpo": (
                            "<b>Wurtz:</b> Dos haluros de alquilo acoplados con sodio metálico (<b>2 Na / éter seco</b>) duplican la cadena carbonada (útil para alcanos simétricos).<br><br>"
                            "<b>Grignard + H₂O:</b> Un reactivo organomagnesiano (<b>RMgBr</b>) preparado en THF o éter seco es una base fuertísima; "
                            "al añadir agua o un ácido débil se protona dando el alcano correspondiente."
                        ),
                        "reaccion": "R–Br  +  Mg  →  RMgBr  +  H₂O  →  R–H  +  Mg(OH)Br",
                        "solvente": "Éter dietílico o THF anhidro (paso 1)",
                        "ejemplo": "CH₃CH₂Br → CH₃CH₂MgBr → Etano (C₂H₆)",
                        "anim_tipo": "alcano_sint",
                    },
                ],
            },
            {
                "id": "alc_hal",
                "titulo": "4. Halogenación radicalaria",
                "badge": "Mecanismo",
                "resumen": "Sustitución en cadena con Cl₂/Br₂ y luz UV (iniciación, propagación, terminación).",
                "anim_tipo": "radical_hal",
                "mec_id": "radical_hal",
                "diapositivas": [
                    {
                        "titulo": "Ecuación global y selectividad (Cl₂ vs Br₂)",
                        "cuerpo": (
                            "Los alcanos son poco reactivos, pero bajo <b>luz UV (hν) o calor (Δ)</b> sufren sustitución "
                            "radicalaria con halógenos.<br><br>"
                            "• <b>Cl₂ / hν:</b> Muy reactivo pero poco selectivo (da mezclas).<br>"
                            "• <b>Br₂ / hν:</b> Mucho más selectivo hacia el hidrógeno que forma el radical más estable "
                            "(<b>3° > 2° > 1° > metilo</b>)."
                        ),
                        "reaccion": "R–H  +  Br₂  →  R–Br  +  HBr",
                        "solvente": "Luz UV (hν) o Δ (fase gas / CCl₄ inerte)",
                        "ejemplo": "Propano + Br₂ / hν → 2-bromopropano (~97% mayoritario)",
                        "anim_tipo": "radical_hal",
                    },
                    {
                        "titulo": "3 etapas con flechas de anzuelo (1 e⁻)",
                        "cuerpo": (
                            "<b>1) Iniciación:</b> Ruptura homolítica del enlace X–X → 2 X• (se usan flechas de media punta, 1 e⁻).<br>"
                            "<b>2) Propagación:</b><br>"
                            "   a) X• abstrae H del alcano → R• + H–X<br>"
                            "   b) R• ataca a otra molécula X₂ → R–X + X• (mantiene la cadena)<br>"
                            "<b>3) Terminación:</b> Dos radicales chocan (X• + X•, R• + X• o R• + R•) y detienen la reacción."
                        ),
                        "reaccion": "Cl–Cl → 2 Cl•  |  CH₄ + Cl• → •CH₃ + HCl  |  •CH₃ + Cl₂ → CH₃Cl + Cl•",
                        "solvente": "Condición indispensable: hν (luz UV) o calor",
                        "ejemplo": "Pulsa 'Abrir mecanismo animado' para ver las flechas de 1 e⁻.",
                        "anim_tipo": "radical_hal",
                    },
                ],
            },
            {
                "id": "alc_comb",
                "titulo": "5. Combustión y pirólisis",
                "badge": "Reacciones",
                "resumen": "Oxidación completa, incompleta y craqueo térmico de hidrocarburos.",
                "anim_tipo": "alcano_nom",
                "mec_id": "",
                "diapositivas": [
                    {
                        "titulo": "Combustión completa vs incompleta",
                        "cuerpo": (
                            "En exceso de oxígeno, todo alcano arde dando <b>CO₂ + H₂O</b> y gran liberación de calor (exotérmica). "
                            "Si falta O₂ ocurre combustión incompleta produciendo <b>CO</b> (tóxico) o carbón (hollín)."
                        ),
                        "reaccion": "CH₄  +  2 O₂  →  CO₂  +  2 H₂O  +  Δ (890 kJ/mol)",
                        "solvente": "Oxígeno (O₂) + ignición / chispa",
                        "ejemplo": "Combustibles: gas natural (CH₄), gas LP (C₃H₈/C₄H₁₀), gasolina (C₈)",
                        "anim_tipo": "alcano_sint",
                    },
                    {
                        "titulo": "Craqueo / pirólisis industrial",
                        "cuerpo": (
                            "Al calentar alcanos largos sin oxígeno (500–800 °C, catalizador zeolita), "
                            "se rompen enlaces C–C produciendo <b>alquenos pequeños</b> (eteno, propeno) y alcanos más cortos, "
                            "fundamentales para la industria petroquímica."
                        ),
                        "reaccion": "Alcano largo  →  Alqueno corto  +  Alcano corto",
                        "solvente": "Alta temperatura (Δ) · sin O₂ · zeolitas",
                        "ejemplo": "C₂H₆ → CH₂=CH₂ (eteno) + H₂ (deshidrogenación térmica)",
                        "anim_tipo": "alcano_sint",
                    },
                ],
            },
        ],
    },
    "alquenos": {
        "titulo": "Alquenos",
        "subtitulo": "Dobles enlaces C=C (sp²) · Estereoquímica E/Z, adiciones Markovnikov/anti-Markovnikov y oxidaciones",
        "color": "#38bdf8",
        "temas": [
            {
                "id": "alq_nom",
                "titulo": "1. Nomenclatura y E/Z",
                "badge": "Bases",
                "resumen": "Prioridad del doble enlace C=C, numeración y reglas CIP (cis/trans y E/Z).",
                "anim_tipo": "alqueno_ez",
                "mec_id": "",
                "diapositivas": [
                    {
                        "titulo": "Nomenclatura IUPAC (-eno)",
                        "cuerpo": (
                            "Los alquenos contienen al menos un <b>doble enlace C=C</b> (1 σ + 1 π, hibridación <b>sp²</b>, 120°). "
                            "Fórmula general acíclica: <b>CₙH₂ₙ</b>.<br><br>"
                            "• La cadena principal <b>debe contener el doble enlace</b>.<br>"
                            "• Numera dando el <b>localizador más bajo al C=C</b> (tiene prioridad sobre haluros y alquilos).<br>"
                            "• Sufijo: <b>-eno</b> (o -adieno, -atrieno si hay varios)."
                        ),
                        "reaccion": "CH₂=CH–CH₃ → Propeno  |  CH₃–CH=CH–CH₃ → But-2-eno",
                        "solvente": "Enlace π rígido (no hay rotación libre)",
                        "ejemplo": "3-metilbut-1-eno · 2-metilpropeno (isobuteno) · ciclohexeno",
                        "anim_tipo": "alqueno_ez",
                    },
                    {
                        "titulo": "Isomería geométrica cis/trans y E/Z",
                        "cuerpo": (
                            "Como el enlace π impide girar libremente, si cada carbono sp² tiene dos grupos distintos existe isomería geométrica:<br>"
                            "• Usa reglas <b>CIP</b> (mayor número atómico Z tiene prioridad 1).<br>"
                            "• <b>Z (zusammen / juntos):</b> prioridades 1 del <b>mismo lado</b>.<br>"
                            "• <b>E (entgegen / opuestos):</b> prioridades 1 en <b>lados opuestos</b> (suele ser más estable)."
                        ),
                        "reaccion": "(Z)-but-2-eno (cis)  ↔  (E)-but-2-eno (trans, más estable)",
                        "solvente": "Prioridad CIP: I > Br > Cl > S > O > N > C > H",
                        "ejemplo": "Sustituyente más grande opuesto = menos repulsión estérica.",
                        "anim_tipo": "alqueno_ez",
                    },
                ],
            },
            {
                "id": "alq_sint",
                "titulo": "2. Síntesis (E1 / E2)",
                "badge": "Síntesis",
                "resumen": "Eliminación de haluros (Zaitsev vs Hofmann) y deshidratación de alcoholes.",
                "anim_tipo": "e2_zaitsev",
                "mec_id": "e2",
                "diapositivas": [
                    {
                        "titulo": "Eliminación E2: Zaitsev vs Hofmann",
                        "cuerpo": (
                            "Un haluro de alquilo + <b>base fuerte</b> elimina HX en un solo paso concertado (geometría <b>anti-periplanar</b>).<br><br>"
                            "• <b>Base pequeña</b> (NaOEt, KOH/EtOH): da el alqueno <b>más sustituido (Zaitsev)</b>.<br>"
                            "• <b>Base voluminosa</b> (t-BuOK): abstrae el H menos impedido → alqueno <b>menos sustituido (Hofmann)</b>."
                        ),
                        "reaccion": "CH₃CH₂CH(Br)CH₃  +  NaOEt  →  CH₃CH=CHCH₃ (Zaitsev)",
                        "solvente": "EtOH (para NaOEt) o t-BuOH (para t-BuOK)",
                        "ejemplo": "Con t-BuOK → CH₃CH₂CH=CH₂ (but-1-eno, Hofmann)",
                        "anim_tipo": "e2_zaitsev",
                    },
                    {
                        "titulo": "Deshidratación de alcoholes (E1 / E2)",
                        "cuerpo": (
                            "Calentar un alcohol con ácido fuerte (<b>H₂SO₄ conc. / Δ</b> o H₃PO₄) protona el –OH para convertirlo "
                            "en buen grupo saliente (<b>H₂O</b>) y elimina para dar el alqueno más estable (Zaitsev).<br>"
                            "Alcoholes 3° y 2° proceden por <b>E1</b> (vía carbocatión); los 1° por <b>E2</b>."
                        ),
                        "reaccion": "(CH₃)₃C–OH  +  H₂SO₄ conc. / Δ  →  (CH₃)₂C=CH₂  +  H₂O",
                        "solvente": "Ácido fuerte + calor (sin agua en exceso)",
                        "ejemplo": "Estabilidad de alquenos: tetra > tri > di > mono > eteno",
                        "anim_tipo": "e2_zaitsev",
                    },
                ],
            },
            {
                "id": "alq_mark",
                "titulo": "3. Adición Markovnikov",
                "badge": "Mecanismo",
                "resumen": "HBr, HCl e hidratación ácida pasando por el carbocatión más estable.",
                "anim_tipo": "add_hbr",
                "mec_id": "add_hbr",
                "diapositivas": [
                    {
                        "titulo": "Regla de Markovnikov (H–X y H₂O/H⁺)",
                        "cuerpo": (
                            "El enlace π es rico en electrones (<b>nucleófilo</b>) y ataca al protón H⁺. "
                            "El H se une al carbono del C=C que <b>ya tiene más hidrógenos</b>, porque así se forma el "
                            "<b>carbocatión más estable</b> (3° > 2° > 1°)."
                        ),
                        "reaccion": "CH₃–CH=CH₂  +  HBr  →  CH₃–CH(Br)–CH₃",
                        "solvente": "Sin peróxidos (medio polar / éter o CH₂Cl₂)",
                        "ejemplo": "Hidratación ácida: Propeno + H₂O / H₂SO₄ → Propan-2-ol",
                        "anim_tipo": "add_hbr",
                    },
                    {
                        "titulo": "Cuidado con transposiciones",
                        "cuerpo": (
                            "Cuando el intermedio es un carbocatión 2° vecino a un carbono cuaternario o terciario, "
                            "puede ocurrir un <b>corrimiento 1,2 de hidruro (H⁻) o metilo (CH₃⁻)</b> para formar un carbocatión 3° más estable."
                        ),
                        "reaccion": "Carbocatión 2°  →  (shift 1,2-H/Me)  →  Carbocatión 3°",
                        "solvente": "Típico en reacciones con carbocatión libre (H⁺, SN1, E1)",
                        "ejemplo": "La hidroboración o la bromación NO transponen porque no hacen carbocatión libre.",
                        "anim_tipo": "add_hbr",
                    },
                ],
            },
            {
                "id": "alq_anti",
                "titulo": "4. Anti-Markovnikov (Kharash / BH₃)",
                "badge": "Mecanismo",
                "resumen": "HBr con peróxidos (radicalario) e Hidroboración-oxidación (BH₃·THF).",
                "anim_tipo": "anti_mark",
                "mec_id": "hydroboration",
                "diapositivas": [
                    {
                        "titulo": "Adición radicalaria de HBr (efecto Kharash)",
                        "cuerpo": (
                            "Solo funciona con <b>HBr en presencia de peróxidos (ROOR)</b>. "
                            "El radical <b>Br•</b> se añade primero al carbono terminal (menos sustituido) formando el "
                            "<b>radical secundario/terciario más estable</b>, dando el producto <b>anti-Markovnikov</b>."
                        ),
                        "reaccion": "CH₃–CH=CH₂  +  HBr  →  CH₃–CH₂–CH₂Br",
                        "solvente": "Peróxidos (ROOR) / hν o Δ",
                        "ejemplo": "No aplica con HCl ni HI por razones termodinámicas.",
                        "anim_tipo": "anti_mark",
                    },
                    {
                        "titulo": "Hidroboración-oxidación (BH₃·THF)",
                        "cuerpo": (
                            "Para obtener el alcohol <b>anti-Markovnikov</b> con adición <b>syn</b> y <b>sin transposiciones</b>:<br>"
                            "<b>Paso 1:</b> BH₃·THF (el B va al C menos impedido y H al más sustituido).<br>"
                            "<b>Paso 2:</b> H₂O₂ / NaOH (oxidación del enlace C–B a C–OH con retención)."
                        ),
                        "reaccion": "CH₃–CH=CH₂  →  CH₃–CH₂–CH₂OH (propan-1-ol)",
                        "solvente": "1) BH₃ / THF anhidro  ·  2) H₂O₂, NaOH / H₂O",
                        "ejemplo": "Nota: THF es el solvente aprótico que estabiliza el BH₃.",
                        "anim_tipo": "anti_mark",
                    },
                ],
            },
            {
                "id": "alq_ox",
                "titulo": "5. Halogenación, epóxidos y ozonólisis",
                "badge": "Oxidación",
                "resumen": "Bromación anti (ion bromonio), mCPBA, OsO₄ syn y ruptura oxidativa O₃.",
                "anim_tipo": "bromination",
                "mec_id": "bromination",
                "diapositivas": [
                    {
                        "titulo": "Bromación anti (Br₂ / CH₂Cl₂)",
                        "cuerpo": (
                            "Al mezclar un alqueno con Br₂ (color rojo-café), el color desaparece (<b>prueba cualitativa de insaturación</b>). "
                            "Se forma un <b>ion bromonio cíclico</b>; el segundo Br⁻ ataca por la cara opuesta → <b>adición anti (trans)</b>."
                        ),
                        "reaccion": "Ciclohexeno  +  Br₂  →  trans-1,2-dibromociclohexano",
                        "solvente": "CH₂Cl₂ (diclorometano) o CCl₄ (inerte)",
                        "ejemplo": "Propeno + Br₂ / CH₂Cl₂ → 1,2-dibromopropano",
                        "anim_tipo": "bromination",
                    },
                    {
                        "titulo": "Epoxidación, dihidroxilación syn y ozonólisis",
                        "cuerpo": (
                            "• <b>mCPBA / CH₂Cl₂:</b> Convierte C=C en un <b>epóxido</b> (oxirano) concertado.<br>"
                            "• <b>OsO₄ (o KMnO₄ frío diluido):</b> Da un <b>cis-1,2-diol</b> (adición syn).<br>"
                            "• <b>O₃ seguido de Me₂S o Zn/H₂O:</b> Rompe el C=C formando <b>aldehídos o cetonas</b> (ozonólisis reductora)."
                        ),
                        "reaccion": "Ciclohexeno  +  O₃ / Me₂S  →  Hexanodial (O=CH-(CH₂)₄-CH=O)",
                        "solvente": "CH₂Cl₂ a −78 °C (ozonólisis) · Me₂S reductor",
                        "ejemplo": "Ciclohexeno + OsO₄ → cis-ciclohexano-1,2-diol",
                        "anim_tipo": "epox_ozon",
                    },
                ],
            },
        ],
    },
    "alquinos": {
        "titulo": "Alquinos, Bencenos y Fenoles",
        "subtitulo": "Triples enlaces C≡C (sp), síntesis aromática SEA (nitración, bromación, Friedel-Crafts) y química del fenol",
        "color": "#a78bfa",
        "temas": [
            {
                "id": "alqi_nom",
                "titulo": "1. Nomenclatura y acidez",
                "badge": "Bases",
                "resumen": "Sufijo -ino, geometría lineal 180° y acidez excepcional de alquinos terminales.",
                "anim_tipo": "alquino_acid",
                "mec_id": "",
                "diapositivas": [
                    {
                        "titulo": "Estructura lineal (sp) y nomenclatura (-ino)",
                        "cuerpo": (
                            "Los alquinos poseen un <b>triple enlace C≡C</b> (1 σ + 2 π, hibridación <b>sp</b>, geometría <b>lineal 180°</b>). "
                            "Fórmula general: <b>CₙH₂ₙ₋₂</b> (IDH = 2).<br><br>"
                            "• La cadena principal contiene el triple enlace.<br>"
                            "• Numera dando el menor número al C≡C (ej. <i>but-1-ino</i>, <i>but-2-ino</i>)."
                        ),
                        "reaccion": "HC≡CH (etino / acetileno) · CH₃C≡CH (propino)",
                        "solvente": "No tienen isomería cis/trans por ser lineales",
                        "ejemplo": "CCC#C → But-1-ino · CC#CC → But-2-ino",
                        "anim_tipo": "alquino_acid",
                    },
                    {
                        "titulo": "Acidez de alquinos terminales (pKa ≈ 25)",
                        "cuerpo": (
                            "Un carbono <b>sp</b> tiene 50% de carácter s, por lo que atrae electrones con fuerza y estabiliza la carga negativa. "
                            "Con una base muy fuerte como <b>NaNH₂ / NH₃(l)</b> se forma el <b>ion acetiluro (R–C≡C⁻)</b>, "
                            "un excelente nucleófilo para alargar cadenas carbonadas vía <b>SN2</b>."
                        ),
                        "reaccion": "R–C≡C–H  +  NaNH₂  →  R–C≡C⁻Na⁺  +  NH₃  (+ R'Br → R–C≡C–R')",
                        "solvente": "NH₃ líquido o THF anhidro (evitar H₂O)",
                        "ejemplo": "Comparación pKa: alcano (~50) > alqueno (~44) > alquino (~25)",
                        "anim_tipo": "alquino_acid",
                    },
                ],
            },
            {
                "id": "alqi_sint",
                "titulo": "2. Síntesis y reducciones",
                "badge": "Síntesis",
                "resumen": "Doble deshidrohalogenación e hidrogenación selectiva (Lindlar cis vs Na/NH₃ trans).",
                "anim_tipo": "alquino_red",
                "mec_id": "alkyne_hydration",
                "diapositivas": [
                    {
                        "titulo": "Síntesis por doble eliminación (E2 × 2)",
                        "cuerpo": (
                            "Se parte de un <b>dihaluro vecinal o geminal</b> (obtenido por bromación de un alqueno). "
                            "Al tratarlo con <b>2–3 equiv. de NaNH₂</b> (base fuerte en NH₃(l) o aceite mineral) "
                            "ocurren dos eliminaciones E2 sucesivas formando el triple enlace C≡C."
                        ),
                        "reaccion": "R–CH(Br)–CH(Br)–R'  +  2 NaNH₂  →  R–C≡C–R'  +  2 NaBr + 2 NH₃",
                        "solvente": "NH₃ líquido / calor (paso final H₂O si es terminal)",
                        "ejemplo": "1,2-dibromopropano + excess NaNH₂ → propino",
                        "anim_tipo": "alquino_red",
                    },
                    {
                        "titulo": "Hidrogenación controlada: cis vs trans",
                        "cuerpo": (
                            "• <b>H₂ / Pd/C (sin envenenar):</b> Reduce por completo hasta <b>alcano</b>.<br>"
                            "• <b>H₂ / catalizador de Lindlar</b> (Pd/BaSO₄ + quinolina): Se detiene en <b>alqueno CIS (Z)</b>.<br>"
                            "• <b>Na (o Li) / NH₃ líquido:</b> Reducción disuelta de metales → <b>alqueno TRANS (E)</b>."
                        ),
                        "reaccion": "Alquino  →  (Lindlar: cis)  |  (Na/NH₃: trans)  |  (Pd/C: alcano)",
                        "solvente": "Elige Lindlar para Z · Na/NH₃(l) para E",
                        "ejemplo": "But-2-ino + Lindlar → (Z)-but-2-eno · + Na/NH₃ → (E)-but-2-eno",
                        "anim_tipo": "alquino_red",
                    },
                ],
            },
            {
                "id": "alqi_hid",
                "titulo": "3. Hidratación y halogenación",
                "badge": "Mecanismo",
                "resumen": "Tautomería ceto-enólica (HgSO₄) y adición de X₂ / HX sobre triples enlaces.",
                "anim_tipo": "alkyne_hydration",
                "mec_id": "alkyne_hydration",
                "diapositivas": [
                    {
                        "titulo": "Hidratación Markovnikov (ceto-enol)",
                        "cuerpo": (
                            "Los alquinos adicionan agua con catálisis de <b>H₂SO₄ / HgSO₄</b> formando inicialmente un <b>enol</b> "
                            "(inestable), el cual <b>tautomeriza rápidamente a cetona</b> (si es etino, da etanal)."
                        ),
                        "reaccion": "CH₃–CH₂–C≡CH  +  H₂O / HgSO₄, H₂SO₄  →  [enol]  →  CH₃–CH₂–CO–CH₃",
                        "solvente": "H₂O / H₂SO₄ acuoso con HgSO₄ catalítico",
                        "ejemplo": "But-1-ino → Butan-2-ona (metil etil cetona)",
                        "anim_tipo": "alkyne_hydration",
                    },
                    {
                        "titulo": "Halogenación de alquinos (1 o 2 equiv.)",
                        "cuerpo": (
                            "• <b>1 equiv. de Br₂ / CH₂Cl₂:</b> da un <b>trans-1,2-dibromoalqueno</b>.<br>"
                            "• <b>2 equiv. (exceso) de Br₂:</b> satura totalmente hasta un <b>1,1,2,2-tetrabromoalcano</b>.<br>"
                            "• Con <b>2 equiv. HBr</b> sin peróxidos: da dibromuro <b>geminal</b> (Markovnikov)."
                        ),
                        "reaccion": "R–C≡C–R'  +  2 Br₂  →  R–CBr₂–CBr₂–R'",
                        "solvente": "CH₂Cl₂ o CCl₄ (controlando equivalentes)",
                        "ejemplo": "El color rojo de Br₂ también desaparece con alquinos.",
                        "anim_tipo": "bromination",
                    },
                ],
            },
            {
                "id": "ben_sea",
                "titulo": "4. Bencenos: SEA completa",
                "badge": "Aromáticos",
                "resumen": "Sustitución electrofílica aromática: bromación, nitración, sulfonación y Friedel-Crafts.",
                "anim_tipo": "sea_benceno",
                "mec_id": "sea_bromacion",
                "diapositivas": [
                    {
                        "titulo": "¿Por qué el benceno sustituye y NO adiciona?",
                        "cuerpo": (
                            "El benceno (C₆H₆) posee <b>aromaticidad</b> (~150 kJ/mol de estabilización por resonancia; regla de Hückel 4n+2 π e⁻, n=1). "
                            "Por eso <b>NO</b> sufre adiciones comunes como los alquenos: prefiere la <b>Sustitución Electrofílica Aromática (SEA)</b>, "
                            "que conserva el anillo aromático tras perder H⁺."
                        ),
                        "reaccion": "Ar–H  +  E⁺  →  [Complejo σ (arenio)]  →  Ar–E  +  H⁺",
                        "solvente": "Requiere electrófilo fuerte (ácido de Lewis o H₂SO₄)",
                        "ejemplo": "Paso lento = ataque aromático al E⁺ · Paso rápido = recuperar aromaticidad.",
                        "anim_tipo": "sea_benceno",
                    },
                    {
                        "titulo": "Las 5 reacciones clásicas de SEA",
                        "cuerpo": (
                            "1) <b>Bromación:</b> Br₂ / FeBr₃ → Bromobenceno (+ HBr)<br>"
                            "2) <b>Nitración:</b> HNO₃ / H₂SO₄ (genera NO₂⁺) → Nitrobenceno (+ H₂O)<br>"
                            "3) <b>Sulfonación:</b> SO₃ / H₂SO₄ fumante → Ác. bencenosulfónico (reversible)<br>"
                            "4) <b>Alquilación Friedel-Crafts:</b> R–Cl / AlCl₃ → Alquilbenceno (cuidado: polialquilación/transposición)<br>"
                            "5) <b>Acilación Friedel-Crafts:</b> R–COCl / AlCl₃ → Arilcetona (sin transposiciones)"
                        ),
                        "reaccion": "C₆H₆  +  CH₃COCl / AlCl₃  →  C₆H₅COCH₃ (acetofenona) + HCl",
                        "solvente": "Anhidro para Friedel-Crafts (CS₂ o exceso de benceno)",
                        "ejemplo": "Usa la pestaña Reacciones para probar cada una en el lienzo.",
                        "anim_tipo": "sea_benceno",
                    },
                ],
            },
            {
                "id": "ben_ori",
                "titulo": "5. Orientación o/p vs meta",
                "badge": "Aromáticos",
                "resumen": "Activantes (orto/para), halógenos (desactivantes o/p) y desactivantes meta.",
                "anim_tipo": "sea_orient",
                "mec_id": "sea_orientacion",
                "diapositivas": [
                    {
                        "titulo": "Activantes (orientadores orto / para)",
                        "cuerpo": (
                            "Donan densidad electrónica al anillo estabilizando el complejo σ cuando el electrófilo entra en <b>orto (1,2) o para (1,4)</b>:<br>"
                            "• <b>Fuertes:</b> –OH, –O⁻, –NH₂, –NHR, –NR₂<br>"
                            "• <b>Moderados:</b> –OCH₃ (éter), –NHCOR (amida)<br>"
                            "• <b>Débiles:</b> –CH₃, –R (alquilos como tolueno)"
                        ),
                        "reaccion": "Tolueno  +  HNO₃ / H₂SO₄  →  p-Nitrotolueno (+ orto)",
                        "solvente": "Mezcla sulfonítrica (más rápida que el benceno)",
                        "ejemplo": "El producto para suele dominar por menor impedimento estérico.",
                        "anim_tipo": "sea_orient",
                    },
                    {
                        "titulo": "Desactivantes meta y excepción de halógenos",
                        "cuerpo": (
                            "<b>Desactivantes META (1,3):</b> Retiran electrones por resonancia/inducción → <b>–NO₂, –CN, –SO₃H, –CHO, –COR, –COOH, –CF₃</b>. "
                            "Reaccionan más lento que el benceno.<br><br>"
                            "<b>Excepción clave:</b> Los halógenos (<b>–F, –Cl, –Br, –I</b>) son <b>desactivantes</b> (por efecto inductivo) "
                            "pero orientan <b>orto / para</b> (por donar par libre por resonancia)."
                        ),
                        "reaccion": "Nitrobenceno  +  Br₂ / FeBr₃  →  m-Bromonitrobenceno",
                        "solvente": "Requiere condiciones más fuertes (Δ)",
                        "ejemplo": "Nitrobenceno no hace Friedel-Crafts (anillo demasiado desactivado).",
                        "anim_tipo": "sea_orient",
                    },
                ],
            },
            {
                "id": "fenoles",
                "titulo": "6. Fenoles y sus reacciones",
                "badge": "Fenoles",
                "resumen": "Acidez (fenóxido), bromación instantánea sin FeBr₃, nitración o/p y síntesis.",
                "anim_tipo": "fenol_rxn",
                "mec_id": "sea_orientacion",
                "diapositivas": [
                    {
                        "titulo": "Acidez del fenol (pKa ≈ 10) vs alcoholes (pKa ≈ 16)",
                        "cuerpo": (
                            "El fenol (<b>Ar–OH</b>) es casi <b>un millón de veces más ácido</b> que un alcohol alifático (como etanol), "
                            "porque la base conjugada <b>ion fenóxido (C₆H₅O⁻)</b> deslocaliza la carga negativa por resonancia en el anillo aromático.<br>"
                            "Por eso reacciona fácilmente con <b>NaOH acuoso</b> (los alcoholes normales no)."
                        ),
                        "reaccion": "C₆H₅OH  +  NaOH  →  C₆H₅O⁻Na⁺ (soluble en H₂O)  +  H₂O",
                        "solvente": "H₂O (reacción ácido-base rápida)",
                        "ejemplo": "No reacciona con NaHCO₃ (solo con NaOH), útil para separarlo de ácidos carboxílicos.",
                        "anim_tipo": "fenol_rxn",
                    },
                    {
                        "titulo": "SEA ultra-activada en fenoles",
                        "cuerpo": (
                            "El –OH es un activante tan potente (4ª estructura resonante con octeto completo) que:<br>"
                            "• <b>Bromación sin catalizador:</b> Fenol + Br₂(ac) o CH₂Cl₂ → <b>2,4,6-tribromofenol</b> (¡NO necesita FeBr₃!).<br>"
                            "• <b>Nitración suave:</b> Con HNO₃ diluido en frío da mezcla de <i>o-</i> y <i>p-nitrofenol</i> (sin H₂SO₄ concentrado para evitar oxidación)."
                        ),
                        "reaccion": "Fenol  +  3 Br₂  →  2,4,6-Tribromofenol (precipitado blanco) + 3 HBr",
                        "solvente": "H₂O o CH₂Cl₂ (sin FeBr₃)",
                        "ejemplo": "Para monobromar (p-bromofenol): Br₂ en CS₂ o CH₂Cl₂ a 0 °C.",
                        "anim_tipo": "fenol_rxn",
                    },
                ],
            },
        ],
    },
}


# ==================== BANCO DE EXAMEN MIXTO ALEATORIO ====================
# Tipos: nomenclatura | producto | solvente | mecanismo
PREGUNTAS_EXAMEN_MIXTO: list[dict[str, Any]] = [
    {
        "tipo": "Producto",
        "enunciado": "¿Cuál es el producto principal al tratar propeno (CC=C) con HBr SIN peróxidos?",
        "opciones": ["2-bromopropano (Markovnikov)", "1-bromopropano", "1,2-dibromopropano", "propan-2-ol"],
        "correcta": "2-bromopropano (Markovnikov)",
        "explicacion": "Sin peróxidos ocurre adición electrofílica pasando por el carbocatión 2° más estable (Markovnikov).",
        "smiles": "CC=C",
    },
    {
        "tipo": "Producto",
        "enunciado": "¿Qué producto resulta de propeno + HBr en presencia de peróxidos (ROOR)?",
        "opciones": ["1-bromopropano (anti-Markovnikov)", "2-bromopropano", "propino", "propan-1-ol"],
        "correcta": "1-bromopropano (anti-Markovnikov)",
        "explicacion": "Efecto Kharash: el radical Br• se une al C terminal formando el radical 2° más estable.",
        "smiles": "CC=C",
    },
    {
        "tipo": "Solvente / Reactivo",
        "enunciado": "¿Qué solvente polar aprótico anhidro se usa típicamente para disolver BH₃ o LiAlH₄ sin que se destruyan?",
        "opciones": ["THF (tetrahidrofurano)", "H₂O (agua)", "EtOH (etanol)", "H₂SO₄ conc."],
        "correcta": "THF (tetrahidrofurano)",
        "explicacion": "El THF es un éter cíclico aprótico inerte que estabiliza reactivos sensibles a protones (BH₃·THF, LiAlH₄, Grignard).",
        "smiles": "C1CCO1",
    },
    {
        "tipo": "Solvente / Reactivo",
        "enunciado": "¿Qué solvente favorece una reacción SN2 acelerando al nucleófilo aniónico (sin solvatarlo por puente de H)?",
        "opciones": ["DMSO o acetona (aprótico polar)", "H₂O (prótico polar)", "EtOH (prótico polar)", "H₂SO₄ acuoso"],
        "correcta": "DMSO o acetona (aprótico polar)",
        "explicacion": "Los solventes polares apróticos (DMSO, DMF, acetona) solvatan al catión dejando al nucleófilo libre y muy reactivo.",
        "smiles": "CS(=O)C",
    },
    {
        "tipo": "Solvente / Reactivo",
        "enunciado": "¿Con qué reactivo y solvente oxidas un alcohol primario (como etanol) SOLO hasta aldehído (etanal)?",
        "opciones": ["PCC en CH₂Cl₂ anhidro", "KMnO₄ acuoso caliente", "NaBH₄ en MeOH", "H₂SO₄ conc. / Δ"],
        "correcta": "PCC en CH₂Cl₂ anhidro",
        "explicacion": "Sin agua (diclorometano anhidro) el aldehído no forma hidrato y la oxidación se detiene con PCC.",
        "smiles": "CCO",
    },
    {
        "tipo": "Solvente / Reactivo",
        "enunciado": "¿Qué condición indispensable inicia la halogenación radicalaria de metano (CH₄ + Cl₂ → CH₃Cl)?",
        "opciones": ["Luz UV (hν) o calor (Δ)", "FeCl₃ anhidro", "DMSO a 0 °C", "Catalizador Lindlar"],
        "correcta": "Luz UV (hν) o calor (Δ)",
        "explicacion": "La luz UV (hν) rompe homolíticamente el enlace Cl–Cl generando radicales Cl• (etapa de iniciación).",
        "smiles": "C",
    },
    {
        "tipo": "Producto",
        "enunciado": "¿Qué se obtiene al hacer reaccionar benceno con CH₃COCl / AlCl₃?",
        "opciones": ["Acetofenona (arilcetona)", "Tolueno", "Ácido benzoico", "Fenol"],
        "correcta": "Acetofenona (arilcetona)",
        "explicacion": "La acilación de Friedel-Crafts introduce el grupo acilo (–COCH₃) sin transposiciones de carbocatión.",
        "smiles": "c1ccccc1",
    },
    {
        "tipo": "Producto",
        "enunciado": "¿Qué producto se forma al añadir Br₂ a fenol en agua o CH₂Cl₂ (sin FeBr₃)?",
        "opciones": ["2,4,6-tribromofenol", "No reacciona sin FeBr₃", "m-bromofenol", "Bromobenceno"],
        "correcta": "2,4,6-tribromofenol",
        "explicacion": "El –OH activa tan fuerte al anillo aromático que se broma en las tres posiciones orto/para incluso sin ácido de Lewis.",
        "smiles": "Oc1ccccc1",
    },
    {
        "tipo": "Mecanismo / Regla",
        "enunciado": "¿En qué posición dirige un grupo –NO₂ en el anillo aromático (SEA)?",
        "opciones": ["Meta (1,3) y desactiva el anillo", "Orto y para (activante)", "Orto y para (desactivante)", "Reacciona por SN2"],
        "correcta": "Meta (1,3) y desactiva el anillo",
        "explicacion": "–NO₂ es fuertemente electroatractor por resonancia e inducción: desactiva y orienta a meta.",
        "smiles": "O=[N+]([O-])c1ccccc1",
    },
    {
        "tipo": "Producto",
        "enunciado": "¿Qué producto resulta de tratar 2-bromobutano con t-BuOK (base muy voluminosa)?",
        "opciones": ["But-1-eno (Hofmann)", "But-2-eno (Zaitsev)", "Butan-2-ol", "But-1-ino"],
        "correcta": "But-1-eno (Hofmann)",
        "explicacion": "Una base impedida como t-BuOK abstrae el Hβ menos estérico (en C1) formando el alqueno menos sustituido.",
        "smiles": "CCC(C)Br",
    },
    {
        "tipo": "Producto",
        "enunciado": "¿Qué obtienes al reducir but-2-ino con H₂ y catalizador de Lindlar?",
        "opciones": ["(Z)-but-2-eno (cis)", "(E)-but-2-eno (trans)", "Butano", "Butan-2-ona"],
        "correcta": "(Z)-but-2-eno (cis)",
        "explicacion": "Lindlar es un catalizador envenenado que realiza adición syn de H₂ y se detiene en el alqueno cis.",
        "smiles": "CC#CC",
    },
    {
        "tipo": "Solvente / Reactivo",
        "enunciado": "¿Qué combinación de reactivo y solvente reduce un alquino interno al alqueno TRANS (E)?",
        "opciones": ["Na (o Li) en NH₃ líquido", "H₂ / Lindlar", "H₂ / Pd/C", "HgSO₄ / H₂SO₄ / H₂O"],
        "correcta": "Na (o Li) en NH₃ líquido",
        "explicacion": "La reducción con metales alcalinos en amoníaco líquido genera un anión radical anti que da el alqueno trans.",
        "smiles": "CC#CC",
    },
    {
        "tipo": "Producto",
        "enunciado": "¿Qué producto se obtiene al hidratar but-1-ino con H₂O / H₂SO₄ / HgSO₄?",
        "opciones": ["Butan-2-ona", "Butanal", "Butan-1-ol", "But-1-eno"],
        "correcta": "Butan-2-ona",
        "explicacion": "Se forma un enol Markovnikov que tautomeriza rápidamente a la cetona más estable (butan-2-ona).",
        "smiles": "CCC#C",
    },
    {
        "tipo": "Solvente / Reactivo",
        "enunciado": "¿Qué reactivo/solvente convierte propeno en propan-1-ol (alcohol anti-Markovnikov)?",
        "opciones": ["1) BH₃·THF  2) H₂O₂ / NaOH", "H₂O / H₂SO₄", "HBr / ROOR", "mCPBA / CH₂Cl₂"],
        "correcta": "1) BH₃·THF  2) H₂O₂ / NaOH",
        "explicacion": "La hidroboración-oxidación adiciona H y OH de forma syn y anti-Markovnikov sin transposiciones.",
        "smiles": "CC=C",
    },
    {
        "tipo": "Producto",
        "enunciado": "¿Qué se forma al mezclar fenol con NaOH acuoso?",
        "opciones": ["Fenóxido de sodio + H₂O", "Benceno + NaOH", "p-hidroxifenol", "No hay reacción"],
        "correcta": "Fenóxido de sodio + H₂O",
        "explicacion": "El fenol (pKa ≈ 10) es mucho más ácido que los alcoholes y se desprotona totalmente con NaOH.",
        "smiles": "Oc1ccccc1",
    },
    {
        "tipo": "Mecanismo / Regla",
        "enunciado": "¿Por qué la bromación de un alqueno (Br₂ / CH₂Cl₂) da el producto TRANS (anti)?",
        "opciones": ["Pasa por un ion bromonio cíclico", "Forma un carbocatión plano", "Es una reacción radicalaria", "Es adición syn concertada"],
        "correcta": "Pasa por un ion bromonio cíclico",
        "explicacion": "El puente bromonio bloquea una cara del doble enlace obligando al Br⁻ a atacar por el lado opuesto.",
        "smiles": "C1=CCCCC1",
    },
    {
        "tipo": "Producto",
        "enunciado": "¿Cuál es el producto de la ozonólisis reductora (1. O₃ / CH₂Cl₂, 2. Me₂S) del ciclohexeno?",
        "opciones": ["Hexanodial", "Ciclohexanol", "Ácido benzoico", "cis-ciclohexano-1,2-diol"],
        "correcta": "Hexanodial",
        "explicacion": "O₃ / Me₂S rompe el doble enlace abriendo el anillo en dos grupos aldehído en los extremos.",
        "smiles": "C1=CCCCC1",
    },
    {
        "tipo": "Nomenclatura",
        "enunciado": "¿Cómo se llama en español la molécula CH₃–CH₃?",
        "opciones": ["Etano", "Metano", "Eteno", "Propano"],
        "correcta": "Etano",
        "explicacion": "2 carbonos unidos por enlace simple = raíz 'et-' + sufijo '-ano' → etano (C₂H₆).",
        "smiles": "CC",
    },
    {
        "tipo": "Nomenclatura",
        "enunciado": "¿Cómo se llama en español el compuesto C₆H₅OH (Oc1ccccc1)?",
        "opciones": ["Fenol", "Anisol", "Benzaldehído", "Tolueno"],
        "correcta": "Fenol",
        "explicacion": "Un anillo de benceno con un grupo hidroxilo (–OH) unido directamente es fenol (hidroxibenceno).",
        "smiles": "Oc1ccccc1",
    },
    {
        "tipo": "Mecanismo / Regla",
        "enunciado": "¿Qué halógeno en un anillo aromático es desactivante pero orientador ORTO / PARA?",
        "opciones": ["Bromo / Cloro (–Br, –Cl)", "Grupo nitro (–NO₂)", "Grupo metilo (–CH₃)", "Grupo hidroxilo (–OH)"],
        "correcta": "Bromo / Cloro (–Br, –Cl)",
        "explicacion": "Los halógenos retiran e⁻ por inducción (desactivan), pero sus pares libres estabilizan intermedios orto/para por resonancia.",
        "smiles": "Brc1ccccc1",
    },
    {
        "tipo": "Solvente / Reactivo",
        "enunciado": "¿Qué mezcla se utiliza para sintetizar nitrobenceno a partir de benceno?",
        "opciones": ["HNO₃ conc. / H₂SO₄ conc.", "Br₂ / FeBr₃", "SO₃ / H₂O", "NaOH / H₂O"],
        "correcta": "HNO₃ conc. / H₂SO₄ conc.",
        "explicacion": "La mezcla sulfonítrica protona el HNO₃ y genera el electrófilo fuerte ion nitronio (NO₂⁺).",
        "smiles": "c1ccccc1",
    },
    {
        "tipo": "Mecanismo / Regla",
        "enunciado": "¿Qué tipo de flecha curva se usa en la etapa de iniciación radicalaria (Cl–Cl → 2 Cl•)?",
        "opciones": ["Media punta / anzuelo (1 e⁻)", "Punta completa (2 e⁻)", "Flecha de resonancia (↔)", "Flecha de equilibrio (⇌)"],
        "correcta": "Media punta / anzuelo (1 e⁻)",
        "explicacion": "Cada enlace covalente tiene 2 e⁻; al romperse homolíticamente, cada átomo recibe 1 electrón (anzuelo).",
        "smiles": "C",
    },
    {
        "tipo": "Producto",
        "enunciado": "¿Qué alcohol se obtiene al reducir ácido acético (CH₃COOH) con LiAlH₄ en THF?",
        "opciones": ["Etanol", "Etanal", "No reacciona", "Propan-2-ol"],
        "correcta": "Etanol",
        "explicacion": "LiAlH₄ en THF anhidro sí reduce ácidos carboxílicos hasta alcohol primario (NaBH₄ no es suficiente).",
        "smiles": "CC(=O)O",
    },
    {
        "tipo": "Solvente / Reactivo",
        "enunciado": "¿Qué solvente se usa comúnmente en la bromación de alquenos con Br₂ sin que ataque el solvente?",
        "opciones": ["CH₂Cl₂ (diclorometano) inerte", "H₂O (formaría halohidrina)", "EtOH (formaría éter)", "NaOH acuoso"],
        "correcta": "CH₂Cl₂ (diclorometano) inerte",
        "explicacion": "CH₂Cl₂ no es nucleófilo y permite que el Br⁻ sea el único que abra el ion bromonio.",
        "smiles": "CC=C",
    },
]


# ==================== DICCIONARIO ORTOGRÁFICO Y DE JERGA (SOLO BOT "DUDAS") ====================
# Permite entender abreviaciones, faltas de ortografía y preguntas sin signos ¿?
_FRASES_CHAT_BOT: list[tuple[str, str]] = [
    ("x q", "por que"),
    ("x que", "por que"),
    ("x k", "por que"),
    ("x ke", "por que"),
    ("por q", "por que"),
    ("por k", "por que"),
    ("por ke", "por que"),
    ("k es", "que es"),
    ("q es", "que es"),
    ("ke es", "que es"),
    ("k s", "que es"),
    ("q s", "que es"),
    ("para k", "para que"),
    ("para q", "para que"),
    ("pa q", "para que"),
    ("pa k", "para que"),
    ("pa que", "para que"),
    ("cual s", "cual es"),
    ("no c", "no se"),
    ("no c k", "no se que"),
    ("q onda", "ayuda"),
    ("anti markonikov", "antimarkovnikov"),
    ("anti markovnikov", "antimarkovnikov"),
    ("anti markovnikof", "antimarkovnikov"),
    ("anti markobnikov", "antimarkovnikov"),
    ("anti mark", "antimarkovnikov"),
    ("friedel craft", "friedel crafts"),
    ("friedel craf", "friedel crafts"),
    ("fridell crafts", "friedel crafts"),
    ("doble enlace", "doble enlace"),
    ("triple enlace", "triple enlace"),
    ("enlace simple", "enlace simple"),
    ("cis trans", "cistrans"),
    ("e z", "ez"),
    ("r s", "rs"),
    ("no entiendo", "no entiendo"),
]

_CORRECCIONES_CHAT_BOT: dict[str, str] = {
    # Abreviaciones / jerga de chat en español
    "pq": "por qué", "xq": "por qué", "xke": "por qué", "porq": "por qué", "pk": "por qué", "prq": "por qué",
    "k": "qué", "ke": "qué", "q": "qué", "qe": "qué", "qeu": "qué", "qie": "qué", "qé": "qué",
    "komo": "cómo", "cmo": "cómo", "cm": "cómo", "dond": "dónde", "dnd": "dónde", "kuando": "cuándo", "cual": "cuál",
    "tb": "también", "tbn": "también", "tmb": "también", "tmbn": "también",
    "kiero": "quiero", "kero": "quiero", "qiero": "quiero", "xfavor": "por favor", "xfa": "por favor",
    "x": "por", "s": "es", "ns": "no sé", "ntiendo": "entiendo", "entiend": "entiendo",
    "d": "de", "dl": "del", "vdd": "verdad", "aki": "aquí", "ayud": "ayuda", "aiuda": "ayuda",
    "diferensia": "diferencia", "diferncia": "diferencia", "dif": "diferencia", "comparasion": "comparación",
    "eje": "ejemplo", "ej": "ejemplo", "ejemp": "ejemplo", "explic": "explica", "explicam": "explica",
    "sirbe": "sirve", "sirv": "sirve", "ase": "hace", "asen": "hacen", "haze": "hace", "haser": "hacer",
    "usa": "usa", "uzar": "usar", "usra": "usar", "funciona": "funciona", "funsiona": "funciona",
    "pasa": "pasa", "paza": "pasa", "sig": "significa", "signifika": "significa", "sinifica": "significa",
    # Faltas frecuentes en química orgánica
    "alkano": "alcano", "alkanos": "alcanos", "alcanoz": "alcanos", "alcan": "alcano", "alacano": "alcano", "alacanos": "alcanos",
    "alkeno": "alqueno", "alkenos": "alquenos", "alquenoz": "alquenos", "alquen": "alqueno", "alken": "alqueno", "alaqueno": "alqueno",
    "alkino": "alquino", "alkinos": "alquinos", "alquinoz": "alquinos", "alquin": "alquino", "alkin": "alquino",
    "hidrocarburos": "hidrocarburo", "hidrocarbur": "hidrocarburo",
    "benseno": "benceno", "bensemo": "benceno", "bençeno": "benceno", "bencenos": "benceno", "benz": "benceno", "bens": "benceno",
    "fenool": "fenol", "phnol": "fenol", "fenl": "fenol", "fenolz": "fenoles", "phenoles": "fenoles",
    "aromati": "aromático", "aromatico": "aromático", "aromatika": "aromática", "aromat": "aromático",
    "halojena": "halogenación", "halogenasion": "halogenación", "alogenacion": "halogenación", "halogena": "halogenación",
    "halojenacion": "halogenación", "halogeno": "halógeno", "alogeno": "halógeno",
    "bromasion": "bromación", "bromacion": "bromación", "clorasion": "cloración", "cloracion": "cloración",
    "nitracion": "nitración", "nitrasion": "nitración", "sulfonasion": "sulfonación", "sulfonacion": "sulfonación",
    "hidroborasion": "hidroboración", "hidroboracion": "hidroboración", "hidratasion": "hidratación", "hidratacion": "hidratación",
    "ozonolisis": "ozonólisis", "osonolisis": "ozonólisis", "ozonolis": "ozonólisis",
    "epoxido": "epóxido", "epoxidos": "epóxidos", "epocido": "epóxido",
    "markonikov": "markovnikov", "markovnikof": "markovnikov", "markobnikov": "markovnikov",
    "markovniko": "markovnikov", "markonickov": "markovnikov", "markov": "markovnikov",
    "antimarkovnikof": "antimarkovnikov", "antimarkonikov": "antimarkovnikov", "antimarkobnikov": "antimarkovnikov",
    "zaitsef": "zaitsev", "zaitzeff": "zaitsev", "saytzeff": "zaitsev", "saizev": "zaitsev", "zaitseb": "zaitsev",
    "hofman": "hofmann", "hoffman": "hofmann", "hoffmann": "hofmann",
    "kharas": "kharash", "karash": "kharash", "karas": "kharash",
    "fridell": "friedel", "fridel": "friedel", "craf": "crafts", "krafts": "crafts",
    "solbente": "solvente", "solbentes": "solventes", "disolbente": "solvente", "disolvente": "solvente",
    "reaxion": "reacción", "reaxiones": "reacciones", "reaccion": "reacción", "reasion": "reacción", "reac": "reacción",
    "mecanimo": "mecanismo", "mekanismo": "mecanismo", "mecanismos": "mecanismo", "mecanizmo": "mecanismo",
    "carbocation": "carbocatión", "carbocationes": "carbocatión", "carbocacion": "carbocatión",
    "nucleofilo": "nucleófilo", "nucleofilos": "nucleófilo", "electrofilo": "electrófilo", "electrofilos": "electrófilo",
    "isomero": "isomería", "isomeros": "isomería", "izomero": "isomería", "isomeria": "isomería",
    "estereoquimica": "estereoquímica", "quira": "quiral", "quiralidad": "quiral", "enantiomero": "enantiómero",
    "iupak": "iupac", "iupakc": "iupac", "nomencaltura": "nomenclatura", "nomenclatura": "nomenclatura",
    "asido": "ácido", "acido": "ácido", "asidez": "acidez", "acides": "acidez", "basico": "básico",
    "alcol": "alcohol", "alcoles": "alcoholes", "alchol": "alcohol", "alcohl": "alcohol",
    "aldeido": "aldehído", "aldeidos": "aldehídos", "setona": "cetona", "setonas": "cetonas",
    "ester": "éster", "esteres": "ésteres", "eter": "éter", "eteres": "éteres",
    "amina": "amina", "aminas": "aminas", "amida": "amida", "amidas": "amidas",
    "bencenico": "benceno", "resonan": "resonancia", "resonansia": "resonancia",
    "hibridasion": "hibridación", "hibridacion": "hibridación", "ibalencia": "valencia", "balencia": "valencia",
    "dmos": "dmso", "tbh": "thf", "fhr": "thf", "pka": "pka", "pks": "pka", "pkh": "pka",
    "ir": "ir", "rmn": "rmn", "nmr": "rmn", "espectroscopia": "espectro", "espektro": "espectro",
    "peroxido": "peróxido", "peroxidos": "peróxidos", "perocsido": "peróxido",
    "orientasion": "orientación", "orientacion": "orientación", "activant": "activante", "desactivant": "desactivante",
    "sustitusion": "sustitución", "sustitucion": "sustitución", "eliminasion": "eliminación", "eliminacion": "eliminación",
    "adision": "adición", "adicion": "adición", "radicalaria": "radicalaria", "radikal": "radical",
    "sintesis": "síntesis", "sintezis": "síntesis", "oxidasion": "oxidación", "oxidacion": "oxidación",
    "redusion": "reducción", "reduccion": "reducción", "estabilidad": "estabilidad", "estabilida": "estabilidad",
    "etanol": "etanol", "metanol": "metanol", "acetona": "acetona", "tolueno": "tolueno", "anilina": "anilina",
    "eteno": "eteno", "propeno": "propeno", "buteno": "buteno", "etano": "etano", "metano": "metano",
    "propano": "propano", "butano": "butano", "acetileno": "acetileno", "etino": "etino", "propino": "propino",
    "cicloh": "ciclohexano", "ciclohexan": "ciclohexano",
    "pares": "pares", "febr": "febr3", "alcl": "alcl3",
}

# Tokens químicos cortos que NUNCA deben mutarse con fuzzy matching
_TOKENS_PROTEGIDOS_BOT: set[str] = {
    "sn1", "sn2", "e1", "e2", "ir", "rmn", "nmr", "uv", "hv", "oh", "nh", "ch", "ph", "ez", "rs",
    "thf", "dmso", "dmf", "pcc", "hbr", "hcl", "hi", "br2", "cl2", "h2", "o2", "o3", "n2", "h2o",
    "nh3", "bh3", "pka", "idh", "sea", "cip", "na", "li", "mg", "zn", "pd", "pt", "ni", "cs2",
    "ccl4", "etoh", "meoh", "naoh", "roor", "febr3", "fecl3", "alcl3", "hno3", "h2so4", "hgso4",
    "oso4", "kmno4", "nabh4", "lialh4", "mcpba", "tbuok", "naoet", "nanh2", "me2s", "sp", "sp2", "sp3",
    "no2", "so3", "co2", "co", "cn", "cho", "cooh", "y", "o", "u", "e", "a", "en", "de", "la", "el",
    "un", "una", "los", "las", "es", "son", "no", "si", "al", "se", "su", "me", "te", "lo", "le", "vs",
}

_VOCABULARIO_BOT: list[str] = sorted({
    "alcano", "alcanos", "alqueno", "alquenos", "alquino", "alquinos", "cicloalcano", "hidrocarburo",
    "benceno", "aromatico", "aromaticidad", "fenol", "fenoles", "fenoxido", "tolueno", "anilina",
    "halogenacion", "bromacion", "cloracion", "nitracion", "sulfonacion", "friedel", "crafts",
    "markovnikov", "antimarkovnikov", "kharash", "hidroboracion", "hidratacion", "ozonolisis",
    "epoxido", "bromonio", "radicalaria", "radical", "iniciacion", "propagacion", "terminacion",
    "zaitsev", "hofmann", "sustitucion", "eliminacion", "adicion", "nucleofilo", "electrofilo",
    "carbocation", "transposicion", "hidruro", "resonancia", "orientador", "activante", "desactivante",
    "orto", "para", "meta", "solvente", "solventes", "aprotico", "protico", "estereoquimica",
    "isomeria", "enantiomero", "diastereomero", "quiral", "racemico", "nomenclatura", "iupac",
    "hibridacion", "valencia", "acidez", "basicidad", "alcohol", "alcoholes", "eter", "eteres",
    "aldehido", "aldehidos", "cetona", "cetonas", "acido", "carboxilico", "ester", "esteres",
    "amina", "aminas", "amida", "amidas", "nitrilo", "espectro", "espectroscopia", "carbonilo",
    "oxidacion", "reduccion", "lindlar", "acetiluro", "grignard", "wurtz", "diferencia", "comparacion",
    "combusti", "pirolisis", "tautomeria", "conformacion", "newman", "silla", "ecuatorial", "axial",
    "sin", "anti", "cis", "trans", "estabilidad", "mecanismo", "reactivo", "reaccion", "sintesis",
})


def _corregir_consulta_bot(pregunta: str) -> tuple[str, str]:
    """Normaliza jerga/errores ortográficos exclusivamente dentro del bot.
    Devuelve (texto_normalizado_para_buscar, correccion_legible_o_vacio).
    """
    raw = (pregunta or "").strip()
    s = _norm_es(raw)
    if not s:
        return "", ""

    corregido = False
    # 1) Frases de jerga multi-palabra
    for src, dst in _FRASES_CHAT_BOT:
        pat = r"(?<!\w)" + re.escape(src) + r"(?!\w)"
        if re.search(pat, s):
            if _norm_es(src) != _norm_es(dst):
                corregido = True
            s = re.sub(pat, dst, s)

    # 2) Token por token: diccionario explícito + difflib fuzzy para errores de dedo
    out_tokens: list[str] = []
    display_tokens: list[str] = []
    for tok in s.split():
        if tok in _CORRECCIONES_CHAT_BOT:
            rep = _CORRECCIONES_CHAT_BOT[tok]
            rep_norm = _norm_es(rep)
            if rep_norm != tok:
                corregido = True
            out_tokens.extend(rep_norm.split())
            display_tokens.append(rep)
            continue

        if tok in _TOKENS_PROTEGIDOS_BOT or len(tok) <= 3 or any(ch.isdigit() for ch in tok):
            out_tokens.append(tok)
            display_tokens.append(tok)
            continue

        if tok in _VOCABULARIO_BOT:
            out_tokens.append(tok)
            display_tokens.append(tok)
            continue

        match = difflib.get_close_matches(tok, _VOCABULARIO_BOT, n=1, cutoff=0.78)
        if match:
            corregido = True
            out_tokens.append(match[0])
            display_tokens.append(match[0])
        else:
            out_tokens.append(tok)
            display_tokens.append(tok)

    norm_final = " ".join(out_tokens)
    sug = " ".join(display_tokens) if corregido else ""
    return norm_final, sug


# ==================== BASE DE CONOCIMIENTO OFFLINE (24 TEMAS DISTINTOS) ====================
_CONOCIMIENTO_BOT: list[dict[str, Any]] = [
    {
        "id": "alcano",
        "keywords": ["alcano", "alcanos", "etano", "metano", "propano", "butano", "pentano", "hexano", "cicloalcano", "ciclohexano", "parafina", "saturado", "saturados", "enlace simple", "cnh2n+2", "sp3", "newman", "silla", "wurtz", "combustion", "pirolisis", "craqueo"],
        "titulo": "Alcanos (enlaces simples C–C, sp³)",
        "respuesta": (
            "Un <b>alcano</b> es un hidrocarburo <b>saturado</b>: solo tiene enlaces simples C–C y C–H (hibridación <b>sp³</b>, ángulo tetraédrico 109.5°, fórmula <b>CₙH₂ₙ₊₂</b>).<br>"
            "• <b>Propiedades:</b> apolares, insolubles en agua y poco reactivos; su giro C–C es libre (conformaciones de Newman y silla en ciclohexano).<br>"
            "• <b>Nomenclatura:</b> raíz (met-, et-, prop-, but-, pent-...) + sufijo <b>-ano</b>. La cadena principal es la más larga y se numera dando el menor número a la primera rama.<br>"
            "• <b>Reacciones típicas:</b> combustión (→ CO₂ + H₂O) y halogenación radicalaria (Cl₂/Br₂ + <b>luz UV hν</b>)."
        ),
        "anim_tipo": "alcano_nom",
        "slides": [
            {"titulo": "Qué distingue a un alcano", "cuerpo": "Solo enlaces simples C–C (–). Fórmula CₙH₂ₙ₊₂ y geometría tetraédrica (109.5°).", "reaccion": "CH₄ (metano) · C₂H₆ (etano) · C₃H₈ (propano)", "solvente": "Hibridación sp³ · apolares"},
            {"titulo": "Síntesis y reactividad", "cuerpo": "Se obtienen por hidrogenación de alquenos (H₂, Pd/C). Reaccionan principalmente con halógenos bajo luz UV.", "reaccion": "R–H + Br₂ (hν) → R–Br + HBr", "solvente": "Sustitución radicalaria (3° > 2° > 1°)"},
        ],
    },
    {
        "id": "alqueno",
        "keywords": ["alqueno", "alquenos", "eteno", "etileno", "propeno", "propileno", "buteno", "ciclohexeno", "doble enlace", "insaturado", "sp2", "ozonolisis", "epoxido", "mcpba", "oso4", "diol"],
        "titulo": "Alquenos (doble enlace C=C, sp²)",
        "respuesta": (
            "Un <b>alqueno</b> es un hidrocarburo <b>insaturado</b> con al menos un <b>doble enlace C=C</b> (1 σ + 1 π, hibridación <b>sp²</b>, trigonal plana 120°, fórmula acíclica <b>CₙH₂ₙ</b>).<br>"
            "• <b>Propiedades clave:</b> el enlace π es rico en electrones (<b>nucleófilo</b>) y <b>no permite giro libre</b>, generando isomería geométrica <b>cis/trans (Z/E)</b>.<br>"
            "• <b>Nomenclatura:</b> cadena que contenga el C=C, menor número posible para el doble enlace y sufijo <b>-eno</b> (ej. <i>but-1-eno</i>).<br>"
            "• <b>Reacciones típicas:</b> adición electrofílica (HBr, H₂O/H⁺, Br₂/CH₂Cl₂), hidroboración (BH₃·THF), epoxidación (mCPBA), dihidroxilación (OsO₄) y ozonólisis (O₃/Me₂S)."
        ),
        "anim_tipo": "alqueno_ez",
        "slides": [
            {"titulo": "Qué distingue a un alqueno", "cuerpo": "Tiene un doble enlace C=C (1 σ + 1 π) rígido que actúa como nucleófilo.", "reaccion": "CH₂=CH₂ (eteno) · CH₃–CH=CH₂ (propeno)", "solvente": "Hibridación sp² · 120° · CₙH₂ₙ"},
            {"titulo": "Reacciones estrella", "cuerpo": "Rompen el enlace π para adicionar dos grupos: H–Br, H–OH, Br–Br, O (epóxido) o diol cis (OsO₄).", "reaccion": "Propeno + HBr → 2-bromopropano  |  + Br₂ → 1,2-dibromopropano", "solvente": "Síntesis por E2 (haluros) o deshidratación"},
        ],
    },
    {
        "id": "alquino",
        "keywords": ["alquino", "alquinos", "etino", "acetileno", "propino", "butino", "triple enlace", "sp", "lindlar", "acetiluro", "nanh2", "hgso4", "tautomeria"],
        "titulo": "Alquinos (triple enlace C≡C, sp)",
        "respuesta": (
            "Un <b>alquino</b> es un hidrocarburo <b>insaturado</b> con al menos un <b>triple enlace C≡C</b> (1 σ + 2 π, hibridación <b>sp</b>, geometría <b>lineal 180°</b>, fórmula <b>CₙH₂ₙ₋₂</b>).<br>"
            "• <b>Acidez terminal:</b> un C≡C–H tiene <b>pKa ≈ 25</b> (mucho más ácido que alquenos ~44 y alcanos ~50). Con <b>NaNH₂/NH₃(l)</b> forma el ion acetiluro (R–C≡C⁻) útil para alargar cadenas vía SN2.<br>"
            "• <b>Reducción controlada:</b> <b>H₂/Lindlar → alqueno CIS (Z)</b> · <b>Na/NH₃(l) → alqueno TRANS (E)</b> · <b>H₂/Pd/C → alcano</b>.<br>"
            "• <b>Hidratación:</b> H₂O/H₂SO₄/HgSO₄ pasa por un enol que tautomeriza a <b>cetona</b> (o etanal en etino)."
        ),
        "anim_tipo": "alquino_red",
        "slides": [
            {"titulo": "Qué distingue a un alquino", "cuerpo": "Triple enlace C≡C lineal (180°, sp). Por ser lineal no tiene isomería cis/trans.", "reaccion": "HC≡CH (etino) · CH₃–C≡CH (propino)", "solvente": "Fórmula CₙH₂ₙ₋₂ · pKa terminal ≈ 25"},
            {"titulo": "Reducción selectiva y cetonas", "cuerpo": "El mismo alquino produce cis, trans o alcano según el catalizador; con HgSO₄ produce cetonas.", "reaccion": "Lindlar → cis  |  Na/NH₃ → trans  |  HgSO₄/H₂O → cetona", "solvente": "Doble eliminación E2 con 2 NaNH₂"},
        ],
    },
    {
        "id": "halogenacion_alcanos",
        "keywords": ["halogenacion radicalaria", "radicalaria", "iniciacion", "propagacion", "terminacion", "luz uv", "uv", "hv", "anzuelo", "homolitica", "cl2 uv", "br2 uv", "cloracion alcano", "bromacion alcano"],
        "titulo": "Halogenación radicalaria de alcanos (Cl₂ / Br₂ + hν)",
        "respuesta": (
            "Los alcanos reaccionan con Cl₂ o Br₂ solo en presencia de <b>luz UV (hν) o calor (Δ)</b> mediante un mecanismo radicalario en cadena (flechas de media punta / anzuelo, 1 e⁻):<br>"
            "1) <b>Iniciación:</b> X–X → 2 X• (ruptura homolítica).<br>"
            "2) <b>Propagación:</b> X• + R–H → R• + H–X ; luego R• + X₂ → R–X + X•.<br>"
            "3) <b>Terminación:</b> dos radicales chocan y detienen la cadena.<br>"
            "• <b>Selectividad:</b> <b>Br₂</b> es mucho más selectivo que Cl₂ y prefiere el H que forma el radical más estable (<b>3° > 2° > 1° > CH₃</b>)."
        ),
        "anim_tipo": "radical_hal",
        "slides": [
            {"titulo": "Las 3 etapas radicalarias", "cuerpo": "Iniciación genera radicales; Propagación mantiene el ciclo; Terminación apaga los radicales.", "reaccion": "Propano + Br₂ (hν) → 2-bromopropano (~97%)", "solvente": "Requiere hν (luz UV) o Δ"},
            {"titulo": "Por qué se usan flechas de anzuelo", "cuerpo": "Porque cada átomo se queda con 1 solo electrón (ruptura homolítica), no con un par.", "reaccion": "Cl–Cl → Cl• + Cl•", "solvente": "Br₂ selectivo · Cl₂ da mezclas"},
        ],
    },
    {
        "id": "halogenacion_alquenos",
        "keywords": ["bromonio", "bromacion alqueno", "adicion br2", "br2 ch2cl2", "halogenacion alqueno", "1 2 dibromuro", "dibromuro", "decolora bromo", "halogenacion"],
        "titulo": "Halogenación de sustratos: alcano vs alqueno vs benceno",
        "respuesta": (
            "El mecanismo de halogenación (Cl₂ / Br₂) cambia por completo según la familia:<br>"
            "• <b>Alcano + Br₂/hν:</b> sustitución <b>radicalaria</b> (necesita luz UV, da R–Br + HBr).<br>"
            "• <b>Alqueno + Br₂/CH₂Cl₂:</b> adición electrofílica <b>anti (trans)</b> vía <b>ion bromonio cíclico</b> → 1,2-dibromuro (decolora el Br₂ rojo al instante).<br>"
            "• <b>Benceno + Br₂/FeBr₃:</b> sustitución electrofílica aromática (SEA) → bromobenceno.<br>"
            "• <b>Fenol + Br₂(ac):</b> ¡NO necesita FeBr₃! → 2,4,6-tribromofenol."
        ),
        "anim_tipo": "bromination",
        "slides": [
            {"titulo": "Mismo Br₂, 3 mecanismos distintos", "cuerpo": "Alcano sustituye con luz UV; alqueno adiciona anti por ion bromonio; benceno sustituye con FeBr₃.", "reaccion": "Ciclohexeno + Br₂ → trans-1,2-dibromociclohexano", "solvente": "CH₂Cl₂ inerte (evita formación de halohidrina)"},
            {"titulo": "Ion bromonio cíclico", "cuerpo": "El puente de Br bloquea una cara del doble enlace, obligando al segundo Br⁻ a entrar por el lado opuesto.", "reaccion": "Estereoquímica obligatoria: ANTI (trans)", "solvente": "Prueba cualitativa de insaturación"},
        ],
    },
    {
        "id": "markovnikov",
        "keywords": ["markovnikov", "regla markovnikov", "hbr", "hcl", "adicion hx", "hidratacion acida", "rico mas rico"],
        "titulo": "Regla de Markovnikov (adición electrofílica)",
        "respuesta": (
            "En la adición de <b>H–X (HBr, HCl, HI)</b> o <b>H₂O/H⁺</b> a un alqueno asimétrico (sin peróxidos), el <b>hidrógeno se une al carbono del C=C que ya tiene más hidrógenos</b>.<br>"
            "• <b>Razón electrónica:</b> así se genera el <b>carbocatión intermedio más estable</b> (3° > 2° > 1° > metilo).<br>"
            "• <b>Ejemplo:</b> propeno + HBr → <b>2-bromopropano</b> (y no 1-bromopropano).<br>"
            "• <b>Cuidado:</b> si se forma un carbocatión 2° vecino a un C cuaternario o terciario, puede haber <b>transposición 1,2</b> de hidruro o metilo."
        ),
        "anim_tipo": "add_hbr",
        "slides": [
            {"titulo": "El truco para nunca fallar", "cuerpo": "Sin peróxidos: el H va al carbono con MÁS hidrógenos; el Br (o –OH) va al carbono más sustituido.", "reaccion": "CH₃–CH=CH₂ + HBr → CH₃–CH(Br)–CH₃", "solvente": "Estabilidad carbocatión: 3° > 2° > 1°"},
            {"titulo": "Ojo con transposiciones", "cuerpo": "Como existe un carbocatión libre, puede reorganizarse por salto 1,2-H⁻ o 1,2-CH₃⁻ hacia uno más estable.", "reaccion": "C⁺ secundario → (shift 1,2) → C⁺ terciario", "solvente": "Usa hidroboración si no quieres transposiciones"},
        ],
    },
    {
        "id": "anti_markovnikov",
        "keywords": ["antimarkovnikov", "anti", "kharash", "peroxido", "peroxidos", "roor", "hidroboracion", "bh3", "bh3 thf", "h2o2", "1 bromopropano", "propan 1 ol"],
        "titulo": "Adición Anti-Markovnikov (Kharash y BH₃·THF)",
        "respuesta": (
            "Coloca el Br o el –OH en el carbono <b>menos sustituido</b> (con más hidrógenos):<br>"
            "1) <b>Halogenuro anti-Markovnikov (efecto Kharash):</b> solo funciona con <b>HBr + peróxidos (ROOR)</b>. Es un mecanismo <b>radicalario</b> donde Br• entra primero formando el radical 2°/3° más estable → <i>1-bromopropano</i>.<br>"
            "2) <b>Alcohol anti-Markovnikov (hidroboración-oxidación):</b> <b>1) BH₃·THF  2) H₂O₂ / NaOH</b>. Adición concertada <b>syn</b> y <b>sin transposiciones</b> → <i>propan-1-ol</i>."
        ),
        "anim_tipo": "anti_mark",
        "slides": [
            {"titulo": "Dos caminos anti-Markovnikov", "cuerpo": "HBr + ROOR da el bromuro terminal; BH₃·THF + H₂O₂/NaOH da el alcohol terminal (syn, sin transposiciones).", "reaccion": "Propeno + HBr/ROOR → 1-bromopropano", "solvente": "No aplica con HCl ni HI"},
            {"titulo": "Por qué se invierte", "cuerpo": "En Kharash entra primero el radical Br• buscando el radical más sustituido y estable.", "reaccion": "Propeno + BH₃·THF → H₂O₂/NaOH → Propan-1-ol", "solvente": "THF estabiliza el BH₃ anhidro"},
        ],
    },
    {
        "id": "sn1",
        "keywords": ["sn1", "sustitucion unimolecular", "racemizacion", "racemica", "solvolisis", "unimolecular"],
        "titulo": "SN1 — Sustitución Nucleofílica Unimolecular",
        "respuesta": (
            "Ocurre en <b>2 pasos</b> formando un <b>carbocatión plano (sp²)</b>:<br>"
            "• <b>Cinética:</b> <b>v = k [Sustrato]</b> (no depende de la fuerza del nucleófilo).<br>"
            "• <b>Mejor sustrato:</b> <b>3° > alílico/bencílico > 2°</b> (los 1° y metilo NO hacen SN1).<br>"
            "• <b>Solvente:</b> <b>polar prótico</b> (H₂O, EtOH, MeOH) para solvatar iones.<br>"
            "• <b>Estereoquímica:</b> ataque por ambas caras → <b>mezcla racémica</b> (inversión + retención). Puede haber transposiciones."
        ),
        "anim_tipo": "add_hbr",
        "slides": [
            {"titulo": "2 pasos vía carbocatión", "cuerpo": "1. Sale el grupo saliente (lento, forma C⁺ plano). 2. Entra el nucleófilo por arriba o abajo.", "reaccion": "(CH₃)₃C–Br + H₂O → (CH₃)₃C–OH + HBr", "solvente": "Polar prótico · nucleófilo débil"},
            {"titulo": "Estereoquímica racémica", "cuerpo": "Al ser plano, el nucleófilo puede atacar por cualquiera de las dos caras con probabilidad similar.", "reaccion": "Velocidad: 3° >> 2° >> 1°", "solvente": "Cinética de primer orden: v = k[R–X]"},
        ],
    },
    {
        "id": "sn2",
        "keywords": ["sn2", "sustitucion bimolecular", "walden", "inversion", "ataque dorsal", "bimolecular"],
        "titulo": "SN2 — Sustitución Nucleofílica Bimolecular",
        "respuesta": (
            "Ocurre en <b>1 solo paso concertado</b> con ataque dorsal (180° opuesto al grupo saliente):<br>"
            "• <b>Cinética:</b> <b>v = k [Sustrato][Nucleófilo]</b>.<br>"
            "• <b>Mejor sustrato:</b> <b>metilo > 1° > 2°</b> (los 3° NO hacen SN2 por impedimento estérico).<br>"
            "• <b>Solvente:</b> <b>polar aprótico</b> (DMSO, DMF, acetona, MeCN) porque deja al nucleófilo libre sin puentes de H.<br>"
            "• <b>Estereoquímica:</b> <b>inversión total de configuración (Walden)</b>. Sin transposiciones."
        ),
        "anim_tipo": "e2_zaitsev",
        "slides": [
            {"titulo": "Un solo paso (ataque por atrás)", "cuerpo": "Mientras entra el nucleófilo a 180°, sale el grupo saliente (estado de transición pentacoordinado).", "reaccion": "CH₃CH₂Br + CN⁻ (DMSO) → CH₃CH₂CN + Br⁻", "solvente": "Polar aprótico · nucleófilo fuerte"},
            {"titulo": "Regla de oro SN2", "cuerpo": "Necesita camino despejado: metilo y 1° vuelan; 3° está bloqueado.", "reaccion": "Inversión de Walden (R → S o S → R)", "solvente": "Velocidad: CH₃ > 1° > 2° >> 3°"},
        ],
    },
    {
        "id": "e1",
        "keywords": ["e1", "eliminacion unimolecular", "deshidratacion alcohol"],
        "titulo": "E1 — Eliminación Unimolecular",
        "respuesta": (
            "Comparte el mismo primer paso lento que SN1 (formación de <b>carbocatión</b>), luego una base débil quita un Hβ dando un alqueno:<br>"
            "• <b>Cinética:</b> <b>v = k [Sustrato]</b>.<br>"
            "• <b>Condiciones:</b> sustrato <b>3° o 2°</b>, calor (<b>Δ</b>) y medio ácido/prótico (ej. alcohol + <b>H₂SO₄ conc. / Δ</b>).<br>"
            "• <b>Producto mayoritario:</b> alqueno <b>más sustituido y estable (Zaitsev)</b>. Puede transponer."
        ),
        "anim_tipo": "e2_zaitsev",
        "slides": [
            {"titulo": "Deshidratación de alcoholes (E1)", "cuerpo": "H⁺ convierte –OH en H₂O (buen grupo saliente), sale formando C⁺ y pierde un Hβ con calor.", "reaccion": "(CH₃)₃C–OH + H₂SO₄ / Δ → (CH₃)₂C=CH₂", "solvente": "Calor favorece eliminación sobre sustitución"},
            {"titulo": "Mismo carbocatión que SN1", "cuerpo": "Sigue Zaitsev (alqueno más sustituido) y también puede sufrir transposiciones 1,2.", "reaccion": "Estabilidad alquenos: tetra > tri > di > mono", "solvente": "Base débil · solvente polar prótico"},
        ],
    },
    {
        "id": "e2",
        "keywords": ["e2", "eliminacion bimolecular", "antiperiplanar", "deshidrohalogenacion"],
        "titulo": "E2 — Eliminación Bimolecular",
        "respuesta": (
            "Elimina H–X en <b>1 solo paso concertado</b> con geometría <b>anti-periplanar (180°)</b>:<br>"
            "• <b>Cinética:</b> <b>v = k [Sustrato][Base]</b>.<br>"
            "• <b>Condiciones:</b> haluro de alquilo + <b>base fuerte</b> (NaOEt, KOH/EtOH, t-BuOK, NaNH₂).<br>"
            "• <b>Regioselectividad:</b> base pequeña → <b>Zaitsev</b> (más sustituido) · base voluminosa (t-BuOK) → <b>Hofmann</b> (menos sustituido)."
        ),
        "anim_tipo": "e2_zaitsev",
        "slides": [
            {"titulo": "Todo pasa a la vez (concertado)", "cuerpo": "La base arranca el Hβ mientras se forma el doble enlace C=C y sale el halógeno X⁻.", "reaccion": "R–CH₂–CH(Br)–R' + NaOEt → R–CH=CH–R'", "solvente": "Geometría obligatoria: anti-periplanar (180°)"},
            {"titulo": "El tamaño de la base manda", "cuerpo": "NaOEt entra al H interno (Zaitsev). t-BuOK es enorme y solo alcanza el H terminal (Hofmann).", "reaccion": "2-bromobutano: NaOEt → but-2-eno | t-BuOK → but-1-eno", "solvente": "Sin transposiciones de carbocatión"},
        ],
    },
    {
        "id": "zaitsev_hofmann",
        "keywords": ["zaitsev", "hofmann", "tbuok", "naoet", "base voluminosa", "mas sustituido", "menos sustituido"],
        "titulo": "Regla de Zaitsev vs Hofmann en eliminaciones",
        "respuesta": (
            "Cuando una eliminación puede formar dos alquenos distintos:<br>"
            "• <b>Zaitsev (termodinámico):</b> predomina el alqueno <b>más sustituido</b> (más estable). Se obtiene con <b>bases pequeñas</b> (NaOEt, KOH/EtOH, NaOMe) o E1.<br>"
            "• <b>Hofmann (cinético):</b> predomina el alqueno <b>menos sustituido</b>. Se obtiene con <b>bases voluminosas/impedidas</b> como <b>t-BuOK</b>, DBU o LDA."
        ),
        "anim_tipo": "e2_zaitsev",
        "slides": [
            {"titulo": "Comparación en 2-bromobutano", "cuerpo": "Con base pequeña (NaOEt) gana but-2-eno (Zaitsev). Con base grande (t-BuOK) gana but-1-eno (Hofmann).", "reaccion": "NaOEt → CH₃CH=CHCH₃  |  t-BuOK → CH₃CH₂CH=CH₂", "solvente": "Impedimento estérico decide el protón"},
            {"titulo": "Estabilidad de alquenos", "cuerpo": "A más grupos alquilo pegados al C=C (hiperconjugación), más estable es el alqueno.", "reaccion": "tetrasustituido > trisustituido > disustituido > monosustituido", "solvente": "E1 casi siempre da Zaitsev"},
        ],
    },
    {
        "id": "benceno_sea",
        "keywords": ["benceno", "aromatico", "aromaticidad", "huckel", "sea", "nitracion", "sulfonacion", "friedel", "crafts", "alcl3", "febr3", "nitrobenceno", "tolueno", "acetofenona", "bromobenceno"],
        "titulo": "Benceno y Sustitución Electrofílica Aromática (SEA)",
        "respuesta": (
            "El <b>benceno (C₆H₆)</b> cumple la regla de Hückel (<b>4n+2 = 6 e⁻ π</b>, n=1) y tiene ~150 kJ/mol de estabilidad aromática. Por eso <b>NO adiciona</b> como un alqueno: hace <b>SEA</b> cambiando un H por un electrófilo E⁺:<br>"
            "• <b>Bromación:</b> Br₂ / FeBr₃ → bromobenceno.<br>"
            "• <b>Nitración:</b> HNO₃ / H₂SO₄ (ion NO₂⁺) → nitrobenceno.<br>"
            "• <b>Sulfonación:</b> SO₃ / H₂SO₄ fumante → ác. bencenosulfónico (reversible).<br>"
            "• <b>Friedel-Crafts alquilación:</b> R–Cl / AlCl₃ (puede transponer/polialquilar).<br>"
            "• <b>Friedel-Crafts acilación:</b> R–COCl / AlCl₃ → arilcetona (sin transposiciones)."
        ),
        "anim_tipo": "sea_benceno",
        "slides": [
            {"titulo": "Por qué sustituye y no adiciona", "cuerpo": "El anillo entra a un intermedio (complejo σ), pero siempre recupera su aromaticidad soltando H⁺.", "reaccion": "C₆H₆ + E⁺ → [Arenio⁺] → C₆H₅–E + H⁺", "solvente": "Requiere catalizador ácido (FeBr₃, AlCl₃, H₂SO₄)"},
            {"titulo": "Las 5 SEA clásicas", "cuerpo": "Halogenación, nitración, sulfonación, alquilación y acilación de Friedel-Crafts.", "reaccion": "C₆H₆ + CH₃COCl / AlCl₃ → Acetofenona", "solvente": "Nitrobenceno no hace Friedel-Crafts"},
        ],
    },
    {
        "id": "orientacion_opm",
        "keywords": ["orto", "orto para", "posicion para", "meta", "orientador", "orientacion", "activante", "desactivante", "dirigente", "halogeno aromatico", "o/p", "1 4"],
        "titulo": "Orientación orto / para vs meta en anillos aromáticos",
        "respuesta": (
            "El grupo ya unido al benceno controla la posición donde entra el segundo electrófilo:<br>"
            "• <b>Activantes → ORTO (1,2) y PARA (1,4):</b> donan e⁻. Fuertes: –OH, –NH₂, –OR · Moderados: –NHCOR · Débiles: –CH₃, –R.<br>"
            "• <b>Halógenos (–F, –Cl, –Br, –I):</b> excepción clásica — son <b>desactivantes</b> (efecto inductivo) pero orientan <b>orto / para</b> (pares libres por resonancia).<br>"
            "• <b>Desactivantes fuertes → META (1,3):</b> jalan e⁻: –NO₂, –CN, –SO₃H, –CHO, –COR, –COOH, –CF₃."
        ),
        "anim_tipo": "sea_orient",
        "slides": [
            {"titulo": "Donadores = orto/para", "cuerpo": "Si el sustituyente inyecta electrones (–OH, –OCH₃, –CH₃), estabiliza el complejo σ en posiciones 2 y 4.", "reaccion": "Tolueno + HNO₃/H₂SO₄ → p-nitrotolueno (+ orto)", "solvente": "El producto PARA suele ser mayoritario"},
            {"titulo": "Retiradores = meta (excepto halógenos)", "cuerpo": "–NO₂, –CHO y –COOH vacían el anillo y obligan al electrófilo a ir a meta (posición 3).", "reaccion": "Nitrobenceno + Br₂/FeBr₃ → m-bromonitrobenceno", "solvente": "–Cl/–Br: desactivan pero orientan o/p"},
        ],
    },
    {
        "id": "fenol",
        "keywords": ["fenol", "fenoles", "fenoxido", "tribromofenol", "sin febr3", "no usa febr3", "febr3", "hidroxibenceno"],
        "titulo": "Fenoles (C₆H₅OH): acidez y bromación sin FeBr₃",
        "respuesta": (
            "El <b>fenol</b> tiene un grupo –OH unido directamente al anillo aromático:<br>"
            "• <b>Acidez excepcional (pKa ≈ 10):</b> es ~1,000,000× más ácido que un alcohol común (pKa ≈ 16) porque el <b>ion fenóxido (C₆H₅O⁻)</b> deslocaliza su carga negativa por resonancia en el anillo. Reacciona con <b>NaOH</b> (no con NaHCO₃).<br>"
            "• <b>¿Por qué NO usa FeBr₃?</b> El –OH es un activante tan potente (resonancia directa con octeto completo) que con simple <b>Br₂ en H₂O o CH₂Cl₂</b> broma instantáneamente las posiciones 2, 4 y 6 → <b>2,4,6-tribromofenol</b> (precipitado blanco)."
        ),
        "anim_tipo": "fenol_rxn",
        "slides": [
            {"titulo": "Acidez del fenol (pKa ≈ 10)", "cuerpo": "El anión fenóxido reparte la carga negativa sobre el oxígeno y tres carbonos del anillo.", "reaccion": "C₆H₅OH + NaOH → C₆H₅O⁻Na⁺ + H₂O", "solvente": "Insoluble en agua → soluble como sal"},
            {"titulo": "SEA ultra-activada sin catalizador", "cuerpo": "Para monobromar (p-bromofenol) hay que usar Br₂ en CS₂ o CH₂Cl₂ a baja temperatura; en agua da el tribromo.", "reaccion": "Fenol + 3 Br₂ → 2,4,6-Tribromofenol + 3 HBr", "solvente": "Sin FeBr₃ · Nitración con HNO₃ diluido"},
        ],
    },
    {
        "id": "solventes",
        "keywords": ["solvente", "solventes", "thf", "dmso", "dmf", "ch2cl2", "diclorometano", "acetona", "aprotico", "protico", "eter", "ccl4"],
        "titulo": "Solventes clave en Química Orgánica",
        "respuesta": (
            "El solvente no siempre reacciona, pero controla estabilidad y mecanismo:<br>"
            "• <b>THF / éter dietílico seco:</b> aprótico inerte. Disuelve y estabiliza <b>BH₃, LiAlH₄ y reactivos de Grignard</b> (sin destruirlos con protones).<br>"
            "• <b>DMSO / DMF / acetona / MeCN (polares apróticos):</b> aceleran <b>SN2</b> al dejar libre al nucleófilo aniónico.<br>"
            "• <b>H₂O / MeOH / EtOH (polares próticos):</b> forman puentes de H y estabilizan carbocationes → favorecen <b>SN1 / E1</b>.<br>"
            "• <b>CH₂Cl₂ / CCl₄ (inertes apolares):</b> usados en bromación (Br₂), oxidación con PCC, mCPBA y ozonólisis (O₃)."
        ),
        "anim_tipo": "e2_zaitsev",
        "slides": [
            {"titulo": "Próticos vs apróticos", "cuerpo": "Próticos (con O–H/N–H) ayudan a SN1/E1. Polares apróticos (DMSO, acetona) disparan la velocidad de SN2.", "reaccion": "DMSO → SN2 rápido  |  H₂O/EtOH → SN1", "solvente": "THF = solvente inerte para BH₃, LiAlH₄, RMgBr"},
            {"titulo": "Por qué se usa CH₂Cl₂ anhidro", "cuerpo": "No es nucleófilo ni aporta agua, evitando productos secundarios con Br₂, PCC o mCPBA.", "reaccion": "Alcohol 1° + PCC (CH₂Cl₂) → Aldehído", "solvente": "Sin agua no sobreoxida a ácido"},
        ],
    },
    {
        "id": "isomeria_ez",
        "keywords": ["cistrans", "cis", "trans", "ez", "e/z", "zusammen", "entgegen", "isomeria geometrica"],
        "titulo": "Isomería geométrica cis/trans y E/Z (reglas CIP)",
        "respuesta": (
            "Existe cuando un doble enlace C=C (o un ciclo) impide la rotación libre y cada carbono tiene dos grupos distintos:<br>"
            "1) Asigna prioridad <b>CIP</b> en cada carbono sp² según el <b>número atómico (Z)</b> del átomo unido directamente (I > Br > Cl > S > O > N > C > H).<br>"
            "2) <b>Z (zusammen / juntos):</b> las prioridades 1 están del <b>mismo lado</b>.<br>"
            "3) <b>E (entgegen / opuestos):</b> las prioridades 1 están en <b>lados opuestos</b> (suele ser más estable)."
        ),
        "anim_tipo": "alqueno_ez",
        "slides": [
            {"titulo": "Cómo asignar E/Z en 3 segundos", "cuerpo": "Parte el C=C a la mitad. En cada extremo marca cuál grupo tiene mayor Z (número atómico). ¿Mismo lado? Z. ¿Cruzados? E.", "reaccion": "(Z)-but-2-eno  vs  (E)-but-2-eno", "solvente": "Alquinos lineales NO tienen E/Z"},
            {"titulo": "Estabilidad comparada", "cuerpo": "El isómero E (trans) suele tener menor energía por evitar choque estérico entre los grupos grandes.", "reaccion": "E (trans) más estable que Z (cis)", "solvente": "Prioridad CIP por desempate átomo a átomo"},
        ],
    },
    {
        "id": "isomeria_rs",
        "keywords": ["rs", "r/s", "quiral", "quiralidad", "enantiomero", "diastereomero", "meso", "cip", "centro quiral", "estereocentro", "estereoquimica", "optica"],
        "titulo": "Quiralidad, enantiómeros y configuración R / S",
        "respuesta": (
            "Un carbono unido a <b>4 grupos diferentes</b> es un <b>centro quiral (estereocentro)</b>:<br>"
            "• <b>Enantiómeros:</b> imágenes especulares no superponibles (invierten todos los R/S).<br>"
            "• <b>Diastereómeros:</b> estereoisómeros que NO son imágenes especulares (cambian algunos R/S, no todos).<br>"
            "• <b>Regla R / S:</b> ordena prioridades CIP (1 mayor Z → 4 menor Z). Con el grupo <b>4 hacia atrás (guiones)</b>: 1→2→3 horario = <b>R</b>; antihorario = <b>S</b>. Si el 4 está al frente (cuña), invierte el resultado."
        ),
        "anim_tipo": "alcano_conf",
        "slides": [
            {"titulo": "Pasos rápidos para R/S", "cuerpo": "1. Prioriza los 4 grupos (Z). 2. Manda el #4 atrás. 3. Traza 1→2→3: derecha = R, izquierda = S.", "reaccion": "1→2→3 horario (4 atrás) = R (rectus)", "solvente": "Si #4 está en cuña, invierte R ↔ S"},
            {"titulo": "Compuesto meso", "cuerpo": "Tiene 2 o más centros quirales pero posee un plano interno de simetría → es aquiral (no desvía luz polarizada).", "reaccion": "Máximo de estereoisómeros = 2ⁿ (n = centros quirales)", "solvente": "Enantiómeros tienen igual p.e. pero rotan luz opuesta"},
        ],
    },
    {
        "id": "acidez_pka",
        "keywords": ["pka", "acidez", "acido fuerte", "acido debil", "basicidad", "base conjugada", "ario", "ka"],
        "titulo": "Acidez orgánica y escala de pKa",
        "respuesta": (
            "Menor <b>pKa</b> = ácido <b>más fuerte</b> (equilibrio favorece a la base conjugada más estable). Evalúa estabilidad con la regla <b>ARIO</b> (Átomo, Resonancia, Inducción, Orbital):<br>"
            "• H₂SO₄/HCl: <b>−7 a −10</b> · Ác. carboxílicos (R–COOH): <b>4–5</b> · Fenoles (Ar–OH): <b>≈ 10</b><br>"
            "• Agua (H₂O): <b>15.7</b> · Alcoholes (R–OH): <b>16–18</b> · Cetonas (α-H): <b>≈ 20</b><br>"
            "• Alquinos terminales (sp): <b>≈ 25</b> · Alquenos (sp²): <b>≈ 44</b> · Alcanos (sp³): <b>≈ 50</b>."
        ),
        "anim_tipo": "alquino_acid",
        "slides": [
            {"titulo": "Escala mental de pKa", "cuerpo": "Cada unidad de pKa es un factor de 10 en fuerza ácida. Fenol (10) es un millón de veces más ácido que etanol (16).", "reaccion": "RCOOH (5) > ArOH (10) > H₂O (15.7) > C≡CH (25) > CH₄ (50)", "solvente": "Ácido + base fuerte → equilibrio al pKa más alto"},
            {"titulo": "Regla ARIO en orden", "cuerpo": "A: Átomo (electronegatividad/tamaño). R: Resonancia. I: Efecto Inductivo (F, Cl). O: Orbital (sp > sp² > sp³).", "reaccion": "Estabilizar A⁻ = aumentar acidez de H–A", "solvente": "Ej. CF₃COOH es mucho más ácido que CH₃COOH"},
        ],
    },
    {
        "id": "alcoholes_eteres",
        "keywords": ["alcohol", "alcoholes", "eter", "eteres", "oxidacion alcohol", "pcc", "kmno4", "williamson", "tosilato", "oh"],
        "titulo": "Alcoholes y éteres: oxidación y síntesis",
        "respuesta": (
            "Los <b>alcoholes (R–OH)</b> forman puentes de H (alto punto de ebullición) y –OH es mal grupo saliente (se protona o convierte en –OTs):<br>"
            "• <b>Alcohol 1° + PCC / CH₂Cl₂:</b> oxida solo hasta <b>aldehído</b>.<br>"
            "• <b>Alcohol 1° + KMnO₄ / H₂CrO₄:</b> oxida hasta <b>ácido carboxílico</b>.<br>"
            "• <b>Alcohol 2° + PCC o Cr(VI):</b> da <b>cetona</b>. Alcohol 3°: no oxida.<br>"
            "• <b>Éteres (R–O–R'):</b> síntesis de <b>Williamson</b> (alcóxido R–O⁻ + haluro 1°/metilo vía SN2)."
        ),
        "anim_tipo": "alcano_sint",
        "slides": [
            {"titulo": "Control de oxidación en alcohol 1°", "cuerpo": "Sin agua (PCC/CH₂Cl₂) se frena en aldehído; en medio acuoso (KMnO₄ o Jones) llega a ácido carboxílico.", "reaccion": "Etanol + PCC/CH₂Cl₂ → Etanal  |  + KMnO₄ → Ác. acético", "solvente": "Alcohol 3° resiste oxidación"},
            {"titulo": "Síntesis de Williamson", "cuerpo": "El haluro debe ser metílico o primario para que gane SN2 y no eliminación E2.", "reaccion": "R–O⁻Na⁺ + CH₃CH₂Br → R–O–CH₂CH₃", "solvente": "Solvente aprótico (THF / DMSO)"},
        ],
    },
    {
        "id": "aldehidos_cetonas",
        "keywords": ["aldehido", "aldehidos", "cetona", "cetonas", "carbonilo", "nabh4", "lialh4", "grignard", "rmgbr", "wittig", "acetal", "imina", "aldolica"],
        "titulo": "Aldehídos y cetonas (grupo carbonilo C=O)",
        "respuesta": (
            "En <b>C=O</b> el carbono es muy electrófilo (δ⁺) y sufre <b>adición nucleofílica</b>:<br>"
            "• <b>Reducción:</b> <b>NaBH₄</b> (suave, MeOH) o <b>LiAlH₄</b> (fuerte, THF) → aldehído da alcohol 1°, cetona da alcohol 2°.<br>"
            "• <b>Grignard (RMgBr / THF):</b> forma enlaces C–C (formaldehído → 1°, aldehído → 2°, cetona → 3°).<br>"
            "• <b>Otras clásicas:</b> amina 1° → <b>imina</b> · alcoholes/H⁺ → <b>acetal</b> (grupo protector) · <b>Wittig</b> → alqueno C=C."
        ),
        "anim_tipo": "alquino_red",
        "slides": [
            {"titulo": "Polaridad del carbonilo", "cuerpo": "El oxígeno jala densidad electrónica (C^δ+ = O^δ−). Los nucleófilos atacan siempre al carbono carbonílico.", "reaccion": "R₂C=O + NaBH₄ (MeOH) → R₂CH–OH", "solvente": "Aldehídos más reactivos que cetonas"},
            {"titulo": "NaBH₄ vs LiAlH₄", "cuerpo": "NaBH₄ solo reduce aldehídos, cetonas y cloruros de acilo. LiAlH₄ reduce también ésteres, ácidos y amidas.", "reaccion": "R–CHO + RMgBr → R₂CH–OH (tras H₃O⁺)", "solvente": "Grignard y LiAlH₄ exigen THF anhidro"},
        ],
    },
    {
        "id": "acidos_esteres",
        "keywords": ["acido carboxilico", "carboxilico", "ester", "esteres", "amida", "amidas", "cloruro de acilo", "anhidrido", "fischer", "saponificacion", "lialh4"],
        "titulo": "Ácidos carboxílicos y derivados (SNAC)",
        "respuesta": (
            "Sufren <b>sustitución nucleofílica en el acilo (adición–eliminación)</b>. Orden de reactividad:<br>"
            "<b>Haluro de acilo (–COCl) > Anhídrido > Éster (–COOR) > Ácido (–COOH) > Amida (–CONR₂)</b>.<br>"
            "• <b>Esterificación de Fischer:</b> R–COOH + R'–OH + H₂SO₄ (cat.) ⇌ éster + H₂O.<br>"
            "• <b>Saponificación:</b> éster + NaOH/H₂O → sal carboxilato + alcohol (irreversible).<br>"
            "• <b>Reducción:</b> requieren <b>LiAlH₄ / THF</b> (NaBH₄ no reduce ácidos ni ésteres)."
        ),
        "anim_tipo": "sea_benceno",
        "slides": [
            {"titulo": "Escalera de reactividad", "cuerpo": "A mejor grupo saliente (Cl⁻ > RCOO⁻ > RO⁻ > NH₂⁻), más rápido reacciona el derivado.", "reaccion": "R–COCl + H₂O → R–COOH  |  R–COOH + R'OH ⇌ R–COOR'", "solvente": "Cloruros de acilo con SOCl₂"},
            {"titulo": "Reducción fuerte", "cuerpo": "Usa LiAlH₄ en THF anhidro para convertir un ácido o éster en alcohol primario.", "reaccion": "CH₃COOH + LiAlH₄ (THF) → CH₃CH₂OH", "solvente": "No usar agua con LiAlH₄"},
        ],
    },
    {
        "id": "aminas_amidas",
        "keywords": ["amina", "aminas", "amida", "amidas", "anilina", "nitrilo", "nitrilos", "basicidad amina"],
        "titulo": "Aminas y amidas (compuestos nitrogenados)",
        "respuesta": (
            "• <b>Aminas (R–NH₂, R₂NH, R₃N):</b> son <b>básicas y nucleofílicas</b> gracias al par libre del nitrógeno (alquilaminas: ácido conjugado pKa ≈ 10–11).<br>"
            "• <b>Anilina (Ar–NH₂):</b> menos básica (pKa ≈ 4.6) porque el par libre del N se deslocaliza por resonancia en el anillo.<br>"
            "• <b>Amidas (R–CONR₂):</b> casi neutras (el par libre del N entra en resonancia con el C=O)."
        ),
        "anim_tipo": "fenol_rxn",
        "slides": [
            {"titulo": "¿Por qué la amina es básica y la amida no?", "cuerpo": "En una amina el par libre está disponible para atrapar H⁺. En la amida está ocupado en resonancia con C=O.", "reaccion": "R–NH₂ + HCl → R–NH₃⁺Cl⁻ (sal soluble en H₂O)", "solvente": "Resonancia baja la basicidad"},
            {"titulo": "Anilina en aromáticos", "cuerpo": "El –NH₂ es activante muy fuerte orto/para (como –OH en el fenol).", "reaccion": "Nitrobenceno + Fe/HCl (o H₂/Pd) → Anilina", "solvente": "Nitrilos se reducen con LiAlH₄ → amina 1°"},
        ],
    },
    {
        "id": "carbocationes",
        "keywords": ["carbocation", "estabilidad", "transposicion", "corrimiento", "hidruro", "hiperconjugacion", "resonancia"],
        "titulo": "Estabilidad de carbocationes, radicales y transposiciones",
        "respuesta": (
            "La estabilidad de <b>carbocationes</b> y <b>radicales</b> aumenta con la sustitución (hiperconjugación) y la <b>resonancia</b>:<br>"
            "<b>Bencílico / alílico (resonancia) > 3° > 2° > 1° > metilo</b>.<br>"
            "• Cuando un carbocatión 2° tiene un carbono vecino más sustituido, puede ocurrir un <b>corrimiento 1,2 de hidruro (H⁻) o metilo (CH₃⁻)</b> para formar un carbocatión 3° más estable.<br>"
            "• Ocurre en <b>SN1, E1 y adición de HX/H₂O</b> a alquenos (NO en bromación ni hidroboración)."
        ),
        "anim_tipo": "add_hbr",
        "slides": [
            {"titulo": "Orden de estabilidad", "cuerpo": "Los grupos alquilo donan densidad electrónica (hiperconjugación) al orbital p vacío del carbocatión.", "reaccion": "Bencílico/alílico > 3° > 2° > 1° > CH₃⁺", "solvente": "Resonancia siempre gana"},
            {"titulo": "Transposición 1,2", "cuerpo": "Si mover un H⁻ o CH₃⁻ vecino produce un carbocatión más estable, la molécula lo hace rapidísimo.", "reaccion": "C⁺ secundario → (1,2-H⁻ shift) → C⁺ terciario", "solvente": "Geometría de carbocatión: plana sp²"},
        ],
    },
    {
        "id": "espectros_ir_rmn",
        "keywords": ["ir", "rmn", "nmr", "espectro", "espectros", "cm-1", "ppm", "pico", "banda", "carbonilo ir", "infrarrojo"],
        "titulo": "Guía rápida de espectroscopía IR y ¹H RMN",
        "respuesta": (
            "<b>Espectro IR (señales diagnósticas):</b><br>"
            "• <b>3200–3600 cm⁻¹ ancha:</b> –OH (alcohol/fenol) · <b>2500–3300 muy ancha:</b> –OH de ácido carboxílico.<br>"
            "• <b>~1715 cm⁻¹ muy intensa y aguda:</b> carbonilo <b>C=O</b>.<br>"
            "• <b>~2200–2260 cm⁻¹:</b> C≡C o C≡N · <b>~3300 aguda:</b> ≡C–H terminal.<br><br>"
            "<b>¹H RMN (desplazamientos δ):</b> 0.9–1.5 alcano · 2.0–2.5 α a C=O · 3.3–4.2 unido a O · 5.0–6.0 alqueno · 6.5–8.0 aromático · 9–10 aldehído · 10–12 ácido."
        ),
        "anim_tipo": "sea_benceno",
        "slides": [
            {"titulo": "Lo que delata a una molécula en IR", "cuerpo": "Panza ancha ~3300 cm⁻¹ = –OH. Colmillo agudo ~1715 cm⁻¹ = C=O.", "reaccion": "O–H (3300)  |  C=O (1715)  |  C≡N/C≡C (2200)", "solvente": "Usa la pestaña Espectros en LQO"},
            {"titulo": "Mapa de ¹H RMN (ppm)", "cuerpo": "Oxígeno, enlaces π y anillos aromáticos desprotegen al H y lo empujan hacia la izquierda (ppm altos).", "reaccion": "Alcano (1) → C=C (5.5) → Ar–H (7.2) → CHO (9.5)", "solvente": "Regla N+1: protones vecinos dan N+1 picos"},
        ],
    },
    {
        "id": "valencia_iupac",
        "keywords": ["valencia", "carbono", "hibridacion", "iupac", "nomenclatura", "idh", "insaturacion", "smiles", "no entiendo", "ayuda", "basico", "principiante", "empezar"],
        "titulo": "Fundamentos: valencia, hibridación, IDH y IUPAC",
        "respuesta": (
            "Tres reglas clave que resuelven el 80% de las dudas:<br>"
            "1) <b>Regla de enlaces:</b> C = 4 · N = 3 · O = 2 · H y halógenos = 1.<br>"
            "2) <b>Hibridación:</b> solo simples = <b>sp³</b> (109.5°) · 1 doble = <b>sp²</b> (120°) · 1 triple = <b>sp</b> (180°).<br>"
            "3) <b>IDH (grados de insaturación):</b> <b>IDH = (2C + 2 + N − H − X) / 2</b> (cada anillo o enlace π suma 1).<br>"
            "4) <b>Nombre IUPAC:</b> [Sustituyentes alfabéticos] + [Raíz cadena principal] + [Sufijo de mayor prioridad]."
        ),
        "anim_tipo": "alcano_nom",
        "slides": [
            {"titulo": "Cuenta enlaces para hallar H", "cuerpo": "En estructuras esqueleto, cada esquina es un carbono: lo que le falte para 4 enlaces son hidrógenos.", "reaccion": "CH₄ (4) · C₂H₄ (sp²) · C₂H₂ (sp)", "solvente": "En LQO pulsa 'Revelar respuesta' para ver el nombre"},
            {"titulo": "Índice de deficiencia de H (IDH)", "cuerpo": "IDH=0 → alcano · IDH=1 → alqueno o anillo · IDH=2 → alquino · IDH=4 → típico de benceno.", "reaccion": "IDH = (2C + 2 + N − H − X) / 2", "solvente": "Aromático = 1 anillo + 3 enlaces π = 4"},
        ],
    },
]

_MAPA_BOT_POR_ID: dict[str, dict[str, Any]] = {item["id"]: item for item in _CONOCIMIENTO_BOT}

# Tablas comparativas automáticas cuando el usuario pregunta por 2 o más temas juntos
_COMPARACIONES_RAPIDAS: dict[frozenset[str], str] = {
    frozenset({"alcano", "alqueno"}): (
        "<b>Tabla comparativa rápida: Alcano vs Alqueno</b><br>"
        "• <b>Enlace:</b> simple C–C (σ) vs doble C=C (σ + π).<br>"
        "• <b>Hibridación / ángulo:</b> sp³ (109.5°) vs sp² (120°).<br>"
        "• <b>Fórmula acíclica:</b> CₙH₂ₙ₊₂ vs CₙH₂ₙ.<br>"
        "• <b>Sufijo / giro:</b> -ano (libre) vs -eno (rígido → E/Z).<br>"
        "• <b>Reacción típica:</b> sustitución radicalaria (hν) vs adición electrofílica (HBr, Br₂)."
    ),
    frozenset({"alcano", "alquino"}): (
        "<b>Comparación rápida: Alcano vs Alquino</b><br>"
        "• <b>Enlace / hibridación:</b> simple C–C (sp³, 109.5°) vs triple C≡C (sp, lineal 180°).<br>"
        "• <b>Fórmula / acidez:</b> CₙH₂ₙ₊₂ (pKa ≈ 50) vs CₙH₂ₙ₋₂ (terminal pKa ≈ 25).<br>"
        "• <b>Reacción típica:</b> halogenación radicalaria (hν) vs adiciones, reducción (Lindlar/Na-NH₃) e hidratación (HgSO₄)."
    ),
    frozenset({"alqueno", "alquino"}): (
        "<b>Comparación rápida: Alqueno vs Alquino</b><br>"
        "• <b>Enlace / geometría:</b> C=C (sp², 120°, cis/trans) vs C≡C (sp, 180°, lineal sin cis/trans).<br>"
        "• <b>Fórmula:</b> CₙH₂ₙ (IDH=1) vs CₙH₂ₙ₋₂ (IDH=2).<br>"
        "• <b>Acidez:</b> pKa ≈ 44 vs terminal pKa ≈ 25 (forma acetiluros con NaNH₂).<br>"
        "• <b>Hidratación:</b> da alcoholes vs da cetonas (tautomería ceto-enólica)."
    ),
    frozenset({"alcano", "alqueno", "alquino"}): (
        "<b>Resumen Alcano vs Alqueno vs Alquino</b><br>"
        "• <b>Alcano:</b> C–C · sp³ · 109.5° · CₙH₂ₙ₊₂ · <i>-ano</i> · pKa ≈ 50 · sustitución radicalaria.<br>"
        "• <b>Alqueno:</b> C=C · sp² · 120° · CₙH₂ₙ · <i>-eno</i> · E/Z · pKa ≈ 44 · adición electrofílica.<br>"
        "• <b>Alquino:</b> C≡C · sp · 180° · CₙH₂ₙ₋₂ · <i>-ino</i> · lineal · pKa ≈ 25 · reducción selectiva y acetiluros."
    ),
    frozenset({"sn1", "sn2"}): (
        "<b>Comparación rápida: SN1 vs SN2</b><br>"
        "• <b>Pasos / cinética:</b> 2 pasos, v = k[R–X] vs 1 paso concertado, v = k[R–X][Nu⁻].<br>"
        "• <b>Sustrato ideal:</b> 3° > 2° vs metilo > 1° > 2°.<br>"
        "• <b>Solvente:</b> polar prótico (H₂O, EtOH) vs polar aprótico (DMSO, acetona).<br>"
        "• <b>Estereoquímica:</b> mezcla racémica vs inversión total (Walden)."
    ),
    frozenset({"e1", "e2"}): (
        "<b>Comparación rápida: E1 vs E2</b><br>"
        "• <b>Pasos / cinética:</b> 2 pasos (carbocatión) vs 1 paso concertado (anti-periplanar).<br>"
        "• <b>Base:</b> débil + calor (H₂SO₄/Δ) vs fuerte (NaOEt, t-BuOK).<br>"
        "• <b>Regla:</b> Zaitsev (puede transponer) vs Zaitsev (NaOEt) o Hofmann (t-BuOK)."
    ),
    frozenset({"markovnikov", "anti_markovnikov"}): (
        "<b>Comparación rápida: Markovnikov vs Anti-Markovnikov</b><br>"
        "• <b>Propeno + HBr sin peróxidos (Mark.):</b> 2-bromopropano (carbocatión 2°).<br>"
        "• <b>Propeno + HBr / ROOR (Anti):</b> 1-bromopropano (radical 2°).<br>"
        "• <b>Alcohol:</b> H₂O/H⁺ → propan-2-ol (Mark.) vs BH₃·THF + H₂O₂/NaOH → propan-1-ol (Anti, syn)."
    ),
    frozenset({"benceno_sea", "fenol"}): (
        "<b>Comparación rápida: Benceno vs Fenol</b><br>"
        "• <b>Bromación:</b> Benceno necesita <b>FeBr₃</b> (da bromobenceno); Fenol reacciona <b>sin FeBr₃</b> (da 2,4,6-tribromofenol).<br>"
        "• <b>Acidez:</b> Benceno no ácido (pKa ≈ 43) vs Fenol ácido (pKa ≈ 10, reacciona con NaOH)."
    ),
}


def _buscar_en_datos_lqo(q_norm: str, datos_app: Optional[dict[str, Any]]) -> list[tuple[str, str]]:
    """Consulta en vivo las tablas reales de LQO (moléculas, reactivos, pKa, IR, IUPAC, mecanismos)."""
    if not datos_app:
        return []
    hallazgos: list[tuple[str, str]] = []
    tokens = {t for t in q_norm.split() if len(t) >= 3}

    # 1) Reactivos (TABLA_REACTIVOS: (reactivo, tipo, uso))
    for fila in datos_app.get("reactivos", []):
        nombre, tipo, uso = fila[0], fila[1], fila[2]
        n_norm = _norm_es(nombre)
        clave = n_norm.split("/")[0].split()[0]
        if (len(clave) >= 3 and clave in q_norm) or (n_norm in q_norm):
            hallazgos.append((f"Reactivo en LQO: {nombre}", f"<b>{nombre}</b> (<i>{tipo}</i>): {uso}"))
            if len(hallazgos) >= 2:
                break

    # 2) Moléculas curadas (MOLECULAS_CURADAS)
    for m in datos_app.get("moleculas", []):
        iup = str(m.get("iupac", ""))
        com = str(m.get("comun", ""))
        if not iup:
            continue
        inorm = _norm_es(iup)
        cnorm = _norm_es(com)
        if (len(inorm) >= 4 and inorm in q_norm) or (len(cnorm) >= 4 and cnorm in q_norm and cnorm not in ("agua", "base", "acido")):
            hallazgos.append((
                f"Compuesto en la base de LQO: {iup}",
                f"<b>{iup}</b> ({com}) · SMILES: <code>{m.get('smiles','')}</code> · Familia: <i>{m.get('familia','')}</i>.<br>"
                f"• {m.get('pista','')} {m.get('nota','')}"
            ))
            break

    # 3) Escala pKa si el usuario menciona "pka" o "acidez"
    if "pka" in tokens or "acidez" in q_norm:
        for esp, fam, val in datos_app.get("pka", []):
            fnorm = _norm_es(fam)
            enorm = _norm_es(esp)
            if any(w in q_norm for w in (enorm.split()[0], fnorm.split()[0]) if len(w) >= 4):
                hallazgos.append((f"Dato exacto pKa (LQO): {fam}", f"<b>{esp}</b> ({fam}) → <b>pKa ≈ {val}</b>"))
                break

    # 4) IR si pregunta por IR / pico / banda / número cm-1
    if any(w in q_norm for w in ("ir", "pico", "banda", "cm-1", "cm1", "infrarrojo")):
        for rango, grupo, desc in datos_app.get("ir", []):
            gnorm = _norm_es(grupo)
            if any(tok in gnorm for tok in tokens if tok not in ("pico", "banda", "que", "como", "espectro", "para", "cual")):
                hallazgos.append((f"Señal IR (LQO): {grupo}", f"<b>{rango} cm⁻¹</b> · {grupo}: {desc}"))
                break

    # 5) Mecanismos gráficos exactos
    for mec in datos_app.get("mecanismos", []):
        mid = _norm_es(str(mec.get("id", "")))
        mnom = _norm_es(str(mec.get("nombre", "")))
        if mid and len(mid) >= 4 and mid in q_norm and mid not in ("sn1", "sn2", "e1", "e2"):
            hallazgos.append((
                f"Mecanismo en LQO: {mec.get('nombre','')}",
                f"• <b>Cinética:</b> {mec.get('cinetica','')}<br>"
                f"• <b>Condiciones:</b> {mec.get('condiciones','')}<br>"
                f"• <b>Estereoquímica:</b> {mec.get('estereo','')}<br>"
                f"• <b>Ejemplo:</b> {mec.get('ejemplo','')}"
            ))
            break
        elif any(tok in mnom.split() for tok in tokens if tok in ("wittig", "aldolica", "grignard", "fischer", "ozonolisis", "epoxidacion", "williamson")):
            hallazgos.append((
                f"Mecanismo en LQO: {mec.get('nombre','')}",
                f"• <b>Condiciones:</b> {mec.get('condiciones','')}<br>• <b>Ejemplo:</b> {mec.get('ejemplo','')}"
            ))
            break

    return hallazgos[:2]


# ==================== BIBLIOTECA LOCAL DE PDFs (GUÍA PARA EL BOT "DUDAS") ====================
LIBROS_PDF_SUGERIDOS: list[dict[str, str]] = [
    {"nombre": "Química Orgánica – John McMurry (8va Edición)", "archivo": "Quimica_Organica_McMurry_8va.pdf"},
    {"nombre": "Química Orgánica – Paula Yurkanis Bruice", "archivo": "Quimica_Organica_Yurkanis.pdf"},
    {"nombre": "Cuaderno de Química Orgánica", "archivo": "cuaderno-quimica-organica.pdf"},
    {"nombre": "Manual de Química Orgánica 2", "archivo": "MANUAL_QUIMICA_ORGANICA_2.pdf"},
]

_STOPWORDS_PDF_BOT: set[str] = {
    "que", "como", "cual", "cuales", "cuando", "donde", "por", "para", "con", "sin", "sobre",
    "entre", "desde", "hasta", "los", "las", "una", "uno", "unos", "unas", "del", "al", "es",
    "son", "fue", "ser", "esta", "este", "estos", "estas", "muy", "mas", "menos", "hay", "ver",
    "dar", "dame", "dime", "explica", "explicame", "quiero", "saber", "diferencia", "ejemplo",
    "significa", "sirve", "usa", "hace", "pasa", "tipo", "tengo", "duda", "tema", "hola", "ayuda",
    "no", "si", "ni", "ya", "lo", "le", "la", "el", "en", "de", "y", "o", "u", "a",
}

_PDF_CACHE_MEM: dict[str, Any] = {"mtime_key": "", "paginas": [], "archivos": [], "carpeta": ""}


def _base_app_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    cur = Path(__file__).resolve().parent
    # En modo modular lqo/data/study_data.py -> subir 2 niveles a la raíz
    if cur.name == "data" and cur.parent.name == "lqo":
        return cur.parent.parent
    return cur


def _carpeta_datos_usuario() -> Path:
    if os.name == "nt":
        base = os.environ.get("LOCALAPPDATA") or os.environ.get("APPDATA") or str(Path.home())
        return Path(base) / "LQO" / "libros_pdf"
    return Path.home() / ".local" / "share" / "LQO" / "libros_pdf"


def obtener_carpeta_pdfs(crear: bool = True) -> Path:
    """Devuelve una carpeta editable libros_pdf/ (usa LOCALAPPDATA si Program Files es solo lectura)."""
    candidata = _base_app_dir() / "libros_pdf"
    if not crear:
        if candidata.exists():
            return candidata
        usr = _carpeta_datos_usuario()
        return usr if usr.exists() else candidata
    try:
        candidata.mkdir(parents=True, exist_ok=True)
        # Verificar permiso de escritura real (evita fallos en C:\Program Files)
        probe = candidata / ".lqo_write_test"
        probe.write_text("ok", encoding="utf-8")
        probe.unlink(missing_ok=True)
        return candidata
    except Exception:
        usr = _carpeta_datos_usuario()
        try:
            usr.mkdir(parents=True, exist_ok=True)
        except Exception:
            pass
        return usr


def _listar_carpetas_pdf() -> list[Path]:
    carpetas: list[Path] = []
    vistas: set[str] = set()
    candidatas = [
        _base_app_dir() / "libros_pdf",
        _carpeta_datos_usuario(),
        _base_app_dir() / "assets" / "pdf",
    ]
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        candidatas.extend([Path(meipass) / "libros_pdf", Path(meipass) / "assets" / "pdf"])
    for c in candidatas:
        key = str(c.resolve()) if c.exists() else str(c)
        if key not in vistas and c.exists() and c.is_dir():
            vistas.add(key)
            carpetas.append(c)
    return carpetas


def _ruta_indice_pdf() -> Path:
    return obtener_carpeta_pdfs(crear=True) / "_indice_lqo.json"


def _listar_archivos_pdf(carpeta_override: Optional[Path] = None) -> list[Path]:
    if carpeta_override is not None:
        return sorted(carpeta_override.glob("*.pdf")) if carpeta_override.exists() else []
    encontrados: list[Path] = []
    vistos: set[str] = set()
    for carpeta in _listar_carpetas_pdf():
        for pdf in sorted(carpeta.glob("*.pdf")):
            if pdf.name.lower() not in vistos:
                vistos.add(pdf.name.lower())
                encontrados.append(pdf)
    return encontrados


def tiene_soporte_pdf() -> bool:
    return bool(TIENE_PYPDF and _PdfReader is not None)


def indexar_biblioteca_pdf(
    forzar: bool = False,
    carpeta_override: Optional[Path] = None,
    max_paginas_por_pdf: int = 1600,
) -> dict[str, Any]:
    """Indexa los PDFs locales con pypdf y guarda caché JSON para búsquedas instantáneas."""
    pdfs = _listar_archivos_pdf(carpeta_override)
    firma = "|".join(f"{p.name}:{p.stat().st_size}:{int(p.stat().st_mtime)}" for p in pdfs)
    cache_path = (carpeta_override / "_indice_lqo.json") if carpeta_override else _ruta_indice_pdf()

    if not forzar and firma and _PDF_CACHE_MEM.get("mtime_key") == firma:
        return {
            "archivos": list(_PDF_CACHE_MEM["archivos"]),
            "total_paginas": len(_PDF_CACHE_MEM["paginas"]),
            "tiene_pypdf": tiene_soporte_pdf(),
        }

    if not pdfs:
        _PDF_CACHE_MEM["mtime_key"] = ""
        _PDF_CACHE_MEM["paginas"] = []
        _PDF_CACHE_MEM["archivos"] = []
        return {"archivos": [], "total_paginas": 0, "tiene_pypdf": tiene_soporte_pdf()}

    # Intentar cargar índice JSON guardado si coincide la firma
    if not forzar and cache_path.exists():
        try:
            data = json.loads(cache_path.read_text(encoding="utf-8"))
            if data.get("firma") == firma and isinstance(data.get("paginas"), list):
                _PDF_CACHE_MEM["mtime_key"] = firma
                _PDF_CACHE_MEM["paginas"] = data["paginas"]
                _PDF_CACHE_MEM["archivos"] = data.get("archivos", [])
                return {
                    "archivos": list(_PDF_CACHE_MEM["archivos"]),
                    "total_paginas": len(_PDF_CACHE_MEM["paginas"]),
                    "tiene_pypdf": tiene_soporte_pdf(),
                }
        except Exception:
            pass

    if not tiene_soporte_pdf():
        info_basica = [{"nombre": p.name, "paginas": 0, "ruta": str(p), "error": "Instala pypdf"} for p in pdfs]
        _PDF_CACHE_MEM["mtime_key"] = firma
        _PDF_CACHE_MEM["paginas"] = []
        _PDF_CACHE_MEM["archivos"] = info_basica
        return {"archivos": info_basica, "total_paginas": 0, "tiene_pypdf": False}

    paginas_idx: list[dict[str, Any]] = []
    archivos_info: list[dict[str, Any]] = []
    for pdf_path in pdfs:
        extraidas = 0
        err_msg = ""
        try:
            reader = _PdfReader(str(pdf_path))
            limite = min(len(reader.pages), max_paginas_por_pdf)
            for idx_p in range(limite):
                try:
                    raw_txt = reader.pages[idx_p].extract_text() or ""
                except Exception:
                    raw_txt = ""
                limpio = " ".join(raw_txt.split())
                if len(limpio) < 25:
                    continue
                extraidas += 1
                paginas_idx.append({
                    "libro": pdf_path.stem.replace("_", " "),
                    "archivo": pdf_path.name,
                    "ruta": str(pdf_path),
                    "pagina": idx_p + 1,
                    "texto": limpio[:2200],
                    "norm": _norm_es(limpio[:2200]),
                })
        except Exception as exc:
            err_msg = str(exc)
        archivos_info.append({
            "nombre": pdf_path.name,
            "paginas": extraidas,
            "ruta": str(pdf_path),
            "error": err_msg,
        })

    _PDF_CACHE_MEM["mtime_key"] = firma
    _PDF_CACHE_MEM["paginas"] = paginas_idx
    _PDF_CACHE_MEM["archivos"] = archivos_info
    try:
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        cache_path.write_text(
            json.dumps({"firma": firma, "archivos": archivos_info, "paginas": paginas_idx}, ensure_ascii=False),
            encoding="utf-8",
        )
    except Exception:
        pass
    return {"archivos": archivos_info, "total_paginas": len(paginas_idx), "tiene_pypdf": True}


def agregar_pdf_a_biblioteca(ruta_origen: str, carpeta_override: Optional[Path] = None) -> tuple[bool, str]:
    """Copia un PDF a libros_pdf/ y actualiza el índice de búsqueda."""
    src = Path(ruta_origen)
    if not src.exists() or src.suffix.lower() != ".pdf":
        return False, "Selecciona un archivo .pdf válido."
    dest_dir = carpeta_override if carpeta_override is not None else obtener_carpeta_pdfs(crear=True)
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest = dest_dir / src.name
    try:
        if src.resolve() != dest.resolve():
            shutil.copy2(src, dest)
    except Exception as exc:
        return False, f"No se pudo copiar el PDF: {exc}"
    info = indexar_biblioteca_pdf(forzar=True, carpeta_override=carpeta_override)
    return True, f"PDF agregado e indexado ({info['total_paginas']} páginas totales con texto buscable)."


def resumen_biblioteca_pdf(carpeta_override: Optional[Path] = None) -> dict[str, Any]:
    """Devuelve estado actual de la carpeta libros_pdf/ y los libros indexados."""
    carpeta = carpeta_override if carpeta_override is not None else obtener_carpeta_pdfs(crear=True)
    info = indexar_biblioteca_pdf(forzar=False, carpeta_override=carpeta_override)
    return {
        "carpeta": str(carpeta),
        "archivos": info["archivos"],
        "total_paginas": info["total_paginas"],
        "tiene_pypdf": info["tiene_pypdf"],
        "sugeridos": list(LIBROS_PDF_SUGERIDOS),
    }


def buscar_en_pdfs(q_norm: str, max_resultados: int = 2) -> list[dict[str, Any]]:
    """Busca los fragmentos más relevantes en los PDFs locales ya indexados."""
    if not _PDF_CACHE_MEM.get("paginas"):
        indexar_biblioteca_pdf(forzar=False)
    paginas = _PDF_CACHE_MEM.get("paginas") or []
    if not paginas:
        return []

    terminos = [t for t in (q_norm or "").split() if len(t) >= 3 and t not in _STOPWORDS_PDF_BOT]
    if not terminos:
        return []

    # Deduplica manteniendo orden
    vistos: set[str] = set()
    uniq_terms: list[str] = []
    for t in terminos:
        if t not in vistos:
            vistos.add(t)
            uniq_terms.append(t)

    puntuadas: list[tuple[int, int, dict[str, Any]]] = []
    frase_larga = " ".join(uniq_terms[:3])
    for pg in paginas:
        txt_n = pg.get("norm", "")
        if not txt_n:
            continue
        score = 0
        hits = 0
        for tok in uniq_terms:
            cnt = txt_n.count(tok)
            if cnt > 0:
                hits += 1
                score += min(cnt, 4) * 3 + (4 if len(tok) >= 5 else 2)
        if hits == 0:
            continue
        if len(uniq_terms) >= 2 and hits >= 2:
            score += hits * 6
        if len(frase_larga) >= 8 and frase_larga in txt_n:
            score += 10
        puntuadas.append((score, hits, pg))

    if not puntuadas:
        return []
    puntuadas.sort(key=lambda x: (-x[0], -x[1], x[2].get("pagina", 0)))

    resultados: list[dict[str, Any]] = []
    paginas_vistas: set[tuple[str, int]] = set()
    for _, _, pg in puntuadas:
        key = (pg["archivo"], pg["pagina"])
        if key in paginas_vistas:
            continue
        paginas_vistas.add(key)
        raw_txt = pg.get("texto", "")
        # Ventana centrada alrededor del primer término encontrado
        pos = -1
        for tok in uniq_terms:
            p = pg.get("norm", "").find(tok)
            if p >= 0:
                pos = p
                break
        if pos < 0:
            pos = 0
        ini = max(0, pos - 90)
        fin = min(len(raw_txt), ini + 300)
        fragmento = raw_txt[ini:fin].strip()
        if ini > 0:
            fragmento = "…" + fragmento
        if fin < len(raw_txt):
            fragmento = fragmento + "…"
        resultados.append({
            "libro": pg["libro"],
            "archivo": pg["archivo"],
            "ruta": pg["ruta"],
            "pagina": pg["pagina"],
            "fragmento": fragmento,
        })
        if len(resultados) >= max_resultados:
            break
    return resultados


def responder_duda_bot(
    pregunta: str,
    contexto_familia: str = "",
    datos_app: Optional[dict[str, Any]] = None,
) -> dict[str, Any]:
    """Motor offline multi-tema con corrector ortográfico privado, comparación automática y búsqueda en datos de LQO."""
    raw = (pregunta or "").strip()
    q_norm, correccion = _corregir_consulta_bot(raw)
    if not q_norm:
        entry = _MAPA_BOT_POR_ID["valencia_iupac"]
        return {
            "titulo": "Escribe cualquier duda abajo",
            "respuesta_html": entry["respuesta"],
            "correccion_sugerida": "",
            "sugerencias": ["¿Qué es un alcano y un alqueno?", "Diferencia entre SN1 y SN2", "¿Por qué el fenol no usa FeBr₃?"],
            "anim_tipo": entry["anim_tipo"],
            "slides": list(entry["slides"]),
            "topic_id": entry["id"],
            "consulta_google": "",
        }

    tokens = q_norm.split()
    tok_set = set(tokens)
    _genericas = {"no entiendo", "ayuda", "basico", "principiante", "empezar", "enlace"}

    # Puntuación por cada tema distinto + primera posición donde aparece en la frase
    scored: list[tuple[int, int, dict[str, Any]]] = []
    for item in _CONOCIMIENTO_BOT:
        score = 0
        first_pos = 999
        matched_specific = False
        for kw in item["keywords"]:
            kwn = _norm_es(kw)
            es_gen = kwn in _genericas
            if " " in kwn:
                pos = q_norm.find(kwn)
                if pos >= 0:
                    score += 1 if es_gen else 10
                    if not es_gen:
                        matched_specific = True
                        first_pos = min(first_pos, pos)
            elif kwn in tok_set:
                score += 1 if es_gen else 8
                if not es_gen:
                    matched_specific = True
                    first_pos = min(first_pos, q_norm.find(kwn))
            elif len(kwn) >= 5 and kwn in q_norm:
                score += 1 if es_gen else 5
                if not es_gen:
                    matched_specific = True
                    first_pos = min(first_pos, q_norm.find(kwn))

        # Bonus leve para formas exactas del propio id (ej. alcano / alqueno / alquino)
        id_base = item["id"].split("_")[0]
        if len(id_base) >= 4 and (id_base in tok_set or (id_base + "s") in tok_set or (id_base + "es") in tok_set):
            score += 4
            matched_specific = True
            p = q_norm.find(id_base)
            if p >= 0:
                first_pos = min(first_pos, p)

        # Solo da bonus de contexto cuando ya hubo coincidencia real
        if matched_specific and contexto_familia and contexto_familia in item["id"]:
            score += 1

        if score >= 5:
            scored.append((score, first_pos, item))

    # Deduplicar y decidir cuántos temas devolver (multi-tema cuando preguntan 2 o 3 cosas!)
    scored.sort(key=lambda x: (-x[0], x[1]))
    top_hits: list[dict[str, Any]] = []
    if scored:
        top_score = scored[0][0]
        # Incluye todos los temas fuertes (>= 7 o >= 55% del máximo) hasta 3 distintos
        candidatos = [x for x in scored if x[0] >= 7 or x[0] >= top_score * 0.55]
        # Ordena por aparición en la pregunta cuando hay comparación (ej. "alcano y alqueno")
        if len(candidatos) >= 2:
            candidatos = sorted(candidatos[:3], key=lambda x: x[1])
        top_hits = [x[2] for x in candidatos[:3]]

    # Evitar redundancia de halogenacion_alcanos + halogenacion_alquenos salvo que mencione ambos
    ids_sel = {x["id"] for x in top_hits}
    if "alcano" in ids_sel and "halogenacion_alcanos" in ids_sel and "radical" not in q_norm and "uv" not in q_norm and "halogen" not in q_norm:
        top_hits = [x for x in top_hits if x["id"] != "halogenacion_alcanos"]
    if "alqueno" in ids_sel and "alqueno_ez" in ids_sel:
        top_hits = [x for x in top_hits if x["id"] != "alqueno_ez"]
    if "fenol" in ids_sel and "benceno_sea" in ids_sel and "bencen" not in q_norm and "aromatic" not in q_norm:
        top_hits = [x for x in top_hits if x["id"] != "benceno_sea"]
    if "benceno_sea" in ids_sel and "orientacion_opm" in ids_sel and not any(w in q_norm for w in ("orto", "para", "meta", "orient")):
        top_hits = [x for x in top_hits if x["id"] != "orientacion_opm"]
    if "markovnikov" in ids_sel and "anti_markovnikov" in ids_sel and not any(w in q_norm for w in ("markovnikov", "regla", "sin perox", "vs", "diferencia")):
        top_hits = [x for x in top_hits if x["id"] != "markovnikov"]

    # Búsqueda complementaria en datos internos de LQO (moléculas, reactivos, pKa, IR, mecanismos)
    hallazgos_lqo = _buscar_en_datos_lqo(q_norm, datos_app)

    # Ensamblar respuesta final clara y separada por tema
    partes_html: list[str] = []
    if correccion:
        partes_html.append(f"<div style='color:#a7f3d0; font-size:11px; margin-bottom:6px;'>💡 Entendí tu pregunta como: <b>«{correccion}»</b></div>")

    if top_hits:
        if len(top_hits) == 1:
            primary = top_hits[0]
            titulo = primary["titulo"]
            partes_html.append(primary["respuesta"])
            slides_out = list(primary["slides"])
            anim_tipo = primary["anim_tipo"]
            topic_id = primary["id"]
        else:
            titulo = " + ".join(x["titulo"].split("(")[0].strip() for x in top_hits)
            for idx_h, hit in enumerate(top_hits, start=1):
                partes_html.append(f"<b>{idx_h}) {hit['titulo']}</b><br>{hit['respuesta']}")
            clave_cmp = frozenset(x["id"] for x in top_hits)
            if clave_cmp in _COMPARACIONES_RAPIDAS:
                partes_html.append(_COMPARACIONES_RAPIDAS[clave_cmp])
            # Mezcla diapositivas de los temas detectados (1 de cada uno + resumen)
            slides_out = []
            for hit in top_hits:
                if hit["slides"]:
                    slides_out.append(hit["slides"][0])
            if len(top_hits) == 2 and len(top_hits[0]["slides"]) > 1:
                slides_out.append(top_hits[0]["slides"][1])
            anim_tipo = top_hits[0]["anim_tipo"]
            topic_id = "+".join(x["id"] for x in top_hits)

        if hallazgos_lqo:
            partes_html.append("<hr>" + "<br><br>".join(f"<b>{t}</b><br>{c}" for t, c in hallazgos_lqo))
    elif hallazgos_lqo:
        titulo = hallazgos_lqo[0][0]
        partes_html.append("<br><br>".join(f"<b>{t}</b><br>{c}" for t, c in hallazgos_lqo))
        slides_out = list(_MAPA_BOT_POR_ID["valencia_iupac"]["slides"])
        anim_tipo = "alcano_nom"
        topic_id = "dato_lqo"
    else:
        fam_map = {"alcanos": "alcano", "alquenos": "alqueno", "alquinos": "alquino"}
        fallback = _MAPA_BOT_POR_ID.get(fam_map.get(contexto_familia, "valencia_iupac"), _MAPA_BOT_POR_ID["valencia_iupac"])
        titulo = f"Sugerencia cercana: {fallback['titulo']}"
        partes_html.append(
            f"<i>No encontré una coincidencia exacta para «{raw}» en la base offline de LQO. "
            "Prueba escribir el tema (ej. <b>alcano y alqueno</b>, <b>SN1 vs SN2</b>, <b>pKa fenol</b>, <b>para qué sirve PCC</b>) "
            "o pulsa <b>Google ↗</b> para consultarlo en tu navegador:</i><br><br>"
            + fallback["respuesta"]
        )
        slides_out = list(fallback["slides"])
        anim_tipo = fallback["anim_tipo"]
        topic_id = fallback["id"]

    # Búsqueda automática en los PDFs locales cargados en libros_pdf/
    pdf_hits = buscar_en_pdfs(q_norm, max_resultados=2)
    if pdf_hits:
        citas_html = "<br><br>".join(
            f"<b>📖 {_html.escape(str(h['libro']))}</b> (pág. {h['pagina']}):<br>"
            f"<i>«{_html.escape(str(h['fragmento']))}»</i>"
            for h in pdf_hits
        )
        partes_html.append("<hr><b>Referencias encontradas en tus PDFs:</b><br>" + citas_html)
        if not top_hits and not hallazgos_lqo:
            titulo = f"Encontrado en {pdf_hits[0]['libro']} (pág. {pdf_hits[0]['pagina']})"
            topic_id = "pdf_match"
    elif not _PDF_CACHE_MEM.get("archivos"):
        partes_html.append(
            "<span style='color:#94a3b8; font-size:10.5px;'>📚 Tip: pulsa <b>PDFs</b> para agregar tus libros (McMurry, Yurkanis, Cuaderno, Manual) a <code>libros_pdf/</code> y que el bot los cite por página.</span>"
        )

    # Sugerencias de seguimiento útiles
    sugerencias_map: dict[str, list[str]] = {
        "alcano": ["¿Qué es un alcano y un alqueno?", "Halogenación radicalaria con Br₂"],
        "alqueno": ["Regla de Markovnikov vs anti", "Isomería E/Z y reglas CIP"],
        "alquino": ["Reducción Lindlar vs Na/NH₃", "Hidratación con HgSO₄"],
        "fenol": ["¿Por qué el fenol es más ácido?", "Orientación orto/para vs meta"],
        "benceno_sea": ["Orientación orto/para vs meta", "Diferencia entre benceno y fenol"],
        "sn1": ["Diferencia entre SN1 y SN2", "Solventes próticos vs apróticos"],
        "sn2": ["Diferencia entre SN1 y SN2", "¿Para qué sirve DMSO?"],
    }
    first_id = top_hits[0]["id"] if top_hits else "valencia_iupac"
    sugerencias = sugerencias_map.get(first_id, ["Diferencia alcano, alqueno y alquino", "Markovnikov vs anti-Markovnikov"])

    query_google = "quimica organica " + (correccion if correccion else raw)
    return {
        "titulo": titulo,
        "respuesta_html": "<br><br>".join(partes_html),
        "correccion_sugerida": correccion,
        "sugerencias": sugerencias,
        "anim_tipo": anim_tipo,
        "slides": slides_out,
        "topic_id": topic_id,
        "pdf_hits": pdf_hits,
        "consulta_google": "https://www.google.com/search?q=" + quote_plus(query_google),
    }

# ==================== 4. LIENZO 2D INTERACTIVO ====================

"""Lienzo interactivo 2D de estructuras orgánicas para LQO (PySide6 + RDKit)."""
import copy
import math
from dataclasses import dataclass
from typing import Any, Optional
from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import (
    QBrush, QColor, QFont, QFontMetricsF, QPainter, QPainterPath,
    QPen, QPixmap, QPolygonF,
)
from PySide6.QtWidgets import QWidget
from rdkit import Chem
from rdkit.Chem import AllChem

try:
    from PySide6.QtSvg import QSvgGenerator
    TIENE_SVG = True
except Exception:
    TIENE_SVG = False


VALENCIAS_NEUTRAS: dict[str, int] = {
    "H": 1, "C": 4, "N": 3, "O": 2, "F": 1, "Cl": 1, "Br": 1, "I": 1,
    "S": 2, "P": 3, "B": 3, "Si": 4, "Li": 1, "Mg": 2, "Na": 1, "K": 1,
}

COLORES_CPK: dict[str, str] = {
    "C": "#111827", "H": "#94a3b8", "O": "#ef4444", "N": "#3b82f6",
    "Cl": "#22c55e", "Br": "#b45309", "S": "#eab308", "P": "#f97316",
    "F": "#4ade80", "I": "#a855f7", "B": "#f472b6", "Si": "#d97706",
    "Li": "#a78bfa", "Mg": "#14b8a6",
}


@dataclass
class AtomItem:
    id: int
    symbol: str
    x: float
    y: float
    charge: int = 0
    radical: int = 0
    explicit_h: int = 0


@dataclass
class BondItem:
    id: int
    a1: int
    a2: int
    order: int = 1      # 1, 2, 3, 4 (aromático)
    stereo: str = ""    # "", "wedge", "dash", "wavy"


# Definición geométrica de grupos rápidos (relativos al punto de anclaje)
GRUPOS_RAPIDOS: dict[str, list[tuple[str, float, float, list[tuple[int, int, int]]]]] = {
    "-OH": [("O", 0, 0, [])],
    "-NH2": [("N", 0, 0, [])],
    "-SH": [("S", 0, 0, [])],
    "-F": [("F", 0, 0, [])],
    "-Cl": [("Cl", 0, 0, [])],
    "-Br": [("Br", 0, 0, [])],
    "-I": [("I", 0, 0, [])],
    "-COOH": [("C", 0, 0, []), ("O", 0.0, -48, [(0, 1, 2)]), ("O", 44, 24, [(0, 2, 1)])],
    "-CHO": [("C", 0, 0, []), ("O", 0, -48, [(0, 1, 2)])],
    "-CN": [("C", 0, 0, []), ("N", 50, 0, [(0, 1, 3)])],
    "-NO2": [("N", 0, 0, []), ("O", 0, -48, [(0, 1, 2)]), ("O", 44, 24, [(0, 2, 1)])],
    "-OCH3": [("O", 0, 0, []), ("C", 46, -24, [(0, 1, 1)])],
    "-SO3H": [("S", 0, 0, []), ("O", 0, -48, [(0, 1, 2)]), ("O", 0, 48, [(0, 2, 2)]), ("O", 48, 0, [(0, 3, 1)])],
    "Me": [("C", 0, 0, [])],
    "Et": [("C", 0, 0, []), ("C", 46, -26, [(0, 1, 1)])],
    "t-Bu": [("C", 0, 0, []), ("C", 0, -48, [(0, 1, 1)]), ("C", 44, 24, [(0, 2, 1)]), ("C", -44, 24, [(0, 3, 1)])],
    "Ac": [("C", 0, 0, []), ("O", 0, -48, [(0, 1, 2)]), ("C", 46, 22, [(0, 2, 1)])],
}


class ChemCanvas(QWidget):
    """Lienzo interactivo 2D para dibujar y editar moléculas orgánicas en tiempo real."""

    molChanged = Signal()
    statusMessage = Signal(str)

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setMinimumSize(460, 320)
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.StrongFocus)

        self.atoms: list[AtomItem] = []
        self.bonds: list[BondItem] = []
        self._next_atom_id = 1
        self._next_bond_id = 1
        self._undo_stack: list[tuple[list[AtomItem], list[BondItem]]] = []
        self._redo_stack: list[tuple[list[AtomItem], list[BondItem]]] = []

        # Estado de herramientas
        self.tool: str = "draw"          # select, draw, erase, move_mol, ring, group, charge+, charge-, radical
        self.active_element: str = "C"
        self.active_bond_order: int = 1
        self.active_bond_stereo: str = ""
        self.active_ring: str = "benzene"
        self.active_group: str = "-OH"

        # Vista y tema
        self.zoom: float = 1.0
        self.pan_x: float = 0.0
        self.pan_y: float = 0.0
        self.show_grid: bool = True
        self.show_all_h: bool = False
        self.tema: dict[str, Any] = {
            "canvas": "#122120", "grid": "#213c39", "bond": "#e6f2ef",
            "accent": "#10b981", "dark": True, "text": "#ecfdf5", "muted": "#94b5b0",
        }
        self.bg_pixmap: Optional[QPixmap] = None
        self.bg_opacity: float = 0.25

        # Interacción de ratón
        self._hover_atom: Optional[int] = None
        self._hover_bond: Optional[int] = None
        self._drag_atom: Optional[int] = None
        self._drag_mode: str = ""        # "move_atom", "bond_preview", "move_mol", "pan"
        self._last_mouse: QPointF = QPointF()
        self._cursor_world: QPointF = QPointF()
        self._selected_atom: Optional[int] = None
        self._drag_snapshot_saved = False

        # Fórmula flotante
        self._badge_text: str = "C₁₀H₁₄O · 150.22 g/mol"

    # ---------------- Gestión de estado e historial ----------------
    def _push_undo(self) -> None:
        self._undo_stack.append((copy.deepcopy(self.atoms), copy.deepcopy(self.bonds)))
        if len(self._undo_stack) > 60:
            self._undo_stack.pop(0)
        self._redo_stack.clear()

    def undo(self) -> None:
        if not self._undo_stack:
            return
        self._redo_stack.append((copy.deepcopy(self.atoms), copy.deepcopy(self.bonds)))
        self.atoms, self.bonds = self._undo_stack.pop()
        self.update()
        self.molChanged.emit()

    def redo(self) -> None:
        if not self._redo_stack:
            return
        self._undo_stack.append((copy.deepcopy(self.atoms), copy.deepcopy(self.bonds)))
        self.atoms, self.bonds = self._redo_stack.pop()
        self.update()
        self.molChanged.emit()

    def clear_canvas(self) -> None:
        if self.atoms or self.bonds:
            self._push_undo()
        self.atoms = []
        self.bonds = []
        self._selected_atom = None
        self.update()
        self.molChanged.emit()

    def set_badge(self, text: str) -> None:
        self._badge_text = text
        self.update()

    def set_theme(self, tema: dict[str, Any]) -> None:
        self.tema = tema
        self.update()

    def set_background_image(self, path: Optional[str], opacity: float = 0.25) -> None:
        if path:
            pix = QPixmap(path)
            self.bg_pixmap = pix if not pix.isNull() else None
        else:
            self.bg_pixmap = None
        self.bg_opacity = max(0.0, min(1.0, opacity))
        self.update()

    # ---------------- Conversión coordenadas ----------------
    def _to_world(self, pos: QPointF) -> QPointF:
        cx, cy = self.width() / 2.0, self.height() / 2.0
        return QPointF((pos.x() - cx - self.pan_x) / self.zoom, (pos.y() - cy - self.pan_y) / self.zoom)

    def _to_screen(self, x: float, y: float) -> QPointF:
        cx, cy = self.width() / 2.0, self.height() / 2.0
        return QPointF(cx + self.pan_x + x * self.zoom, cy + self.pan_y + y * self.zoom)

    def _atom_by_id(self, aid: int) -> Optional[AtomItem]:
        for a in self.atoms:
            if a.id == aid:
                return a
        return None

    def _find_atom_at(self, wx: float, wy: float, tol: float = 18.0) -> Optional[AtomItem]:
        tol_w = tol / max(self.zoom, 0.3)
        mejor = None
        mejor_d = tol_w
        for a in self.atoms:
            d = math.hypot(a.x - wx, a.y - wy)
            if d < mejor_d:
                mejor_d = d
                mejor = a
        return mejor

    def _find_bond_at(self, wx: float, wy: float, tol: float = 11.0) -> Optional[BondItem]:
        tol_w = tol / max(self.zoom, 0.3)
        mejor = None
        mejor_d = tol_w
        for b in self.bonds:
            a1, a2 = self._atom_by_id(b.a1), self._atom_by_id(b.a2)
            if not a1 or not a2:
                continue
            dx, dy = a2.x - a1.x, a2.y - a1.y
            l2 = dx * dx + dy * dy
            if l2 == 0:
                continue
            t = max(0.0, min(1.0, ((wx - a1.x) * dx + (wy - a1.y) * dy) / l2))
            px, py = a1.x + t * dx, a1.y + t * dy
            d = math.hypot(wx - px, wy - py)
            if d < mejor_d:
                mejor_d = d
                mejor = b
        return mejor

    def _bond_between(self, id1: int, id2: int) -> Optional[BondItem]:
        for b in self.bonds:
            if (b.a1 == id1 and b.a2 == id2) or (b.a1 == id2 and b.a2 == id1):
                return b
        return None

    # ---------------- Transformaciones ----------------
    def center_view(self) -> None:
        if not self.atoms:
            self.pan_x = 0.0
            self.pan_y = 0.0
            self.zoom = 1.0
            self.update()
            return
        xs = [a.x for a in self.atoms]
        ys = [a.y for a in self.atoms]
        mx, my = (min(xs) + max(xs)) / 2.0, (min(ys) + max(ys)) / 2.0
        for a in self.atoms:
            a.x -= mx
            a.y -= my
        span_x = max(max(xs) - min(xs), 80.0)
        span_y = max(max(ys) - min(ys), 80.0)
        fit_z = min((self.width() * 0.68) / span_x, (self.height() * 0.66) / span_y)
        self.zoom = max(0.55, min(1.85, fit_z))
        self.pan_x = 0.0
        self.pan_y = 0.0
        self.update()

    def rotate_molecule(self, degrees: float = 30.0) -> None:
        if not self.atoms:
            return
        self._push_undo()
        rad = math.radians(degrees)
        cx = sum(a.x for a in self.atoms) / len(self.atoms)
        cy = sum(a.y for a in self.atoms) / len(self.atoms)
        c, s = math.cos(rad), math.sin(rad)
        for a in self.atoms:
            dx, dy = a.x - cx, a.y - cy
            a.x = cx + dx * c - dy * s
            a.y = cy + dx * s + dy * c
        self.update()
        self.molChanged.emit()

    def mirror_molecule(self, horizontal: bool = True) -> None:
        if not self.atoms:
            return
        self._push_undo()
        cx = sum(a.x for a in self.atoms) / len(self.atoms)
        cy = sum(a.y for a in self.atoms) / len(self.atoms)
        for a in self.atoms:
            if horizontal:
                a.x = 2 * cx - a.x
            else:
                a.y = 2 * cy - a.y
        self.update()
        self.molChanged.emit()

    def adjust_zoom(self, factor: float) -> None:
        self.zoom = max(0.35, min(3.2, self.zoom * factor))
        self.update()

    # ---------------- Creación de átomos, enlaces, anillos y grupos ----------------
    def _add_atom(self, symbol: str, x: float, y: float, charge: int = 0, explicit_h: int = 0) -> AtomItem:
        a = AtomItem(id=self._next_atom_id, symbol=symbol, x=x, y=y, charge=charge, explicit_h=explicit_h)
        self._next_atom_id += 1
        self.atoms.append(a)
        return a

    def _add_bond(self, a1: int, a2: int, order: int = 1, stereo: str = "") -> BondItem:
        existing = self._bond_between(a1, a2)
        if existing:
            existing.order = order
            existing.stereo = stereo
            return existing
        b = BondItem(id=self._next_bond_id, a1=a1, a2=a2, order=order, stereo=stereo)
        self._next_bond_id += 1
        self.bonds.append(b)
        return b

    def _stamp_ring(self, wx: float, wy: float, anchor: Optional[AtomItem] = None) -> None:
        self._push_undo()
        ring = self.active_ring
        r_len = 52.0
        if ring == "naphthalene":
            # Dos anillos fusionados de 6 miembros aromáticos
            ids = []
            for i in range(6):
                ang = math.radians(i * 60 - 90)
                ids.append(self._add_atom("C", wx + r_len * math.cos(ang), wy + r_len * math.sin(ang)).id)
            for i in range(6):
                self._add_bond(ids[i], ids[(i + 1) % 6], order=4)
            cx2 = wx + r_len * math.sqrt(3)
            right_ids = [ids[1], ids[2]]
            extra = []
            for ang_deg in (90, 30, -30, -90):
                ang = math.radians(ang_deg)
                extra.append(self._add_atom("C", cx2 + r_len * math.cos(ang), wy + r_len * math.sin(ang)).id)
            self._add_bond(ids[2], extra[0], order=4)
            self._add_bond(extra[0], extra[1], order=4)
            self._add_bond(extra[1], extra[2], order=4)
            self._add_bond(extra[2], extra[3], order=4)
            self._add_bond(extra[3], ids[1], order=4)
            if anchor is not None:
                self._add_bond(anchor.id, ids[4], order=1)
            self.update()
            self.molChanged.emit()
            return

        mapa = {
            "cyclopropane": (3, ["C"] * 3, False),
            "cyclobutane": (4, ["C"] * 4, False),
            "cyclopentane": (5, ["C"] * 5, False),
            "cyclohexane": (6, ["C"] * 6, False),
            "cycloheptane": (7, ["C"] * 7, False),
            "benzene": (6, ["C"] * 6, True),
            "pyridine": (6, ["N", "C", "C", "C", "C", "C"], True),
            "pyrrole": (5, ["N", "C", "C", "C", "C"], True),
            "furan": (5, ["O", "C", "C", "C", "C"], True),
            "thiophene": (5, ["S", "C", "C", "C", "C"], True),
        }
        n, symbols, aromatic = mapa.get(ring, (6, ["C"] * 6, True))
        radius = r_len / (2 * math.sin(math.pi / n))
        cx, cy = (wx + radius, wy) if anchor is not None else (wx, wy)
        ids = []
        for i in range(n):
            if anchor is not None and i == 0 and symbols[0] == "C":
                ids.append(anchor.id)
                continue
            ang = math.radians((360.0 / n) * i + (180.0 if anchor is not None else -90.0))
            ex_h = 1 if (ring == "pyrrole" and i == 0) else 0
            ids.append(self._add_atom(symbols[i], cx + radius * math.cos(ang), cy + radius * math.sin(ang), explicit_h=ex_h).id)
        for i in range(n):
            self._add_bond(ids[i], ids[(i + 1) % n], order=4 if aromatic else 1)
        if anchor is not None and ids[0] != anchor.id:
            self._add_bond(anchor.id, ids[0], order=1)
        self.update()
        self.molChanged.emit()

    def _stamp_group(self, wx: float, wy: float, anchor: Optional[AtomItem] = None) -> None:
        self._push_undo()
        if self.active_group == "Ph":
            self.active_ring = "benzene"
            self._stamp_ring(wx, wy, anchor=anchor)
            return
        spec = GRUPOS_RAPIDOS.get(self.active_group, [("O", 0, 0, [])])
        ox, oy = (anchor.x + 54, anchor.y - 24) if anchor else (wx, wy)
        created = []
        for sym, dx, dy, _ in spec:
            created.append(self._add_atom(sym, ox + dx, oy + dy))
        for _, _, _, rels in spec:
            for i1, i2, order in rels:
                self._add_bond(created[i1].id, created[i2].id, order=order)
        if anchor and created:
            self._add_bond(anchor.id, created[0].id, order=1)
        self.update()
        self.molChanged.emit()

    # ---------------- Conversión a/desde RDKit ----------------
    def to_rdkit_mol(self) -> Optional[Chem.Mol]:
        if not self.atoms:
            return None
        rw = Chem.RWMol()
        id_to_idx: dict[int, int] = {}
        for a in self.atoms:
            at = Chem.Atom(a.symbol)
            if a.charge:
                at.SetFormalCharge(a.charge)
            if a.radical:
                at.SetNumRadicalElectrons(a.radical)
            if a.explicit_h:
                at.SetNumExplicitHs(a.explicit_h)
            idx = rw.AddAtom(at)
            id_to_idx[a.id] = idx
        btype_map = {
            1: Chem.BondType.SINGLE,
            2: Chem.BondType.DOUBLE,
            3: Chem.BondType.TRIPLE,
            4: Chem.BondType.AROMATIC,
        }
        for b in self.bonds:
            if b.a1 in id_to_idx and b.a2 in id_to_idx and b.a1 != b.a2:
                i1, i2 = id_to_idx[b.a1], id_to_idx[b.a2]
                if rw.GetBondBetweenAtoms(i1, i2) is None:
                    rw.AddBond(i1, i2, btype_map.get(b.order, Chem.BondType.SINGLE))
        mol = rw.GetMol()
        conf = Chem.Conformer(mol.GetNumAtoms())
        for a in self.atoms:
            conf.SetAtomPosition(id_to_idx[a.id], (a.x / 52.0, -a.y / 52.0, 0.0))
        mol.AddConformer(conf, assignId=True)
        return mol

    def load_from_rdkit_mol(self, mol: Chem.Mol, push_undo: bool = True) -> None:
        if mol is None:
            return
        if push_undo and self.atoms:
            self._push_undo()
        copia = Chem.Mol(mol)
        if copia.GetNumConformers() == 0:
            AllChem.Compute2DCoords(copia)
        conf = copia.GetConformer()
        self.atoms = []
        self.bonds = []
        self._next_atom_id = 1
        self._next_bond_id = 1
        escala = 54.0
        idx_map: dict[int, int] = {}
        for a in copia.GetAtoms():
            pos = conf.GetAtomPosition(a.GetIdx())
            ai = self._add_atom(a.GetSymbol(), pos.x * escala, -pos.y * escala, a.GetFormalCharge())
            ai.radical = a.GetNumRadicalElectrons()
            idx_map[a.GetIdx()] = ai.id
        for b in copia.GetBonds():
            bt = b.GetBondType()
            order = 4 if bt == Chem.BondType.AROMATIC or b.GetIsAromatic() else (
                3 if bt == Chem.BondType.TRIPLE else (2 if bt == Chem.BondType.DOUBLE else 1)
            )
            self._add_bond(idx_map[b.GetBeginAtomIdx()], idx_map[b.GetEndAtomIdx()], order=order)
        self.center_view()
        self.molChanged.emit()

    def load_from_smiles(self, smiles: str) -> bool:
        mol = Chem.MolFromSmiles(smiles)
        if mol is None:
            self.statusMessage.emit("No se pudo interpretar el SMILES.")
            return False
        AllChem.Compute2DCoords(mol)
        self.load_from_rdkit_mol(mol)
        return True

    def clean_2d_rdkit(self) -> None:
        mol = self.to_rdkit_mol()
        if mol is None:
            return
        try:
            Chem.SanitizeMol(mol)
            AllChem.Compute2DCoords(mol)
            self.load_from_rdkit_mol(mol)
            self.statusMessage.emit("Estructura ordenada en 2D con RDKit.")
        except Exception as exc:
            self.statusMessage.emit(f"No se pudo reordenar: {exc}")

    # ---------------- Exportación ----------------
    def export_png(self, ruta: str) -> bool:
        pix = QPixmap(self.size() * 2)
        pix.setDevicePixelRatio(2.0)
        self.render(pix)
        return pix.save(ruta, "PNG")

    def export_svg(self, ruta: str) -> bool:
        if not TIENE_SVG:
            return False
        gen = QSvgGenerator()
        gen.setFileName(ruta)
        gen.setSize(self.size())
        gen.setViewBox(QRectF(0, 0, self.width(), self.height()))
        gen.setTitle("LQO - Estructura Química")
        painter = QPainter(gen)
        self._paint_scene(painter, draw_ui_overlay=False)
        painter.end()
        return True

    # ---------------- Serialización .lqo ----------------
    def to_dict(self) -> dict[str, Any]:
        return {
            "atoms": [a.__dict__ for a in self.atoms],
            "bonds": [b.__dict__ for b in self.bonds],
        }

    def load_dict(self, data: dict[str, Any]) -> None:
        self._push_undo()
        self.atoms = [AtomItem(**a) for a in data.get("atoms", [])]
        self.bonds = [BondItem(**b) for b in data.get("bonds", [])]
        self._next_atom_id = max([a.id for a in self.atoms], default=0) + 1
        self._next_bond_id = max([b.id for b in self.bonds], default=0) + 1
        self.center_view()
        self.molChanged.emit()

    # ---------------- Hidrógenos implícitos ----------------
    def _implicit_h_count(self, atom: AtomItem) -> int:
        if atom.symbol == "H":
            return 0
        val = VALENCIAS_NEUTRAS.get(atom.symbol, 0)
        if val == 0:
            return 0
        bond_sum = 0.0
        for b in self.bonds:
            if b.a1 == atom.id or b.a2 == atom.id:
                bond_sum += 1.5 if b.order == 4 else float(b.order)
        # En anillos aromáticos de 6 carbonos el aporte es 3 -> 1 H implícito
        if atom.symbol == "C" and any((b.a1 == atom.id or b.a2 == atom.id) and b.order == 4 for b in self.bonds):
            used = round(bond_sum)
        else:
            used = int(round(bond_sum))
        target = val + (atom.charge if atom.symbol in ("N", "P") else -abs(atom.charge) if atom.charge else 0)
        if atom.symbol == "C":
            target = 4 - abs(atom.charge)
        if atom.symbol == "O":
            target = 2 + atom.charge
        return max(0, target - used - atom.radical)

    # ---------------- Eventos de ratón y teclado ----------------
    def wheelEvent(self, event) -> None:
        factor = 1.12 if event.angleDelta().y() > 0 else 1 / 1.12
        self.adjust_zoom(factor)

    def keyPressEvent(self, event) -> None:
        if event.key() == Qt.Key_Delete and self._selected_atom is not None:
            self._delete_atom(self._selected_atom)
            self._selected_atom = None

    def _delete_atom(self, aid: int) -> None:
        self._push_undo()
        self.atoms = [a for a in self.atoms if a.id != aid]
        self.bonds = [b for b in self.bonds if b.a1 != aid and b.a2 != aid]
        self.update()
        self.molChanged.emit()

    def _delete_bond(self, bid: int) -> None:
        self._push_undo()
        self.bonds = [b for b in self.bonds if b.id != bid]
        self.update()
        self.molChanged.emit()

    def mousePressEvent(self, event) -> None:
        self.setFocus()
        w = self._to_world(event.position())
        self._last_mouse = event.position()
        self._cursor_world = w
        self._drag_snapshot_saved = False

        if event.button() == Qt.MiddleButton or event.button() == Qt.RightButton:
            self._drag_mode = "pan"
            return

        atom = self._find_atom_at(w.x(), w.y())
        bond = self._find_bond_at(w.x(), w.y()) if atom is None else None

        if self.tool == "erase":
            if atom:
                self._delete_atom(atom.id)
            elif bond:
                self._delete_bond(bond.id)
            return

        if self.tool == "move_mol":
            self._drag_mode = "move_mol"
            return

        if self.tool in ("charge+", "charge-", "radical"):
            if atom:
                self._push_undo()
                if self.tool == "charge+":
                    atom.charge += 1
                elif self.tool == "charge-":
                    atom.charge -= 1
                else:
                    atom.radical = 0 if atom.radical else 1
                self.update()
                self.molChanged.emit()
            return

        if self.tool == "ring":
            self._stamp_ring(atom.x if atom else w.x(), atom.y if atom else w.y(), anchor=atom)
            return

        if self.tool == "group":
            self._stamp_group(atom.x if atom else w.x(), atom.y if atom else w.y(), anchor=atom)
            return

        if self.tool == "select":
            if atom:
                self._selected_atom = atom.id
                self._drag_atom = atom.id
                self._drag_mode = "move_atom"
            else:
                self._selected_atom = None
                self._drag_mode = "pan"
            self.update()
            return

        # Herramienta de dibujo
        if atom:
            self._selected_atom = atom.id
            self._drag_atom = atom.id
            self._drag_mode = "bond_preview"
        elif bond:
            self._push_undo()
            if self.active_bond_stereo:
                bond.stereo = "" if bond.stereo == self.active_bond_stereo else self.active_bond_stereo
            elif bond.order != self.active_bond_order:
                bond.order = self.active_bond_order
                bond.stereo = ""
            else:
                bond.order = 1 if bond.order >= 3 else bond.order + 1
            self.update()
            self.molChanged.emit()
        else:
            self._push_undo()
            nuevo = self._add_atom(self.active_element, w.x(), w.y())
            self._selected_atom = nuevo.id
            self._drag_atom = nuevo.id
            self._drag_mode = "bond_preview"
            self.update()
            self.molChanged.emit()

    def mouseMoveEvent(self, event) -> None:
        w = self._to_world(event.position())
        self._cursor_world = w
        dx = event.position().x() - self._last_mouse.x()
        dy = event.position().y() - self._last_mouse.y()
        self._last_mouse = event.position()

        if self._drag_mode == "pan":
            self.pan_x += dx
            self.pan_y += dy
            self.update()
            return

        if self._drag_mode == "move_mol" and self.atoms:
            if not self._drag_snapshot_saved:
                self._push_undo()
                self._drag_snapshot_saved = True
            for a in self.atoms:
                a.x += dx / self.zoom
                a.y += dy / self.zoom
            self.update()
            return

        if self._drag_mode == "move_atom" and self._drag_atom is not None:
            a = self._atom_by_id(self._drag_atom)
            if a:
                if not self._drag_snapshot_saved:
                    self._push_undo()
                    self._drag_snapshot_saved = True
                a.x = w.x()
                a.y = w.y()
                self.update()
            return

        atom = self._find_atom_at(w.x(), w.y())
        bond = self._find_bond_at(w.x(), w.y()) if atom is None else None
        self._hover_atom = atom.id if atom else None
        self._hover_bond = bond.id if bond else None
        self.update()

    def mouseReleaseEvent(self, event) -> None:
        if self._drag_mode == "bond_preview" and self._drag_atom is not None:
            start = self._atom_by_id(self._drag_atom)
            w = self._to_world(event.position())
            if start:
                dist = math.hypot(w.x() - start.x, w.y() - start.y)
                if dist > 18:
                    target = self._find_atom_at(w.x(), w.y())
                    if target and target.id != start.id:
                        self._push_undo()
                        self._add_bond(start.id, target.id, self.active_bond_order, self.active_bond_stereo)
                    elif target is None:
                        self._push_undo()
                        ang = math.atan2(w.y() - start.y, w.x() - start.x)
                        nx = start.x + 54 * math.cos(ang)
                        ny = start.y + 54 * math.sin(ang)
                        nuevo = self._add_atom(self.active_element, nx, ny)
                        self._add_bond(start.id, nuevo.id, self.active_bond_order, self.active_bond_stereo)
                        self._selected_atom = nuevo.id
                    self.molChanged.emit()
                elif event.button() == Qt.LeftButton and self.active_element != start.symbol:
                    self._push_undo()
                    start.symbol = self.active_element
                    self.molChanged.emit()
        self._drag_mode = ""
        self._drag_atom = None
        self.update()

    # ---------------- Renderizado ----------------
    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setRenderHint(QPainter.TextAntialiasing)
        self._paint_scene(painter, draw_ui_overlay=True)
        painter.end()

    def _paint_scene(self, painter: QPainter, draw_ui_overlay: bool = True) -> None:
        rect = self.rect()
        bg_color = QColor(self.tema.get("canvas", "#122120"))
        painter.fillRect(rect, bg_color)

        if self.bg_pixmap and not self.bg_pixmap.isNull():
            painter.save()
            painter.setOpacity(self.bg_opacity)
            scaled = self.bg_pixmap.scaled(rect.size(), Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation)
            painter.drawPixmap((rect.width() - scaled.width()) // 2, (rect.height() - scaled.height()) // 2, scaled)
            painter.restore()

        # Cuadrícula suave
        if self.show_grid:
            step = max(18, int(32 * self.zoom))
            grid_pen = QPen(QColor(self.tema.get("grid", "#213c39")), 1)
            painter.setPen(grid_pen)
            ox = int((rect.width() / 2 + self.pan_x) % step)
            oy = int((rect.height() / 2 + self.pan_y) % step)
            for x in range(ox, rect.width(), step):
                painter.drawLine(x, 0, x, rect.height())
            for y in range(oy, rect.height(), step):
                painter.drawLine(0, y, rect.width(), y)

        bond_color = QColor(self.tema.get("bond", "#e6f2ef"))
        accent = QColor(self.tema.get("accent", "#10b981"))

        # Dibujar enlaces
        for b in self.bonds:
            a1, a2 = self._atom_by_id(b.a1), self._atom_by_id(b.a2)
            if not a1 or not a2:
                continue
            p1 = self._to_screen(a1.x, a1.y)
            p2 = self._to_screen(a2.x, a2.y)
            dx, dy = p2.x() - p1.x(), p2.y() - p1.y()
            dist = math.hypot(dx, dy)
            if dist < 1:
                continue
            ux, uy = dx / dist, dy / dist
            nx, ny = -uy, ux
            col = accent if (b.id == self._hover_bond and draw_ui_overlay) else bond_color
            width = max(1.8, 2.2 * self.zoom)

            if b.stereo == "wedge":
                poly = QPolygonF([
                    p1,
                    QPointF(p2.x() + nx * 6.0 * self.zoom, p2.y() + ny * 6.0 * self.zoom),
                    QPointF(p2.x() - nx * 6.0 * self.zoom, p2.y() - ny * 6.0 * self.zoom),
                ])
                painter.setBrush(QBrush(col))
                painter.setPen(Qt.NoPen)
                painter.drawPolygon(poly)
            elif b.stereo == "dash":
                painter.setPen(QPen(col, max(1.4, 1.8 * self.zoom)))
                pasos = 6
                for i in range(1, pasos + 1):
                    t = i / pasos
                    half = 5.5 * self.zoom * t
                    cx, cy = p1.x() + dx * t, p1.y() + dy * t
                    painter.drawLine(QPointF(cx + nx * half, cy + ny * half), QPointF(cx - nx * half, cy - ny * half))
            elif b.stereo == "wavy":
                path = QPainterPath(p1)
                pasos = 10
                for i in range(1, pasos + 1):
                    t = i / pasos
                    amp = (4.5 * self.zoom) * (1 if i % 2 else -1) * (0 if i == pasos else 1)
                    path.lineTo(p1.x() + dx * t + nx * amp, p1.y() + dy * t + ny * amp)
                painter.setBrush(Qt.NoBrush)
                painter.setPen(QPen(col, width))
                painter.drawPath(path)
            elif b.order == 2:
                off = 3.4 * self.zoom
                painter.setPen(QPen(col, width))
                painter.drawLine(QPointF(p1.x() + nx * off, p1.y() + ny * off), QPointF(p2.x() + nx * off, p2.y() + ny * off))
                painter.drawLine(QPointF(p1.x() - nx * off, p1.y() - ny * off), QPointF(p2.x() - nx * off, p2.y() - ny * off))
            elif b.order == 3:
                off = 4.6 * self.zoom
                painter.setPen(QPen(col, width * 0.9))
                painter.drawLine(p1, p2)
                painter.drawLine(QPointF(p1.x() + nx * off, p1.y() + ny * off), QPointF(p2.x() + nx * off, p2.y() + ny * off))
                painter.drawLine(QPointF(p1.x() - nx * off, p1.y() - ny * off), QPointF(p2.x() - nx * off, p2.y() - ny * off))
            elif b.order == 4:
                painter.setPen(QPen(col, width))
                painter.drawLine(p1, p2)
                # Orientar la línea punteada hacia el interior del anillo aromático
                nbr_pts = []
                for ob in self.bonds:
                    if ob.id != b.id and ob.order == 4:
                        if ob.a1 == a1.id or ob.a1 == a2.id:
                            oa = self._atom_by_id(ob.a2)
                            if oa:
                                nbr_pts.append(self._to_screen(oa.x, oa.y))
                        elif ob.a2 == a1.id or ob.a2 == a2.id:
                            oa = self._atom_by_id(ob.a1)
                            if oa:
                                nbr_pts.append(self._to_screen(oa.x, oa.y))
                side = 1.0
                if nbr_pts:
                    mid_x = (p1.x() + p2.x()) / 2.0
                    mid_y = (p1.y() + p2.y()) / 2.0
                    cx_n = sum(pt.x() for pt in nbr_pts) / len(nbr_pts)
                    cy_n = sum(pt.y() for pt in nbr_pts) / len(nbr_pts)
                    if (cx_n - mid_x) * nx + (cy_n - mid_y) * ny < 0:
                        side = -1.0
                dash_pen = QPen(col, width * 0.85, Qt.DashLine)
                painter.setPen(dash_pen)
                off = 4.6 * self.zoom * side
                s1 = QPointF(p1.x() + dx * 0.16 + nx * off, p1.y() + dy * 0.16 + ny * off)
                s2 = QPointF(p1.x() + dx * 0.84 + nx * off, p1.y() + dy * 0.84 + ny * off)
                painter.drawLine(s1, s2)
            else:
                painter.setPen(QPen(col, width, Qt.SolidLine, Qt.RoundCap))
                painter.drawLine(p1, p2)

        # Vista previa de enlace al arrastrar
        if draw_ui_overlay and self._drag_mode == "bond_preview" and self._drag_atom is not None:
            start = self._atom_by_id(self._drag_atom)
            if start:
                p1 = self._to_screen(start.x, start.y)
                p2 = self._to_screen(self._cursor_world.x(), self._cursor_world.y())
                painter.setPen(QPen(accent, 2.0, Qt.DashLine))
                painter.drawLine(p1, p2)

        # Dibujar átomos y etiquetas
        font = QFont("Segoe UI", max(9, int(13 * self.zoom)), QFont.Bold)
        small_font = QFont("Segoe UI", max(7, int(9.5 * self.zoom)), QFont.Bold)
        painter.setFont(font)
        fm = QFontMetricsF(font)
        oscuro = bool(self.tema.get("dark", True))

        for a in self.atoms:
            p = self._to_screen(a.x, a.y)
            grado = sum(1 for b in self.bonds if b.a1 == a.id or b.a2 == a.id)
            es_carbono_vertice = (a.symbol == "C" and grado > 0 and a.charge == 0 and a.radical == 0 and not self.show_all_h)

            if draw_ui_overlay and (a.id == self._hover_atom or a.id == self._selected_atom):
                painter.setBrush(QColor(accent.red(), accent.green(), accent.blue(), 65))
                painter.setPen(QPen(accent, 1.5))
                r = 14.0 * self.zoom
                painter.drawEllipse(p, r, r)

            if es_carbono_vertice:
                continue

            h_cnt = self._implicit_h_count(a) if a.symbol != "H" else 0
            texto = a.symbol
            if h_cnt == 1:
                texto += "H"
            elif h_cnt > 1:
                texto += "H" + str(h_cnt).translate(str.maketrans("0123456789", "₀₁₂₃₄₅₆₇₈₉"))

            tw = fm.horizontalAdvance(texto) + 8
            th = fm.height() + 2
            halo = QRectF(p.x() - tw / 2, p.y() - th / 2, tw, th)
            painter.setBrush(bg_color)
            painter.setPen(Qt.NoPen)
            painter.drawRoundedRect(halo, 5, 5)

            if a.symbol == "C":
                atom_col = QColor("#e6f2ef" if oscuro else "#111827")
            else:
                atom_col = QColor(COLORES_CPK.get(a.symbol, "#f8fafc" if oscuro else "#0f172a"))
            painter.setFont(font)
            painter.setPen(atom_col)
            painter.drawText(halo, Qt.AlignCenter, texto)

            if a.charge != 0:
                signo = "+" if a.charge > 0 else "−"
                carga_txt = f"{abs(a.charge) if abs(a.charge) > 1 else ''}{signo}"
                painter.setFont(small_font)
                painter.setPen(QColor("#facc15" if a.charge > 0 else "#38bdf8"))
                painter.drawText(QPointF(p.x() + tw / 2 - 2, p.y() - th / 3), carga_txt)

            if a.radical:
                painter.setBrush(QColor("#fb923c"))
                painter.setPen(Qt.NoPen)
                painter.drawEllipse(QPointF(p.x() + tw / 2 + 1, p.y() + 2), 3.0 * self.zoom, 3.0 * self.zoom)

        # Insignia flotante inferior derecha con fórmula y masa molar
        if draw_ui_overlay and self._badge_text:
            badge_font = QFont("Consolas", 10, QFont.Bold)
            painter.setFont(badge_font)
            bfm = QFontMetricsF(badge_font)
            bw = bfm.horizontalAdvance(self._badge_text) + 22
            bh = 28
            brect = QRectF(rect.width() - bw - 14, rect.height() - bh - 12, bw, bh)
            painter.setBrush(QColor(10, 18, 17, 210) if oscuro else QColor(255, 255, 255, 230))
            painter.setPen(QPen(accent, 1.2))
            painter.drawRoundedRect(brect, 10, 10)
            painter.setPen(QColor(self.tema.get("text", "#ecfdf5")))
            painter.drawText(brect, Qt.AlignCenter, self._badge_text)

        # Texto guía si el lienzo está vacío
        if draw_ui_overlay and not self.atoms:
            hint_font = QFont("Segoe UI", 12, QFont.Medium)
            painter.setFont(hint_font)
            painter.setPen(QColor(self.tema.get("muted", "#94b5b0")))
            painter.drawText(rect, Qt.AlignCenter, "Haz clic o arrastra aquí para dibujar · O elige un anillo o ejemplo a la izquierda")

# ==================== 4B. WIDGETS 3D, NEWMAN, MECANISMOS, SPLASH Y ESQUEMAS ====================

"""Widgets animados 2D/3D para LQO en PySide6 (Mecanismos, Vista 3D y Newman/Silla)."""
import math
from typing import Any, Optional
from PySide6.QtCore import QPointF, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import (
    QBrush, QColor, QFont, QFontMetricsF, QIcon, QLinearGradient,
    QPainter, QPainterPath, QPen, QPixmap, QPolygonF, QRadialGradient,
)
from PySide6.QtWidgets import QDialog, QWidget
from rdkit import Chem
from rdkit.Chem import AllChem, Descriptors, rdMolDescriptors


RADIOS_VDW: dict[str, float] = {
    "H": 0.24, "C": 0.42, "N": 0.40, "O": 0.38, "F": 0.35,
    "Cl": 0.48, "Br": 0.54, "I": 0.60, "S": 0.50, "P": 0.49,
    "B": 0.40, "Si": 0.52,
}

COLORES_3D: dict[str, str] = {
    "H": "#e2e8f0", "C": "#475569", "N": "#3b82f6", "O": "#ef4444",
    "F": "#4ade80", "Cl": "#22c55e", "Br": "#b45309", "I": "#9333ea",
    "S": "#eab308", "P": "#f97316", "B": "#f472b6", "Si": "#d97706",
    "Li": "#a78bfa", "Mg": "#14b8a6",
}


class MechanismWidget(QWidget):
    """Lienzo animado que dibuja cada paso de un mecanismo con electrones y flechas curvas."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setMinimumHeight(235)
        self.step_data: dict[str, Any] = {}
        self.tema: dict[str, Any] = {"canvas": "#0d1a19", "bond": "#e6f2ef", "text": "#ecfdf5", "muted": "#94b5b0", "accent": "#10b981", "dark": True}
        self._phase: float = 0.0
        self._timer = QTimer(self)
        self._timer.setInterval(45)
        self._timer.timeout.connect(self._tick)
        self._timer.start()

    def set_theme(self, tema: dict[str, Any]) -> None:
        self.tema = tema
        self.update()

    def set_step(self, step: dict[str, Any]) -> None:
        self.step_data = step or {}
        self._phase = 0.0
        self.update()

    def _tick(self) -> None:
        if self.isVisible():
            self._phase = (self._phase + 0.025) % 1.0
            self.update()

    def _pt(self, x: float, y: float, r: QRectF) -> QPointF:
        return QPointF(r.left() + r.width() * (x / 100.0), r.top() + r.height() * (y / 100.0))

    def _bezier_pt(self, p0: QPointF, p1: QPointF, p2: QPointF, t: float) -> QPointF:
        u = 1.0 - t
        return QPointF(
            u * u * p0.x() + 2 * u * t * p1.x() + t * t * p2.x(),
            u * u * p0.y() + 2 * u * t * p1.y() + t * t * p2.y(),
        )

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.TextAntialiasing)

        rect = self.rect()
        bg = QColor(self.tema.get("canvas", "#0d1a19"))
        border = QColor(self.tema.get("border", "#284945"))
        p.fillRect(rect, bg)
        p.setPen(QPen(border, 1))
        p.drawRoundedRect(rect.adjusted(1, 1, -1, -1), 10, 10)

        area = QRectF(18, 18, max(80, rect.width() - 36), max(80, rect.height() - 36))
        if not self.step_data:
            p.setPen(QColor(self.tema.get("muted", "#94b5b0")))
            p.drawText(rect, Qt.AlignCenter, "Selecciona un mecanismo para ver la animación.")
            p.end()
            return

        nodes = {n["id"]: n for n in self.step_data.get("nodos", [])}
        bond_col = QColor(self.tema.get("bond", "#e6f2ef"))
        dark = bool(self.tema.get("dark", True))

        # 1. Enlaces (simples, dobles, triples o parciales punteados)
        for en in self.step_data.get("enlaces", []):
            n1 = nodes.get(en.get("a"))
            n2 = nodes.get(en.get("b"))
            if not n1 or not n2:
                continue
            p1 = self._pt(n1["x"], n1["y"], area)
            p2 = self._pt(n2["x"], n2["y"], area)
            dx, dy = p2.x() - p1.x(), p2.y() - p1.y()
            d = math.hypot(dx, dy) or 1.0
            nx, ny = -dy / d, dx / d
            order = int(en.get("order", 1))
            if order == 0:
                p.setPen(QPen(QColor("#facc15"), 2.2, Qt.DashLine))
                p.drawLine(p1, p2)
            elif order == 2:
                p.setPen(QPen(bond_col, 2.3))
                off = 3.2
                p.drawLine(QPointF(p1.x() + nx * off, p1.y() + ny * off), QPointF(p2.x() + nx * off, p2.y() + ny * off))
                p.drawLine(QPointF(p1.x() - nx * off, p1.y() - ny * off), QPointF(p2.x() - nx * off, p2.y() - ny * off))
            elif order == 3:
                p.setPen(QPen(bond_col, 2.0))
                off = 4.2
                p.drawLine(p1, p2)
                p.drawLine(QPointF(p1.x() + nx * off, p1.y() + ny * off), QPointF(p2.x() + nx * off, p2.y() + ny * off))
                p.drawLine(QPointF(p1.x() - nx * off, p1.y() - ny * off), QPointF(p2.x() - nx * off, p2.y() - ny * off))
            else:
                p.setPen(QPen(bond_col, 2.5, Qt.SolidLine, Qt.RoundCap))
                p.drawLine(p1, p2)

        # 2. Flechas curvas de electrones animadas (2 e⁻ punta completa, 1 e⁻ media punta / anzuelo)
        for fl in self.step_data.get("flechas", []):
            p0 = self._pt(fl["from"][0], fl["from"][1], area)
            pc = self._pt(fl["ctrl"][0], fl["ctrl"][1], area)
            p2 = self._pt(fl["to"][0], fl["to"][1], area)
            col = QColor(fl.get("color", "#38bdf8"))
            is_one_e = int(fl.get("e", 2)) == 1

            # Trazo guía suave
            guide = QPainterPath(p0)
            guide.quadTo(pc, p2)
            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(QColor(col.red(), col.green(), col.blue(), 80), 2.0, Qt.DashLine))
            p.drawPath(guide)

            # Trazo animado hasta t_end
            t_end = min(1.0, 0.28 + 0.72 * self._phase)
            anim_path = QPainterPath(p0)
            steps = 22
            prev = p0
            for i in range(1, steps + 1):
                tt = t_end * (i / steps)
                cur = self._bezier_pt(p0, pc, p2, tt)
                anim_path.lineTo(cur)
                if i == steps - 1:
                    prev = cur
            p.setPen(QPen(col, 2.6, Qt.SolidLine, Qt.RoundCap))
            p.drawPath(anim_path)

            # Cabeza de flecha en la punta actual
            tip = self._bezier_pt(p0, pc, p2, t_end)
            ang = math.atan2(tip.y() - prev.y(), tip.x() - prev.x())
            head_len = 9.5
            p.setBrush(col)
            p.setPen(QPen(col, 2.0))
            if is_one_e:
                # Media punta (anzuelo / 1 electrón)
                wing = QPointF(tip.x() - head_len * math.cos(ang - 0.55), tip.y() - head_len * math.sin(ang - 0.55))
                p.drawLine(tip, wing)
            else:
                # Punta completa (2 electrones)
                w1 = QPointF(tip.x() - head_len * math.cos(ang - 0.45), tip.y() - head_len * math.sin(ang - 0.45))
                w2 = QPointF(tip.x() - head_len * math.cos(ang + 0.45), tip.y() - head_len * math.sin(ang + 0.45))
                p.drawPolygon(QPolygonF([tip, w1, w2]))

            # Electrón(es) brillante(s) viajando por la flecha
            glow_pt = self._bezier_pt(p0, pc, p2, self._phase)
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(col.red(), col.green(), col.blue(), 110))
            p.drawEllipse(glow_pt, 6.5, 6.5)
            p.setBrush(QColor("#ffffff"))
            p.drawEllipse(glow_pt, 2.8, 2.8)

        # 3. Nodos (átomos, grupos, cargas, pares libres y radicales)
        font = QFont("Segoe UI", 11, QFont.Bold)
        sfont = QFont("Segoe UI", 8, QFont.Bold)
        p.setFont(font)
        fm = QFontMetricsF(font)
        for n in self.step_data.get("nodos", []):
            pt = self._pt(n["x"], n["y"], area)
            label = str(n.get("label", ""))
            tw = fm.horizontalAdvance(label) + 12
            th = fm.height() + 4
            box = QRectF(pt.x() - tw / 2, pt.y() - th / 2, tw, th)
            p.setBrush(bg)
            p.setPen(Qt.NoPen)
            p.drawRoundedRect(box, 6, 6)

            col_hex = n.get("color")
            if col_hex:
                acol = QColor(col_hex)
            else:
                acol = QColor("#e6f2ef" if dark else "#0f172a")
            p.setFont(font)
            p.setPen(acol)
            p.drawText(box, Qt.AlignCenter, label)

            # Carga formal / parcial
            chg = n.get("charge")
            if chg:
                p.setFont(sfont)
                p.setPen(QColor("#facc15" if "+" in chg else "#38bdf8"))
                p.drawText(QPointF(box.right() - 2, box.top() + 5), chg)

            # Pares libres (••)
            lp = str(n.get("lp", ""))
            if lp:
                p.setBrush(QColor("#38bdf8"))
                p.setPen(Qt.NoPen)
                for side in lp.split(","):
                    side = side.strip()
                    if side == "top":
                        p.drawEllipse(QPointF(pt.x() - 3.5, box.top() - 4), 2.1, 2.1)
                        p.drawEllipse(QPointF(pt.x() + 3.5, box.top() - 4), 2.1, 2.1)
                    elif side == "bottom":
                        p.drawEllipse(QPointF(pt.x() - 3.5, box.bottom() + 4), 2.1, 2.1)
                        p.drawEllipse(QPointF(pt.x() + 3.5, box.bottom() + 4), 2.1, 2.1)
                    elif side == "left":
                        p.drawEllipse(QPointF(box.left() - 4, pt.y() - 3.5), 2.1, 2.1)
                        p.drawEllipse(QPointF(box.left() - 4, pt.y() + 3.5), 2.1, 2.1)
                    elif side == "right":
                        p.drawEllipse(QPointF(box.right() + 4, pt.y() - 3.5), 2.1, 2.1)
                        p.drawEllipse(QPointF(box.right() + 4, pt.y() + 3.5), 2.1, 2.1)

            # Electrón desapareado (radical •)
            if n.get("rad"):
                p.setBrush(QColor("#fb923c"))
                p.setPen(Qt.NoPen)
                p.drawEllipse(QPointF(box.right() + 4, pt.y()), 3.2, 3.2)

        # Leyenda discreta de flechas en esquina inferior izquierda
        p.setFont(QFont("Segoe UI", 8))
        p.setPen(QColor(self.tema.get("muted", "#94b5b0")))
        p.drawText(QPointF(10, rect.height() - 8), "●● par libre   ▲ 2 e⁻ (flecha llena)   ¬ 1 e⁻ (anzuelo radical)")
        p.end()


class Molecule3DWidget(QWidget):
    """Vista 3D interactiva usando conformeros reales de RDKit (ETKDGv3 + MMFF) y sombreado 3D."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setMinimumHeight(250)
        self.atoms_3d: list[tuple[str, float, float, float]] = []
        self.bonds_3d: list[tuple[int, int, int]] = []
        self.yaw = 0.55
        self.pitch = 0.35
        self.zoom_3d = 1.0
        self.style_mode = "ball_stick"  # ball_stick | spheres | sticks
        self.show_h = True
        self.auto_rotate = True
        self._last_pos = QPointF()
        self._dragging = False
        self.tema: dict[str, Any] = {"canvas": "#0d1a19", "border": "#284945", "text": "#ecfdf5", "muted": "#94b5b0", "accent": "#10b981", "dark": True}

        self._timer = QTimer(self)
        self._timer.setInterval(40)
        self._timer.timeout.connect(self._spin_tick)
        self._timer.start()

    def set_theme(self, tema: dict[str, Any]) -> None:
        self.tema = tema
        self.update()

    def reset_view(self) -> None:
        self.yaw = 0.55
        self.pitch = 0.35
        self.zoom_3d = 1.0
        self.update()

    def _spin_tick(self) -> None:
        if self.auto_rotate and not self._dragging and self.isVisible() and self.atoms_3d:
            self.yaw += 0.018
            self.update()

    def set_molecule(self, mol: Optional[Chem.Mol]) -> None:
        self.atoms_3d = []
        self.bonds_3d = []
        if mol is None or mol.GetNumAtoms() == 0:
            self.update()
            return
        try:
            copia = Chem.Mol(mol)
            Chem.SanitizeMol(copia)
            mol_h = Chem.AddHs(copia)
            params = AllChem.ETKDGv3()
            params.randomSeed = 42
            ok = AllChem.EmbedMolecule(mol_h, params)
            if ok != 0:
                AllChem.EmbedMolecule(mol_h, useRandomCoords=True, randomSeed=42)
            try:
                AllChem.MMFFOptimizeMolecule(mol_h, maxIters=200)
            except Exception:
                pass
            conf = mol_h.GetConformer()
            pts = []
            for a in mol_h.GetAtoms():
                pos = conf.GetAtomPosition(a.GetIdx())
                pts.append((a.GetSymbol(), pos.x, pos.y, pos.z))
            cx = sum(p[1] for p in pts) / len(pts)
            cy = sum(p[2] for p in pts) / len(pts)
            cz = sum(p[3] for p in pts) / len(pts)
            self.atoms_3d = [(s, x - cx, y - cy, z - cz) for s, x, y, z in pts]
            for b in mol_h.GetBonds():
                bt = b.GetBondType()
                order = 3 if bt == Chem.BondType.TRIPLE else (2 if bt == Chem.BondType.DOUBLE else 1)
                self.bonds_3d.append((b.GetBeginAtomIdx(), b.GetEndAtomIdx(), order))
        except Exception:
            self.atoms_3d = []
            self.bonds_3d = []
        self.update()

    def _project(self, x: float, y: float, z: float, scale: float, cx: float, cy: float) -> tuple[float, float, float]:
        cyaw, syaw = math.cos(self.yaw), math.sin(self.yaw)
        cp, sp = math.cos(self.pitch), math.sin(self.pitch)
        x1 = x * cyaw + z * syaw
        z1 = -x * syaw + z * cyaw
        y2 = y * cp - z1 * sp
        z2 = y * sp + z1 * cp
        persp = 7.5 / (7.5 + z2 * 0.45)
        return cx + x1 * scale * persp, cy - y2 * scale * persp, z2

    def mousePressEvent(self, event) -> None:
        self._dragging = True
        self._last_pos = event.position()

    def mouseMoveEvent(self, event) -> None:
        if self._dragging:
            dx = event.position().x() - self._last_pos.x()
            dy = event.position().y() - self._last_pos.y()
            self._last_pos = event.position()
            self.yaw += dx * 0.012
            self.pitch += dy * 0.012
            self.update()

    def mouseReleaseEvent(self, event) -> None:
        self._dragging = False

    def wheelEvent(self, event) -> None:
        factor = 1.1 if event.angleDelta().y() > 0 else 1 / 1.1
        self.zoom_3d = max(0.45, min(2.6, self.zoom_3d * factor))
        self.update()

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        rect = self.rect()
        bg = QColor(self.tema.get("canvas", "#0d1a19"))
        p.fillRect(rect, bg)
        p.setPen(QPen(QColor(self.tema.get("border", "#284945")), 1))
        p.drawRoundedRect(rect.adjusted(1, 1, -1, -1), 10, 10)

        if not self.atoms_3d:
            p.setPen(QColor(self.tema.get("muted", "#94b5b0")))
            p.drawText(rect, Qt.AlignCenter, "Dibuja una estructura válida para generar su vista 3D (RDKit).")
            p.end()
            return

        max_r = max((math.hypot(x, y, z) for _, x, y, z in self.atoms_3d), default=1.0) or 1.0
        scale = (min(rect.width(), rect.height()) * 0.36 / max_r) * self.zoom_3d
        cx, cy = rect.width() / 2.0, rect.height() / 2.0

        projected = []
        for idx, (sym, x, y, z) in enumerate(self.atoms_3d):
            sx, sy, sz = self._project(x, y, z, scale, cx, cy)
            projected.append((idx, sym, sx, sy, sz))

        draw_items: list[tuple[float, str, Any]] = []
        for i1, i2, order in self.bonds_3d:
            s1, s2 = self.atoms_3d[i1][0], self.atoms_3d[i2][0]
            if not self.show_h and (s1 == "H" or s2 == "H"):
                continue
            p1, p2 = projected[i1], projected[i2]
            avg_z = (p1[4] + p2[4]) / 2.0
            if self.style_mode != "spheres":
                draw_items.append((avg_z, "bond", (p1, p2, order)))

        for idx, sym, sx, sy, sz in projected:
            if not self.show_h and sym == "H":
                continue
            draw_items.append((sz, "atom", (sym, sx, sy, sz)))

        # Orden Z: del fondo al frente
        draw_items.sort(key=lambda it: it[0], reverse=True)

        for _, kind, payload in draw_items:
            if kind == "bond":
                p1, p2, order = payload
                x1, y1 = p1[2], p1[3]
                x2, y2 = p2[2], p2[3]
                dx, dy = x2 - x1, y2 - y1
                d = math.hypot(dx, dy) or 1.0
                nx, ny = -dy / d, dx / d
                bcol = QColor("#cbd5e1" if bool(self.tema.get("dark", True)) else "#475569")
                pen_w = max(2.2, 4.5 * self.zoom_3d)
                p.setPen(QPen(bcol, pen_w, Qt.SolidLine, Qt.RoundCap))
                if order == 2:
                    off = 3.2 * self.zoom_3d
                    p.drawLine(QPointF(x1 + nx * off, y1 + ny * off), QPointF(x2 + nx * off, y2 + ny * off))
                    p.drawLine(QPointF(x1 - nx * off, y1 - ny * off), QPointF(x2 - nx * off, y2 - ny * off))
                elif order == 3:
                    off = 4.2 * self.zoom_3d
                    p.drawLine(QPointF(x1, y1), QPointF(x2, y2))
                    p.drawLine(QPointF(x1 + nx * off, y1 + ny * off), QPointF(x2 + nx * off, y2 + ny * off))
                    p.drawLine(QPointF(x1 - nx * off, y1 - ny * off), QPointF(x2 - nx * off, y2 - ny * off))
                else:
                    p.drawLine(QPointF(x1, y1), QPointF(x2, y2))
            else:
                sym, sx, sy, sz = payload
                base_r = RADIOS_VDW.get(sym, 0.42)
                if self.style_mode == "spheres":
                    rad = max(8.0, base_r * 1.45 * scale * 0.85)
                elif self.style_mode == "sticks":
                    rad = max(3.5, base_r * 0.30 * scale)
                else:
                    rad = max(5.5, base_r * 0.72 * scale)
                c_base = QColor(COLORES_3D.get(sym, "#94a3b8"))
                grad = QRadialGradient(sx - rad * 0.32, sy - rad * 0.32, rad * 1.25)
                grad.setColorAt(0.0, c_base.lighter(175))
                grad.setColorAt(0.55, c_base)
                grad.setColorAt(1.0, c_base.darker(190))
                p.setBrush(QBrush(grad))
                p.setPen(Qt.NoPen)
                p.drawEllipse(QPointF(sx, sy), rad, rad)

        p.setFont(QFont("Segoe UI", 8))
        p.setPen(QColor(self.tema.get("muted", "#94b5b0")))
        p.drawText(QPointF(10, rect.height() - 8), "Arrastra para rotar · Rueda para zoom (RDKit ETKDGv3 + MMFF)")
        p.end()


_NW_SUB = str.maketrans("0123456789", "₀₁₂₃₄₅₆₇₈₉")


def _format_newman_group(mol: Chem.Mol, start_idx: int, exclude_idx: int) -> str:
    """Devuelve una etiqueta corta y química del sustituyente unido al carbono de Newman."""
    a = mol.GetAtomWithIdx(start_idx)
    sym = a.GetSymbol()
    if sym == "H":
        return "H"
    if sym == "O":
        n_h = a.GetTotalNumHs()
        if n_h >= 1:
            return "OH"
        others = [nb for nb in a.GetNeighbors() if nb.GetIdx() != exclude_idx]
        if others and others[0].GetSymbol() == "C" and others[0].GetTotalNumHs() == 3:
            return "OCH₃"
        return "OR"
    if sym == "N":
        n_h = a.GetTotalNumHs()
        others = [nb for nb in a.GetNeighbors() if nb.GetIdx() != exclude_idx]
        if len(others) == 2 and all(nb.GetSymbol() == "O" for nb in others):
            return "NO₂"
        return "NH₂" if n_h == 2 else ("NHR" if n_h == 1 else "NR₂")
    if sym == "S":
        return "SH" if a.GetTotalNumHs() >= 1 else "SR"
    if sym in ("F", "Cl", "Br", "I"):
        return sym
    if sym == "C":
        if a.GetIsAromatic():
            # Contar si es fenilo sin sustituyentes
            ring_info = mol.GetRingInfo()
            for r in ring_info.AtomRings():
                if start_idx in r and len(r) == 6 and all(mol.GetAtomWithIdx(i).GetIsAromatic() for i in r):
                    ext = 0
                    for i in r:
                        for nb in mol.GetAtomWithIdx(i).GetNeighbors():
                            if nb.GetIdx() not in r and nb.GetSymbol() != "H":
                                ext += 1
                    return "Ph" if ext <= 1 else "Ar"
            return "Ar"
        others = [nb for nb in a.GetNeighbors() if nb.GetIdx() != exclude_idx]
        # Grupos carbonilo / nitrilo
        if any(nb.GetSymbol() == "O" and mol.GetBondBetweenAtoms(start_idx, nb.GetIdx()).GetBondType() == Chem.BondType.DOUBLE for nb in others):
            if any(nb.GetSymbol() == "O" and mol.GetBondBetweenAtoms(start_idx, nb.GetIdx()).GetBondType() == Chem.BondType.SINGLE for nb in others):
                return "COOH"
            if a.GetTotalNumHs() >= 1:
                return "CHO"
            return "COR"
        if any(nb.GetSymbol() == "N" and mol.GetBondBetweenAtoms(start_idx, nb.GetIdx()).GetBondType() == Chem.BondType.TRIPLE for nb in others):
            return "CN"
        # Alquilos pequeños (BFS limitado para etiqueta legible)
        visited = {exclude_idx, start_idx}
        stack = [start_idx]
        c_cnt = 1
        while stack and c_cnt < 10:
            cur = stack.pop()
            for nb in mol.GetAtomWithIdx(cur).GetNeighbors():
                nid = nb.GetIdx()
                if nid not in visited:
                    visited.add(nid)
                    if nb.GetSymbol() == "C":
                        c_cnt += 1
                        stack.append(nid)
        if not others:
            return "CH₃"
        if c_cnt == 2 and all(nb.GetSymbol() == "C" for nb in others):
            return "Et"
        if c_cnt == 3 and len(others) == 2 and all(nb.GetSymbol() == "C" for nb in others):
            return "i-Pr"
        if c_cnt == 4 and len(others) == 3 and all(nb.GetSymbol() == "C" for nb in others):
            return "t-Bu"
        if c_cnt == 1 and any(nb.GetSymbol() == "O" for nb in others):
            return "CH₂OH"
        if c_cnt <= 3:
            return f"C{c_cnt}H{2*c_cnt+1}".translate(_NW_SUB)
        return "R"
    return sym


def _extract_three_groups(mol: Chem.Mol, c_idx: int, other_idx: int) -> list[str]:
    atom = mol.GetAtomWithIdx(c_idx)
    groups = [_format_newman_group(mol, nb.GetIdx(), c_idx) for nb in atom.GetNeighbors() if nb.GetIdx() != other_idx]
    while len(groups) < 3:
        groups.append("H")
    return groups[:3]


def list_newman_bonds(mol: Optional[Chem.Mol]) -> list[tuple[int, str]]:
    """Lista los enlaces simples C–C acíclicos válidos para proyección de Newman."""
    if mol is None or mol.GetNumAtoms() < 2:
        return []
    try:
        m = Chem.Mol(mol)
        Chem.SanitizeMol(m)
    except Exception:
        return []
    out: list[tuple[int, str]] = []
    for b in m.GetBonds():
        if b.GetBondType() != Chem.BondType.SINGLE or b.IsInRing():
            continue
        a1, a2 = b.GetBeginAtom(), b.GetEndAtom()
        if a1.GetSymbol() != "C" or a2.GetSymbol() != "C":
            continue
        if a1.GetHybridization() != Chem.HybridizationType.SP3 or a2.GetHybridization() != Chem.HybridizationType.SP3:
            continue
        fg = _extract_three_groups(m, a1.GetIdx(), a2.GetIdx())
        rg = _extract_three_groups(m, a2.GetIdx(), a1.GetIdx())
        lbl = f"C{a1.GetIdx()+1}–C{a2.GetIdx()+1} ({', '.join(fg)} | {', '.join(rg)})"
        out.append((b.GetIdx(), lbl))
    return out


class NewmanWidget(QWidget):
    """Proyección de Newman animada con curva de energía y vista Silla de ciclohexano."""

    angleChanged = Signal(int)

    PRESETS = {
        "3-Fenilbutan-2-ol": (["OH", "CH₃", "H"], ["Ph", "CH₃", "H"], "butano"),
        "Butano (CH₃–CH₂–CH₂–CH₃)": (["CH₃", "H", "H"], ["CH₃", "H", "H"], "butano"),
        "Etano (CH₃–CH₃)": (["H", "H", "H"], ["H", "H", "H"], "etano"),
        "2-Metilbutano": (["CH₃", "CH₃", "H"], ["CH₃", "H", "H"], "butano"),
        "2-Clorobutano": (["Cl", "CH₃", "H"], ["CH₃", "H", "H"], "butano"),
        "1,2-Dibromoetano": (["Br", "H", "H"], ["Br", "H", "H"], "butano"),
        "Etilenglicol (HOCH₂–CH₂OH)": (["OH", "H", "H"], ["OH", "H", "H"], "butano"),
    }

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setMinimumHeight(310)
        self.angle_deg: float = 180.0
        self.front_groups: list[str] = ["OH", "CH₃", "H"]
        self.rear_groups: list[str] = ["Ph", "CH₃", "H"]
        self.energy_profile: str = "butano"
        self.detected_title: str = ""
        self.chair_mode: bool = False
        self.chair_sub_label: str = "CH₃"
        self.chair_extra_subs: list[tuple[int, str]] = []
        self.chair_detected_title: str = ""
        self.chair_flip: float = 0.0   # 0..1
        self.flip_dir: int = 1
        self.animating: bool = False
        self.tema: dict[str, Any] = {"canvas": "#0d1a19", "border": "#284945", "bond": "#e6f2ef", "text": "#ecfdf5", "muted": "#94b5b0", "accent": "#10b981", "dark": True}

        self._timer = QTimer(self)
        self._timer.setInterval(40)
        self._timer.timeout.connect(self._tick)
        self._timer.start()

    def set_theme(self, tema: dict[str, Any]) -> None:
        self.tema = tema
        self.update()

    def set_preset(self, name: str) -> None:
        if name in self.PRESETS:
            f, r, prof = self.PRESETS[name]
            self.front_groups = list(f)
            self.rear_groups = list(r)
            self.energy_profile = prof
            self.detected_title = ""
            self.chair_detected_title = ""
            self.chair_sub_label = "CH₃"
            self.chair_extra_subs = []
            self.update()

    def detect_from_mol(self, mol: Optional[Chem.Mol], bond_idx: Optional[int] = None) -> tuple[bool, str]:
        """Detecta automáticamente los sustituyentes de un enlace simple C–C sp³–sp³ desde RDKit."""
        bonds = list_newman_bonds(mol)
        if not bonds or mol is None:
            return False, "No hay enlaces simples C(sp³)–C(sp³) acíclicos en la estructura actual."
        try:
            m = Chem.Mol(mol)
            Chem.SanitizeMol(m)
        except Exception:
            return False, "Estructura aún incompleta (revisa valencias)."
        chosen_idx = bond_idx if (bond_idx is not None and any(bi == bond_idx for bi, _ in bonds)) else bonds[0][0]
        b = m.GetBondWithIdx(chosen_idx)
        i1, i2 = b.GetBeginAtomIdx(), b.GetEndAtomIdx()
        fg = _extract_three_groups(m, i1, i2)
        rg = _extract_three_groups(m, i2, i1)
        self.front_groups = fg
        self.rear_groups = rg
        all_h = all(x == "H" for x in fg) or all(x == "H" for x in rg)
        self.energy_profile = "etano" if all_h else "butano"
        self.chair_mode = False
        self.detected_title = f"Detectado del dibujo: enlace C{i1+1}–C{i2+1}"
        self.update()
        return True, f"C{i1+1}–C{i2+1}: frente ({', '.join(fg)}) · atrás ({', '.join(rg)})"

    def detect_chair_from_mol(self, mol: Optional[Chem.Mol]) -> tuple[bool, str]:
        """Detecta un anillo de 6 miembros no aromático y sus sustituyentes para la conformación Silla."""
        if mol is None or mol.GetNumAtoms() < 6:
            return False, "No hay un anillo de 6 miembros no aromático en la estructura."
        try:
            m = Chem.Mol(mol)
            Chem.SanitizeMol(m)
        except Exception:
            return False, "Estructura aún incompleta (revisa valencias)."
        rings = [list(r) for r in m.GetRingInfo().AtomRings() if len(r) == 6 and not all(m.GetAtomWithIdx(i).GetIsAromatic() for i in r)]
        if not rings:
            return False, "Dibuja un anillo de ciclohexano o piranosa (6 átomos, no aromático) para detectar su silla."
        ring = rings[0]
        ring_set = set(ring)
        subs_by_pos: list[tuple[int, str]] = []
        for pos, aidx in enumerate(ring):
            at = m.GetAtomWithIdx(aidx)
            ext = [_format_newman_group(m, nb.GetIdx(), aidx) for nb in at.GetNeighbors() if nb.GetIdx() not in ring_set and nb.GetSymbol() != "H"]
            if ext:
                subs_by_pos.append((pos, "/".join(ext[:2])))
        if subs_by_pos:
            shift = subs_by_pos[0][0]
            rot = [((p - shift) % 6, lbl) for p, lbl in subs_by_pos]
            rot.sort(key=lambda t: t[0])
            self.chair_sub_label = rot[0][1]
            self.chair_extra_subs = rot[1:]
            resumen = ", ".join(f"C{p+1}: {lbl}" for p, lbl in rot)
            self.chair_detected_title = f"Silla detectada: {resumen}"
        else:
            self.chair_sub_label = "H"
            self.chair_extra_subs = []
            self.chair_detected_title = "Silla detectada: ciclohexano sin sustituyentes"
            resumen = "anillo sin sustituyentes"
        self.chair_mode = True
        self.update()
        return True, resumen

    def _tick(self) -> None:
        if not self.animating or not self.isVisible():
            return
        if self.chair_mode:
            self.chair_flip += 0.04 * self.flip_dir
            if self.chair_flip >= 1.0:
                self.chair_flip = 1.0
                self.flip_dir = -1
            elif self.chair_flip <= 0.0:
                self.chair_flip = 0.0
                self.flip_dir = 1
        else:
            self.angle_deg = (self.angle_deg + 2.0) % 360.0
            self.angleChanged.emit(int(round(self.angle_deg)))
        self.update()

    def _energy(self, deg: float) -> float:
        rad = math.radians(deg)
        if self.energy_profile == "etano":
            return 6.0 * (1.0 + math.cos(3.0 * rad))
        # Perfil tipo butano (0° máx ~19 kJ/mol, 60°/300° gauche ~3.8, 120°/240° eclips. ~16, 180° anti 0)
        return 7.5 * (1.0 + math.cos(3.0 * rad)) + 2.2 * (1.0 + math.cos(rad))

    def _conf_label(self, deg: float) -> str:
        d = deg % 360.0
        if self.energy_profile == "etano":
            if min(abs(d % 120), 120 - abs(d % 120)) < 15:
                return "Eclipsada (≈ 12 kJ/mol)"
            return "Alternada (0 kJ/mol · mínima energía)"
        if d < 15 or d > 345:
            return "Totalmente eclipsada (≈ 19 kJ/mol)"
        if 165 < d < 195:
            return "Anti (0 kJ/mol · más estable)"
        if (45 < d < 75) or (285 < d < 315):
            return "Gauche (≈ 3.8 kJ/mol)"
        if (105 < d < 135) or (225 < d < 255):
            return "Eclipsada (≈ 16 kJ/mol)"
        return "Conformación intermedia"

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        rect = self.rect()
        bg = QColor(self.tema.get("canvas", "#0d1a19"))
        bond = QColor(self.tema.get("bond", "#e6f2ef"))
        accent = QColor(self.tema.get("accent", "#10b981"))
        muted = QColor(self.tema.get("muted", "#94b5b0"))
        p.fillRect(rect, bg)
        p.setPen(QPen(QColor(self.tema.get("border", "#284945")), 1))
        p.drawRoundedRect(rect.adjusted(1, 1, -1, -1), 10, 10)

        if self.chair_mode:
            self._paint_chair(p, rect, bond, accent, muted)
            p.end()
            return

        # 1) Proyección de Newman arriba
        if self.detected_title:
            p.setFont(QFont("Segoe UI", 8, QFont.Bold))
            p.setPen(accent)
            p.drawText(QRectF(10, 6, rect.width() - 20, 16), Qt.AlignCenter, self.detected_title)
        cx = rect.width() / 2.0
        cy = min(rect.height() * 0.38, 126.0) if self.detected_title else min(rect.height() * 0.36, 118.0)
        r_circle = min(rect.width(), rect.height()) * 0.145
        r_circle = max(30.0, min(50.0, r_circle))
        r_rear = r_circle * 1.65
        r_front = r_circle * 1.50

        # Enlaces del carbono trasero (salen del borde del círculo)
        rear_pen = QPen(QColor("#38bdf8"), 2.6, Qt.SolidLine, Qt.RoundCap)
        p.setFont(QFont("Segoe UI", 9, QFont.Bold))
        for i, grp in enumerate(self.rear_groups):
            ang = math.radians(-90 + i * 120 + self.angle_deg)
            p1 = QPointF(cx + r_circle * math.cos(ang), cy + r_circle * math.sin(ang))
            p2 = QPointF(cx + r_rear * math.cos(ang), cy + r_rear * math.sin(ang))
            p.setPen(rear_pen)
            p.drawLine(p1, p2)
            lp = QPointF(cx + (r_rear + 17) * math.cos(ang), cy + (r_rear + 17) * math.sin(ang))
            p.setPen(QColor("#38bdf8"))
            p.drawText(QRectF(lp.x() - 20, lp.y() - 10, 40, 20), Qt.AlignCenter, grp)

        # Círculo (carbono trasero)
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(bond, 2.6))
        p.drawEllipse(QPointF(cx, cy), r_circle, r_circle)

        # Enlaces del carbono frontal (salen del centro)
        front_pen = QPen(bond, 3.0, Qt.SolidLine, Qt.RoundCap)
        for i, grp in enumerate(self.front_groups):
            ang = math.radians(-90 + i * 120)
            p2 = QPointF(cx + r_front * math.cos(ang), cy + r_front * math.sin(ang))
            p.setPen(front_pen)
            p.drawLine(QPointF(cx, cy), p2)
            lp = QPointF(cx + (r_front + 17) * math.cos(ang), cy + (r_front + 17) * math.sin(ang))
            p.setPen(QColor(self.tema.get("text", "#ecfdf5")))
            p.drawText(QRectF(lp.x() - 20, lp.y() - 10, 40, 20), Qt.AlignCenter, grp)

        p.setBrush(accent)
        p.setPen(Qt.NoPen)
        p.drawEllipse(QPointF(cx, cy), 4.5, 4.5)

        # 2) Etiqueta conformacional + ángulo diedro
        info_y = cy + r_rear + 32
        p.setFont(QFont("Segoe UI", 9, QFont.Bold))
        p.setPen(QColor(self.tema.get("text", "#ecfdf5")))
        p.drawText(QRectF(10, info_y, rect.width() - 20, 20), Qt.AlignCenter, f"θ = {int(round(self.angle_deg))}° · {self._conf_label(self.angle_deg)}")

        # 3) Curva de energía potencial E vs θ abajo
        gx, gy = 34.0, info_y + 28
        gw, gh = max(120.0, rect.width() - 56.0), max(55.0, rect.height() - gy - 26.0)
        p.setPen(QPen(muted, 1.0))
        p.drawLine(QPointF(gx, gy + gh), QPointF(gx + gw, gy + gh))
        p.drawLine(QPointF(gx, gy), QPointF(gx, gy + gh))

        max_e = 21.0
        path = QPainterPath()
        for deg in range(0, 361, 4):
            ex = gx + (deg / 360.0) * gw
            ey = gy + gh - (self._energy(deg) / max_e) * (gh - 6)
            if deg == 0:
                path.moveTo(ex, ey)
            else:
                path.lineTo(ex, ey)
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(accent, 2.2))
        p.drawPath(path)

        # Punto activo en la curva
        px = gx + ((self.angle_deg % 360.0) / 360.0) * gw
        py = gy + gh - (self._energy(self.angle_deg) / max_e) * (gh - 6)
        p.setBrush(QColor("#facc15"))
        p.setPen(QPen(QColor("#111827"), 1.2))
        p.drawEllipse(QPointF(px, py), 5.5, 5.5)

        p.setFont(QFont("Segoe UI", 7))
        p.setPen(muted)
        for deg in (0, 60, 120, 180, 240, 300, 360):
            tx = gx + (deg / 360.0) * gw
            p.drawText(QRectF(tx - 14, gy + gh + 2, 28, 14), Qt.AlignCenter, f"{deg}°")
        p.end()

    def _paint_chair(self, p: QPainter, rect: QRectF, bond: QColor, accent: QColor, muted: QColor) -> None:
        cx, cy = rect.width() / 2.0, rect.height() / 2.0 - 8
        t = self.chair_flip   # 0 = silla 1, 1 = silla 2 (invertida)
        s = min(rect.width(), rect.height()) * 0.24
        dy_flip = (t - 0.5) * 2.0   # -1 a +1

        pts = [
            QPointF(cx - s * 1.1, cy - s * 0.25 * dy_flip),   # C1 (izquierda)
            QPointF(cx - s * 0.45, cy - s * 0.55 * dy_flip),  # C2
            QPointF(cx + s * 0.55, cy - s * 0.35 * dy_flip),  # C3
            QPointF(cx + s * 1.1, cy + s * 0.25 * dy_flip),   # C4 (derecha)
            QPointF(cx + s * 0.45, cy + s * 0.55 * dy_flip),  # C5
            QPointF(cx - s * 0.55, cy + s * 0.35 * dy_flip),  # C6
        ]

        # Enlaces del anillo silla
        p.setPen(QPen(bond, 3.0, Qt.SolidLine, Qt.RoundCap))
        for i in range(6):
            p.drawLine(pts[i], pts[(i + 1) % 6])

        # Sustituyentes axial (rojo/ámbar) y ecuatorial (esmeralda)
        if self.chair_detected_title:
            p.setFont(QFont("Segoe UI", 8, QFont.Bold))
            p.setPen(accent)
            p.drawText(QRectF(10, 8, rect.width() - 20, 18), Qt.AlignCenter, self.chair_detected_title)

        ax_col = QColor("#fb7185")
        eq_col = accent
        sub_lbl = self.chair_sub_label or "CH₃"
        up_flag = dy_flip < 0  # en C1 alterna axial arriba/abajo al invertir silla
        c1_ax_end = QPointF(pts[0].x(), pts[0].y() + (-46 if up_flag else 46))
        c1_eq_end = QPointF(pts[0].x() - 42, pts[0].y() + (16 if up_flag else -16))
        p.setPen(QPen(ax_col if up_flag else eq_col, 2.4))
        p.drawLine(pts[0], c1_ax_end)
        p.setPen(QPen(eq_col if up_flag else ax_col, 2.4))
        p.drawLine(pts[0], c1_eq_end)

        p.setFont(QFont("Segoe UI", 9, QFont.Bold))
        p.setPen(ax_col if up_flag else eq_col)
        p.drawText(QRectF(c1_ax_end.x() - 32, c1_ax_end.y() - 10, 64, 20), Qt.AlignCenter, f"{sub_lbl} ax." if up_flag else f"{sub_lbl} ec.")
        p.setPen(eq_col if up_flag else ax_col)
        p.drawText(QRectF(c1_eq_end.x() - 28, c1_eq_end.y() - 10, 56, 20), Qt.AlignCenter, "H")

        # Sustituyentes extra detectados en C2..C6
        for pos, elbl in self.chair_extra_subs:
            if 1 <= pos <= 5:
                pt = pts[pos]
                is_up = ((pos % 2 == 0) == up_flag)
                end_pt = QPointF(pt.x(), pt.y() + (-38 if is_up else 38))
                p.setPen(QPen(ax_col if is_up else eq_col, 2.2))
                p.drawLine(pt, end_pt)
                p.setFont(QFont("Segoe UI", 8, QFont.Bold))
                p.drawText(QRectF(end_pt.x() - 26, end_pt.y() - 10, 52, 20), Qt.AlignCenter, elbl)

        p.setFont(QFont("Segoe UI", 9, QFont.Bold))
        p.setPen(QColor(self.tema.get("text", "#ecfdf5")))
        if sub_lbl == "H" and not self.chair_extra_subs:
            estado = "Ciclohexano: ambas sillas tienen igual energía (ΔG = 0)"
        else:
            estado = f"Silla 1 ({sub_lbl} ecuatorial más estable)" if dy_flip > 0 else (f"Silla 2 ({sub_lbl} axial · tensión 1,3-diaxial)" if dy_flip < -0.2 else "Intermedio bote / retorcido")
        p.drawText(QRectF(10, rect.height() - 46, rect.width() - 20, 22), Qt.AlignCenter, estado)
        p.setFont(QFont("Segoe UI", 8))
        p.setPen(muted)
        p.drawText(QRectF(10, rect.height() - 24, rect.width() - 20, 18), Qt.AlignCenter, "Interconversión silla ↔ silla (ring-flip animado)")


class ProjectionsWidget(QWidget):
    """Proyecciones estereoquímicas interactivas: Fischer (con espejo R/S), Caballete y Haworth."""

    FISCHER_PRESETS: dict[str, dict[str, Any]] = {
        "D-Gliceraldehído (R)": {
            "top": "CHO", "bottom": "CH₂OH",
            "rows": [("H", "OH")],
            "nota": "C2 es (R); –OH a la derecha en el último centro quiral → serie D.",
        },
        "L-Gliceraldehído (S)": {
            "top": "CHO", "bottom": "CH₂OH",
            "rows": [("OH", "H")],
            "nota": "Enantiómero espejo del D-gliceraldehído; –OH a la izquierda → serie L.",
        },
        "L-Alanina (S)": {
            "top": "COOH", "bottom": "CH₃",
            "rows": [("H₂N", "H")],
            "nota": "Aminoácido natural L: –NH₂ a la izquierda en proyección de Fischer.",
        },
        "Ácido (2R,3S)-tartárico (meso)": {
            "top": "COOH", "bottom": "COOH",
            "rows": [("H", "OH"), ("H", "OH")],
            "nota": "Posee plano de simetría interno → compuesto meso (aquiral).",
        },
        "D-Glucosa (cadena abierta)": {
            "top": "CHO", "bottom": "CH₂OH",
            "rows": [("H", "OH"), ("OH", "H"), ("H", "OH"), ("H", "OH")],
            "nota": "Aldohexosa clásica (4 centros quirales, C5 con –OH a la derecha → D).",
        },
    }

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setMinimumHeight(295)
        self.mode: str = "fischer"  # fischer | caballete | haworth
        self.fischer_key: str = "D-Gliceraldehído (R)"
        self.inverted: bool = False
        self.sawhorse_eclipsed: bool = False
        self.haworth_beta: bool = True
        self.detected_fischer: Optional[dict[str, Any]] = None
        self.detected_sawhorse: Optional[dict[str, Any]] = None
        self.detected_haworth: Optional[dict[str, Any]] = None
        self.tema: dict[str, Any] = {
            "canvas": "#0d1a19", "border": "#284945", "bond": "#e6f2ef",
            "text": "#ecfdf5", "muted": "#94b5b0", "accent": "#10b981", "dark": True,
        }

    def set_theme(self, tema: dict[str, Any]) -> None:
        self.tema = tema
        self.update()

    def set_mode(self, mode: str) -> None:
        self.mode = mode
        self.update()

    def set_fischer_preset(self, key: str) -> None:
        if key in self.FISCHER_PRESETS:
            self.fischer_key = key
            self.detected_fischer = None
            self.inverted = False
            self.update()

    def toggle_invert(self) -> None:
        self.inverted = not self.inverted
        self.sawhorse_eclipsed = not self.sawhorse_eclipsed
        self.haworth_beta = not self.haworth_beta
        self.update()

    def _oxidation_score(self, mol: Chem.Mol, idx: int) -> int:
        a = mol.GetAtomWithIdx(idx)
        score = 0
        for nb in a.GetNeighbors():
            bt = mol.GetBondBetweenAtoms(idx, nb.GetIdx()).GetBondType()
            mult = 3 if bt == Chem.BondType.TRIPLE else (2 if bt == Chem.BondType.DOUBLE else 1)
            if nb.GetSymbol() in ("O", "N", "F", "Cl", "Br", "I", "S"):
                score += 2 * mult
        return score

    def detect_fischer_from_mol(self, mol: Optional[Chem.Mol]) -> tuple[bool, str]:
        """Genera una proyección de Fischer a partir de los centros quirales (o C sp³ central) del dibujo."""
        if mol is None or mol.GetNumAtoms() < 2:
            return False, "Dibuja una molécula con al menos un carbono tetraédrico (sp³)."
        try:
            m = Chem.Mol(mol)
            Chem.SanitizeMol(m)
            Chem.AssignStereochemistry(m, cleanIt=True, force=True)
        except Exception:
            return False, "Estructura aún incompleta (revisa valencias)."

        chiral = Chem.FindMolChiralCenters(m, includeUnassigned=True, useLegacyImplementation=False)
        centers = [idx for idx, _ in chiral if not m.GetAtomWithIdx(idx).IsInRing()]
        rs_map = {idx: rs for idx, rs in chiral}

        if not centers:
            # Si no hay centros quirales, elegir un carbono sp³ acíclico con >=2 vecinos pesados
            cands = [
                a.GetIdx() for a in m.GetAtoms()
                if a.GetSymbol() == "C" and a.GetHybridization() == Chem.HybridizationType.SP3
                and not a.IsInRing() and a.GetDegree() >= 2
            ]
            if not cands:
                return False, "Esta molécula no tiene carbonos sp³ acíclicos para proyectar en Fischer."
            cands.sort(key=lambda i: (-m.GetAtomWithIdx(i).GetDegree(), -self._oxidation_score(m, i)))
            centers = [cands[0]]

        # Limitar a máximo 4 cruces para mantener legibilidad
        if len(centers) > 4:
            centers = centers[:4]
        center_set = set(centers)

        # Ordenar centros dejando el carbono más oxidado arriba (regla IUPAC / Wade)
        centers.sort(key=lambda i: -self._oxidation_score(m, i))

        # Determinar extremos superior e inferior de la cadena vertical
        first, last = centers[0], centers[-1]
        def _ext_label(c_idx: int, avoid: set[int]) -> tuple[str, Optional[int]]:
            nbs = [nb for nb in m.GetAtomWithIdx(c_idx).GetNeighbors() if nb.GetIdx() not in avoid]
            c_nbs = [nb for nb in nbs if nb.GetSymbol() == "C"]
            # Preferir grupo más oxidado en extremo superior o cadena carbonada
            pool = nbs if not c_nbs else sorted(nbs, key=lambda nb: (-self._oxidation_score(m, nb.GetIdx()), 0 if nb.GetSymbol() == "C" else 1))
            if not pool:
                return "H", None
            chosen = pool[0]
            return _format_newman_group(m, chosen.GetIdx(), c_idx), chosen.GetIdx()

        top_lbl, top_idx = _ext_label(first, center_set)
        bot_avoid = center_set | ({top_idx} if top_idx is not None else set())
        bot_lbl, bot_idx = _ext_label(last, bot_avoid)
        if top_idx is not None and bot_idx is not None:
            # Asegurar el más oxidado arriba
            if self._oxidation_score(m, bot_idx) > self._oxidation_score(m, top_idx):
                top_lbl, bot_lbl = bot_lbl, top_lbl
                top_idx, bot_idx = bot_idx, top_idx
                centers.reverse()

        vert_used = center_set | ({top_idx} if top_idx is not None else set()) | ({bot_idx} if bot_idx is not None else set())
        rows: list[tuple[str, str]] = []
        tags: list[str] = []
        any_unassigned = False
        for c_idx in centers:
            ext = [_format_newman_group(m, nb.GetIdx(), c_idx) for nb in m.GetAtomWithIdx(c_idx).GetNeighbors() if nb.GetIdx() not in vert_used]
            while len(ext) < 2:
                ext.append("H")
            # Si hay H, colocarlo a la izquierda; si no, el grupo más corto a la izquierda
            left_g, right_g = ext[0], ext[1]
            if right_g == "H" and left_g != "H":
                left_g, right_g = right_g, left_g
            rows.append((left_g, right_g))
            rs = rs_map.get(c_idx, "")
            if rs == "?":
                any_unassigned = True
                tags.append(f"C{c_idx+1}(?)")
            elif rs in ("R", "S"):
                tags.append(f"C{c_idx+1}({rs})")
            else:
                tags.append(f"C{c_idx+1}")

        if chiral:
            nota = (
                f"Centros detectados: {', '.join(tags)}."
                + (" Dibuja cuñas/punteadas o SMILES con @/@@ para fijar (R)/(S) exacto." if any_unassigned else " Configuración CIP asignada por RDKit.")
            )
            titulo = f"Detectado del dibujo ({len(rows)} centro{'s' if len(rows)>1 else ''} quiral{'es' if len(rows)>1 else ''})"
        else:
            nota = f"Molécula aquiral · proyección sobre {tags[0]} (cadena más oxidada arriba)."
            titulo = f"Detectado del dibujo (vista sobre {tags[0]})"

        self.detected_fischer = {
            "titulo": titulo,
            "top": top_lbl,
            "bottom": bot_lbl,
            "rows": rows,
            "tags": tags,
            "nota": nota,
        }
        self.inverted = False
        self.update()
        return True, f"Fischer: {top_lbl} / {len(rows)} cruce(s) / {bot_lbl}"

    def detect_caballete_from_mol(self, mol: Optional[Chem.Mol], bond_idx: Optional[int] = None) -> tuple[bool, str]:
        """Detecta un enlace C(sp³)–C(sp³) acíclico del dibujo para la proyección de Caballete."""
        bonds = list_newman_bonds(mol)
        if not bonds or mol is None:
            return False, "No hay enlaces simples C(sp³)–C(sp³) acíclicos para Caballete."
        try:
            m = Chem.Mol(mol)
            Chem.SanitizeMol(m)
        except Exception:
            return False, "Estructura aún incompleta (revisa valencias)."
        chosen_idx = bond_idx if (bond_idx is not None and any(bi == bond_idx for bi, _ in bonds)) else bonds[0][0]
        b = m.GetBondWithIdx(chosen_idx)
        i1, i2 = b.GetBeginAtomIdx(), b.GetEndAtomIdx()
        fg = _extract_three_groups(m, i1, i2)
        rg = _extract_three_groups(m, i2, i1)
        self.detected_sawhorse = {
            "title": f"Detectado del dibujo: enlace C{i1+1}–C{i2+1}",
            "front": fg,
            "rear": rg,
        }
        self.update()
        return True, f"Caballete C{i1+1}–C{i2+1}: ({', '.join(fg)}) | ({', '.join(rg)})"

    def detect_haworth_from_mol(self, mol: Optional[Chem.Mol]) -> tuple[bool, str]:
        """Detecta un anillo de 5 o 6 miembros del dibujo para representarlo en proyección de Haworth."""
        if mol is None or mol.GetNumAtoms() < 5:
            return False, "Dibuja un anillo de 5 o 6 miembros (furanosa, piranosa o cicloalcano) para Haworth."
        try:
            m = Chem.Mol(mol)
            Chem.SanitizeMol(m)
        except Exception:
            return False, "Estructura aún incompleta (revisa valencias)."
        rings = [list(r) for r in m.GetRingInfo().AtomRings() if len(r) in (5, 6)]
        if not rings:
            return False, "No se detectó ningún anillo de 5 o 6 miembros en el dibujo actual."
        # Priorizar: heterociclo con O no aromático > no aromático 6 > no aromático 5 > resto
        def _ring_rank(r: list[int]) -> tuple[int, int, int]:
            is_arom = 1 if all(m.GetAtomWithIdx(i).GetIsAromatic() for i in r) else 0
            has_o = 0 if any(m.GetAtomWithIdx(i).GetSymbol() == "O" for i in r) else 1
            sz_pref = 0 if len(r) == 6 else 1
            return (is_arom, has_o, sz_pref)
        rings.sort(key=_ring_rank)
        ring = rings[0]
        ring_set = set(ring)
        # Rotar si hay heteroátomo (O, N, S) para ubicarlo arriba (posición 0)
        het_pos = next((k for k, idx in enumerate(ring) if m.GetAtomWithIdx(idx).GetSymbol() in ("O", "N", "S")), None)
        if het_pos is not None:
            ring = ring[het_pos:] + ring[:het_pos]

        is_arom = all(m.GetAtomWithIdx(i).GetIsAromatic() for i in ring)
        nodes: list[dict[str, Any]] = []
        c_num = 1
        for k, aidx in enumerate(ring):
            at = m.GetAtomWithIdx(aidx)
            sym = at.GetSymbol()
            if sym in ("O", "N", "S"):
                nodes.append({"sym": sym, "is_het": True, "tag": sym, "up": "", "dn": ""})
            else:
                ext = [_format_newman_group(m, nb.GetIdx(), aidx) for nb in at.GetNeighbors() if nb.GetIdx() not in ring_set and nb.GetSymbol() != "H"]
                if not ext:
                    up_g, dn_g = "H", "H"
                elif len(ext) == 1:
                    # Alternar ligeramente en anillos tipo azúcar si no hay estereo explícito
                    up_g, dn_g = (ext[0], "H") if (k % 2 == 1) else ("H", ext[0])
                else:
                    up_g, dn_g = ext[0], ext[1]
                nodes.append({"sym": sym, "is_het": False, "tag": f"C{c_num}", "up": up_g, "dn": dn_g})
                c_num += 1

        kind = f"{len(ring)} miembros" + (" · aromático" if is_arom else " · saturado")
        self.detected_haworth = {
            "title": f"Haworth detectado ({kind})",
            "size": len(ring),
            "nodes": nodes,
            "is_arom": is_arom,
        }
        self.update()
        return True, f"Haworth detectado: anillo de {len(ring)} miembros"

    def detect_current_mode(self, mol: Optional[Chem.Mol], bond_idx: Optional[int] = None) -> tuple[bool, str]:
        if self.mode == "fischer":
            return self.detect_fischer_from_mol(mol)
        if self.mode == "caballete":
            return self.detect_caballete_from_mol(mol, bond_idx)
        return self.detect_haworth_from_mol(mol)

    def _color_grp(self, txt: str, bond: QColor) -> QColor:
        if "OH" in txt or "O" == txt or "OCH" in txt:
            return QColor("#fb7185")
        if "N" in txt:
            return QColor("#60a5fa")
        if "CHO" in txt or "COOH" in txt or "COR" in txt:
            return QColor("#facc15")
        if txt in ("Cl", "Br", "F", "I"):
            return QColor("#4ade80")
        return bond

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.TextAntialiasing)
        rect = self.rect()
        bg = QColor(self.tema.get("canvas", "#0d1a19"))
        bond = QColor(self.tema.get("bond", "#e6f2ef"))
        accent = QColor(self.tema.get("accent", "#10b981"))
        muted = QColor(self.tema.get("muted", "#94b5b0"))
        p.fillRect(rect, bg)
        p.setPen(QPen(QColor(self.tema.get("border", "#284945")), 1))
        p.drawRoundedRect(rect.adjusted(1, 1, -1, -1), 10, 10)

        if self.mode == "fischer":
            self._paint_fischer(p, rect, bond, accent, muted)
        elif self.mode == "caballete":
            self._paint_caballete(p, rect, bond, accent, muted)
        else:
            self._paint_haworth(p, rect, bond, accent, muted)
        p.end()

    def _paint_fischer(self, p: QPainter, rect: QRectF, bond: QColor, accent: QColor, muted: QColor) -> None:
        if self.detected_fischer is not None:
            data = self.detected_fischer
            titulo = data["titulo"]
            tags = data.get("tags", [f"C{i+2}" for i in range(len(data["rows"]))])
        else:
            data = self.FISCHER_PRESETS[self.fischer_key]
            titulo = self.fischer_key
            tags = [f"C{i+2}" for i in range(len(data["rows"]))]
        rows = data["rows"]
        n = len(rows)
        cx = rect.width() / 2.0
        top_y = 46.0
        bot_y = max(top_y + 110.0, rect.height() - 80.0)
        step = (bot_y - top_y) / (n + 1)

        if self.inverted:
            titulo = titulo + " [ESPEJO / ENANTIÓMERO]"
        p.setFont(QFont("Segoe UI", 9, QFont.Bold))
        p.setPen(accent)
        p.drawText(QRectF(10, 10, rect.width() - 20, 22), Qt.AlignCenter, titulo)

        p.setPen(QPen(bond, 2.5, Qt.SolidLine, Qt.RoundCap))
        p.drawLine(QPointF(cx, top_y + 10), QPointF(cx, bot_y - 10))

        p.setFont(QFont("Segoe UI", 10, QFont.Bold))
        p.setPen(self._color_grp(data["top"], bond))
        p.drawText(QRectF(cx - 58, top_y - 14, 116, 22), Qt.AlignCenter, data["top"])
        p.setPen(self._color_grp(data["bottom"], bond))
        p.drawText(QRectF(cx - 58, bot_y - 8, 116, 22), Qt.AlignCenter, data["bottom"])

        arm = min(74.0, rect.width() * 0.22)
        for i, (left_g, right_g) in enumerate(rows):
            if self.inverted:
                left_g, right_g = right_g, left_g
            yy = top_y + step * (i + 1)
            p.setPen(QPen(bond, 3.0, Qt.SolidLine, Qt.RoundCap))
            p.drawLine(QPointF(cx - arm, yy), QPointF(cx + arm, yy))
            p.setBrush(accent)
            p.setPen(Qt.NoPen)
            p.drawEllipse(QPointF(cx, yy), 3.4, 3.4)
            p.setFont(QFont("Segoe UI", 10, QFont.Bold))
            p.setPen(self._color_grp(left_g, bond))
            p.drawText(QRectF(cx - arm - 54, yy - 12, 50, 24), Qt.AlignRight | Qt.AlignVCenter, left_g)
            p.setPen(self._color_grp(right_g, bond))
            p.drawText(QRectF(cx + arm + 4, yy - 12, 50, 24), Qt.AlignLeft | Qt.AlignVCenter, right_g)
            p.setFont(QFont("Segoe UI", 7))
            p.setPen(muted)
            tag_txt = tags[i] if i < len(tags) else f"C{i+2}"
            p.drawText(QRectF(cx + 5, yy - 16, 48, 12), Qt.AlignLeft, tag_txt)

        p.setFont(QFont("Segoe UI", 8))
        p.setPen(QColor(self.tema.get("text", "#ecfdf5")))
        p.drawText(QRectF(14, rect.height() - 50, rect.width() - 28, 24), Qt.AlignCenter | Qt.TextWordWrap, data["nota"])
        p.setPen(muted)
        p.drawText(QRectF(14, rect.height() - 23, rect.width() - 28, 18), Qt.AlignCenter, "Regla: horizontales salen hacia ti (cuñas) · verticales entran al plano (punteadas)")

    def _paint_caballete(self, p: QPainter, rect: QRectF, bond: QColor, accent: QColor, muted: QColor) -> None:
        cx, cy = rect.width() / 2.0, rect.height() / 2.0 - 10
        f_pt = QPointF(cx - 52, cy + 36)
        b_pt = QPointF(cx + 52, cy - 36)

        if self.detected_sawhorse is not None:
            fg = self.detected_sawhorse["front"]
            rg = self.detected_sawhorse["rear"]
            base_title = self.detected_sawhorse["title"]
        else:
            fg = ["H", "H", "CH₃"]
            rg = ["CH₃", "H", "H"]
            base_title = "Proyección de Caballete (ejemplo butano)"

        p.setFont(QFont("Segoe UI", 9, QFont.Bold))
        p.setPen(accent)
        estado = "Eclipsada (mayor tensión torsional)" if self.sawhorse_eclipsed else "Alternada (mínima energía)"
        p.drawText(QRectF(10, 10, rect.width() - 20, 22), Qt.AlignCenter, f"{base_title} · {estado}")

        p.setPen(QPen(bond, 3.2, Qt.SolidLine, Qt.RoundCap))
        p.drawLine(f_pt, b_pt)

        front_dirs = [(0, 56), (-46, -24), (46, -18)]
        for (dx, dy), lbl in zip(front_dirs, fg):
            end = QPointF(f_pt.x() + dx, f_pt.y() + dy)
            col = self._color_grp(lbl, bond) if lbl != "H" else bond
            p.setPen(QPen(col if lbl != "CH₃" else accent, 2.5))
            p.drawLine(f_pt, end)
            p.setFont(QFont("Segoe UI", 9, QFont.Bold))
            p.drawText(QRectF(end.x() - 24, end.y() - 12, 48, 24), Qt.AlignCenter, lbl)

        back_dirs = [(0, 56), (-46, -24), (46, -18)] if self.sawhorse_eclipsed else [(0, -56), (-46, 22), (46, 20)]
        for (dx, dy), lbl in zip(back_dirs, rg):
            end = QPointF(b_pt.x() + dx, b_pt.y() + dy)
            col = QColor("#38bdf8") if lbl != "H" else bond
            p.setPen(QPen(col, 2.5))
            p.drawLine(b_pt, end)
            p.setFont(QFont("Segoe UI", 9, QFont.Bold))
            p.drawText(QRectF(end.x() - 24, end.y() - 12, 48, 24), Qt.AlignCenter, lbl)

        p.setFont(QFont("Segoe UI", 8))
        p.setPen(muted)
        p.drawText(QRectF(14, rect.height() - 28, rect.width() - 28, 20), Qt.AlignCenter, "Vista oblicua del enlace σ C–C (pulsa Invertir / Alternar para eclipsar o alternar)")

    def _paint_haworth(self, p: QPainter, rect: QRectF, bond: QColor, accent: QColor, muted: QColor) -> None:
        cx, cy = rect.width() / 2.0, rect.height() / 2.0 - 6
        rx = min(98.0, rect.width() * 0.27)
        ry = 40.0
        bg = QColor(self.tema.get("canvas", "#0d1a19"))

        if self.detected_haworth is not None:
            info = self.detected_haworth
            size = info["size"]
            nodes = info["nodes"]
            p.setFont(QFont("Segoe UI", 9, QFont.Bold))
            p.setPen(accent)
            p.drawText(QRectF(10, 10, rect.width() - 20, 22), Qt.AlignCenter, info["title"])

            if size == 5:
                pts = [
                    QPointF(cx, cy - ry * 1.1),
                    QPointF(cx + rx * 0.92, cy - ry * 0.15),
                    QPointF(cx + rx * 0.56, cy + ry),
                    QPointF(cx - rx * 0.56, cy + ry),
                    QPointF(cx - rx * 0.92, cy - ry * 0.15),
                ]
                front_edges = {(2, 3)}
            else:
                pts = [
                    QPointF(cx + rx * 0.55, cy - ry),
                    QPointF(cx + rx, cy),
                    QPointF(cx + rx * 0.55, cy + ry),
                    QPointF(cx - rx * 0.55, cy + ry),
                    QPointF(cx - rx, cy),
                    QPointF(cx - rx * 0.55, cy - ry),
                ]
                front_edges = {(1, 2), (2, 3), (3, 4)}

            for i in range(size):
                j = (i + 1) % size
                w = 4.4 if (i, j) in front_edges else 2.2
                p.setPen(QPen(bond, w, Qt.SolidLine, Qt.RoundCap))
                p.drawLine(pts[i], pts[j])

            for i, nd in enumerate(nodes):
                pt = pts[i]
                if nd["is_het"]:
                    p.setBrush(bg)
                    p.setPen(Qt.NoPen)
                    p.drawEllipse(pt, 12, 12)
                    p.setFont(QFont("Segoe UI", 11, QFont.Bold))
                    p.setPen(QColor("#fb7185") if nd["sym"] == "O" else (QColor("#60a5fa") if nd["sym"] == "N" else QColor("#facc15")))
                    p.drawText(QRectF(pt.x() - 12, pt.y() - 12, 24, 24), Qt.AlignCenter, nd["sym"])
                else:
                    up_txt, dn_txt = nd["up"], nd["dn"]
                    if not self.haworth_beta and i == 1:
                        up_txt, dn_txt = dn_txt, up_txt
                    p.setPen(QPen(bond, 2.0))
                    p.drawLine(pt, QPointF(pt.x(), pt.y() - 32))
                    p.drawLine(pt, QPointF(pt.x(), pt.y() + 32))
                    p.setFont(QFont("Segoe UI", 8, QFont.Bold))
                    p.setPen(self._color_grp(up_txt, bond))
                    p.drawText(QRectF(pt.x() - 28, pt.y() - 50, 56, 18), Qt.AlignCenter, up_txt)
                    p.setPen(self._color_grp(dn_txt, bond))
                    p.drawText(QRectF(pt.x() - 28, pt.y() + 33, 56, 18), Qt.AlignCenter, dn_txt)
                    p.setFont(QFont("Segoe UI", 7))
                    p.setPen(muted)
                    p.drawText(QRectF(pt.x() - 12, pt.y() - 7, 24, 14), Qt.AlignCenter, nd["tag"])

            p.setFont(QFont("Segoe UI", 8))
            p.setPen(muted)
            p.drawText(QRectF(14, rect.height() - 26, rect.width() - 28, 18), Qt.AlignCenter, "Pulsa Invertir / Alternar para intercambiar la orientación α ↔ β en C1")
            return

        # Preset clásico: D-Glucopiranosa
        o_pt = QPointF(cx + rx * 0.55, cy - ry)
        c1 = QPointF(cx + rx, cy)
        c2 = QPointF(cx + rx * 0.55, cy + ry)
        c3 = QPointF(cx - rx * 0.55, cy + ry)
        c4 = QPointF(cx - rx, cy)
        c5 = QPointF(cx - rx * 0.55, cy - ry)

        anomero = "β-D-Glucopiranosa (–OH en C1 arriba)" if self.haworth_beta else "α-D-Glucopiranosa (–OH en C1 abajo)"
        p.setFont(QFont("Segoe UI", 9, QFont.Bold))
        p.setPen(accent)
        p.drawText(QRectF(10, 10, rect.width() - 20, 22), Qt.AlignCenter, f"Proyección de Haworth · {anomero}")

        p.setPen(QPen(bond, 2.2))
        p.drawLine(c5, o_pt)
        p.drawLine(o_pt, c1)
        p.drawLine(c4, c5)
        p.setPen(QPen(bond, 4.4, Qt.SolidLine, Qt.RoundCap))
        p.drawLine(c1, c2)
        p.drawLine(c2, c3)
        p.drawLine(c3, c4)

        p.setBrush(bg)
        p.setPen(Qt.NoPen)
        p.drawEllipse(o_pt, 12, 12)
        p.setFont(QFont("Segoe UI", 11, QFont.Bold))
        p.setPen(QColor("#fb7185"))
        p.drawText(QRectF(o_pt.x() - 12, o_pt.y() - 12, 24, 24), Qt.AlignCenter, "O")

        subs = [
            (c1, "OH" if self.haworth_beta else "H", "H" if self.haworth_beta else "OH", "C1"),
            (c2, "H", "OH", "C2"),
            (c3, "OH", "H", "C3"),
            (c4, "H", "OH", "C4"),
            (c5, "CH₂OH", "H", "C5"),
        ]
        for pt, up_txt, dn_txt, tag in subs:
            p.setPen(QPen(bond, 2.0))
            p.drawLine(pt, QPointF(pt.x(), pt.y() - 34))
            p.drawLine(pt, QPointF(pt.x(), pt.y() + 34))
            p.setFont(QFont("Segoe UI", 8, QFont.Bold))
            p.setPen(self._color_grp(up_txt, bond))
            p.drawText(QRectF(pt.x() - 26, pt.y() - 52, 52, 18), Qt.AlignCenter, up_txt)
            p.setPen(self._color_grp(dn_txt, bond))
            p.drawText(QRectF(pt.x() - 26, pt.y() + 35, 52, 18), Qt.AlignCenter, dn_txt)
            p.setFont(QFont("Segoe UI", 7))
            p.setPen(muted)
            p.drawText(QRectF(pt.x() - 10, pt.y() - 7, 20, 14), Qt.AlignCenter, tag)

        p.setFont(QFont("Segoe UI", 8))
        p.setPen(muted)
        p.drawText(QRectF(14, rect.height() - 26, rect.width() - 28, 18), Qt.AlignCenter, "Pulsa Invertir / Alternar para cambiar entre anómeros α y β")


def sugerir_mecanismos_para_mol(mol: Optional[Chem.Mol]) -> list[tuple[str, str]]:
    """Sugiere IDs de mecanismos animados según los grupos funcionales detectados en el dibujo."""
    if mol is None or mol.GetNumAtoms() == 0:
        return []
    try:
        m = Chem.Mol(mol)
        Chem.SanitizeMol(m)
    except Exception:
        return []
    has_sm = lambda sm: m.HasSubstructMatch(Chem.MolFromSmarts(sm))
    sug: list[tuple[str, str]] = []
    if has_sm("c1ccccc1"):
        sug.append(("sea_bromacion", "Anillo aromático: bromación SEA"))
        sug.append(("sea_nitration", "Anillo aromático: nitración SEA"))
        sug.append(("sea_fc", "Anillo aromático: acilación Friedel-Crafts"))
        if has_sm("c1ccccc1[F,Cl,Br,I]"):
            sug.append(("snar", "Arilo halogenado: SNA / bencino"))
            sug.append(("bencino", "Arilo halogenado: mecanismo bencino"))
    if has_sm("[CX3](=O)[OX2H1]"):
        sug.append(("fischer", "Ácido carboxílico: esterificación de Fischer"))
    if has_sm("[CX3](=O)[OX2][#6]"):
        sug.append(("saponificacion", "Éster: saponificación básica"))
        sug.append(("claisen", "Éster: condensación de Claisen"))
    if has_sm("[CX3H1](=O)") or (has_sm("[#6][CX3](=O)[#6]") and not has_sm("[CX3](=O)[OX2]")):
        sug.append(("carbonyl_add", "Carbonilo: adición nucleofílica"))
        sug.append(("reduccion_nabh4", "Carbonilo: reducción con NaBH₄"))
        sug.append(("aldol", "Carbonilo enolizable: condensación aldólica"))
        sug.append(("wittig", "Carbonilo: olefinación de Wittig"))
    if has_sm("[CX3]=[CX3]"):
        sug.append(("add_hbr", "Alqueno: adición electrofílica de HBr"))
        sug.append(("bromination", "Alqueno: bromación anti"))
        sug.append(("hydroboration", "Alqueno: hidroboración-oxidación anti-Markovnikov"))
        sug.append(("epoxidacion", "Alqueno: epoxidación con mCPBA"))
        sug.append(("ozonolisis", "Alqueno: ozonólisis reductora"))
        sug.append(("dihidroxilacion_syn", "Alqueno: dihidroxilación syn (OsO₄)"))
    if has_sm("[CX2]#[CX2]"):
        sug.append(("alkyne_hydration", "Alquino: hidratación tautómera"))
    if has_sm("[CX4][F,Cl,Br,I]"):
        sug.append(("sn2", "Haloalcano: sustitución SN2"))
        sug.append(("sn1", "Haloalcano: sustitución SN1"))
        sug.append(("e2", "Haloalcano: eliminación E2"))
    if has_sm("[OX2H]") and not has_sm("[CX3](=O)[OX2H1]"):
        sug.append(("e1", "Alcohol: deshidratación E1/E2"))
        sug.append(("fischer", "Alcohol: esterificación de Fischer"))
    if not sug:
        sug.append(("radical_hal", "Alcano: halogenación por radicales libres"))
    # Quitar duplicados preservando orden
    vistos: set[str] = set()
    out: list[tuple[str, str]] = []
    for mid, why in sug:
        if mid not in vistos:
            vistos.add(mid)
            out.append((mid, why))
    return out


def simular_espectros_rdkit(mol: Optional[Chem.Mol]) -> dict[str, Any]:
    """Calcula espectros didácticos deterministas (IR, ¹H RMN, ¹³C RMN, EM, UV-Vis) usando RDKit."""
    vacio = {"ir": [], "hnmr": [], "cnmr": [], "ms": [], "uv": [], "m_ion": 0}
    if mol is None or mol.GetNumAtoms() == 0:
        return vacio
    try:
        m = Chem.Mol(mol)
        Chem.SanitizeMol(m)
        mh = Chem.AddHs(m)
    except Exception:
        return vacio

    ir: list[dict[str, Any]] = []
    hnmr: list[dict[str, Any]] = []
    cnmr: list[dict[str, Any]] = []
    uv: list[dict[str, Any]] = []

    has_sm = lambda smarts: m.HasSubstructMatch(Chem.MolFromSmarts(smarts))
    count_sm = lambda smarts: len(m.GetSubstructMatches(Chem.MolFromSmarts(smarts)))

    # ---- 1) IR (4000 → 500 cm⁻¹) ----
    if has_sm("[CX3](=O)[OX2H1]"):
        ir.append({"x": 3000, "int": 0.72, "w": 240, "lbl": "O–H (ácido)", "desc": "Banda muy ancha 2500–3300 cm⁻¹"})
        ir.append({"x": 1712, "int": 0.90, "w": 28, "lbl": "C=O (ácido)", "desc": "Estiramiento carbonilo intenso"})
        ir.append({"x": 1280, "int": 0.62, "w": 42, "lbl": "C–O", "desc": "Estiramiento C–O del carboxilo"})
    elif has_sm("[OX2H]"):
        ir.append({"x": 3360, "int": 0.80, "w": 135, "lbl": "O–H", "desc": "Banda ancha por puentes de H (3200–3600 cm⁻¹)"})
        ir.append({"x": 1065, "int": 0.56, "w": 40, "lbl": "C–O", "desc": "Estiramiento C–O alcohol/fenol"})
    if has_sm("[NX3;H2,H1]"):
        ir.append({"x": 3380, "int": 0.55, "w": 55, "lbl": "N–H", "desc": "Estiramiento N–H amina/amida"})
    if has_sm("[CX2]#[CX2]"):
        ir.append({"x": 2130, "int": 0.36, "w": 24, "lbl": "C≡C", "desc": "Estiramiento triple enlace alquino"})
        if has_sm("[CX2H1]#[CX2]"):
            ir.append({"x": 3295, "int": 0.64, "w": 22, "lbl": "≡C–H", "desc": "Alquino terminal agudo"})
    if has_sm("[CX2]#[NX1]"):
        ir.append({"x": 2245, "int": 0.68, "w": 22, "lbl": "C≡N", "desc": "Estiramiento nitrilo agudo"})
    if has_sm("[CX3H1](=O)"):
        ir.append({"x": 2820, "int": 0.42, "w": 28, "lbl": "C–H (ald.)", "desc": "Doblete de Fermi característico de aldehído"})
        ir.append({"x": 2720, "int": 0.40, "w": 28, "lbl": "C–H (ald.)", "desc": "Segundo pico de aldehído"})
        ir.append({"x": 1725, "int": 0.90, "w": 26, "lbl": "C=O (ald.)", "desc": "Carbonilo de aldehído"})
    elif has_sm("[#6][CX3](=O)[#6]") and not has_sm("[CX3](=O)[OX2]"):
        ir.append({"x": 1715, "int": 0.92, "w": 26, "lbl": "C=O (cet.)", "desc": "Carbonilo de cetona muy intenso"})
    elif has_sm("[CX3](=O)[OX2][#6]"):
        ir.append({"x": 1738, "int": 0.92, "w": 26, "lbl": "C=O (éster)", "desc": "Carbonilo de éster (~1735–1750 cm⁻¹)"})
        ir.append({"x": 1240, "int": 0.72, "w": 38, "lbl": "C–O (éster)", "desc": "Estiramiento C–O intenso de éster"})
    if has_sm("[$([NX3](=O)=O),$([NX3+](=O)[O-])]"):
        ir.append({"x": 1525, "int": 0.84, "w": 32, "lbl": "NO₂ asim.", "desc": "Estiramiento asimétrico del grupo nitro"})
        ir.append({"x": 1348, "int": 0.76, "w": 32, "lbl": "NO₂ sim.", "desc": "Estiramiento simétrico del grupo nitro"})
    if has_sm("c1ccccc1"):
        ir.append({"x": 3045, "int": 0.40, "w": 32, "lbl": "=C–H (Ar)", "desc": "C–H aromático >3000 cm⁻¹"})
        ir.append({"x": 1600, "int": 0.56, "w": 28, "lbl": "C=C (Ar)", "desc": "Vibración de anillo aromático"})
        ir.append({"x": 1495, "int": 0.52, "w": 28, "lbl": "C=C (Ar)", "desc": "Segunda banda aromática"})
        ir.append({"x": 745, "int": 0.62, "w": 36, "lbl": "δ C–H (Ar)", "desc": "Flexión fuera del plano aromática"})
    elif has_sm("[CX3]=[CX3]"):
        ir.append({"x": 3080, "int": 0.36, "w": 30, "lbl": "=C–H", "desc": "Estiramiento C–H vinílico"})
        ir.append({"x": 1645, "int": 0.52, "w": 26, "lbl": "C=C", "desc": "Estiramiento alqueno"})
    if has_sm("[CX4H1,CX4H2,CX4H3]"):
        ir.append({"x": 2925, "int": 0.62, "w": 48, "lbl": "C–H (sp³)", "desc": "Estiramiento alifático <3000 cm⁻¹"})
        ir.append({"x": 1455, "int": 0.38, "w": 28, "lbl": "δ CH₂/CH₃", "desc": "Flexión de carbonos sp³"})
    if has_sm("[Cl]"):
        ir.append({"x": 720, "int": 0.58, "w": 30, "lbl": "C–Cl", "desc": "Estiramiento carbono–cloro"})
    if has_sm("[Br]"):
        ir.append({"x": 605, "int": 0.56, "w": 30, "lbl": "C–Br", "desc": "Estiramiento carbono–bromo"})
    if not ir:
        ir.append({"x": 2920, "int": 0.55, "w": 55, "lbl": "C–H", "desc": "Referencia alifática"})

    # ---- 2) ¹H RMN (12 → 0 ppm) y 3) ¹³C RMN (220 → 0 ppm) ----
    # Usamos clases de simetría de RDKit para agrupar equivalentes de forma realista
    ranks = list(Chem.CanonicalRankAtoms(m, breakTies=False))
    h_buckets: dict[tuple[int, str], dict[str, Any]] = {}
    c_buckets: dict[int, dict[str, Any]] = {}

    for atom in m.GetAtoms():
        sym = atom.GetSymbol()
        rk = ranks[atom.GetIdx()]
        n_h = atom.GetTotalNumHs()
        hyb = atom.GetHybridization()
        nbrs = [nb.GetSymbol() for nb in atom.GetNeighbors()]
        has_o = "O" in nbrs
        has_n = "N" in nbrs
        has_x = any(x in nbrs for x in ("Cl", "Br", "F", "I"))
        has_co = any(nb.GetSymbol() == "C" and any(b.GetBondType() == Chem.BondType.DOUBLE and b.GetOtherAtom(nb).GetSymbol() == "O" for b in nb.GetBonds()) for nb in atom.GetNeighbors())
        has_ar = any(nb.GetIsAromatic() for nb in atom.GetNeighbors())

        if sym == "C":
            # ¹³C desplazamiento aproximado
            is_co = any(b.GetBondType() == Chem.BondType.DOUBLE and b.GetOtherAtom(atom).GetSymbol() == "O" for b in atom.GetBonds())
            if is_co:
                if has_o and len([nb for nb in atom.GetNeighbors() if nb.GetSymbol() == "O"]) >= 2:
                    shift_c, c_lbl = (176.0 if has_sm("[CX3](=O)[OX2H1]") else 171.0), "C=O (ácido/éster)"
                elif n_h >= 1:
                    shift_c, c_lbl = 199.0, "CHO (aldehído)"
                else:
                    shift_c, c_lbl = 206.0, "C=O (cetona)"
            elif atom.GetIsAromatic():
                shift_c, c_lbl = (154.0 if has_o else (146.0 if has_n else 128.5)), "C (aromático)"
            elif hyb == Chem.HybridizationType.SP:
                shift_c, c_lbl = (118.0 if has_n else 78.0), "C (sp / triple)"
            elif hyb == Chem.HybridizationType.SP2:
                shift_c, c_lbl = 126.0, "C=C (alqueno)"
            elif has_o:
                shift_c, c_lbl = 62.0, "C–O"
            elif has_n or has_x:
                shift_c, c_lbl = 44.0, "C–N / C–X"
            elif has_co:
                shift_c, c_lbl = 30.0, "Cα (junto a C=O)"
            else:
                shift_c, c_lbl = (14.5 if n_h == 3 else (24.0 if n_h == 2 else 34.0)), f"CH{n_h} (sp³)"
            if rk not in c_buckets:
                c_buckets[rk] = {"x": shift_c, "int": 0.45 + 0.15 * min(3, n_h), "lbl": c_lbl, "count": 0}
            c_buckets[rk]["count"] += 1

            # ¹H desplazamiento + multiplicidad (regla n+1)
            if n_h > 0:
                if is_co:
                    shift_h, h_lbl = 9.85, "–CHO (aldehído)"
                elif atom.GetIsAromatic():
                    shift_h, h_lbl = 7.25, "H–Ar (aromático)"
                elif hyb == Chem.HybridizationType.SP:
                    shift_h, h_lbl = 2.35, "≡C–H (alquino)"
                elif hyb == Chem.HybridizationType.SP2:
                    shift_h, h_lbl = 5.45, "=C–H (alqueno)"
                elif has_x:
                    shift_h, h_lbl = (3.95 if n_h == 1 else 3.45), "CH–X"
                elif has_o:
                    shift_h, h_lbl = (3.95 if n_h == 1 else (3.65 if n_h == 2 else 3.35)), "CH–O"
                elif has_n:
                    shift_h, h_lbl = 2.65, "CH–N"
                elif has_ar:
                    shift_h, h_lbl = (2.75 if n_h == 1 else 2.32), "CH bencílico"
                elif has_co:
                    shift_h, h_lbl = 2.15, "CHα (a C=O)"
                else:
                    shift_h, h_lbl = (0.95 if n_h == 3 else (1.32 if n_h == 2 else 1.65)), f"–CH{n_h}"

                nbr_h = sum(nb.GetTotalNumHs() for nb in atom.GetNeighbors() if nb.GetSymbol() == "C")
                mult_map = {0: "s", 1: "d", 2: "t", 3: "c"}
                mult = mult_map.get(nbr_h, "m")
                key = (rk, h_lbl)
                if key not in h_buckets:
                    h_buckets[key] = {"x": shift_h, "h_count": 0, "mult": mult, "lbl": h_lbl, "broad": False}
                h_buckets[key]["h_count"] += n_h

        elif sym == "O" and n_h > 0:
            is_acid = any(b.GetOtherAtom(atom).GetSymbol() == "C" and any(b2.GetBondType() == Chem.BondType.DOUBLE and b2.GetOtherAtom(b.GetOtherAtom(atom)).GetSymbol() == "O" for b2 in b.GetOtherAtom(atom).GetBonds()) for b in atom.GetBonds())
            shift_h, h_lbl = (11.4, "–COOH (ácido)") if is_acid else ((5.3, "Ar–OH (fenol)") if has_ar else (2.9, "–OH (alcohol)"))
            key = (rk, h_lbl)
            if key not in h_buckets:
                h_buckets[key] = {"x": shift_h, "h_count": 0, "mult": "sa", "lbl": h_lbl, "broad": True}
            h_buckets[key]["h_count"] += n_h
        elif sym == "N" and n_h > 0:
            shift_h, h_lbl = (3.8, "Ar–NH") if has_ar else (1.8, "–NH")
            key = (rk, h_lbl)
            if key not in h_buckets:
                h_buckets[key] = {"x": shift_h, "h_count": 0, "mult": "sa", "lbl": h_lbl, "broad": True}
            h_buckets[key]["h_count"] += n_h

    max_h = max((b["h_count"] for b in h_buckets.values()), default=1) or 1
    for b in sorted(h_buckets.values(), key=lambda z: z["x"], reverse=True):
        hnmr.append({
            "x": round(b["x"], 2),
            "int": max(0.28, min(1.0, b["h_count"] / max_h)),
            "h": b["h_count"],
            "mult": b["mult"],
            "lbl": b["lbl"],
            "broad": b["broad"],
        })
    for c in sorted(c_buckets.values(), key=lambda z: z["x"], reverse=True):
        cnmr.append({"x": round(c["x"], 1), "int": min(1.0, c["int"]), "lbl": f"{c['lbl']} (×{c['count']})"})

    # ---- 4) EM (Espectrometría de masas, m/z) ----
    m_ion = int(round(Descriptors.ExactMolWt(m)))
    ms_peaks: dict[int, tuple[float, str]] = {m_ion: (0.72, "M⁺• (ion molecular)")}
    if has_sm("[Cl]"):
        ms_peaks[m_ion + 2] = (0.24, "M+2 (isótopo ³⁷Cl, ~3:1)")
    if has_sm("[Br]"):
        ms_peaks[m_ion + 2] = (0.70, "M+2 (isótopo ⁸¹Br, ~1:1)")
    if has_sm("[CX4H3]") and m_ion > 30:
        ms_peaks[m_ion - 15] = (0.52, "M−15 (pérdida de •CH₃)")
    if has_sm("[OX2H]") and m_ion > 32:
        ms_peaks[m_ion - 18] = (0.62, "M−18 (pérdida de H₂O)")
    if has_sm("[CX3](=O)[OX2H1]") and m_ion > 50:
        ms_peaks[m_ion - 45] = (0.68, "M−45 (pérdida de •COOH)")
    if has_sm("c1ccccc1"):
        if m_ion >= 91 and has_sm("c1ccccc1[CH2,CH3,CH]"):
            ms_peaks[91] = (1.0, "m/z 91 (ion tropilio C₇H₇⁺)")
        elif m_ion >= 105 and has_sm("c1ccccc1C(=O)"):
            ms_peaks[105] = (1.0, "m/z 105 (ion benzoílo PhCO⁺)")
        if m_ion >= 77:
            ms_peaks[77] = (0.78 if 91 not in ms_peaks and 105 not in ms_peaks else 0.55, "m/z 77 (ion fenilo C₆H₅⁺)")
    if has_sm("CC(=O)") and m_ion >= 45:
        ms_peaks[43] = (0.95, "m/z 43 (ion acilio CH₃CO⁺)")
    if len(ms_peaks) == 1 and m_ion > 29:
        ms_peaks[m_ion - 15] = (0.85, "M−15 (fragmentación α)")
    if ms_peaks:
        best_mz = max(ms_peaks, key=lambda k: ms_peaks[k][0])
        # Normalizar pico base a 100%
        top = ms_peaks[best_mz][0] or 1.0
        ms = [{"x": mz, "int": v[0] / top, "lbl": v[1]} for mz, v in sorted(ms_peaks.items()) if mz > 0]
    else:
        ms = []

    # ---- 5) UV-Vis (190 → 450 nm) ----
    if has_sm("c1ccccc1"):
        uv.append({"x": 204, "int": 0.90, "w": 16, "lbl": "π → π* (banda B/E)", "desc": "Anillo aromático"})
        uv.append({"x": 254, "int": 0.45, "w": 22, "lbl": "π → π* (arom.)", "desc": "Transición bencenoide prohibida"})
        if has_sm("[$([NX3](=O)=O),$([NX3+](=O)[O-])]"):
            uv.append({"x": 270, "int": 0.65, "w": 30, "lbl": "n → π* / CT", "desc": "Grupo nitro conjugado"})
    if has_sm("[CX3]=[OX1]"):
        uv.append({"x": 280, "int": 0.28, "w": 26, "lbl": "n → π* (C=O)", "desc": "Carbonilo (banda débil)"})
    if has_sm("[CX3]=[CX3]-[CX3]=[CX3]"):
        uv.append({"x": 222, "int": 0.85, "w": 18, "lbl": "π → π* (dieno)", "desc": "Sistema conjugado"})
    if not uv:
        uv.append({"x": 195, "int": 0.30, "w": 16, "lbl": "σ → σ*", "desc": "Sin cromóforo UV cercano"})

    return {"ir": ir, "hnmr": hnmr, "cnmr": cnmr, "ms": ms, "uv": uv, "m_ion": m_ion}


def resumen_diagnostico_espectros(mol: Optional[Chem.Mol]) -> str:
    """Devuelve un resumen breve de grupos detectados, fórmula con subíndices y M⁺•."""
    if mol is None or mol.GetNumAtoms() == 0:
        return "Dibuja una estructura válida y pulsa 'Detectar del dibujo'."
    try:
        m = Chem.Mol(mol)
        Chem.SanitizeMol(m)
    except Exception:
        return "Estructura aún incompleta (revisa valencias)."
    form = rdMolDescriptors.CalcMolFormula(m).translate(_NW_SUB)
    m_ion = int(round(Descriptors.ExactMolWt(m)))
    has_sm = lambda sm: m.HasSubstructMatch(Chem.MolFromSmarts(sm))
    tags: list[str] = []
    if has_sm("[CX3](=O)[OX2H1]"): tags.append("Ác. carboxílico")
    elif has_sm("[CX3](=O)[OX2][#6]"): tags.append("Éster")
    elif has_sm("[CX3H1](=O)"): tags.append("Aldehído")
    elif has_sm("[#6][CX3](=O)[#6]"): tags.append("Cetona")
    if has_sm("[OX2H]") and not has_sm("[CX3](=O)[OX2H1]"): tags.append("O–H (alcohol/fenol)")
    if has_sm("[NX3;H2,H1]"): tags.append("N–H (amina/amida)")
    if has_sm("[$([NX3](=O)=O),$([NX3+](=O)[O-])]"): tags.append("–NO₂")
    if has_sm("[CX2]#[NX1]"): tags.append("–C≡N")
    if has_sm("[CX2]#[CX2]"): tags.append("C≡C")
    if has_sm("c1ccccc1"): tags.append("Anillo aromático")
    elif has_sm("[CX3]=[CX3]"): tags.append("Alqueno C=C")
    if has_sm("[Cl]"): tags.append("C–Cl")
    if has_sm("[Br]"): tags.append("C–Br")
    grp = ", ".join(tags) if tags else "Esqueleto saturado C–H"
    return f"Detectado: {form} · M⁺• ≈ {m_ion} m/z · Señales clave: {grp} (simulación didáctica)."


class SpectraWidget(QWidget):
    """Graficador QPainter de espectros didácticos: IR, ¹H RMN, ¹³C RMN, EM y UV-Vis."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setMinimumHeight(210)
        self.mode: str = "ir"  # ir | hnmr | cnmr | ms | uv
        self.data: dict[str, Any] = simular_espectros_rdkit(None)
        self.tema: dict[str, Any] = {
            "canvas": "#0d1a19", "border": "#284945", "bond": "#e6f2ef",
            "text": "#ecfdf5", "muted": "#94b5b0", "accent": "#10b981", "dark": True,
        }

    def set_theme(self, tema: dict[str, Any]) -> None:
        self.tema = tema
        self.update()

    def set_mode(self, mode: str) -> None:
        self.mode = mode
        self.update()

    def set_molecule(self, mol: Optional[Chem.Mol]) -> None:
        self.data = simular_espectros_rdkit(mol)
        self.update()

    def export_png(self, ruta: str) -> bool:
        pix = QPixmap(self.size())
        self.render(pix)
        return pix.save(ruta, "PNG")

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.TextAntialiasing)
        rect = self.rect()
        bg = QColor(self.tema.get("canvas", "#0d1a19"))
        muted = QColor(self.tema.get("muted", "#94b5b0"))
        text_col = QColor(self.tema.get("text", "#ecfdf5"))
        p.fillRect(rect, bg)
        p.setPen(QPen(QColor(self.tema.get("border", "#284945")), 1))
        p.drawRoundedRect(rect.adjusted(1, 1, -1, -1), 10, 10)

        gx, gy = 40.0, 28.0
        gw, gh = max(120.0, rect.width() - 62.0), max(90.0, rect.height() - 68.0)

        # Ejes y rejilla suave
        p.setPen(QPen(QColor(muted.red(), muted.green(), muted.blue(), 60), 1, Qt.DotLine))
        for i in range(1, 4):
            yy = gy + gh * (i / 4.0)
            p.drawLine(QPointF(gx, yy), QPointF(gx + gw, yy))
        p.setPen(QPen(muted, 1.2))
        p.drawLine(QPointF(gx, gy + gh), QPointF(gx + gw, gy + gh))
        p.drawLine(QPointF(gx, gy), QPointF(gx, gy + gh))

        peaks = self.data.get(self.mode, [])
        if not peaks:
            p.setPen(muted)
            p.drawText(rect, Qt.AlignCenter, "Dibuja una molécula válida para simular sus espectros.")
            p.end()
            return

        if self.mode == "ir":
            self._draw_ir(p, gx, gy, gw, gh, peaks, text_col, muted)
        elif self.mode == "hnmr":
            self._draw_hnmr(p, gx, gy, gw, gh, peaks, text_col, muted)
        elif self.mode == "cnmr":
            self._draw_cnmr(p, gx, gy, gw, gh, peaks, text_col, muted)
        elif self.mode == "ms":
            self._draw_ms(p, gx, gy, gw, gh, peaks, text_col, muted)
        else:
            self._draw_uv(p, gx, gy, gw, gh, peaks, text_col, muted)

        p.setFont(QFont("Segoe UI", 7))
        p.setPen(muted)
        p.drawText(QRectF(10, rect.height() - 18, rect.width() - 20, 14), Qt.AlignCenter, "Simulación didáctica basada en reglas + RDKit (NO experimental)")
        p.end()

    def _draw_ir(self, p: QPainter, gx, gy, gw, gh, peaks, text_col, muted) -> None:
        p.setFont(QFont("Segoe UI", 8, QFont.Bold))
        p.setPen(QColor("#a78bfa"))
        p.drawText(QRectF(gx, 6, gw, 18), Qt.AlignLeft, "IR · Transmitancia (%) vs Número de onda (cm⁻¹)")
        path = QPainterPath()
        for idx, wn in enumerate(range(4000, 499, -14)):
            trans = 0.94
            for pk in peaks:
                w = pk.get("w", 38)
                trans -= pk["int"] * 0.78 * math.exp(-((wn - pk["x"]) ** 2) / (2.0 * w * w))
            trans = max(0.08, min(0.96, trans))
            px = gx + ((4000.0 - wn) / 3500.0) * gw
            py = gy + (1.0 - trans) * gh
            if idx == 0:
                path.moveTo(px, py)
            else:
                path.lineTo(px, py)
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QColor("#a78bfa"), 2.0))
        p.drawPath(path)

        p.setFont(QFont("Segoe UI", 7, QFont.Bold))
        for pk in peaks:
            px = gx + ((4000.0 - pk["x"]) / 3500.0) * gw
            py = gy + min(0.92, pk["int"] * 0.80) * gh
            p.setPen(text_col)
            p.drawText(QRectF(px - 28, min(gy + gh - 13, py + 4), 56, 13), Qt.AlignCenter, pk["lbl"])

        p.setFont(QFont("Segoe UI", 7))
        p.setPen(muted)
        for v in (4000, 3500, 3000, 2500, 2000, 1500, 1000, 500):
            tx = gx + ((4000.0 - v) / 3500.0) * gw
            p.drawText(QRectF(tx - 16, gy + gh + 3, 32, 13), Qt.AlignCenter, str(v))

    def _draw_hnmr(self, p: QPainter, gx, gy, gw, gh, peaks, text_col, muted) -> None:
        p.setFont(QFont("Segoe UI", 8, QFont.Bold))
        p.setPen(QColor("#34d399"))
        p.drawText(QRectF(gx, 6, gw, 18), Qt.AlignLeft, "¹H RMN · Intensidad vs Desplazamiento químico δ (ppm)")
        path = QPainterPath()
        steps = 240
        for i in range(steps + 1):
            ppm = 12.0 - (12.0 * i / steps)
            amp = 0.0
            for pk in peaks:
                w = 0.14 if pk.get("broad") else 0.055
                amp += pk["int"] * math.exp(-((ppm - pk["x"]) ** 2) / (2.0 * w * w))
            amp = min(1.0, amp)
            px = gx + ((12.0 - ppm) / 12.0) * gw
            py = gy + gh - amp * (gh - 18)
            if i == 0:
                path.moveTo(px, py)
            else:
                path.lineTo(px, py)
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QColor("#34d399"), 2.0))
        p.drawPath(path)

        p.setFont(QFont("Segoe UI", 7, QFont.Bold))
        for pk in peaks:
            px = gx + ((12.0 - pk["x"]) / 12.0) * gw
            py = gy + gh - pk["int"] * (gh - 18)
            p.setPen(text_col)
            p.drawText(QRectF(px - 24, max(gy, py - 15), 48, 13), Qt.AlignCenter, f"{pk['x']:.1f} ({pk['mult']})")

        p.setFont(QFont("Segoe UI", 7))
        p.setPen(muted)
        for v in (12, 10, 8, 6, 4, 2, 0):
            tx = gx + ((12.0 - v) / 12.0) * gw
            p.drawText(QRectF(tx - 12, gy + gh + 3, 24, 13), Qt.AlignCenter, str(v))

    def _draw_cnmr(self, p: QPainter, gx, gy, gw, gh, peaks, text_col, muted) -> None:
        p.setFont(QFont("Segoe UI", 8, QFont.Bold))
        p.setPen(QColor("#38bdf8"))
        p.drawText(QRectF(gx, 6, gw, 18), Qt.AlignLeft, "¹³C RMN (desacoplado) · δ (ppm)")
        for pk in peaks:
            px = gx + ((220.0 - pk["x"]) / 220.0) * gw
            py = gy + gh - pk["int"] * (gh - 20)
            p.setPen(QPen(QColor("#38bdf8"), 2.6))
            p.drawLine(QPointF(px, gy + gh), QPointF(px, py))
            p.setFont(QFont("Segoe UI", 7, QFont.Bold))
            p.setPen(text_col)
            p.drawText(QRectF(px - 18, max(gy, py - 14), 36, 13), Qt.AlignCenter, f"{pk['x']:.0f}")

        p.setFont(QFont("Segoe UI", 7))
        p.setPen(muted)
        for v in (220, 180, 140, 100, 60, 20, 0):
            tx = gx + ((220.0 - v) / 220.0) * gw
            p.drawText(QRectF(tx - 14, gy + gh + 3, 28, 13), Qt.AlignCenter, str(v))

    def _draw_ms(self, p: QPainter, gx, gy, gw, gh, peaks, text_col, muted) -> None:
        m_ion = self.data.get("m_ion", 100)
        max_mz = max(110.0, float(m_ion) + 15.0)
        p.setFont(QFont("Segoe UI", 8, QFont.Bold))
        p.setPen(QColor("#fb7185"))
        p.drawText(QRectF(gx, 6, gw, 18), Qt.AlignLeft, f"EM · Abundancia relativa (%) vs m/z  (M⁺• ≈ {m_ion})")
        for pk in peaks:
            px = gx + (pk["x"] / max_mz) * gw
            py = gy + gh - pk["int"] * (gh - 20)
            p.setPen(QPen(QColor("#fb7185"), 3.2))
            p.drawLine(QPointF(px, gy + gh), QPointF(px, py))
            p.setFont(QFont("Segoe UI", 7, QFont.Bold))
            p.setPen(text_col)
            p.drawText(QRectF(px - 18, max(gy, py - 14), 36, 13), Qt.AlignCenter, str(pk["x"]))

        p.setFont(QFont("Segoe UI", 7))
        p.setPen(muted)
        for frac in (0, 0.25, 0.5, 0.75, 1.0):
            v = int(round(max_mz * frac))
            tx = gx + frac * gw
            p.drawText(QRectF(tx - 14, gy + gh + 3, 28, 13), Qt.AlignCenter, str(v))

    def _draw_uv(self, p: QPainter, gx, gy, gw, gh, peaks, text_col, muted) -> None:
        p.setFont(QFont("Segoe UI", 8, QFont.Bold))
        p.setPen(QColor("#facc15"))
        p.drawText(QRectF(gx, 6, gw, 18), Qt.AlignLeft, "UV-Vis · Absorbancia vs Longitud de onda λ (nm)")
        path = QPainterPath()
        for i in range(131):
            nm = 190.0 + (260.0 * i / 130.0)
            amp = 0.0
            for pk in peaks:
                w = pk.get("w", 20)
                amp += pk["int"] * math.exp(-((nm - pk["x"]) ** 2) / (2.0 * w * w))
            amp = min(1.0, amp)
            px = gx + ((nm - 190.0) / 260.0) * gw
            py = gy + gh - amp * (gh - 20)
            if i == 0:
                path.moveTo(px, py)
            else:
                path.lineTo(px, py)
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QColor("#facc15"), 2.2))
        p.drawPath(path)

        p.setFont(QFont("Segoe UI", 7, QFont.Bold))
        for pk in peaks:
            px = gx + ((pk["x"] - 190.0) / 260.0) * gw
            py = gy + gh - pk["int"] * (gh - 20)
            p.setPen(text_col)
            p.drawText(QRectF(px - 26, max(gy, py - 15), 52, 13), Qt.AlignCenter, f"{pk['x']} nm")

        p.setFont(QFont("Segoe UI", 7))
        p.setPen(muted)
        for v in (190, 250, 300, 350, 400, 450):
            tx = gx + ((v - 190.0) / 260.0) * gw
            p.drawText(QRectF(tx - 14, gy + gh + 3, 28, 13), Qt.AlignCenter, str(v))


def _reproducir_sonido_burbuja() -> None:
    """Reproduce un sonido suave de burbuja sintetizado en memoria (100% offline, sin archivos externos)."""
    def _play() -> None:
        try:
            import io
            import struct
            import sys as _sys
            import wave
            if _sys.platform != "win32":
                return
            import winsound
            sr = 44100
            dur = 0.27
            n = int(sr * dur)
            frames = bytearray()
            phase1 = 0.0
            phase2 = 0.0
            for i in range(n):
                t = i / sr
                # Burbuja principal: chirp suave 310 Hz -> 1020 Hz
                sample = 0.0
                if t <= 0.155:
                    u = t / 0.155
                    f1 = 310.0 + 710.0 * (u ** 1.35)
                    phase1 += 2.0 * math.pi * f1 / sr
                    env1 = math.sin(math.pi * u) ** 0.7 * (1.0 - 0.55 * u)
                    sample += 0.36 * env1 * math.sin(phase1)
                # Eco armónico suave de segunda burbuja
                if 0.105 <= t <= 0.245:
                    u2 = (t - 0.105) / 0.140
                    f2 = 580.0 + 760.0 * (u2 ** 1.25)
                    phase2 += 2.0 * math.pi * f2 / sr
                    env2 = math.sin(math.pi * u2) ** 0.8 * (1.0 - 0.4 * u2)
                    sample += 0.18 * env2 * math.sin(phase2)
                val = max(-32767, min(32767, int(sample * 32767)))
                frames += struct.pack("<h", val)
            buf = io.BytesIO()
            with wave.open(buf, "wb") as wf:
                wf.setnchannels(1)
                wf.setsampwidth(2)
                wf.setframerate(sr)
                wf.writeframes(bytes(frames))
            winsound.PlaySound(buf.getvalue(), winsound.SND_MEMORY)
        except Exception:
            pass
    try:
        import threading
        threading.Thread(target=_play, daemon=True).start()
    except Exception:
        pass


def _recortar_logo_sin_blanco(pix: QPixmap) -> QPixmap:
    """Elimina por flood-fill desde los bordes el fondo blanco exterior (conservando el LQO blanco) y recorta centrado."""
    if pix.isNull():
        return pix
    from collections import deque
    from PySide6.QtGui import QImage
    img = pix.toImage().convertToFormat(QImage.Format_ARGB32)
    w, h = img.width(), img.height()
    if w < 4 or h < 4:
        return pix

    def _es_fondo_blanco(x: int, y: int) -> bool:
        c = img.pixelColor(x, y)
        if c.alpha() < 28:
            return True
        r, g, b = c.red(), c.green(), c.blue()
        mx, mn = max(r, g, b), min(r, g, b)
        # Blanco / gris muy claro / azul hielo muy pálido del margen exterior
        return (r >= 205 and g >= 205 and b >= 205 and (mx - mn) <= 40) or (r + g + b >= 675)

    visited = [[False] * w for _ in range(h)]
    q: deque[tuple[int, int]] = deque()
    for x in range(w):
        for y in (0, h - 1):
            if not visited[y][x] and _es_fondo_blanco(x, y):
                visited[y][x] = True
                q.append((x, y))
    for y in range(h):
        for x in (0, w - 1):
            if not visited[y][x] and _es_fondo_blanco(x, y):
                visited[y][x] = True
                q.append((x, y))

    while q:
        cx, cy = q.popleft()
        img.setPixelColor(cx, cy, QColor(0, 0, 0, 0))
        for nx, ny in ((cx - 1, cy), (cx + 1, cy), (cx, cy - 1), (cx, cy + 1)):
            if 0 <= nx < w and 0 <= ny < h and not visited[ny][nx] and _es_fondo_blanco(nx, ny):
                visited[ny][nx] = True
                q.append((nx, ny))

    # Caja delimitadora ajustada a los píxeles visibles del logo
    min_x, min_y, max_x, max_y = w, h, -1, -1
    for y in range(h):
        for x in range(w):
            if img.pixelColor(x, y).alpha() > 25:
                if x < min_x: min_x = x
                if y < min_y: min_y = y
                if x > max_x: max_x = x
                if y > max_y: max_y = y
    if max_x >= min_x and max_y >= min_y:
        img = img.copy(min_x, min_y, max_x - min_x + 1, max_y - min_y + 1)
    return QPixmap.fromImage(img)


class AppSheenSweepOverlay(QWidget):
    """Brillo vertical luminoso que recorre y rodea toda la ventana principal UNA sola vez al abrir."""

    def __init__(self, target: QWidget, duration_ms: int = 920):
        super().__init__(target)
        self._target = target
        self._duration_ms = max(400, duration_ms)
        self._progress = 0.0
        self._step_ms = 16
        self._running = False
        self.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WA_NoSystemBackground, True)
        self.setGeometry(target.rect())
        target.installEventFilter(self)
        self._timer = QTimer(self)
        self._timer.setInterval(self._step_ms)
        self._timer.timeout.connect(self._tick)

    def eventFilter(self, obj, event):
        from PySide6.QtCore import QEvent
        if obj is self._target and event.type() == QEvent.Resize:
            self.setGeometry(self._target.rect())
        return super().eventFilter(obj, event)

    def start(self) -> None:
        self.setGeometry(self._target.rect())
        self._progress = 0.0
        self._running = True
        self.show()
        self.raise_()
        self._timer.start()

    def _tick(self) -> None:
        self._progress += self._step_ms / float(self._duration_ms)
        if self._progress >= 1.0:
            self._progress = 1.0
            self._running = False
            self._timer.stop()
            try:
                self._target.removeEventFilter(self)
            except Exception:
                pass
            self.hide()
            self.deleteLater()
            return
        self.update()

    def paintEvent(self, event) -> None:
        if not self._running:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = float(self.width()), float(self.height())
        t = self._progress
        # Curva suave ease-in-out para un barrido continuo y limpio
        e = t * t * (3.0 - 2.0 * t)
        beam_w = max(140.0, w * 0.24)
        cx = -beam_w * 0.75 + e * (w + beam_w * 1.5)
        fade = math.sin(math.pi * max(0.0, min(1.0, t))) ** 0.45

        # Banda vertical translúcida que ilumina todo el alto de la app
        grad = QLinearGradient(cx - beam_w / 2.0, 0.0, cx + beam_w / 2.0, 0.0)
        grad.setColorAt(0.0, QColor(56, 189, 248, 0))
        grad.setColorAt(0.32, QColor(56, 189, 248, int(44 * fade)))
        grad.setColorAt(0.50, QColor(240, 253, 255, int(115 * fade)))
        grad.setColorAt(0.68, QColor(52, 211, 153, int(48 * fade)))
        grad.setColorAt(1.0, QColor(52, 211, 153, 0))
        p.fillRect(QRectF(0.0, 0.0, w, h), QBrush(grad))

        # Resplandor que rodea el perímetro completo de la ventana siguiendo el barrido
        edge_grad = QLinearGradient(cx - beam_w * 0.9, 0.0, cx + beam_w * 0.9, 0.0)
        edge_grad.setColorAt(0.0, QColor(56, 189, 248, int(35 * fade)))
        edge_grad.setColorAt(0.45, QColor(186, 230, 253, int(220 * fade)))
        edge_grad.setColorAt(0.50, QColor(255, 255, 255, int(245 * fade)))
        edge_grad.setColorAt(0.55, QColor(110, 231, 183, int(220 * fade)))
        edge_grad.setColorAt(1.0, QColor(52, 211, 153, int(35 * fade)))
        p.setPen(QPen(QBrush(edge_grad), 4.5))
        p.setBrush(Qt.NoBrush)
        p.drawRoundedRect(QRectF(2.5, 2.5, max(1.0, w - 5.0), max(1.0, h - 5.0)), 6.0, 6.0)
        p.end()


class CrystalSplashWidget(QDialog):
    """Animación de arranque: hexágono cristalino centrado con LQO sin fondo blanco, sonido burbuja y explosión."""

    finished_splash = Signal()

    def __init__(self, app_icon: Optional[QIcon] = None, duration_ms: int = 2250, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Dialog)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.resize(560, 440)
        self._app_icon = app_icon
        self._logo_pix: Optional[QPixmap] = None
        if app_icon is not None and not app_icon.isNull():
            raw = app_icon.pixmap(256, 256)
            self._logo_pix = _recortar_logo_sin_blanco(raw)
        self._progress: float = 0.0
        self._duration_ms = max(1200, duration_ms)
        self._step_ms = 16
        self._done = False
        self._sound_played = False
        # Partículas radiales para la explosión final
        self._particles: list[tuple[float, float, float, QColor]] = []
        pal = [
            QColor(186, 230, 253),
            QColor(56, 189, 248),
            QColor(110, 231, 183),
            QColor(255, 255, 255),
            QColor(52, 211, 153),
        ]
        for i in range(32):
            ang = (2.0 * math.pi * i) / 32.0 + (0.09 if i % 2 else -0.06)
            spd = 115.0 + (i % 5) * 28.0
            sz = 4.5 + (i % 4) * 2.2
            self._particles.append((ang, spd, sz, pal[i % len(pal)]))
        self._timer = QTimer(self)
        self._timer.setInterval(self._step_ms)
        self._timer.timeout.connect(self._tick)

    def start(self) -> None:
        from PySide6.QtWidgets import QApplication
        scr = QApplication.primaryScreen()
        if scr is not None:
            geo = scr.availableGeometry()
            self.move(geo.center().x() - self.width() // 2, geo.center().y() - self.height() // 2)
        self._progress = 0.0
        self._done = False
        self._sound_played = False
        self.show()
        self._timer.start()

    def mousePressEvent(self, event) -> None:
        # Clic permite saltar la animación si el usuario lo desea
        self._finish()

    def _tick(self) -> None:
        if not self._sound_played and self._progress >= 0.02:
            self._sound_played = True
            _reproducir_sonido_burbuja()
        self._progress += self._step_ms / float(self._duration_ms)
        if self._progress >= 1.0:
            self._progress = 1.0
            self._finish()
            return
        self.update()

    def _finish(self) -> None:
        if self._done:
            return
        self._done = True
        self._timer.stop()
        self.close()
        self.finished_splash.emit()

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.SmoothPixmapTransform)

        w, h = float(self.width()), float(self.height())
        t = self._progress
        cx, cy = w / 2.0, h / 2.0 - 16.0

        # Fase 1: Entrada elástica suave (0.00 -> 0.25)
        enter = min(1.0, t / 0.25)
        scale_in = 0.68 + 0.32 * (1.0 - (1.0 - enter) ** 3)

        # Fase 2: Explosión radial (0.68 -> 1.00)
        burst_raw = max(0.0, (t - 0.68) / 0.32)
        burst = 1.0 - (1.0 - burst_raw) ** 3
        scale = scale_in * (1.0 + 1.35 * burst)
        logo_fade = max(0.0, 1.0 - burst_raw * 1.15)
        text_fade = min(1.0, t / 0.18) * max(0.0, 1.0 - burst_raw * 1.6)

        # Halo exterior cristalino
        halo_r = (140.0 + 110.0 * burst) * min(scale_in, 1.0)
        halo_alpha = int(125 * logo_fade)
        if halo_alpha > 0:
            halo = QRadialGradient(cx, cy, max(10.0, halo_r))
            halo.setColorAt(0.0, QColor(56, 189, 248, halo_alpha))
            halo.setColorAt(0.45, QColor(16, 185, 129, int(halo_alpha * 0.45)))
            halo.setColorAt(1.0, QColor(10, 20, 30, 0))
            p.setBrush(QBrush(halo))
            p.setPen(Qt.NoPen)
            p.drawEllipse(QPointF(cx, cy), halo_r, halo_r)

        # Ondas expansivas tipo burbuja + fragmentos cristalinos al explotar
        if burst_raw > 0.0:
            ring_alpha = int(210 * (1.0 - burst_raw))
            for idx_r, mult in enumerate((1.0, 0.72)):
                rr = 86.0 + 150.0 * burst * mult
                rc = QColor(186, 230, 253, ring_alpha) if idx_r == 0 else QColor(110, 231, 183, int(ring_alpha * 0.85))
                p.setPen(QPen(rc, max(1.0, 3.8 * (1.0 - burst_raw))))
                p.setBrush(Qt.NoBrush)
                p.drawEllipse(QPointF(cx, cy), rr, rr)

            for ang, spd, sz, col in self._particles:
                dist = 36.0 + spd * burst
                px = cx + math.cos(ang) * dist
                py = cy + math.sin(ang) * dist
                pc = QColor(col)
                pc.setAlpha(int(235 * (1.0 - burst_raw)))
                pr = max(1.0, sz * (1.0 - 0.55 * burst_raw))
                p.setBrush(QBrush(pc))
                p.setPen(Qt.NoPen)
                p.drawEllipse(QPointF(px, py), pr, pr)

        # Hexágono cristalino contenedor con logo recortado y centrado
        if logo_fade > 0.01:
            p.save()
            p.setOpacity(logo_fade)
            p.translate(cx, cy)
            p.scale(scale, scale)
            hex_r = 92.0
            hex_path = QPainterPath()
            inner_hex = QPainterPath()
            for i in range(6):
                ang = math.radians(-90 + i * 60)
                pt = QPointF(hex_r * math.cos(ang), hex_r * math.sin(ang))
                pt_in = QPointF((hex_r - 3.5) * math.cos(ang), (hex_r - 3.5) * math.sin(ang))
                if i == 0:
                    hex_path.moveTo(pt)
                    inner_hex.moveTo(pt_in)
                else:
                    hex_path.lineTo(pt)
                    inner_hex.lineTo(pt_in)
            hex_path.closeSubpath()
            inner_hex.closeSubpath()

            glass = QLinearGradient(-hex_r, -hex_r, hex_r, hex_r)
            glass.setColorAt(0.0, QColor(15, 29, 44, 240))
            glass.setColorAt(0.45, QColor(20, 42, 54, 242))
            glass.setColorAt(1.0, QColor(14, 52, 48, 238))
            p.fillPath(hex_path, QBrush(glass))

            # Recortar estrictamente al interior del hexágono
            p.save()
            p.setClipPath(inner_hex)
            if self._logo_pix is not None and not self._logo_pix.isNull():
                target_sz = 152
                scaled_logo = self._logo_pix.scaled(
                    target_sz, target_sz, Qt.KeepAspectRatio, Qt.SmoothTransformation
                )
                p.drawPixmap(
                    QPointF(-scaled_logo.width() / 2.0, -scaled_logo.height() / 2.0),
                    scaled_logo,
                )
            else:
                p.setPen(QColor("#ecfdf5"))
                p.setFont(QFont("Segoe UI", 38, QFont.Bold))
                p.drawText(QRectF(-76, -34, 152, 68), Qt.AlignCenter, "LQO")

            # Reflejo diagonal cristalino cruzando el hexágono (t: 0.14 -> 0.64)
            if 0.10 <= t <= 0.68:
                sweep_t = max(-0.35, min(1.35, (t - 0.14) / 0.50))
                sx = -175.0 + sweep_t * 350.0
                sheen = QLinearGradient(sx - 34.0, -hex_r, sx + 34.0, hex_r)
                sheen.setColorAt(0.0, QColor(255, 255, 255, 0))
                sheen.setColorAt(0.48, QColor(255, 255, 255, 160))
                sheen.setColorAt(0.54, QColor(186, 230, 253, 175))
                sheen.setColorAt(1.0, QColor(255, 255, 255, 0))
                p.fillRect(QRectF(-hex_r - 10, -hex_r - 10, (hex_r + 10) * 2, (hex_r + 10) * 2), QBrush(sheen))
            p.restore()

            # Borde biselado tipo cristal nítido
            p.setPen(QPen(QColor(56, 189, 248, 125), 6.0))
            p.drawPath(hex_path)
            p.setPen(QPen(QColor(235, 250, 255, 225), 2.3))
            p.drawPath(hex_path)
            p.restore()

        # Texto inferior legible sobre cualquier fondo
        if text_fade > 0.02:
            p.save()
            p.setOpacity(text_fade)
            pill_r = QRectF(cx - 175.0, h - 98.0, 350.0, 60.0)
            p.setBrush(QColor(9, 19, 30, 178))
            p.setPen(QPen(QColor(110, 231, 183, 95), 1.1))
            p.drawRoundedRect(pill_r, 14.0, 14.0)
            p.setFont(QFont("Segoe UI", 15, QFont.Bold))
            p.setPen(QColor(236, 253, 245))
            p.drawText(QRectF(pill_r.left() + 10, pill_r.top() + 8, pill_r.width() - 20, 26), Qt.AlignCenter, "LQO · Química Orgánica")
            p.setFont(QFont("Segoe UI", 9))
            p.setPen(QColor(167, 243, 208))
            p.drawText(QRectF(pill_r.left() + 10, pill_r.top() + 34, pill_r.width() - 20, 18), Qt.AlignCenter, "Cargando motor químico RDKit…  (clic para entrar)")
            p.restore()
        p.end()


class ReactionSchemeWidget(QWidget):
    """Dibuja un esquema completo: Reactante —[Reactivo / Solvente]→ Producto + Subproducto."""

    def __init__(self, compact: bool = False, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.compact = compact
        self.setMinimumHeight(74 if compact else 118)
        self.data: dict[str, Any] = {}
        self.tema: dict[str, Any] = {
            "canvas": "#0d1a19", "border": "#284945", "text": "#ecfdf5",
            "muted": "#94b5b0", "accent": "#10b981", "panel2": "#182e2c", "dark": True,
        }

    def set_theme(self, tema: dict[str, Any]) -> None:
        self.tema = tema
        self.update()

    def set_reaction(self, data: dict[str, Any]) -> None:
        self.data = data or {}
        self.update()

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.TextAntialiasing)
        rect = self.rect()
        bg = QColor(self.tema.get("canvas", "#0d1a19"))
        panel2 = QColor(self.tema.get("panel2", "#182e2c"))
        border = QColor(self.tema.get("border", "#284945"))
        accent = QColor(self.tema.get("accent", "#10b981"))
        text_col = QColor(self.tema.get("text", "#ecfdf5"))
        muted = QColor(self.tema.get("muted", "#94b5b0"))

        p.fillRect(rect, bg)
        p.setPen(QPen(border, 1.2))
        p.drawRoundedRect(rect.adjusted(1, 1, -1, -1), 9, 9)

        if not self.data:
            p.setPen(muted)
            p.drawText(rect, Qt.AlignCenter, "Pulsa 'Predecir reacción' para ver el esquema completo.")
            p.end()
            return

        w, h = float(rect.width()), float(rect.height())
        pad = 10.0
        box_w = max(84.0, min(195.0, (w - pad * 4.0) * 0.30))
        box_h = max(44.0, h - (24.0 if self.compact else 34.0))
        cy = h / 2.0 + (2.0 if self.compact else 0.0)
        left_r = QRectF(pad, cy - box_h / 2.0, box_w, box_h)
        right_r = QRectF(w - pad - box_w, cy - box_h / 2.0, box_w, box_h)

        # Caja reactante
        p.setBrush(panel2)
        p.setPen(QPen(border, 1.2))
        p.drawRoundedRect(left_r, 8, 8)
        p.setFont(QFont("Segoe UI", 7 if self.compact else 7, QFont.Bold))
        p.setPen(muted)
        p.drawText(left_r.adjusted(6, 4, -6, 0), Qt.AlignHCenter | Qt.AlignTop, "REACTANTE")
        p.setFont(QFont("Segoe UI", 8 if self.compact else 9, QFont.Bold))
        p.setPen(text_col)
        r_nom = str(self.data.get("sustrato_nombre", "Sustrato"))
        p.drawText(left_r.adjusted(5, 16, -5, -4), Qt.AlignCenter | Qt.TextWordWrap, r_nom)

        # Caja producto (+ subproducto)
        sin_rxn = bool(self.data.get("sin_reaccion"))
        p_border = QColor("#f59e0b") if sin_rxn else accent
        p.setBrush(panel2)
        p.setPen(QPen(p_border, 1.5))
        p.drawRoundedRect(right_r, 8, 8)
        p.setFont(QFont("Segoe UI", 7, QFont.Bold))
        p.setPen(p_border)
        p.drawText(right_r.adjusted(6, 4, -6, 0), Qt.AlignHCenter | Qt.AlignTop, "SIN REACCIÓN" if sin_rxn else "PRODUCTO")
        p.setFont(QFont("Segoe UI", 8 if self.compact else 9, QFont.Bold))
        p.setPen(text_col)
        p_nom = str(self.data.get("producto_nombre", "—"))
        subp = str(self.data.get("subproductos", "—"))
        if subp and subp != "—" and not self.compact:
            p_txt = f"{p_nom}\n+ {subp}"
        else:
            p_txt = p_nom
        p.drawText(right_r.adjusted(5, 16, -5, -4), Qt.AlignCenter | Qt.TextWordWrap, p_txt)

        # Flecha central con reactivo arriba y solvente/condiciones abajo
        ax1 = left_r.right() + 8.0
        ax2 = right_r.left() - 8.0
        if ax2 - ax1 < 30.0:
            p.end()
            return
        arrow_col = QColor("#f59e0b") if sin_rxn else accent
        p.setPen(QPen(arrow_col, 2.4, Qt.DashLine if sin_rxn else Qt.SolidLine, Qt.RoundCap))
        p.drawLine(QPointF(ax1, cy), QPointF(ax2 - 6.0, cy))
        p.setBrush(arrow_col)
        p.setPen(Qt.NoPen)
        p.drawPolygon(QPolygonF([
            QPointF(ax2, cy),
            QPointF(ax2 - 9.0, cy - 5.0),
            QPointF(ax2 - 9.0, cy + 5.0),
        ]))

        mid_r_top = QRectF(ax1 - 4.0, max(2.0, cy - 36.0 if not self.compact else cy - 28.0), (ax2 - ax1) + 8.0, 26.0 if self.compact else 32.0)
        mid_r_bot = QRectF(ax1 - 4.0, cy + 5.0, (ax2 - ax1) + 8.0, 28.0 if self.compact else 34.0)
        p.setFont(QFont("Segoe UI", 7 if self.compact else 8, QFont.Bold))
        p.setPen(QColor("#38bdf8"))
        p.drawText(mid_r_top, Qt.AlignHCenter | Qt.AlignBottom | Qt.TextWordWrap, str(self.data.get("reactivo_arriba", "")))
        p.setFont(QFont("Segoe UI", 7 if self.compact else 7))
        p.setPen(muted)
        solv_txt = str(self.data.get("solvente_abajo", ""))
        p.drawText(mid_r_bot, Qt.AlignHCenter | Qt.AlignTop | Qt.TextWordWrap, solv_txt)

        if not self.compact and self.data.get("mecanismo"):
            p.setFont(QFont("Segoe UI", 7, QFont.Bold))
            p.setPen(muted)
            p.drawText(QRectF(10, h - 16, w - 20, 14), Qt.AlignCenter, f"Mecanismo: {self.data.get('mecanismo')}")
        p.end()


class StudySlideCanvas(QWidget):
    """Lienzo animado didáctico para diapositivas de Estudio y refuerzo visual del bot Dudas."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setMinimumHeight(148)
        self.anim_tipo: str = "alcano_nom"
        self.reaccion_txt: str = ""
        self.solvente_txt: str = ""
        self._phase: float = 0.0
        self.tema: dict[str, Any] = {
            "canvas": "#0d1a19", "border": "#284945", "text": "#ecfdf5",
            "muted": "#94b5b0", "accent": "#10b981", "bond": "#e6f2ef", "dark": True,
        }
        self._timer = QTimer(self)
        self._timer.setInterval(45)
        self._timer.timeout.connect(self._tick)
        self._timer.start()

    def set_theme(self, tema: dict[str, Any]) -> None:
        self.tema = tema
        self.update()

    def set_content(self, anim_tipo: str, reaccion_txt: str = "", solvente_txt: str = "") -> None:
        self.anim_tipo = anim_tipo or "alcano_nom"
        self.reaccion_txt = reaccion_txt or ""
        self.solvente_txt = solvente_txt or ""
        self._phase = 0.0
        self.update()

    def _tick(self) -> None:
        if self.isVisible():
            self._phase = (self._phase + 0.025) % 1.0
            self.update()

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.TextAntialiasing)
        rect = self.rect()
        bg = QColor(self.tema.get("canvas", "#0d1a19"))
        border = QColor(self.tema.get("border", "#284945"))
        accent = QColor(self.tema.get("accent", "#10b981"))
        bond = QColor(self.tema.get("bond", "#e6f2ef"))
        text_col = QColor(self.tema.get("text", "#ecfdf5"))
        muted = QColor(self.tema.get("muted", "#94b5b0"))

        p.fillRect(rect, bg)
        p.setPen(QPen(border, 1.2))
        p.drawRoundedRect(rect.adjusted(1, 1, -1, -1), 10, 10)

        w, h = float(rect.width()), float(rect.height())
        cx, cy = w / 2.0, h * 0.44
        pulse = 0.5 + 0.5 * math.sin(self._phase * 2.0 * math.pi)

        if self.anim_tipo in ("sea_benceno", "sea_orient", "fenol_rxn"):
            r = min(w, h) * 0.24
            pts = [QPointF(cx - 70 + r * math.cos(math.radians(-90 + i * 60)), cy + r * math.sin(math.radians(-90 + i * 60))) for i in range(6)]
            p.setPen(QPen(bond, 2.5))
            for i in range(6):
                p.drawLine(pts[i], pts[(i + 1) % 6])
            p.setPen(QPen(QColor("#a78bfa"), 1.8, Qt.DashLine))
            p.drawEllipse(QPointF(cx - 70, cy), r * 0.58, r * 0.58)
            # Sustituyente superior en fenol / orientacion
            top_lbl = "–OH" if self.anim_tipo == "fenol_rxn" else ("–G" if self.anim_tipo == "sea_orient" else "H")
            p.setPen(QPen(accent, 2.2))
            p.drawLine(pts[0], QPointF(pts[0].x(), pts[0].y() - 22))
            p.setFont(QFont("Segoe UI", 9, QFont.Bold))
            p.setPen(QColor("#38bdf8" if self.anim_tipo == "fenol_rxn" else accent))
            p.drawText(QRectF(pts[0].x() - 24, pts[0].y() - 40, 48, 18), Qt.AlignCenter, top_lbl)

            # Electrófilo / Br2 acercándose
            ex = cx + 25.0 + (1.0 - self._phase) * 58.0
            e_lbl = "3 Br₂" if self.anim_tipo == "fenol_rxn" else "E⁺"
            p.setBrush(QColor(250, 204, 21, int(110 + 90 * pulse)))
            p.setPen(QPen(QColor("#facc15"), 1.8))
            p.drawEllipse(QPointF(ex, cy), 17, 17)
            p.setPen(QColor("#111827"))
            p.setFont(QFont("Segoe UI", 8, QFont.Bold))
            p.drawText(QRectF(ex - 20, cy - 10, 40, 20), Qt.AlignCenter, e_lbl)

            # Destello en posiciones orto / para
            if self.anim_tipo in ("sea_orient", "fenol_rxn"):
                for idx in (1, 3, 5):
                    p.setBrush(QColor(52, 211, 153, int(90 + 130 * pulse)))
                    p.setPen(Qt.NoPen)
                    p.drawEllipse(pts[idx], 7, 7)

        elif self.anim_tipo in ("radical_hal",):
            # Ruptura homolítica animada: Cl—Cl -> Cl•  +  Cl•
            gap = 12.0 + self._phase * 48.0
            p.setPen(QPen(QColor("#facc15"), 2.0, Qt.DashLine))
            p.drawText(QRectF(cx - 50, cy - 42, 100, 18), Qt.AlignCenter, "hν (luz UV)")
            for sgn in (-1.0, 1.0):
                px = cx + sgn * gap
                p.setBrush(QColor("#22c55e"))
                p.setPen(Qt.NoPen)
                p.drawEllipse(QPointF(px, cy), 18, 18)
                p.setPen(QColor("#052e16"))
                p.setFont(QFont("Segoe UI", 10, QFont.Bold))
                p.drawText(QRectF(px - 18, cy - 11, 36, 22), Qt.AlignCenter, "Cl•")
            if self._phase < 0.25:
                p.setPen(QPen(bond, 3.0))
                p.drawLine(QPointF(cx - 4, cy), QPointF(cx + 4, cy))

        elif self.anim_tipo in ("alqueno_ez", "e2_zaitsev", "add_hbr", "anti_mark", "bromination", "epox_ozon"):
            # Doble enlace C=C central + partícula atacante
            p.setPen(QPen(bond, 3.0, Qt.SolidLine, Qt.RoundCap))
            p.drawLine(QPointF(cx - 42, cy - 5), QPointF(cx + 42, cy - 5))
            p.drawLine(QPointF(cx - 42, cy + 5), QPointF(cx + 42, cy + 5))
            p.setPen(QPen(accent, 2.2))
            p.drawLine(QPointF(cx - 42, cy), QPointF(cx - 72, cy - 26))
            p.drawLine(QPointF(cx + 42, cy), QPointF(cx + 72, cy + (26 if self.anim_tipo == "alqueno_ez" else -26)))
            p.setFont(QFont("Segoe UI", 9, QFont.Bold))
            p.setPen(text_col)
            p.drawText(QRectF(cx - 98, cy - 42, 34, 18), Qt.AlignCenter, "R")
            p.drawText(QRectF(cx + 64, cy + (16 if self.anim_tipo == "alqueno_ez" else -42), 34, 18), Qt.AlignCenter, "R'")
            # Especie entrante animada
            att_lbl = {"add_hbr": "H⁺", "anti_mark": "Br• / BH₃", "bromination": "Br₂", "epox_ozon": "O / O₃", "e2_zaitsev": "B⁻"}.get(self.anim_tipo, "π")
            ay = cy - 44.0 + self._phase * 24.0
            p.setBrush(QColor(56, 189, 248, 210))
            p.setPen(Qt.NoPen)
            p.drawRoundedRect(QRectF(cx - 32, ay - 12, 64, 22), 8, 8)
            p.setPen(QColor("#082f49"))
            p.setFont(QFont("Segoe UI", 8, QFont.Bold))
            p.drawText(QRectF(cx - 32, ay - 12, 64, 22), Qt.AlignCenter, att_lbl)

        elif self.anim_tipo in ("alquino_acid", "alquino_red", "alkyne_hydration"):
            # Triple enlace lineal C≡C
            p.setPen(QPen(bond, 2.6, Qt.SolidLine, Qt.RoundCap))
            for dy in (-7, 0, 7):
                p.drawLine(QPointF(cx - 46, cy + dy), QPointF(cx + 46, cy + dy))
            p.setPen(QPen(accent, 2.2))
            p.drawLine(QPointF(cx - 88, cy), QPointF(cx - 46, cy))
            p.drawLine(QPointF(cx + 46, cy), QPointF(cx + 88, cy))
            p.setFont(QFont("Segoe UI", 9, QFont.Bold))
            p.setPen(text_col)
            p.drawText(QRectF(cx - 118, cy - 10, 30, 20), Qt.AlignCenter, "R")
            p.drawText(QRectF(cx + 88, cy - 10, 48, 20), Qt.AlignCenter, "H" if self.anim_tipo == "alquino_acid" else "R'")
            dot_x = cx - 42.0 + self._phase * 84.0
            p.setBrush(QColor("#a78bfa"))
            p.setPen(Qt.NoPen)
            p.drawEllipse(QPointF(dot_x, cy - 18), 5.5, 5.5)

        else:
            # Alcano zigzag animado (C-C-C-C)
            z_pts = [
                QPointF(cx - 90, cy + 12),
                QPointF(cx - 45, cy - 14),
                QPointF(cx, cy + 12),
                QPointF(cx + 45, cy - 14),
                QPointF(cx + 90, cy + 12),
            ]
            p.setPen(QPen(bond, 3.0, Qt.SolidLine, Qt.RoundCap))
            for i in range(len(z_pts) - 1):
                p.drawLine(z_pts[i], z_pts[i + 1])
            active_idx = int(self._phase * len(z_pts)) % len(z_pts)
            for i, pt in enumerate(z_pts):
                rad = 11.0 if i == active_idx else 6.0
                p.setBrush(accent if i == active_idx else QColor("#38bdf8"))
                p.setPen(Qt.NoPen)
                p.drawEllipse(pt, rad, rad)
                if i == active_idx:
                    p.setPen(QColor("#052e16"))
                    p.setFont(QFont("Segoe UI", 8, QFont.Bold))
                    p.drawText(QRectF(pt.x() - 14, pt.y() - 10, 28, 20), Qt.AlignCenter, f"C{i+1}")

        # Pie de reacción y solvente
        p.setFont(QFont("Segoe UI", 8, QFont.Bold))
        p.setPen(QColor("#6ee7b7") if bool(self.tema.get("dark", True)) else accent)
        p.drawText(QRectF(10, h - 42, w - 20, 20), Qt.AlignCenter, self.reaccion_txt)
        p.setFont(QFont("Segoe UI", 7))
        p.setPen(muted)
        p.drawText(QRectF(10, h - 22, w - 20, 18), Qt.AlignCenter, self.solvente_txt)
        p.end()

# ==================== 5. VENTANA PRINCIPAL 3 ZONAS ====================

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

# ==================== 6. PUNTO DE ENTRADA ====================

def resolver_ruta_recurso(relativa: str) -> Path:
    """Funciona tanto en desarrollo como dentro del ejecutable PyInstaller 5/6."""
    candidatos: list[Path] = []
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        candidatos.append(Path(meipass))
    if getattr(sys, "frozen", False):
        exe_dir = Path(sys.executable).resolve().parent
        candidatos.append(exe_dir)
        candidatos.append(exe_dir / "_internal")
    else:
        candidatos.append(Path(__file__).resolve().parent)
    for base in candidatos:
        ruta = base / relativa
        if ruta.exists():
            return ruta
    return (candidatos[0] if candidatos else Path.cwd()) / relativa


def instalar_excepthook() -> None:
    """Muestra un error claro en ventana en vez de fallos genéricos o cierres silenciosos."""
    import traceback

    def _manejar_error(exc_type, exc_value, exc_tb) -> None:
        detalle = "".join(traceback.format_exception(exc_type, exc_value, exc_tb))
        try:
            log_dir = Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "LQO"
            log_dir.mkdir(parents=True, exist_ok=True)
            (log_dir / "lqo_error.log").write_text(detalle, encoding="utf-8")
        except Exception:
            pass
        try:
            app_inst = QApplication.instance()
            if app_inst is not None:
                resumen = f"{exc_type.__name__}: {exc_value}"
                QMessageBox.critical(
                    None,
                    "LQO - Error inesperado",
                    f"Ocurrió un error al ejecutar LQO:\n\n{resumen}\n\nSe guardó el detalle en %LOCALAPPDATA%\\LQO\\lqo_error.log",
                )
        except Exception:
            pass
        sys.__excepthook__(exc_type, exc_value, exc_tb)

    sys.excepthook = _manejar_error


def crear_icono_temporal() -> QIcon:
    """Genera un icono temporal LQO si icon.ico / icon.png aún no existen."""
    pix = QPixmap(256, 256)
    pix.fill(QColor("#1e0b3a"))
    painter = QPainter(pix)
    painter.setRenderHint(QPainter.Antialiasing)
    painter.setPen(QPen(QColor("#34d399"), 10))
    painter.setBrush(Qt.NoBrush)
    painter.drawRoundedRect(14, 14, 228, 228, 42, 42)
    painter.setPen(QColor("#ffffff"))
    painter.setFont(QFont("Segoe UI", 72, QFont.Bold))
    painter.drawText(pix.rect(), Qt.AlignCenter, "LQO")
    painter.end()
    return QIcon(pix)


def cargar_icono_app() -> tuple[QIcon, bool]:
    for rel in ("assets/icon.ico", "icon.ico", "assets/icon.png", "icon.png"):
        p = resolver_ruta_recurso(rel)
        if p.exists():
            return QIcon(str(p)), True
    return crear_icono_temporal(), False


def configurar_id_barra_tareas() -> None:
    if sys.platform == "win32":
        try:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("LQO.QuimicaOrganica.1")
        except Exception:
            pass


def main() -> int:
    instalar_excepthook()
    configurar_id_barra_tareas()
    app = QApplication(sys.argv)
    app.setApplicationName("LQO")
    app.setOrganizationName("kevin ramirez")

    icono, personalizado = cargar_icono_app()
    app.setWindowIcon(icono)

    archivo_inicial = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1].endswith(".lqo") else None
    ventana = LQOMainWindow(
        icono_personalizado=personalizado,
        archivo_inicial=archivo_inicial,
        app_icon=icono,
    )
    ventana.setWindowIcon(icono)

    # Animación de entrada: hexágono con LQO centrado + sonido burbuja + explosión -> fade-in + brillo vertical
    splash = CrystalSplashWidget(app_icon=icono, duration_ms=2250)
    anim_holder: list[QPropertyAnimation] = []
    sheen_holder: list[AppSheenSweepOverlay] = []

    def _lanzar_brillo() -> None:
        overlay = AppSheenSweepOverlay(ventana, duration_ms=920)
        sheen_holder.append(overlay)
        overlay.start()

    def _abrir_ventana() -> None:
        ventana.setWindowOpacity(0.0)
        if getattr(ventana, "_prefer_maximize", False):
            ventana.showMaximized()
        else:
            target = ventana.geometry()
            cw = max(560, int(target.width() * 0.90))
            ch = max(380, int(target.height() * 0.90))
            start_geo = QRect(
                target.center().x() - cw // 2,
                target.center().y() - ch // 2,
                cw, ch,
            )
            ventana.setGeometry(start_geo)
            ventana.show()
            anim_geo = QPropertyAnimation(ventana, b"geometry")
            anim_geo.setDuration(340)
            anim_geo.setStartValue(start_geo)
            anim_geo.setEndValue(target)
            anim_geo.setEasingCurve(QEasingCurve.OutCubic)
            anim_geo.start()
            anim_holder.append(anim_geo)

        anim_op = QPropertyAnimation(ventana, b"windowOpacity")
        anim_op.setDuration(360)
        anim_op.setStartValue(0.0)
        anim_op.setEndValue(1.0)
        anim_op.setEasingCurve(QEasingCurve.OutCubic)
        anim_op.start()
        anim_holder.append(anim_op)
        QTimer.singleShot(140, _lanzar_brillo)

    splash.finished_splash.connect(_abrir_ventana)
    splash.start()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
