"""
nota.py
-------
Classe Nota: representa uma nota secreta de um utilizador do PyVault.

A nota guarda SEMPRE os dados já cifrados (título e conteúdo). A cifragem e a
decifragem são feitas no main.py com as funções do segurancaHelper.py, por isso
esta classe nunca tem acesso ao texto limpo (plaintext) nem à password.
"""


class Nota:

    def __init__(self, titulo: str, conteudoCifrado: str):
        # Atributos privados (name mangling com "__") -> encapsulamento.
        # Só se acede a eles através dos getters e setters.
        self.__titulo = None
        self.__conteudoCifrado = None
        self.setTitulo(titulo)
        self.setConteudoCifrado(conteudoCifrado)

    # ------------------------------------------------------------------ #
    # Getters
    # ------------------------------------------------------------------ #
    def getTitulo(self) -> str:
        """Devolve o título (cifrado) da nota."""
        return self.__titulo

    def getConteudoCifrado(self) -> str:
        """Devolve o conteúdo cifrado da nota."""
        return self.__conteudoCifrado

    # ------------------------------------------------------------------ #
    # Setters (com validação)
    # ------------------------------------------------------------------ #
    def setTitulo(self, titulo: str):
        if not isinstance(titulo, str) or titulo.strip() == "":
            raise ValueError("O título da nota tem de ser um texto não vazio.")
        self.__titulo = titulo

    def setConteudoCifrado(self, conteudoCifrado: str):
        if not isinstance(conteudoCifrado, str) or conteudoCifrado.strip() == "":
            raise ValueError("O conteúdo cifrado tem de ser um texto não vazio.")
        self.__conteudoCifrado = conteudoCifrado

    # ------------------------------------------------------------------ #
    # Métodos especiais e de conversão
    # ------------------------------------------------------------------ #
    def __str__(self) -> str:
        # Mostra apenas o início do token cifrado: nunca expõe o texto limpo.
        return (f"Nota cifrada | título: {self.__titulo[:15]}... | "
                f"conteúdo: {len(self.__conteudoCifrado)} caracteres cifrados")

    def to_dict(self) -> dict:
        """Converte a nota num dicionário compatível com o cofre.json."""
        return {
            "titulo": self.__titulo,
            "conteudo_cifrado": self.__conteudoCifrado,
        }

    @staticmethod
    def from_dict(dicionario: dict) -> "Nota":
        """Cria um objeto Nota a partir de um dicionário lido do JSON."""
        if not isinstance(dicionario, dict):
            raise ValueError("Formato de nota inválido no ficheiro.")
        return Nota(dicionario.get("titulo"), dicionario.get("conteudo_cifrado"))
