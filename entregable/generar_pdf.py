#!/usr/bin/env python3
"""Genera el PDF del entregable a partir del Markdown, con las capturas incrustadas.

    python3 generar_pdf.py                 # jlmartinez_entrega_proyecto_final.md -> .pdf
    python3 generar_pdf.py --html          # deja tambien el HTML intermedio, para depurar estilos

Necesita:
    pip install markdown pygments          # conversion Markdown -> HTML
    Chromium o Google Chrome               # HTML -> PDF (modo headless)

Por que Chromium y no wkhtmltopdf o weasyprint: ya esta instalado en la maquina de trabajo y
respeta bien page-break-inside, que es lo que evita que una tabla o una captura se parta entre
dos paginas.

OJO si tu Chromium viene de snap (Ubuntu): el confinamiento le impide leer /tmp, asi que el HTML
intermedio se escribe AL LADO del Markdown (dentro del repo) y se borra al terminar.
"""

import argparse
import base64
import pathlib
import re
import shutil
import subprocess
import sys

AQUI = pathlib.Path(__file__).resolve().parent
MARKDOWN = AQUI / "jlmartinez_entrega_proyecto_final.md"
NAVEGADORES = ("chromium", "chromium-browser", "google-chrome", "google-chrome-stable")

CSS = """
@page { size: A4; margin: 16mm 14mm 18mm 14mm; }
* { box-sizing: border-box; }
body { font-family: "DejaVu Sans", "Segoe UI", Helvetica, Arial, sans-serif;
       font-size: 10pt; line-height: 1.5; color: #1a1f2b; margin: 0; }
h1 { font-size: 21pt; color: #0f1729; border-bottom: 3px solid #3b82f6;
     padding-bottom: 8px; margin: 0 0 18px; }
h2 { font-size: 15.5pt; color: #0f1729; margin: 26px 0 10px; padding-top: 4px;
     border-top: 1px solid #d7dfea; page-break-after: avoid; }
h3 { font-size: 12.5pt; color: #1e3a8a; margin: 20px 0 8px; page-break-after: avoid; }
h4 { font-size: 11pt; color: #334155; margin: 15px 0 6px; page-break-after: avoid; }
p, li { orphans: 2; widows: 2; }
a { color: #1d4ed8; text-decoration: none; }
code { font-family: "DejaVu Sans Mono", Consolas, monospace; font-size: 8.6pt;
       background: #eef2f8; padding: 1px 4px; border-radius: 3px; color: #11306b; }
pre { background: #f6f8fc; border: 1px solid #dbe3ef; border-left: 3px solid #3b82f6;
      border-radius: 4px; padding: 9px 11px; overflow-wrap: break-word;
      white-space: pre-wrap; page-break-inside: avoid; margin: 10px 0; }
pre code { background: none; padding: 0; font-size: 8.1pt; line-height: 1.42; }
table { border-collapse: collapse; width: 100%; margin: 12px 0; font-size: 8.8pt;
        page-break-inside: avoid; }
th { background: #16223f; color: #fff; text-align: left; font-weight: 600;
     padding: 6px 8px; border: 1px solid #16223f; }
td { padding: 5px 8px; border: 1px solid #ccd6e5; vertical-align: top; }
tr:nth-child(even) td { background: #f7f9fc; }
td code, th code { font-size: 8.2pt; }
blockquote { margin: 12px 0; padding: 8px 12px; background: #fff8e8;
             border-left: 4px solid #f59e0b; border-radius: 0 4px 4px 0;
             page-break-inside: avoid; }
blockquote p { margin: 4px 0; }
img { max-width: 100%; height: auto; display: block; margin: 12px auto;
      border: 1px solid #ccd6e5; border-radius: 4px; page-break-inside: avoid; }
hr { border: none; border-top: 2px solid #e2e8f0; margin: 22px 0; }
ul, ol { padding-left: 22px; margin: 8px 0; }
li { margin: 3px 0; }
strong { color: #0f1729; }
/* ---- Portada ----
   Pagina con nombre propio y margen 0: es la unica forma de que la banda del logo llegue al
   borde del papel. Los margenes negativos NO sirven: Chromium recorta lo que sale del area
   de impresion de @page. */
@page portada { size: A4; margin: 0; }
.portada { page: portada; page-break-after: always; }
.portada-banda { background: #1a1964; padding: 15mm 18mm 13mm; }
.portada-banda img { height: 16mm; width: auto; display: block;
                     margin: 0; border: none; border-radius: 0; }
.portada-interior { padding: 0 18mm; }
.portada-tipo { margin: 32mm 0 0; font-size: 10pt; font-weight: 700; color: #3b82f6;
                letter-spacing: 3.4px; text-transform: uppercase; }
.portada-titulo { font-size: 23pt; line-height: 1.26; color: #0f1729; font-weight: 700;
                  border: none; margin: 7mm 0 0; padding: 0; }
.portada-regla { width: 44mm; height: 4px; background: #3b82f6; margin: 9mm 0 7mm; }
.portada-lema { font-size: 11pt; color: #44536b; line-height: 1.62; max-width: 142mm; margin: 0; }
.portada-datos { margin: 22mm 0 0; font-size: 10pt; }
.portada-datos th { width: 38mm; background: #16223f; font-weight: 600;
                    letter-spacing: 0.3px; }
.portada-datos td { padding: 7px 10px; }
.portada-pie { margin: 20mm 0 0; padding-top: 5mm; border-top: 1px solid #d7dfea;
               font-size: 9pt; color: #7585a0; }

/* El indice, a dos columnas, para que no ocupe una pagina entera */
h2#indice + ul { column-count: 2; column-gap: 26px; font-size: 9pt; }
h2#indice + ul ul { column-count: 1; }
"""


