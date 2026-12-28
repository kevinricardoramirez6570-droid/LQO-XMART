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
