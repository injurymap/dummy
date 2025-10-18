import os
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate

db = SQLAlchemy()
migrate = Migrate()

def create_app(test_config=None):

    # Create and configure the app
    app = Flask(__name__)

    # Database configuration (Production and Testing environments)
    db_url = os.getenv("DATABASE_URL", "sqlite:///:memory:")
    if db_url.startswith("postgres://"):
        db_url = db_url.replace("://", "ql://")

    app.config["SQLALCHEMY_DATABASE_URI"] = db_url
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

    if test_config:
        app.config.update(test_config)
        
    # Initialize extensions properly
    db.init_app(app)
    migrate.init_app(app, db)

    # Register routes
    from app import routes
    app.register_blueprint(routes.bp)

    return app

app = create_app()