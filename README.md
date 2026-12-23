# PyVault — Cofre Digital em CLI

Projeto Final de Fundamentos de Programação 2026/2027 (1.º semestre), ISCTE-Sintra.

Aplicação de consola para guardar notas pessoais de forma segura:
- as passwords são guardadas como hash SHA-256 com salt;
- as notas (título e conteúdo) são cifradas com Fernet (AES);
- ao fim de 3 tentativas de login falhadas, o sistema fica bloqueado durante 30 segundos, controlado por uma thread.

## Instalação e execução

```bash
python -m pip install -r requirements.txt     # no Windows: py -m pip install -r requirements.txt
python src/main.py                            # também funciona a partir da pasta src/
```

## Contas de teste (já existem no data/cofre.json)

| Username       | Password    | Notas |
|----------------|-------------|-------|
| `ana_silva`    | `Cofre2026` | 2     |
| `joao.pereira` | `Teste1234` | 1     |

## Estrutura

```
pyvault-cofre-digital/
├─ src/
│  ├─ main.py             # menus, registo, login, notas, persistência JSON
│  ├─ nota.py             # classe Nota
│  ├─ utilizador.py       # classe Utilizador (contém uma lista de Nota)
│  ├─ segurancaHelper.py  # fornecido pelos docentes (hash, salt, Fernet)
│  └─ gestorThreads.py    # fornecido pelos docentes (bloqueio por thread)
├─ data/
│  └─ cofre.json
├─ requirements.txt
└─ README.md
```

## Onde está cada requisito

| Requisito | Onde está |
|-----------|-----------|
| RF1 Registo | `registarUtilizador()`: valida o username (tamanho e caracteres) e a força da password, pede confirmação e verifica se o username já existe |
| RF2 Login | `autenticarUtilizador()` + `credenciaisValidas()`, que usam `verificar_password()` |
| RF3 Força bruta | contador `falhas`; à 3.ª falha seguida chama `bloqueio.iniciar_bloqueio(30)` |
| RF4 Criar nota | `adicionarNota()`: cifra o título e o conteúdo com `cifrar_para_utilizador()` |
| RF5 Listar notas | `decifrarNotas()` (matriz) + `listarNotas()`, com ordenação e filtro |
| RF6 Logout | opção 3 de `menuCofre()`; a password deixa de estar em memória |
| RF7 Persistência | `carregarDados()` / `guardarDados()` |
| RNF1 CLI | menus construídos a partir de listas, `limpar_ecra()`, `pausar()` |
| RNF2 Segurança | nunca se grava texto limpo; as passwords são pedidas mascaradas |
| RNF3 Modularidade | 5 ficheiros; os módulos auxiliares são usados no `main.py` |
| RNF4 Threads | `finally: bloqueio.parar_forcado()` em `main()`; thread daemon |
| RNF5 Robustez | ficheiro inexistente, vazio ou corrompido (é feita cópia `.corrompido`), opções inválidas, Ctrl+C |

## Decisões de implementação (para a discussão oral)

- **Escrita atómica do JSON:** `guardarDados()` escreve primeiro num ficheiro `.tmp` e só depois usa `os.replace()`. Se o programa falhar a meio da escrita, o cofre antigo continua intacto.
- **Rollback:** se a gravação falhar, a alteração feita em memória é desfeita. Assim, a memória e o disco nunca ficam diferentes.
- **Mensagem de erro genérica no login:** a mensagem "Credenciais inválidas" não diz se o erro foi no username ou na password. Isto impede que um atacante descubra que contas existem (*user enumeration*).
- **Bloqueio sem atalhos:** só é possível cancelar o login antes da 1.ª tentativa. Assim, não dá para "repor" o contador saindo e voltando a entrar.
- **Título também cifrado:** segue o documento de apoio e evita a fuga de metadados (*metadata leakage*).
- **Classes e dicionário:** o dicionário `dados` é a estrutura principal, como pede o enunciado. As classes `Utilizador` e `Nota` são usadas para construir e validar os registos, e `to_dict()` / `from_dict()` fazem a conversão entre os objetos e o JSON.
- **Matriz:** `decifrarNotas()` devolve uma lista de listas `[[titulo, conteudo], ...]`, que depois é ordenada (`sort` com `key`) e filtrada (*list comprehension*).
- **Username em minúsculas:** "Ana" e "ana" são tratados como o mesmo utilizador, para não haver contas duplicadas.
