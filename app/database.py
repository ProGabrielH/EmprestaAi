import json
from pathlib import Path

from app.models import EmprestimoResponse, LivroResponse, UsuarioResponse

DATA_DIR: Path = Path(__file__).resolve().parent.parent / "data"


class BibliotecaDatabase:
    """Armazenamento em memória inicializado a partir dos arquivos JSON de seed."""

    def __init__(self, data_dir: Path = DATA_DIR) -> None:
        self._data_dir = data_dir
        self.livros: dict[int, LivroResponse] = {}
        self.usuarios: dict[int, UsuarioResponse] = {}
        self.emprestimos: dict[int, EmprestimoResponse] = {}
        self.carregar_seeds()

    def carregar_seeds(self) -> None:
        """Recarrega os dados iniciais dos arquivos JSON para a memória sem alterá-los."""
        livros_raw = json.loads(
            (self._data_dir / "livros_seed.json").read_text(encoding="utf-8")
        )
        usuarios_raw = json.loads(
            (self._data_dir / "usuarios_seed.json").read_text(encoding="utf-8")
        )
        emprestimos_raw = json.loads(
            (self._data_dir / "emprestimos_seed.json").read_text(encoding="utf-8")
        )

        self.livros = {
            item["id"]: LivroResponse(**item) for item in livros_raw
        }
        self.usuarios = {
            item["id"]: UsuarioResponse(**item) for item in usuarios_raw
        }
        self.emprestimos = {
            item["id"]: EmprestimoResponse(**item) for item in emprestimos_raw
        }


db = BibliotecaDatabase()
