#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import sys
import tempfile
import logging
import time
from flask import Flask, request, jsonify

# Win32 bindings para impresión
import win32api
import win32print

app = Flask(__name__)
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger('print_service')

# 1) Determinar carpeta base (EXE vs .py)
if getattr(sys, 'frozen', False):
    BASE_DIR = os.path.dirname(sys.executable)
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# 2) Leer impresora desde printer_name.txt o usar valor por defecto
CONFIG_PATH = os.path.join(BASE_DIR, 'printer_name.txt')
DEFAULT_PRINTER = "Carlos"

try:
    with open(CONFIG_PATH, 'r', encoding='utf-8') as f:
        name = f.read().strip()
        PRINTER_NAME = name or DEFAULT_PRINTER
        logger.info("Usando impresora desde config: %s", PRINTER_NAME)
except FileNotFoundError:
    PRINTER_NAME = DEFAULT_PRINTER
    logger.warning("printer_name.txt no encontrado; usando: %s", PRINTER_NAME)

@app.route('/print/pdf', methods=['POST'])
def print_pdf():
    # 3) Leer bytes del PDF
    pdf_bytes = request.get_data()
    if not pdf_bytes:
        return jsonify(error="No se recibió PDF"), 400

    # 4) Guardar PDF en archivo temporal
    tmp_file = tempfile.NamedTemporaryFile(suffix=".pdf", delete=False)
    tmp_path = tmp_file.name
    try:
        tmp_file.write(pdf_bytes)
        tmp_file.close()

        logger.info("Archivo temporal creado: %s", tmp_path)
        logger.info("Enviando a impresora %s con ShellExecute PrintTo", PRINTER_NAME)

        # 5) Invocar ShellExecute con verbo PrintTo y nombre de impresora
        win32api.ShellExecute(
            0,
            "printto",             # verbo correcto
            tmp_path,              # archivo a imprimir
            f'"{PRINTER_NAME}"',   # impresora destino entre comillas
            ".",                   # directorio de trabajo
            0                      # SW_HIDE
        )

        # 6) Breve espera para que el spooler inicie
        time.sleep(1)

        logger.info("Solicitud de impresión enviada correctamente")
        return jsonify(status="Impresión enviada"), 200

    except Exception as e:
        logger.exception("Error imprimiendo PDF")
        return jsonify(error=str(e)), 500

    finally:
        # 7) Limpieza del archivo temporal
        try:
            os.remove(tmp_path)
            logger.info("Archivo temporal borrado: %s", tmp_path)
        except OSError:
            logger.warning("No se pudo borrar %s", tmp_path)

if __name__ == '__main__':
    # 8) Arranque del servidor
    app.run(host='0.0.0.0', port=5000, debug=True)
