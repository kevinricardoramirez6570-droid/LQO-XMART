# LQO - Little- Química Orgánica (Windows 10/11)

## Método MÁS FÁCIL en GitHub (sin arrastrar carpetas)
Crea un repositorio nuevo vacío en GitHub y sube **SOLO estos 5 archivos sueltos** (en la raíz):
1. `LQO.py` *(toda la app completa en 1 solo archivo)*
2. `requirements.txt`
3. `LQO.spec`
4. `installer.iss`
5. `icon.png` *(tu logo oficial del benceno)*

Después crea `.github/workflows/build-windows.yml` pegando el contenido de ese archivo y pulsa **Commit changes**.
GitHub Actions:
- Recorta los márgenes blancos de `icon.png` y genera `assets/icon.ico` (16–256 px) junto con las marcas de agua `assets/wizard.bmp` y `assets/wizard_small.bmp` para el instalador.
- Verifica la sintaxis de `LQO.py` (con 30 mecanismos animados, Isómeros, Reacciones, detección en Newman/Espectros y subíndices reales).
- Compila `LQO.exe` y el instalador `LQO-Setup.exe` copiando `assets/icon.ico` directamente a `{app}/assets/` para que el acceso directo del Escritorio siempre muestre tu logo.
- Sube ambos en **Actions → Artifacts**.

> **Importante al ejecutar en Windows:** extrae primero todo el contenido de `LQO-Setup-Windows.zip` o `LQO-Portable-Windows.zip` a una carpeta normal antes de abrir `LQO-Setup.exe` o `LQO.exe` para evitar el error *"El sistema no puede encontrar la ruta especificada."*.

## Biblioteca PDF para el bot Dudas
Coloca tus libros PDF en la carpeta `libros_pdf/` junto a `LQO.exe` o `LQO.py` (o agrégalos desde el botón **PDFs** dentro de **Estudio → Dudas**):
- Química Orgánica – John McMurry (8va Edición)
- Química Orgánica – Paula Yurkanis Bruice
- Cuaderno de Química Orgánica
- Manual de Química Orgánica 2

LQO los indexa automáticamente con `pypdf` (guarda caché en `libros_pdf/_indice_lqo.json`) y el bot cita página y fragmento al responder tus dudas.

**Creado por: Kevin Ricardo Ramírez · ESIQIE · IPN**
