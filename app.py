import os;
import sys;
import math;
from datetime import datetime, timedelta, timezone
from flask import Flask, render_template, request, redirect, url_for, make_response;
import firebase_admin;
from firebase_admin import credentials, auth, db;
from flask_cors import CORS


app = Flask(__name__)
CORS(app)
firebase_admin.initialize_app(credentials.Certificate("serviceAccountKey.json"),
  {'databaseURL': 'https://nrhours-d92cf-default-rtdb.firebaseio.com'}
)
@app.route('/')
def index():
  return render_template('index.html', nome='login');

@app.route('/register')
def register():
  return render_template('register.html')

@app.route('/api/register', methods=['POST'])
def api_register():
  data = request.get_json(silent=True) or {}
  if not isinstance(data, dict):
    return {'error': 'Dados de cadastro inválidos.'}, 400
  name = data.get('name')
  email = data.get('email')
  password = data.get('password')
  if not isinstance(name, str) or not name.strip() or not isinstance(email, str) or not email.strip() or not isinstance(password, str) or not password:
    return {'error': 'Preencha todos os campos.'}, 400
  name = name.strip()
  email = email.strip()
  if len(name) > 100 or len(email) > 254:
    return {'error': 'Nome ou e-mail excede o limite permitido.'}, 400
  if len(password) < 6:
    return {'error': 'A senha precisa ter pelo menos 6 caracteres.'}, 400
  if len(password) > 128:
    return {'error': 'A senha deve ter no máximo 128 caracteres.'}, 400
  try:
    user = auth.create_user(
      email=email,
      password=password,
      display_name=name
    )
  except auth.EmailAlreadyExistsError:
    return {'error': 'Já existe uma conta cadastrada com esse e-mail.'}, 409
  except ValueError:
    return {'error': 'Confira o e-mail e a senha informados.'}, 400
  except Exception:
    app.logger.exception('Erro ao criar usuário no Firebase Authentication')
    return {'error': 'Não foi possível criar a conta agora. Tente novamente.'}, 500

  try:
    db.reference(f'users/{user.uid}').set({
      'name': name,
      'email': email
    })
  except Exception:
    app.logger.exception('Usuário criado, mas não foi possível salvar o perfil no Realtime Database')
    return {'error': 'A conta foi criada, mas não foi possível salvar o perfil. Procure o suporte.'}, 500
  return {'success': True, 'uid': user.uid}, 201
  
@app.route('/session', methods=['POST'])
def make_session():
  data = request.get_json(silent=True) or {}
  id_token = data.get('idToken') if isinstance(data, dict) else None
  if not isinstance(id_token, str) or not id_token.strip():
    return {'error': 'Token inválido.'}, 400
  try:
    cookie = auth.create_session_cookie(id_token, expires_in=timedelta(minutes=30))
  except Exception:
    return {'error': 'Sessão não autorizada.'}, 401
  
  answer = make_response({'authorized': True})
  answer.set_cookie(
    'session',
    cookie,
    max_age=30 * 60,
    secure=False,
    httponly=True,
    samesite='Lax'
  )
  return answer

@app.route('/workpanel')
def workpanel():
  try:
    user = auth.verify_session_cookie(request.cookies.get('session'), check_revoked=True)
  except Exception:
    app.logger.exception('Sessão inválida ou expirada')
    return redirect(url_for('index'))
  return render_template('workpanel.html', user=user)
def current_session_user():
  session_cookie = request.cookies.get('session')
  if not session_cookie:
    return None
  try:
    return auth.verify_session_cookie(session_cookie, check_revoked=True)
  except Exception:
    return None 
def project_hours(tasks):
  total_hours = 0
  if isinstance(tasks, dict):
    for task in tasks.values():
      if isinstance(task, dict):
        try:
          total_hours += float(task.get('hours', 0))
        except (ValueError, TypeError):
          continue
  return round(total_hours, 2)

@app.route('/api/projects', methods = ['GET', 'POST'])
def api_projects():
  user = current_session_user()
  if not user: 
    return {'error': 'Usuário não autenticado.'}, 401
  projects_ref = db.reference(f"projects/{user['uid']}")
  if request.method == 'GET':
    try:
      stored_projects = projects_ref.get()
      projects = []
      if isinstance(stored_projects, dict):
        for project_id, project in stored_projects.items():
          if not isinstance(project, dict):
            continue
          tasks = project.get('tasks')
          projects.append({
            'id': project_id,
            'name': project.get('name', 'Projeto sem nome'),
            'description': project.get('description', ''),
            'status': project.get('status', 'ideas'),
            'created_at': project.get('created_at', ''),
            'task_count': len(tasks) if isinstance(tasks, dict) else 0,
            'total_hours': project_hours(tasks) if isinstance(tasks, dict) else 0,
          })
      projects.sort(key=lambda item: item['created_at'], reverse=True)
      return{'projects': projects}
    except Exception:
      app.logger.exception('Não foi possível recuperar os projetos.')
      return {'error': 'Não foi possível recuperar os projetos.'}, 500
    
  data = request.get_json(silent=True)
  if not isinstance(data, dict):
    return {'error': 'Dados inválidos.'}, 400
  name = data.get('name')
  description = data.get('description', '')
  status = data.get('status', 'ideas')
  if not isinstance(name, str) or not name.strip() or len(name.strip()) > 100:
      return {'error': 'O nome do projeto é obrigatório e deve ter até 100 caracteres.'}, 400
  if not isinstance(description, str) or len(description.strip()) > 500:
      return {'error': 'A descrição do projeto deve ter até 500 caracteres.'}, 400
  if not isinstance(status, str) or status not in {'ideas', 'planned', 'progress', 'done'}:
    return {'error': 'Escolha uma coluna válida para o projeto.'}, 400
  project = {
    'name': name.strip(),
    'description': description.strip(),
    'status': status,
    'created_at': datetime.now(timezone.utc).isoformat(timespec='seconds'),
    'tasks': {}
  }
  project_ref = projects_ref.push()
  try:
    project_ref.set(project)
    return {'project': {'id': project_ref.key, **project, 'task_count': 0, 'total_hours': 0}}, 201
  except Exception:
    app.logger.exception('Não foi possível criar o projeto.')
    return {'error': 'Não foi possível criar o projeto.'}, 500

