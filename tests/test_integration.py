from fastapi.testclient import TestClient


def test_fluxo_completo_emprestimo_e_devolucao_com_multa(client: TestClient):
    """Fluxo completo via API: POST /emprestimos seguido de PATCH /emprestimos/{id}/devolver."""
    resp_emp = client.post(
        "/emprestimos",
        json={
            "livro_id": 1,
            "usuario_id": 1,
            "data_emprestimo": "2026-01-01",
        },
    )
    assert resp_emp.status_code == 201
    emprestimo = resp_emp.json()
    assert emprestimo["status"] == "ATIVO"
    assert emprestimo["data_prevista_devolucao"] == "2026-01-08"

    resp_livro_indisp = client.get("/livros/1")
    assert resp_livro_indisp.status_code == 200
    assert resp_livro_indisp.json()["disponivel"] is False

    resp_dev = client.patch(
        f"/emprestimos/{emprestimo['id']}/devolver",
        json={"data_devolucao": "2026-01-11"},
    )
    assert resp_dev.status_code == 200
    devolucao = resp_dev.json()
    assert devolucao["status"] == "DEVOLVIDO"
    assert devolucao["data_devolucao"] == "2026-01-11"
    assert devolucao["multa"] == 6.0

    resp_livro_disp = client.get("/livros/1")
    assert resp_livro_disp.status_code == 200
    assert resp_livro_disp.json()["disponivel"] is True


def test_post_emprestimos_isolado_define_datas_e_indisponibiliza_livro(client: TestClient):
    """Chamada isolada de POST /emprestimos verifica status 201, datas previstas e indisponibilização."""
    resp = client.post(
        "/emprestimos",
        json={
            "livro_id": 6,
            "usuario_id": 1,
            "data_emprestimo": "2026-05-10",
        },
    )
    assert resp.status_code == 201
    dados = resp.json()
    assert dados["livro_id"] == 6
    assert dados["usuario_id"] == 1
    assert dados["data_emprestimo"] == "2026-05-10"
    assert dados["data_prevista_devolucao"] == "2026-05-17"
    assert dados["data_devolucao"] is None
    assert dados["multa"] == 0.0
    assert dados["status"] == "ATIVO"

    resp_livro = client.get("/livros/6")
    assert resp_livro.status_code == 200
    assert resp_livro.json()["disponivel"] is False


def test_devolver_mesmo_emprestimo_duas_vezes_rejeita_segunda_tentativa(client: TestClient):
    """Segunda devolução do mesmo empréstimo deve retornar 409 sem corromper o estado."""
    # Na seed, o empréstimo 4 (livro 5, usuário 3) está ATIVO com previsão 2026-01-10.
    primeira = client.patch(
        "/emprestimos/4/devolver",
        json={"data_devolucao": "2026-01-12"},
    )
    assert primeira.status_code == 200
    dados_primeira = primeira.json()
    assert dados_primeira["status"] == "DEVOLVIDO"
    assert dados_primeira["data_devolucao"] == "2026-01-12"
    assert dados_primeira["multa"] == 4.0

    segunda = client.patch(
        "/emprestimos/4/devolver",
        json={"data_devolucao": "2026-01-20"},
    )
    assert segunda.status_code == 409
    erro = segunda.json()
    assert erro["codigo"] == "EMPRESTIMO_JA_DEVOLVIDO"

    # Confirma que o estado do empréstimo e do livro permanece íntegro após a rejeição.
    emprestimos = client.get("/emprestimos", params={"usuario_id": 3}).json()
    emp_4 = next(item for item in emprestimos if item["id"] == 4)
    assert emp_4["status"] == "DEVOLVIDO"
    assert emp_4["data_devolucao"] == "2026-01-12"
    assert emp_4["multa"] == 4.0

    resp_livro = client.get("/livros/5")
    assert resp_livro.status_code == 200
    assert resp_livro.json()["disponivel"] is True
