# Timetask

Aplicação web para organizar tarefas em um quadro Kanban e registrar o tempo dedicado a cada uma. Cada conta acessa as próprias tarefas e horas registradas.

**Demonstração:** [tasktime-2i69.onrender.com](https://tasktime-2i69.onrender.com/)

## Acesso de demonstração

As credenciais da conta de demonstração serão incluídas aqui quando forem fornecidas.

## Funcionalidades

- Cadastro e autenticação com e-mail e senha pelo Firebase Authentication.
- Entrada com Google.
- Criação de tarefas com nome, descrição e status inicial.
- Quadro Kanban com as colunas **Backlog**, **Em andamento**, **Em revisão** e **Concluído**.
- Mudança de status arrastando os cards ou pelo seletor de status nos detalhes.
- Registro de horas com data, duração e descrição.
- Consulta do total de horas, quantidade de registros e histórico por tarefa.
- Exclusão de tarefas com confirmação.
- Tema claro e escuro, menu de conta e layout responsivo.
- Bloqueio de alterações em tarefas concluídas.

## Tecnologias

- **Servidor:** Python, Flask e Flask-CORS.
- **Autenticação:** Firebase Authentication, com SDK Web no navegador e Firebase Admin no servidor.
- **Banco de dados:** Firebase Realtime Database.
- **Interface:** HTML, CSS e JavaScript.
- **Servidor WSGI:** Gunicorn.

## Rotas da API

| Método | Rota | Descrição |
| --- | --- | --- |
| `POST` | `/api/register` | Cria uma conta e salva o perfil no banco. |
| `POST` | `/session` | Troca um token do Firebase por um cookie de sessão. |
| `GET` | `/api/tasks` | Lista as tarefas da conta autenticada. |
| `POST` | `/api/tasks` | Cria uma tarefa. |
| `GET` | `/api/tasks/<task_id>` | Consulta uma tarefa e seu histórico de horas. |
| `PATCH` | `/api/tasks/<task_id>` | Atualiza o status da tarefa. |
| `DELETE` | `/api/tasks/<task_id>` | Exclui a tarefa e seus registros. |
| `POST` | `/api/tasks/<task_id>/hours` | Adiciona um registro de horas. |
| `POST` | `/logout` | Encerra a sessão no navegador. |

As rotas de tarefas exigem uma sessão autenticada. Os status aceitos pela API são `backlog`, `in_progress`, `review` e `completed`.

## Executar localmente

### Requisitos

- Python 3.
- Um projeto Firebase com **Authentication** e **Realtime Database** configurados.
- Uma credencial de serviço do Firebase Admin para o servidor.

### Instalação

1. Clone o repositório e entre na pasta do projeto.
2. Crie e ative um ambiente virtual:

   **Windows PowerShell:**

   ```powershell
   python -m venv .venv
   .venv\Scripts\Activate.ps1
   ```

   **macOS ou Linux:**

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

3. Instale as dependências:

   ```bash
   pip install -r requirements.txt
   ```

4. Coloque a credencial de serviço em `serviceAccountKey.json`, na raiz do projeto. O arquivo é lido por `app.py` para inicializar o Firebase Admin.
5. Inicie o Flask:

   ```bash
   python app.py
   ```

   O servidor local fica disponível, por padrão, em `http://127.0.0.1:5000`.

### Configuração do Firebase no navegador

O formulário de entrada em `templates/index.html` contém a configuração pública do aplicativo Firebase Web. Para usar outro projeto, substitua `firebaseConfig` pelos dados do aplicativo Web desse projeto e confira se os provedores desejados estão ativos no Firebase Authentication.

O backend também precisa apontar para o Realtime Database correto. A URL está configurada na inicialização do Firebase em `app.py`.

> **Observação sobre execução local:** os templates atualmente enviam as chamadas da API para o endereço do serviço no Render. Para apontar o frontend para o Flask local, altere a constante `API_URL` nos templates para `http://127.0.0.1:5000` enquanto desenvolve localmente.

## Executar com Gunicorn

Para iniciar o aplicativo com Gunicorn, use:

```bash
gunicorn app:app
```

O processo precisa ter acesso à credencial do Firebase Admin no caminho `serviceAccountKey.json` e à instância correta do Realtime Database.

## Estrutura do projeto

```text
.
├── app.py                   # Rotas Flask, sessão e acesso ao Firebase
├── requirements.txt         # Dependências Python
├── templates/
│   ├── index.html           # Entrada e autenticação
│   ├── register.html        # Cadastro de conta
│   └── workpanel.html       # Quadro, detalhes e registro de horas
└── static/
    └── styles/
        └── style.css        # Estilos das páginas e temas
```

## Credenciais e segurança

`serviceAccountKey.json` contém uma credencial privada do Firebase Admin. Não a adicione ao Git nem a publique no GitHub. O `.gitignore` do projeto já ignora esse arquivo.

As credenciais de demonstração desta página são destinadas somente à avaliação do aplicativo. Não reutilize uma senha pessoal ou uma conta que contenha dados privados.
