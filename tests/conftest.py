import pytest
from fastapi.testclient import TestClient

from app.database import db
from app.main import app


@pytest.fixture(autouse=True)
def resetar_estado_memoria():
    """Garante isolamento entre testes recarregando os seeds em memória."""
    db.carregar_seeds()
    yield
    db.carregar_seeds()


@pytest.fixture
def client() -> TestClient:
    """Retorna um TestClient configurado para a aplicação FastAPI."""
    return TestClient(app)
