"""API layer: everything that has to do with HTTP (Flask).

Each route file is a Flask "blueprint": a group of routes that belong
together. app.py plugs them into the application. The routes only translate
between HTTP and Python. What is valid is decided in domain/, storing
happens in db/.
"""
