from datetime import date

import pytest
from pydantic import ValidationError

from app import services
from app.database import db
from app.models import DevolucaoRequest, EmprestimoCreate, LivroCreate, StatusEmprestimo


def test_criar_livro_titulo_em_branco_gera_erro_validacao():
    """Cadastro de livro com título vazio ou apenas espaços deve falhar na validação."""
    with pytest.raises(ValidationError):
        LivroCreate(titulo="")

    with pytest.raises(ValidationError):
        LivroCreate(titulo="   \t\n  ")


def test_criar_livro_sem_autor_assume_padrao_e_nasce_disponivel():
    """Cadastro de livro sem autor deve assumir 'Desconhecido' e iniciar disponível."""
    livro_omitido = services.criar_livro(LivroCreate(titulo="Estruturas de Dados"))
    assert livro_omitido.autor == "Desconhecido"
    assert livro_omitido.disponivel is True
    assert db.livros[livro_omitido.id] == livro_omitido

    livro_espacos = services.criar_livro(LivroCreate(titulo="Algoritmos", autor="   "))
    assert livro_espacos.autor == "Desconhecido"
    assert livro_espacos.disponivel is True


def test_emprestar_livro_indisponivel_gera_erro_negocio():
    """Tentativa de emprestar livro já indisponível deve lançar NegocioError 409."""
    # Na seed, o livro 2 está indisponível e o usuário 1 (Ana Silva) não tem empréstimos.
    with pytest.raises(services.NegocioError) as exc_info:
        services.criar_emprestimo(EmprestimoCreate(livro_id=2, usuario_id=1))

    assert exc_info.value.status_code == 409
    assert exc_info.value.codigo == "LIVRO_INDISPONIVEL"


def test_emprestar_quarto_livro_para_usuario_no_limite_gera_erro_negocio():
    """Usuário com 3 empréstimos ativos não pode realizar o 4º empréstimo."""
    # Na seed, o usuário 2 (Carlos Souza) já possui 3 empréstimos ativos (livros 2, 3 e 4)
    # e o livro 1 está disponível.
    with pytest.raises(services.NegocioError) as exc_info:
        services.criar_emprestimo(EmprestimoCreate(livro_id=1, usuario_id=2))

    assert exc_info.value.status_code == 409
    assert exc_info.value.codigo == "LIMITE_EMPRESTIMOS_ATINGIDO"


def test_devolucao_com_atraso_de_3_dias_calcula_multa_e_libera_livro():
    """Devolução 3 dias após o prazo de 7 dias deve gerar multa de 6.0 e liberar o livro."""
    emprestimo = services.criar_emprestimo(
        EmprestimoCreate(
            livro_id=1,
            usuario_id=1,
            data_emprestimo=date(2026, 1, 1),
        )
    )
    assert emprestimo.data_prevista_devolucao == date(2026, 1, 8)
    assert db.livros[1].disponivel is False

    devolvido = services.devolver_emprestimo(
        emprestimo.id,
        DevolucaoRequest(data_devolucao=date(2026, 1, 11)),
    )

    assert devolvido.status == StatusEmprestimo.DEVOLVIDO
    assert devolvido.data_devolucao == date(2026, 1, 11)
    assert devolvido.multa == 6.0
    assert db.livros[1].disponivel is True
