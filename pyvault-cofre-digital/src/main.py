"""
main.py
-------
PyVault — Cofre Digital em CLI (Projeto Final de Fundamentos de Programação).

Ficheiro principal: gere os menus, o registo e a autenticação dos utilizadores,
a criação/consulta de notas cifradas e a persistência no ficheiro data/cofre.json.

Módulos auxiliares (fornecidos pelos docentes):
  - segurancaHelper.py -> hash com salt (SHA-256) e cifragem simétrica (Fernet)
  - gestorThreads.py   -> temporizador de bloqueio por thread e limpeza do ecrã
"""

import json
import os
import shutil

from cryptography.fernet import InvalidToken

from segurancaHelper import (
    criar_hash_password,
    verificar_password,
    cifrar_para_utilizador,
    decifrar_para_utilizador,
    pedir_password_com_asteriscos,
)
from gestorThreads import TemporizadorBloqueio, limpar_ecra
from nota import Nota
from utilizador import Utilizador


# ====================================================================== #
# Constantes de configuração
# ====================================================================== #
# Caminho absoluto para data/cofre.json, calculado a partir da localização
# deste ficheiro -> funciona quer se execute a partir da raiz, quer de src/.
PASTA_PROJETO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PASTA_DADOS = os.path.join(PASTA_PROJETO, "data")
CAMINHO_COFRE = os.path.join(PASTA_DADOS, "cofre.json")

MAX_TENTATIVAS = 3          # RF3: tentativas falhadas antes do bloqueio
TEMPO_BLOQUEIO = 30         # RF3: segundos de bloqueio
MIN_TAM_USERNAME = 3
MAX_TAM_USERNAME = 20
MIN_TAM_PASSWORD = 8
MAX_TAM_TITULO = 60

LINHA = "=" * 40
LINHA_FINA = "-" * 40


# ====================================================================== #
# Utilitários de interface (RNF1)
# ====================================================================== #
def pausar():
    """Pausa para o utilizador conseguir ler as mensagens."""
    input("\nPrima Enter para continuar...")


def mostrarCabecalho():
    limpar_ecra()
    print(LINHA)
    print("   PYVAULT: COFRE DIGITAL CLI")
    print(LINHA)


def mostrarMenu(titulo: str, opcoes: list):
    """
    Desenha um menu a partir de uma lista de pares (tecla, descrição).
    Usar uma lista evita repetir prints e facilita acrescentar opções.
    """
    print(f"--- {titulo} ---")
    for tecla, descricao in opcoes:
        print(f"{tecla}. {descricao}")
    print(LINHA_FINA)


def lerOpcao(opcoes: list) -> str:
    """Lê uma opção do menu e repete até ser uma das opções válidas (RNF5)."""
    validas = [tecla for tecla, _ in opcoes]
    while True:
        opcao = input("Escolha uma opção: ").strip()
        if opcao in validas:
            return opcao
        print(f"[ERRO] Opção inválida. Opções possíveis: {', '.join(validas)}")


def pedirTextoObrigatorio(mensagem: str, tamanhoMaximo: int = None) -> str:
    """Pede um texto não vazio (e opcionalmente com tamanho máximo)."""
    while True:
        texto = input(mensagem).strip()
        if texto == "":
            print("[ERRO] Este campo não pode ficar vazio.")
        elif tamanhoMaximo is not None and len(texto) > tamanhoMaximo:
            print(f"[ERRO] Máximo de {tamanhoMaximo} caracteres (escreveu {len(texto)}).")
        else:
            return texto


def pedirConteudoMultilinha() -> str:
    """Permite escrever uma nota com várias linhas. Uma linha vazia termina."""
    print("Conteúdo da nota (várias linhas permitidas; linha vazia para terminar):")
    linhas = []
    while True:
        linha = input("> ")
        if linha == "":
            if len(linhas) > 0:
                break
            print("[ERRO] A nota não pode ficar vazia.")
        else:
            linhas.append(linha)
    return "\n".join(linhas)


# ====================================================================== #
# Persistência de dados (RF7)
# ====================================================================== #
def estruturaVazia() -> dict:
    return {"utilizadores": {}}