@app.route('/api/projects/<project_id>', methods=['GET', 'PATCH', 'DELETE'])
def api_project(project_id):
  user = current_session_user()
  if not user:
    return {'error': 'Sua sessão expirou. Entre novamente.'}, 401
  if request.method == 'PATCH':
    data = request.get_json(silent=True)
    status = data.get('status') if isinstance(data, dict) else None
    if not isinstance(status, str) or status not in {'ideas', 'planned', 'progress', 'done'}:
      return {'error': 'Escolha uma coluna válida para o projeto.'}, 400
    project_ref = db.reference(f'projects/{user["uid"]}/{project_id}')
    try:
      project = project_ref.get()
      if not isinstance(project, dict):
        return {'error': 'Projeto não encontrado.'}, 404
      if project.get('status') == 'done':
        return {'error': 'Projetos concluídos estão bloqueados e só podem ser excluídos.'}, 409
      project_ref.update({'status': status})
      project['status'] = status
      return {'project': {'id': project_id, **project}}
    except Exception:
      app.logger.exception('Não foi possível atualizar o status do projeto.')
      return {'error': 'Não foi possível atualizar o status do projeto.'}, 500
  if request.method == 'DELETE':
    project_ref = db.reference(f'projects/{user["uid"]}/{project_id}')
    try:
      if not isinstance(project_ref.get(), dict):
        return {'error': 'Projeto não encontrado.'}, 404
      project_ref.delete()
      return {'message': 'Projeto excluído com sucesso'}
    except Exception:
      app.logger.exception('Não foi possível excluir o projeto.')
      return {'error': 'Não foi possível excluir o projeto.'}, 500
  try:
    project = db.reference(f'projects/{user["uid"]}/{project_id}').get()
  except Exception:
    app.logger.exception('Não foi possível recuperar o projeto.')
    return {'error': 'Não foi possível recuperar o projeto.'}, 500
  if not isinstance(project, dict):
    return {'error': 'Projeto não encontrado.'}, 404
  stored_tasks = project.get('tasks') or {}
  tasks = []
  if isinstance(stored_tasks, dict):
    for task_id, task in stored_tasks.items():
        if isinstance(task, dict):
            tasks.append({'id': task_id, **task})
  tasks.sort(key=lambda item: item.get('created_at', ''), reverse=True)
  return{
    'project': {
      'id': project_id,
      'name': project.get('name', 'Projeto sem nome'),
      'description': project.get('description', ''),
      'status': project.get('status', 'ideas'),
      'tasks': tasks,
      'task_count': len(tasks),
      'total_hours': project_hours(stored_tasks)
      }
    }
 
@app.route('/api/projects/<project_id>/tasks', methods=['POST'])
def api_project_tasks(project_id):
  user = current_session_user()
  if not user:
    return {'error': 'Sua sessão expirou. Entre novamente.'}, 401
  data = request.get_json(silent=True)
  if not isinstance(data, dict):
    return {'error': 'Dados da tarefa inválidos.'}, 400

  description = data.get('description')
  task_date = data.get('date')
  raw_hours = data.get('hours')
  if not isinstance(description, str) or not description.strip() or len(description.strip()) > 500:
    return {'error': 'Descreva o que foi feito (até 500 caracteres).'}, 400
  try:
    datetime.strptime(task_date, '%Y-%m-%d')
  except (TypeError, ValueError):
    return {'error': 'Informe uma data válida.'}, 400
  if isinstance(raw_hours, bool) or not isinstance(raw_hours, (int, float)):
    return {'error': 'Informe as horas como um número.'}, 400
  hours = float(raw_hours)
  if not math.isfinite(hours) or hours <= 0 or hours > 24:
    return {'error': 'As horas devem ser maiores que zero e no máximo 24.'}, 400

  project_ref = db.reference(f'projects/{user["uid"]}/{project_id}')
  try:
    project = project_ref.get()
    if not isinstance(project, dict):
      return {'error': 'Projeto não encontrado.'}, 404
    if project.get('status') == 'done':
      return {'error': 'Projetos concluídos estão bloqueados para alterações.'}, 409
    task_ref = project_ref.child('tasks').push()
    task = {
      'description': description.strip(),
      'date': task_date,
      'hours': round(hours, 2),
      'created_at': datetime.now(timezone.utc).isoformat(timespec='seconds')
    }
    task_ref.set(task)
    saved_tasks = project_ref.child('tasks').get() or {}
    return {
      'task': {'id': task_ref.key, **task},
      'total_hours': project_hours(saved_tasks)
    }, 201
  except Exception:
    app.logger.exception('Erro ao salvar tarefa do projeto')
    return {'error': 'Não foi possível salvar a tarefa.'}, 500
 
@app.route('/logout', methods=['POST'])
def logout():
    response = make_response(render_template('index.html', nome='login'))
    response.delete_cookie('session')
    return response

if __name__ == '__main__':
  app.run(debug=True)
  
