from datetime import date, timedelta

from app.database import db
from app.models import (
    DevolucaoRequest,
    EmprestimoCreate,
    EmprestimoResponse,
    LivroCreate,
    LivroResponse,
    ResetResponse,
    StatusEmprestimo,
    UsuarioCreate,
    UsuarioResponse,
)

PRAZO_EMPRESTIMO_DIAS: int = 7
LIMITE_EMPRESTIMOS_ATIVOS: int = 3
MULTA_POR_DIA_ATRASO: float = 2.00


class NegocioError(Exception):
    """Exceção lançada quando uma regra de negócio é violada."""

    def __init__(self, status_code: int, codigo: str, mensagem: str) -> None:
        self.status_code = status_code
        self.codigo = codigo
        self.mensagem = mensagem
        super().__init__(mensagem)


def _proximo_id(registros: dict[int, object]) -> int:
    return max(registros.keys(), default=0) + 1


def criar_livro(dados: LivroCreate) -> LivroResponse:
    """Cadastra um novo livro disponível na biblioteca."""
    autor = dados.autor if dados.autor and dados.autor.strip() else "Desconhecido"
    novo_livro = LivroResponse(
        id=_proximo_id(db.livros),
        titulo=dados.titulo,
        autor=autor,
        disponivel=True,
    )
    db.livros[novo_livro.id] = novo_livro
    return novo_livro


def listar_livros(disponivel: bool | None = None) -> list[LivroResponse]:
    """Lista todos os livros, com filtro opcional de disponibilidade."""
    livros = list(db.livros.values())
    if disponivel is not None:
        livros = [livro for livro in livros if livro.disponivel == disponivel]
    return livros


def obter_livro(livro_id: int) -> LivroResponse:
    """Retorna um livro pelo ID ou lança 404 caso não exista."""
    livro = db.livros.get(livro_id)
    if livro is None:
        raise NegocioError(
            status_code=404,
            codigo="LIVRO_NAO_ENCONTRADO",
            mensagem=f"Livro com id {livro_id} não encontrado.",
        )
    return livro


def criar_usuario(dados: UsuarioCreate) -> UsuarioResponse:
    """Cadastra um novo usuário na biblioteca."""
    novo_usuario = UsuarioResponse(
        id=_proximo_id(db.usuarios),
        nome=dados.nome,
    )
    db.usuarios[novo_usuario.id] = novo_usuario
    return novo_usuario


def listar_usuarios() -> list[UsuarioResponse]:
    """Lista todos os usuários cadastrados."""
    return list(db.usuarios.values())


def criar_emprestimo(dados: EmprestimoCreate) -> EmprestimoResponse:
    """Realiza um empréstimo validando usuário, livro, disponibilidade e limite ativo."""
    usuario = db.usuarios.get(dados.usuario_id)
    if usuario is None:
        raise NegocioError(
            status_code=404,
            codigo="USUARIO_NAO_ENCONTRADO",
            mensagem=f"Usuário com id {dados.usuario_id} não encontrado.",
        )

    livro = db.livros.get(dados.livro_id)
    if livro is None:
        raise NegocioError(
            status_code=404,
            codigo="LIVRO_NAO_ENCONTRADO",
            mensagem=f"Livro com id {dados.livro_id} não encontrado.",
        )

    if not livro.disponivel:
        raise NegocioError(
            status_code=409,
            codigo="LIVRO_INDISPONIVEL",
            mensagem=f"O livro '{livro.titulo}' não está disponível para empréstimo.",
        )

    total_ativos = sum(
        1
        for emp in db.emprestimos.values()
        if emp.usuario_id == dados.usuario_id and emp.status == StatusEmprestimo.ATIVO
    )
    if total_ativos >= LIMITE_EMPRESTIMOS_ATIVOS:
        raise NegocioError(
            status_code=409,
            codigo="LIMITE_EMPRESTIMOS_ATINGIDO",
            mensagem="O usuário já possui o limite máximo de 3 empréstimos ativos.",
        )

    data_emprestimo = dados.data_emprestimo or date.today()
    data_prevista = data_emprestimo + timedelta(days=PRAZO_EMPRESTIMO_DIAS)

    novo_emprestimo = EmprestimoResponse(
        id=_proximo_id(db.emprestimos),
        livro_id=livro.id,
        usuario_id=usuario.id,
        data_emprestimo=data_emprestimo,
        data_prevista_devolucao=data_prevista,
        data_devolucao=None,
        multa=0.0,
        status=StatusEmprestimo.ATIVO,
    )

    db.livros[livro.id] = livro.model_copy(update={"disponivel": False})
    db.emprestimos[novo_emprestimo.id] = novo_emprestimo
    return novo_emprestimo


def listar_emprestimos(
    status: StatusEmprestimo | None = None,
    usuario_id: int | None = None,
) -> list[EmprestimoResponse]:
    """Lista os empréstimos com filtros opcionais por status e usuário."""
    emprestimos = list(db.emprestimos.values())
    if status is not None:
        emprestimos = [emp for emp in emprestimos if emp.status == status]
    if usuario_id is not None:
        emprestimos = [emp for emp in emprestimos if emp.usuario_id == usuario_id]
    return emprestimos


def devolver_emprestimo(
    emprestimo_id: int,
    dados: DevolucaoRequest | None = None,
) -> EmprestimoResponse:
    """Registra a devolução de um empréstimo ativo, calcula multa e libera o livro."""
    emprestimo = db.emprestimos.get(emprestimo_id)
    if emprestimo is None:
        raise NegocioError(
            status_code=404,
            codigo="EMPRESTIMO_NAO_ENCONTRADO",
            mensagem=f"Empréstimo com id {emprestimo_id} não encontrado.",
        )

    if emprestimo.status != StatusEmprestimo.ATIVO:
        raise NegocioError(
            status_code=409,
            codigo="EMPRESTIMO_JA_DEVOLVIDO",
            mensagem=f"O empréstimo {emprestimo_id} já foi devolvido.",
        )

    data_devolucao = (
        dados.data_devolucao
        if dados is not None and dados.data_devolucao is not None
        else date.today()
    )
    dias_atraso = max(0, (data_devolucao - emprestimo.data_prevista_devolucao).days)
    multa = round(dias_atraso * MULTA_POR_DIA_ATRASO, 2)

    emprestimo_atualizado = emprestimo.model_copy(
        update={
            "data_devolucao": data_devolucao,
            "multa": multa,
            "status": StatusEmprestimo.DEVOLVIDO,
        }
    )
    db.emprestimos[emprestimo_id] = emprestimo_atualizado

    livro = db.livros.get(emprestimo.livro_id)
    if livro is not None:
        db.livros[livro.id] = livro.model_copy(update={"disponivel": True})

    return emprestimo_atualizado


def resetar_estado() -> ResetResponse:
    """Restaura os dados em memória a partir dos arquivos JSON de seed."""
    db.carregar_seeds()
    return ResetResponse(
        mensagem="Estado inicial da biblioteca restaurado com sucesso."
    )
