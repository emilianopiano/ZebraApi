import os
import sys
import tempfile
import logging
from flask import Flask, request, jsonify

# importa los bindings de Win32
import win32print
import win32api

app = Flask(__name__)
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger('print_service')

# 1) Determinar carpeta base (donde está el EXE o el .py)
if getattr(sys, 'frozen', False):
    BASE_DIR = os.path.dirname(sys.executable)
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# 2) Ruta al archivo de configuración
CONFIG_PATH = os.path.join(BASE_DIR, 'printer_name.txt')

# 3) Leer el nombre de la impresora desde el archivo
DEFAULT_PRINTER = "GenericT"
try:
    with open(CONFIG_PATH, 'r', encoding='utf-8') as f:
        name = f.read().strip()
        PRINTER_NAME = name if name else DEFAULT_PRINTER
        logger.info("Usando impresora desde config: %s", PRINTER_NAME)
except FileNotFoundError:
    PRINTER_NAME = DEFAULT_PRINTER
    logger.warning("printer_name.txt no encontrado, usando: %s", PRINTER_NAME)

@app.route('/print/pdf', methods=['POST'])
def print_pdf():
    pdf_bytes = request.get_data()
    if not pdf_bytes:
        return jsonify(error="No se recibió PDF"), 400

    # Guardar PDF en temp
    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
        tmp.write(pdf_bytes)
        tmp_path = tmp.name

    try:
        # Establece la impresora por defecto tomada del archivo
        win32print.SetDefaultPrinter(PRINTER_NAME)
        # Lanza la impresión
        win32api.ShellExecute(0, "print", tmp_path, None, ".", 0)
        logger.info("PDF enviado a impresora %s", PRINTER_NAME)
        return jsonify(status="Impresión enviada"), 200

    except Exception as e:
        logger.exception("Error imprimiendo PDF")
        return jsonify(error=str(e)), 500

    finally:
        try:
            os.remove(tmp_path)
        except OSError:
            pass

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
