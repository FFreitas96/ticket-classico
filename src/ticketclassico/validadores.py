"""Validação e mascaramento de CPF."""
import re


def somente_digitos(cpf: str) -> str:
    return re.sub(r"\D", "", cpf or "")


def validar_cpf(cpf: str) -> bool:
    """Aceita CPF com ou sem máscara. Confere tamanho, sequências repetidas e os dois dígitos verificadores."""
    if cpf is None or re.search(r"[^\d.\-\s]", cpf):
        return False
    digitos = somente_digitos(cpf)
    if len(digitos) != 11 or digitos == digitos[0] * 11:
        return False
    for posicao in (9, 10):
        soma = sum(int(digitos[i]) * (posicao + 1 - i) for i in range(posicao))
        dv = (soma * 10) % 11 % 10
        if dv != int(digitos[posicao]):
            return False
    return True


def mascarar_cpf(cpf: str) -> str:
    """LGPD (minimização): o comprovante exibe só os dígitos do meio. Ex.: ***.982.247-**"""
    d = somente_digitos(cpf)
    if len(d) != 11:
        raise ValueError("CPF deve ter 11 dígitos para ser mascarado.")
    return f"***.{d[3:6]}.{d[6:9]}-**"