def carregarDados() -> dict:
    """
    Lê o cofre.json e devolve o dicionário principal.
    - Se o ficheiro não existir (primeira execução) -> estrutura vazia.
    - Se estiver vazio/corrompido -> faz cópia de segurança e começa do zero,
      para não perder definitivamente os dados originais.
    """
    if not os.path.exists(CAMINHO_COFRE):
        return estruturaVazia()

    try:
        with open(CAMINHO_COFRE, "r", encoding="utf-8") as ficheiro:
            conteudo = ficheiro.read()
        if conteudo.strip() == "":
            return estruturaVazia()
        dados = json.loads(conteudo)

    except json.JSONDecodeError:
        copia = CAMINHO_COFRE + ".corrompido"
        try:
            shutil.copy(CAMINHO_COFRE, copia)
            print(f"[AVISO] cofre.json corrompido. Cópia guardada em: {copia}")
        except OSError:
            print("[AVISO] cofre.json corrompido e não foi possível criar cópia.")
        return estruturaVazia()

    except OSError as erro:
        print(f"[ERRO] Não foi possível ler o cofre: {erro}")
        return estruturaVazia()

    # Validação da estrutura mínima esperada
    if not isinstance(dados, dict) or not isinstance(dados.get("utilizadores"), dict):
        print("[AVISO] Estrutura do cofre.json inválida. A iniciar cofre vazio.")
        return estruturaVazia()

    return dados


def guardarDados(dados: dict) -> bool:
    """
    Grava o dicionário principal no cofre.json.
    Escreve primeiro para um ficheiro temporário e só depois o substitui
    (escrita atómica): se o programa falhar a meio, o cofre antigo não se perde.
    Devolve True se gravou com sucesso, False caso contrário.
    """
    temporario = CAMINHO_COFRE + ".tmp"
    try:
        os.makedirs(PASTA_DADOS, exist_ok=True)
        with open(temporario, "w", encoding="utf-8") as ficheiro:
            json.dump(dados, ficheiro, indent=4, ensure_ascii=False)
        os.replace(temporario, CAMINHO_COFRE)
        return True
    except (OSError, TypeError) as erro:
        print(f"[ERRO] Não foi possível guardar o cofre: {erro}")
        return False


# ====================================================================== #
# Validações
# ====================================================================== #
def validarUsername(username: str) -> str:
    """Devolve uma mensagem de erro, ou "" se o username for válido."""
    if len(username) < MIN_TAM_USERNAME or len(username) > MAX_TAM_USERNAME:
        return f"O username deve ter entre {MIN_TAM_USERNAME} e {MAX_TAM_USERNAME} caracteres."
    for caracter in username:
        if not (caracter.isalnum() or caracter in "_.-"):
            return "O username só pode ter letras, números e os símbolos _ . -"
    return ""


def validarPassword(password: str) -> list:
    """Devolve a lista de regras que a password NÃO cumpre (vazia = válida)."""
    regras = [
        (len(password) >= MIN_TAM_PASSWORD, f"ter pelo menos {MIN_TAM_PASSWORD} caracteres"),
        (any(c.isupper() for c in password), "ter pelo menos uma letra maiúscula"),
        (any(c.islower() for c in password), "ter pelo menos uma letra minúscula"),
        (any(c.isdigit() for c in password), "ter pelo menos um número"),
        (" " not in password, "não conter espaços"),
    ]
    return [descricao for cumpre, descricao in regras if not cumpre]


# ====================================================================== #
# RF1 - Registo de utilizador
# ====================================================================== #
def registarUtilizador(dados: dict):
    print("\n--- REGISTO DE UTILIZADOR ---")

    # 1) Username (normalizado em minúsculas: "Ana" e "ana" são o mesmo)
    while True:
        username = input("Username (Enter vazio para cancelar): ").strip().lower()
        if username == "":
            print("Registo cancelado.")
            return
        erro = validarUsername(username)
        if erro:
            print(f"[ERRO] {erro}")
        elif username in dados["utilizadores"]:
            print("[ERRO] Esse username já está registado. Escolha outro.")
        else:
            break

    # 2) Password (mascarada) com regras mínimas de segurança e confirmação
    while True:
        password = pedir_password_com_asteriscos("Password: ")
        falhas = validarPassword(password)
        if falhas:
            print("[ERRO] A password deve:")
            for regra in falhas:
                print(f"   - {regra}")
            continue
        confirmacao = pedir_password_com_asteriscos("Confirme a password: ")
        if confirmacao != password:
            print("[ERRO] As passwords não coincidem. Tente novamente.")
            continue
        break

    # 3) Hash com salt (a password em texto limpo nunca é guardada - RNF2)
    hashHex, salt = criar_hash_password(password)
    novoUtilizador = Utilizador(username, hashHex, salt)
    dados["utilizadores"][username] = novoUtilizador.to_dict()

    # 4) Persistência (se falhar, desfaz a alteração em memória)
    if guardarDados(dados):
        print(f"\n[OK] Utilizador '{username}' registado com sucesso!")
    else:
        del dados["utilizadores"][username]
        print("[ERRO] O registo não foi concluído.")


