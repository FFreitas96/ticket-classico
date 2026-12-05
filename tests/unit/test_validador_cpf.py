"""UNITÁRIO 1 — Validação e mascaramento de CPF.
Técnicas: partição de equivalência (válidos x inválidos) + teste parametrizado com ids."""
import pytest

from ticketclassico.validadores import mascarar_cpf, validar_cpf


@pytest.mark.parametrize(
    "cpf, esperado",
    [
        pytest.param("529.982.247-25", True, id="valido-com-mascara"),
        pytest.param("52998224725", True, id="valido-sem-mascara"),
        pytest.param("111.444.777-35", True, id="valido-outro"),
        pytest.param("529.982.247-24", False, id="segundo-dv-errado"),
        pytest.param("529.982.247-15", False, id="primeiro-dv-errado"),
        pytest.param("111.111.111-11", False, id="digitos-repetidos"),
        pytest.param("5299822472", False, id="10-digitos"),
        pytest.param("529982247250", False, id="12-digitos"),
        pytest.param("529.982.ABC-25", False, id="contem-letras"),
        pytest.param("", False, id="vazio"),
        pytest.param(None, False, id="nulo"),
    ],
)
def test_validar_cpf(cpf, esperado):
    assert validar_cpf(cpf) is esperado


def test_mascarar_cpf_esconde_inicio_e_digitos_verificadores():
    assert mascarar_cpf("529.982.247-25") == "***.982.247-**"


def test_mascarar_cpf_incompleto_lanca_erro():
    with pytest.raises(ValueError):
        mascarar_cpf("123")
