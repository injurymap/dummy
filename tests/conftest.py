import os, sys

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import pytest
from app import create_app, db

os.environ["DATABASE_URL"] = "sqlite:///:memory:"
os.environ["PARTNER_KEY"] = "test_partner_key"
os.environ["ADMIN_KEY"] = "test_admin_key"

@pytest.fixture(scope='session')
def test_app():
    """Create a Flask app instance configured for testing."""
    
    app = create_app({
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
        
    })
    
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()

@pytest.fixture()
def client(test_app):
    """Provides a test client for the Flask app."""
    return test_app.test_client()


