"""Ajudas para comparar textos de opções fixas (tipo, nível de dificuldade...)."""
import unicodedata


def _sem_acento(texto):
    decomposto = unicodedata.normalize("NFD", texto)
    return "".join(c for c in decomposto if unicodedata.category(c) != "Mn")


def normalizar_opcao(valor, validos):
    """
    Compara ignorando acento e maiúsculas e devolve a forma OFICIAL da opção,
    ou None se não existir. Ex.: "MULTIPLA escolha" -> "múltipla escolha".

    Útil porque o PowerShell/Postman às vezes enviam acentos corrompidos.
    """
    if not isinstance(valor, str):
        return None
    chave = _sem_acento(valor).strip().casefold()
    for oficial in validos:
        if _sem_acento(oficial).casefold() == chave:
            return oficial
    return None
