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