PORTADA = """
<div class="portada">
  <div class="portada-banda"><img src="{logo}" alt="thePower Tech School"></div>
  <div class="portada-interior">
    <p class="portada-tipo">Trabajo de Fin de M\u00e1ster</p>
    <h1 class="portada-titulo">Desarrollo, despliegue y evaluaci\u00f3n<br>de un agente para la gesti\u00f3n<br>de gastos de una empresa</h1>
    <div class="portada-regla"></div>
    <p class="portada-lema">Un asistente conversacional con memoria persistente, recuperaci\u00f3n
    sem\u00e1ntica sobre la pol\u00edtica de gastos, herramientas servidas por MCP, observabilidad
    extremo a extremo y despliegue continuo en dos nubes.</p>
    <table class="portada-datos">
      <tr><th>Autor</th><td><strong>Jos\u00e9 Luis Mart\u00ednez P\u00e9rez</strong></td></tr>
      <tr><th>M\u00e1ster</th><td>AI Engineer</td></tr>
      <tr><th>Escuela</th><td>thePower Tech School</td></tr>
      <tr><th>Entrega</th><td>Proyecto final &middot; Sesi\u00f3n 20</td></tr>
      <tr><th>Fecha</th><td>8 de diciembre de 2026</td></tr>
      <tr><th>Repositorio</th><td>github.com/jlmartinez1981/thepower-ai-engineer-final-project</td></tr>
      <tr><th>Desplegado en</th><td>AWS &middot; ECS/Fargate (eu-north-1) &nbsp;|&nbsp; Azure Container Apps</td></tr>
    </table>
    <p class="portada-pie">Esta memoria, sus cinco diagramas y sus 32 capturas se reconstruyen
    desde el repositorio con un solo comando: no hay nada maquetado a mano.</p>
  </div>
</div>
"""


def portada(carpeta: pathlib.Path) -> str:
    """La portada, con el logo incrustado. Si el logo no esta, no se pone portada."""
    logo = carpeta / "logo-thepower.png"
    if not logo.exists():
        print("AVISO: falta logo-thepower.png, el PDF sale sin portada")
        return ""
    datos = base64.b64encode(logo.read_bytes()).decode()
    return PORTADA.format(logo=f"data:image/png;base64,{datos}")


def construir_html(origen: pathlib.Path) -> str:
    """Markdown -> HTML completo, con las imagenes como data URI (PDF autocontenido)."""
    try:
        import markdown
    except ImportError:
        sys.exit("Falta el paquete 'markdown'. Instala:  pip install markdown pygments")

    cuerpo = markdown.markdown(
        origen.read_text(encoding="utf-8"),
        extensions=["tables", "fenced_code", "codehilite", "toc", "sane_lists", "attr_list"],
        extension_configs={"codehilite": {"noclasses": True, "pygments_style": "friendly"}},
    )

    faltan = []

    def incrustar(m: re.Match) -> str:
        ruta = origen.parent / m.group(1)
        if not ruta.exists():
            faltan.append(m.group(1))
            return m.group(0)
        return f'src="data:image/png;base64,{base64.b64encode(ruta.read_bytes()).decode()}"'

    cuerpo = re.sub(r'src="([^":]+\.png)"', incrustar, cuerpo)
    if faltan:
        print(f"AVISO: {len(faltan)} imagen(es) no encontradas: {', '.join(faltan)}")

    return (
        "<!DOCTYPE html><html lang='es'><head><meta charset='utf-8'>"
        "<title>Asistente de la mesa de gastos</title>"
        f"<style>{CSS}</style></head><body>{portada(origen.parent)}{cuerpo}</body></html>"
    )


def a_pdf(html: pathlib.Path, pdf: pathlib.Path) -> None:
    navegador = next((n for n in NAVEGADORES if shutil.which(n)), None)
    if navegador is None:
        sys.exit(f"No encuentro ningun navegador. Instala uno de: {', '.join(NAVEGADORES)}")
    subprocess.run(
        [navegador, "--headless", "--disable-gpu", "--no-sandbox", "--no-pdf-header-footer",
         f"--print-to-pdf={pdf}", html.as_uri()],
        check=True,
        capture_output=True,  # chromium escupe avisos de dbus/snap que no interesan
    )


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("markdown", nargs="?", type=pathlib.Path, default=MARKDOWN)
    p.add_argument("--html", action="store_true", help="conservar el HTML intermedio")
    a = p.parse_args()

    origen = a.markdown.resolve()
    if not origen.exists():
        sys.exit(f"No existe {origen}")

    # Al lado del Markdown, no en /tmp: el Chromium de snap no puede leer /tmp
    html = origen.with_suffix(".html") if a.html else origen.parent / ".generar_pdf.tmp.html"
    pdf = origen.with_suffix(".pdf")

    html.write_text(construir_html(origen), encoding="utf-8")
    try:
        a_pdf(html, pdf)
    finally:
        if not a.html:
            html.unlink(missing_ok=True)

    print(f"PDF generado: {pdf}  ({pdf.stat().st_size / 1024 / 1024:.1f} MB)")


if __name__ == "__main__":
    main()
