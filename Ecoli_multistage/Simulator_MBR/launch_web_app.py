"""Launcher para Spyder: ejecutar con F5.

Levanta la web app sin parsear los argumentos del kernel de Spyder y sin
llamar a os._exit(0), asi que el boton "Detener app" solo devuelve el prompt.
"""

import tornado.ioloop

import Web_app.app as webapp

PORT = 5000  # editar aca si queres otro puerto


if __name__ == '__main__':
    webapp.options.port = PORT
    webapp.make_app().listen(PORT)
    print('Web app en http://localhost:%d' % PORT, flush=True)
    try:
        tornado.ioloop.IOLoop.current().start()
    finally:
        webapp._pool.shutdown(wait=False, cancel_futures=True)
