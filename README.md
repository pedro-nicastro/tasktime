# Tasktime

Aplicação web para organizar tarefas em um quadro Kanban e registrar o tempo dedicado a cada uma. Cada conta acessa as próprias tarefas e horas registradas.

**Demonstração:** [tasktime-2i69.onrender.com](https://tasktime-2i69.onrender.com/)

## Problema abordado

Em uma empresa de engenharia e gestão de projetos como a +NR, o dia a dia gira em torno de horas, pessoas e tecnologia. Sem um registro centralizado, fica difícil saber em que etapa está cada tarefa e quanto tempo ela consumiu.

O Tasktime reúne o andamento das tarefas em um quadro Kanban e permite registrar as horas dedicadas a cada uma, com data e descrição. Assim, cada pessoa consulta o total e o histórico das suas tarefas em um só lugar.

## Funcionalidades

- Cadastro e autenticação com e-mail e senha pelo Firebase Authentication.
- Entrada com Google.
- Criação de tarefas com nome, descrição e status inicial.
- Quadro Kanban com as colunas **Backlog**, **Em andamento**, **Em revisão** e **Concluído**.
- Mudança de status arrastando os cards ou pelo seletor de status nos detalhes.
- Registro de horas com data, duração e descrição.
- Consulta do total de horas, quantidade de registros e histórico por tarefa.
- Exclusão de registros de horas em tarefas não concluídas.
- Exclusão de tarefas com confirmação.
- Tema claro e escuro, menu de conta e layout responsivo.
- Bloqueio de alterações em tarefas concluídas (elas ainda podem ser excluídas).
- Sessão com duração de 30 minutos.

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
| `DELETE` | `/api/tasks/<task_id>/hours/<hour_id>` | Exclui um registro de horas. |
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
5. Se necessário, crie um arquivo `.env` na raiz para mudar as configurações padrão:

   ```env
   FIREBASE_CREDENTIALS=serviceAccountKey.json
   FIREBASE_DATABASE_URL=https://seu-projeto-default-rtdb.firebaseio.com
   ```

6. Inicie o Flask:

   ```bash
   python app.py
   ```

   O servidor local fica disponível, por padrão, em `http://127.0.0.1:5000`.

### Configuração do Firebase no navegador

Os arquivos `templates/index.html` e `templates/register.html` contêm a configuração pública do aplicativo Firebase Web. Para usar outro projeto, substitua `firebaseConfig` nos dois e ative os provedores de e-mail/senha e Google no Firebase Authentication.

O backend deve apontar para o Realtime Database do mesmo projeto, pela variável `FIREBASE_DATABASE_URL`.

> **Atenção na execução local:** os templates enviam as chamadas para o serviço no Render. Para usar o Flask local, altere a constante `API_URL` em `index.html`, `register.html` e `workpanel.html` para `http://127.0.0.1:5000`. A variável de ambiente `API_URL` ainda não tem efeito, pois a linha que a lê está comentada nos templates.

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