# ====================================================================== #
# RF2 + RF3 - Autenticação com proteção contra força bruta
# ====================================================================== #
def credenciaisValidas(dados: dict, username: str, password: str) -> bool:
    """Confirma a password comparando a hash calculada com a hash guardada."""
    registo = dados["utilizadores"].get(username)
    if not isinstance(registo, dict):
        return False
    try:
        return verificar_password(password, registo["hash_password"], registo["salt"])
    except (KeyError, TypeError):
        return False


def autenticarUtilizador(dados: dict, bloqueio: TemporizadorBloqueio):
    """
    Pede credenciais até MAX_TENTATIVAS vezes seguidas.
    Devolve (username, password) se o login for bem sucedido, ou None.
    À 3.ª falha consecutiva ativa o temporizador de bloqueio (thread).
    """
    print("\n--- INICIAR SESSÃO ---")

    if bloqueio.esta_bloqueado():
        print("[BLOQUEADO] Demasiadas tentativas falhadas. Aguarde e tente mais tarde.")
        return None

    falhas = 0
    while falhas < MAX_TENTATIVAS:
        if falhas == 0:
            username = input("Username (Enter vazio para cancelar): ").strip().lower()
            if username == "":
                return None
        else:
            username = input("Username: ").strip().lower()

        password = pedir_password_com_asteriscos("Password: ")

        if credenciaisValidas(dados, username, password):
            return username, password

        falhas += 1
        restantes = MAX_TENTATIVAS - falhas
        # Mensagem genérica: não revela se o erro foi no username ou na password
        # (evita que um atacante descubra que utilizadores existem).
        if restantes > 0:
            print(f"[ERRO] Credenciais inválidas. Restam {restantes} tentativa(s).")

    bloqueio.iniciar_bloqueio(TEMPO_BLOQUEIO)
    return None


# ====================================================================== #
# RF4 - Criação e cifragem de notas
# ====================================================================== #
def adicionarNota(dados: dict, username: str, password: str):
    print("\n--- NOVA NOTA SECRETA ---")
    registo = dados["utilizadores"][username]

    titulo = pedirTextoObrigatorio(f"Título (máx. {MAX_TAM_TITULO} caracteres): ", MAX_TAM_TITULO)
    conteudo = pedirConteudoMultilinha()

    try:
        # Cifra o título E o conteúdo (evita fuga de metadados pelo título)
        tituloCifrado = cifrar_para_utilizador(titulo, password, registo)
        conteudoCifrado = cifrar_para_utilizador(conteudo, password, registo)

        utilizador = Utilizador.from_dict(username, registo)
        utilizador.adicionarNota(Nota(tituloCifrado, conteudoCifrado))
    except (KeyError, TypeError, ValueError) as erro:
        print(f"[ERRO] Não foi possível criar a nota: {erro}")
        return

    # to_dict() cria um dicionário novo, por isso 'registo' fica intacto
    # e pode ser reposto se a gravação falhar.
    dados["utilizadores"][username] = utilizador.to_dict()
    if guardarDados(dados):
        print(f"\n[OK] Nota cifrada e guardada. Total de notas: {utilizador.getNumeroNotas()}")
    else:
        dados["utilizadores"][username] = registo
        print("[ERRO] A nota não foi guardada.")


