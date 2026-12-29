"""Launcher para Spyder: ejecutar con F5.

Levanta la web app root sin parsear argumentos del kernel de Spyder y sin
llamar a os._exit(0).
"""

import os
import sys

import tornado.ioloop

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT_DIR)

import Web_app.app as webapp

PORT = 5001  # editar aca si queres otro puerto


if __name__ == '__main__':
    webapp.options.port = PORT
    webapp.make_app().listen(PORT)
    print('Web app en http://localhost:%d' % PORT, flush=True)
    try:
        tornado.ioloop.IOLoop.current().start()
    finally:
        webapp.cleanup()
