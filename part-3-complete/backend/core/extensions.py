"""
Shared Flask extension instances.

Created here (uninitialized) and bound to the app inside the application
factory (core/__init__.py) via extension.init_app(app). This avoids
circular imports between models, routes, and the app factory.
"""

from flask_sqlalchemy import SQLAlchemy
from flask_jwt_extended import JWTManager
from flask_cors import CORS

db = SQLAlchemy()
jwt = JWTManager()
cors = CORS()