# ====================================================================== #
# RF5 - Consulta e decifragem de notas
# ====================================================================== #
def decifrarNotas(dados: dict, username: str, password: str) -> tuple:
    """
    Decifra todas as notas do utilizador para uma matriz (lista de listas):
        [[titulo, conteudo], [titulo, conteudo], ...]
    Devolve (matriz, numero_de_notas_que_falharam).
    """
    registo = dados["utilizadores"][username]
    matriz = []
    falhadas = 0
    for nota in registo.get("notas", []):
        try:
            titulo = decifrar_para_utilizador(nota["titulo"], password, registo)
            conteudo = decifrar_para_utilizador(nota["conteudo_cifrado"], password, registo)
            matriz.append([titulo, conteudo])
        except (InvalidToken, KeyError, TypeError, ValueError):
            falhadas += 1
    return matriz, falhadas


def listarNotas(dados: dict, username: str, password: str):
    print("\n--- AS MINHAS NOTAS ---")
    matriz, falhadas = decifrarNotas(dados, username, password)

    if falhadas > 0:
        print(f"[AVISO] {falhadas} nota(s) não puderam ser decifradas (dados corrompidos).")
    if len(matriz) == 0:
        print("Ainda não tem notas guardadas.")
        return

    # Ordenação alfabética pelo título (coluna 0 da matriz)
    matriz.sort(key=lambda linha: linha[0].lower())

    # Filtro opcional por palavra-chave (no título ou no conteúdo)
    filtro = input("Filtrar por palavra-chave (Enter para ver todas): ").strip().lower()
    if filtro:
        matriz = [linha for linha in matriz
                  if filtro in linha[0].lower() or filtro in linha[1].lower()]
        if len(matriz) == 0:
            print(f"Nenhuma nota contém '{filtro}'.")
            return

    print(f"\n{len(matriz)} nota(s) encontrada(s):")
    for indice, (titulo, conteudo) in enumerate(matriz, start=1):
        print(LINHA_FINA)
        print(f"[{indice}] {titulo}")
        for linha in conteudo.split("\n"):
            print(f"    {linha}")
    print(LINHA_FINA)


# ====================================================================== #
# Menus
# ====================================================================== #
OPCOES_PRINCIPAL = [
    ("1", "Registo de Utilizador"),
    ("2", "Iniciar Sessão (Login)"),
    ("0", "Sair do Programa"),
]

OPCOES_COFRE = [
    ("1", "Criar Nova Nota Secreta"),
    ("2", "Listar e Decifrar Notas"),
    ("3", "Terminar Sessão (Logout)"),
]


def menuCofre(dados: dict, username: str, password: str):
    """Área autenticada. Termina (logout - RF6) e volta ao menu principal."""
    while True:
        mostrarCabecalho()
        total = len(dados["utilizadores"][username].get("notas", []))
        print(f"Sessão iniciada: {username}  |  Notas: {total}")
        print(LINHA_FINA)
        mostrarMenu("MENU DO COFRE (Área Autenticada)", OPCOES_COFRE)
        opcao = lerOpcao(OPCOES_COFRE)

        if opcao == "1":
            adicionarNota(dados, username, password)
            pausar()
        elif opcao == "2":
            listarNotas(dados, username, password)
            pausar()
        elif opcao == "3":
            print(f"\nSessão de '{username}' terminada.")
            pausar()
            break


def main():
    dados = carregarDados()
    bloqueio = TemporizadorBloqueio()

    try:
        while True:
            mostrarCabecalho()
            mostrarMenu("MENU PRINCIPAL", OPCOES_PRINCIPAL)
            opcao = lerOpcao(OPCOES_PRINCIPAL)

            if opcao == "1":
                registarUtilizador(dados)
                pausar()
            elif opcao == "2":
                sessao = autenticarUtilizador(dados, bloqueio)
                if sessao is not None:
                    username, password = sessao
                    print(f"\n[OK] Bem-vindo(a), {username}!")
                    pausar()
                    menuCofre(dados, username, password)
                    # Após o logout, a password deixa de estar em memória
                    password = None
                    sessao = None
                else:
                    pausar()
            elif opcao == "0":
                print("\nA encerrar o PyVault...")
                break

    except (KeyboardInterrupt, EOFError):
        # Ctrl+C / Ctrl+D não devem rebentar o programa com um traceback
        print("\n\n[INFO] Programa interrompido pelo utilizador.")

    finally:
        # RNF4: encerramento limpo de threads em segundo plano
        bloqueio.parar_forcado()
        print("Cofre fechado. Até breve!")


if __name__ == "__main__":
    main()
