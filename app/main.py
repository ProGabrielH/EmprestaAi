from fastapi import Body, FastAPI, Query, Request, status
from fastapi.responses import JSONResponse

from app import services
from app.models import (
    DevolucaoRequest,
    EmprestimoCreate,
    EmprestimoResponse,
    ErroResponse,
    LivroCreate,
    LivroResponse,
    ResetResponse,
    StatusEmprestimo,
    UsuarioCreate,
    UsuarioResponse,
)

app = FastAPI(
    title="EmprestaAi",
    description=(
        "API REST mockada para gerenciamento de biblioteca fictícia "
        "(livros, usuários, empréstimos, devoluções com cálculo de multa e reset de seed)."
    ),
    version="1.0.0",
)


@app.exception_handler(services.NegocioError)
async def negocio_error_handler(
    _request: Request, exc: services.NegocioError
) -> JSONResponse:
    """Retorna erros de regra de negócio no formato JSON padronizado."""
    return JSONResponse(
        status_code=exc.status_code,
        content={"codigo": exc.codigo, "mensagem": exc.mensagem},
    )


@app.post(
    "/livros",
    response_model=LivroResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["Livros"],
    summary="Cadastrar livro",
    description="Cadastra um novo livro disponível. Se o autor for omitido ou vazio, assume 'Desconhecido'.",
)
def cadastrar_livro(dados: LivroCreate) -> LivroResponse:
    return services.criar_livro(dados)


@app.get(
    "/livros",
    response_model=list[LivroResponse],
    tags=["Livros"],
    summary="Listar livros",
    description="Retorna todos os livros cadastrados, com filtro opcional por disponibilidade.",
)
def listar_livros(
    disponivel: bool | None = Query(
        default=None, description="Filtrar por disponibilidade (true ou false)"
    ),
) -> list[LivroResponse]:
    return services.listar_livros(disponivel=disponivel)


@app.get(
    "/livros/{id}",
    response_model=LivroResponse,
    tags=["Livros"],
    summary="Obter livro por ID",
    responses={404: {"model": ErroResponse}},
)
def obter_livro(id: int) -> LivroResponse:
    return services.obter_livro(id)


@app.post(
    "/usuarios",
    response_model=UsuarioResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["Usuários"],
    summary="Cadastrar usuário",
    description="Registra um novo usuário informando apenas o nome.",
)
def cadastrar_usuario(dados: UsuarioCreate) -> UsuarioResponse:
    return services.criar_usuario(dados)


@app.get(
    "/usuarios",
    response_model=list[UsuarioResponse],
    tags=["Usuários"],
    summary="Listar usuários",
    description="Retorna todos os usuários cadastrados.",
)
def listar_usuarios() -> list[UsuarioResponse]:
    return services.listar_usuarios()


@app.post(
    "/emprestimos",
    response_model=EmprestimoResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["Empréstimos"],
    summary="Realizar empréstimo",
    description="Realiza o empréstimo de um livro disponível com prazo de 7 dias e limite de 3 ativos por usuário.",
    responses={
        404: {"model": ErroResponse},
        409: {"model": ErroResponse},
    },
)
def realizar_emprestimo(dados: EmprestimoCreate) -> EmprestimoResponse:
    return services.criar_emprestimo(dados)


@app.get(
    "/emprestimos",
    response_model=list[EmprestimoResponse],
    tags=["Empréstimos"],
    summary="Listar empréstimos",
    description="Retorna os empréstimos registrados, com filtros opcionais por status e usuario_id.",
)
def listar_emprestimos(
    status: StatusEmprestimo | None = Query(
        default=None, description="Filtrar por status (ATIVO ou DEVOLVIDO)"
    ),
    usuario_id: int | None = Query(
        default=None, description="Filtrar por ID do usuário"
    ),
) -> list[EmprestimoResponse]:
    return services.listar_emprestimos(status=status, usuario_id=usuario_id)


@app.patch(
    "/emprestimos/{id}/devolver",
    response_model=EmprestimoResponse,
    tags=["Empréstimos"],
    summary="Devolver livro",
    description="Registra a devolução de um empréstimo ativo, libera o livro e calcula multa de R$ 2,00/dia de atraso.",
    responses={
        404: {"model": ErroResponse},
        409: {"model": ErroResponse},
    },
)
def devolver_emprestimo(
    id: int,
    dados: DevolucaoRequest | None = Body(default=None),
) -> EmprestimoResponse:
    return services.devolver_emprestimo(id, dados)


@app.post(
    "/reset",
    response_model=ResetResponse,
    tags=["Utilitário"],
    summary="Resetar estado da biblioteca",
    description="Recarrega os dados iniciais dos arquivos JSON de seed para a memória.",
)
def resetar_estado() -> ResetResponse:
    return services.resetar_estado()
