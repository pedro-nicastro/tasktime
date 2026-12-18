# Timetask

**Acompanhe projetos em um quadro Kanban e registre as horas trabalhadas em cada tarefa.**

Timetask é uma aplicação web para organizar projetos e acompanhar o tempo dedicado a eles. Cada projeto reúne suas tarefas, o total de horas registradas e seu status no quadro.

## Funcionalidades

- Criar projetos com nome e descrição.
- Acompanhar o andamento nas colunas **Ideias**, **Planejados**, **Em andamento** e **Concluídos**.
- Mover projetos entre as colunas do Kanban.
- Registrar tarefas com data, descrição e horas trabalhadas.
- Consultar a quantidade de tarefas e o total de horas de cada projeto.
- Associar os dados ao usuário autenticado.

## Tecnologias

- **Backend:** Python e Flask.
- **Persistência:** Firebase Admin SDK e Firebase Realtime Database.
- **Interface:** HTML, CSS e JavaScript.

## Requisitos

- Python instalado.
- Um projeto Firebase com Realtime Database configurado.
- Uma chave de conta de serviço do Firebase Admin para execução local.

## Executar localmente

1. Clone este repositório e abra a pasta do projeto no terminal.
2. Crie e ative um ambiente virtual:

   **Windows (PowerShell):**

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
   pip install Flask firebase-admin
   ```

4. Configure o acesso ao Firebase conforme a configuração usada em `app.py` e coloque a chave de serviço em `serviceAccountKey.json`, no local esperado pelo aplicativo.
5. Inicie o servidor:

   ```bash
   python app.py
   ```

   O endereço local será exibido no terminal pelo Flask.

## Segurança das credenciais

`serviceAccountKey.json` contém credenciais privadas e não deve ser publicado no GitHub. Mantenha-o fora dos commits e confira os arquivos preparados para envio antes de publicar. Se uma chave for exposta, revogue-a no Firebase e gere uma nova.

## Estrutura do projeto

```text
.
├── app.py                 # Rotas, autenticação e integração com o Firebase
├── templates/             # Páginas HTML do Flask
└── static/                # Estilos e arquivos estáticos do frontend
```

## Status do Kanban

Os status internos são `ideas`, `planned`, `progress` e `done`, exibidos na interface como **Ideias**, **Planejados**, **Em andamento** e **Concluídos**.
