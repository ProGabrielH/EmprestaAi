from datetime import date
from enum import Enum
from pydantic import BaseModel, Field, field_validator


class StatusEmprestimo(str, Enum):
    """Status possíveis de um empréstimo."""

    ATIVO = "ATIVO"
    DEVOLVIDO = "DEVOLVIDO"


class ErroResponse(BaseModel):
    """Schema padronizado de resposta de erro de negócio."""

    codigo: str = Field(..., description="Código identificador do erro")
    mensagem: str = Field(..., description="Descrição legível do erro")


class LivroCreate(BaseModel):
    """Schema de entrada para cadastro de livro."""

    titulo: str = Field(..., description="Título do livro (obrigatório, não vazio)")
    autor: str | None = Field(
        default=None,
        description="Autor do livro (opcional; assume 'Desconhecido' se omitido ou vazio)",
    )

    @field_validator("titulo")
    @classmethod
    def validar_titulo(cls, valor: str) -> str:
        titulo_limpo = valor.strip()
        if not titulo_limpo:
            raise ValueError("O título do livro é obrigatório e não pode ser vazio.")
        return titulo_limpo

    @field_validator("autor", mode="before")
    @classmethod
    def normalizar_autor(cls, valor: str | None) -> str:
        if valor is None or not str(valor).strip():
            return "Desconhecido"
        return str(valor).strip()


class LivroResponse(BaseModel):
    """Schema de saída de livro."""

    id: int = Field(..., description="Identificador sequencial do livro")
    titulo: str = Field(..., description="Título do livro")
    autor: str = Field(..., description="Autor do livro")
    disponivel: bool = Field(..., description="Indica se o livro está disponível para empréstimo")


class UsuarioCreate(BaseModel):
    """Schema de entrada para cadastro de usuário."""

    nome: str = Field(..., description="Nome do usuário (obrigatório, não vazio)")

    @field_validator("nome")
    @classmethod
    def validar_nome(cls, valor: str) -> str:
        nome_limpo = valor.strip()
        if not nome_limpo:
            raise ValueError("O nome do usuário é obrigatório e não pode ser vazio.")
        return nome_limpo


class UsuarioResponse(BaseModel):
    """Schema de saída de usuário."""

    id: int = Field(..., description="Identificador sequencial do usuário")
    nome: str = Field(..., description="Nome do usuário")


class EmprestimoCreate(BaseModel):
    """Schema de entrada para realização de empréstimo."""

    livro_id: int = Field(..., description="ID do livro a ser emprestado")
    usuario_id: int = Field(..., description="ID do usuário solicitante")
    data_emprestimo: date | None = Field(
        default=None,
        description="Data do empréstimo (YYYY-MM-DD). Se omitida, utiliza a data atual.",
    )


class DevolucaoRequest(BaseModel):
    """Schema de entrada opcional para devolução de empréstimo."""

    data_devolucao: date | None = Field(
        default=None,
        description="Data da devolução (YYYY-MM-DD). Se omitida, utiliza a data atual.",
    )


class EmprestimoResponse(BaseModel):
    """Schema de saída de empréstimo."""

    id: int = Field(..., description="Identificador sequencial do empréstimo")
    livro_id: int = Field(..., description="ID do livro emprestado")
    usuario_id: int = Field(..., description="ID do usuário")
    data_emprestimo: date = Field(..., description="Data de realização do empréstimo")
    data_prevista_devolucao: date = Field(..., description="Data prevista para devolução (+7 dias)")
    data_devolucao: date | None = Field(default=None, description="Data efetiva da devolução")
    multa: float = Field(..., description="Valor da multa calculada em reais")
    status: StatusEmprestimo = Field(..., description="Status atual do empréstimo")


class ResetResponse(BaseModel):
    """Schema de resposta do endpoint de reset."""

    mensagem: str = Field(..., description="Mensagem de confirmação do reset")
