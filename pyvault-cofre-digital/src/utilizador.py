"""
utilizador.py
-------------
Classe Utilizador: representa a conta de um utilizador registado no PyVault
e a respetiva coleção de notas privadas (objetos do tipo Nota).

A password NUNCA é guardada: apenas a sua hash (SHA-256) e o salt.
"""

from nota import Nota


class Utilizador:

    def __init__(self, username: str, hashPassword: str, salt: str, notas: list = None):
        # Atributos privados -> encapsulamento
        self.__username = None
        self.__hashPassword = None
        self.__salt = None
        self.__notas = []          # lista interna de objetos Nota

        self.setUsername(username)
        self.setHashPassword(hashPassword)
        self.setSalt(salt)

        if notas is not None:
            for nota in notas:
                self.adicionarNota(nota)

    # ------------------------------------------------------------------ #
    # Getters
    # ------------------------------------------------------------------ #
    def getUsername(self) -> str:
        return self.__username

    def getHashPassword(self) -> str:
        return self.__hashPassword

    def getSalt(self) -> str:
        return self.__salt

    def getNotas(self) -> list:
        # Devolve uma CÓPIA da lista, para que ninguém de fora
        # consiga alterar a lista interna sem passar por adicionarNota().
        return list(self.__notas)

    def getNumeroNotas(self) -> int:
        return len(self.__notas)

    # ------------------------------------------------------------------ #
    # Setters (com validação)
    # ------------------------------------------------------------------ #
    def setUsername(self, username: str):
        if not isinstance(username, str) or username.strip() == "":
            raise ValueError("O username tem de ser um texto não vazio.")
        self.__username = username

    def setHashPassword(self, hashPassword: str):
        if not isinstance(hashPassword, str) or hashPassword == "":
            raise ValueError("A hash da password é inválida.")
        self.__hashPassword = hashPassword

    def setSalt(self, salt: str):
        if not isinstance(salt, str) or salt == "":
            raise ValueError("O salt é inválido.")
        self.__salt = salt

    # ------------------------------------------------------------------ #
    # Métodos operativos
    # ------------------------------------------------------------------ #
    def adicionarNota(self, nota: Nota):
        """Adiciona uma nova nota (objeto Nota) à coleção do utilizador."""
        if not isinstance(nota, Nota):
            raise TypeError("Só é possível adicionar objetos do tipo Nota.")
        self.__notas.append(nota)

    # ------------------------------------------------------------------ #
    # Métodos especiais e de conversão
    # ------------------------------------------------------------------ #
    def __str__(self) -> str:
        total = self.getNumeroNotas()
        palavra = "nota guardada" if total == 1 else "notas guardadas"
        return f"Utilizador '{self.__username}' com {total} {palavra}."

    def to_dict(self) -> dict:
        """
        Prepara os dados para gravar no cofre.json.
        O username não entra no dicionário porque é a CHAVE em dados["utilizadores"].
        """
        return {
            "hash_password": self.__hashPassword,
            "salt": self.__salt,
            "notas": [nota.to_dict() for nota in self.__notas],
        }

    @classmethod
    def from_dict(cls, username: str, dicionario: dict) -> "Utilizador":
        """Reconstrói um Utilizador (e as suas Notas) a partir do JSON."""
        if not isinstance(dicionario, dict):
            raise ValueError(f"Registo do utilizador '{username}' inválido.")
        notas = [Nota.from_dict(n) for n in dicionario.get("notas", [])]
        return cls(username, dicionario.get("hash_password"), dicionario.get("salt"), notas)
