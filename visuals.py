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
