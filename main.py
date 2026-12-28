"""Punto de entrada modular de LQO (para uso con la carpeta lqo/)."""
import ctypes
import sys
from pathlib import Path
from PySide6.QtCore import QEasingCurve, QPropertyAnimation, QRect, Qt, QTimer
from PySide6.QtGui import QColor, QFont, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import QApplication
from lqo.ui.main_window import LQOMainWindow
from lqo.ui.visuals import AppSheenSweepOverlay, CrystalSplashWidget


def resolver_ruta_recurso(relativa: str) -> Path:
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    return base / relativa


def crear_icono_temporal() -> QIcon:
    pix = QPixmap(256, 256)
    pix.fill(QColor("#1e0b3a"))
    painter = QPainter(pix)
    painter.setRenderHint(QPainter.Antialiasing)
    painter.setPen(QColor("#34d399"))
    painter.setBrush(Qt.NoBrush)
    painter.drawRoundedRect(12, 12, 232, 232, 42, 42)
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


def main() -> int:
    if sys.platform == "win32":
        try:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("LQO.QuimicaOrganica.1")
        except Exception:
            pass
    app = QApplication(sys.argv)
    app.setApplicationName("LQO")
    app.setOrganizationName("kevin ramirez")
    icono, personalizado = cargar_icono_app()
    app.setWindowIcon(icono)
    archivo_inicial = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1].endswith(".lqo") else None
    ventana = LQOMainWindow(icono_personalizado=personalizado, archivo_inicial=archivo_inicial, app_icon=icono)
    ventana.setWindowIcon(icono)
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
            start_geo = QRect(target.center().x() - cw // 2, target.center().y() - ch // 2, cw, ch)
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
