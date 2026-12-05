def formatar_brl(valor: float) -> str:
    """12345.6 -> 'R$ 12.345,60'"""
    texto = f"{valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"R$ {texto}"
