import math;
import os;
from datetime import datetime, timedelta, timezone
from flask import Flask, render_template, request, redirect, url_for, make_response;
from dotenv import load_dotenv;
import firebase_admin;
from firebase_admin import credentials, auth, db, exceptions;
from flask_cors import CORS


load_dotenv()

app = Flask(__name__)
app.config['API_URL'] = os.getenv('API_URL', 'https://tasktime-2i69.onrender.com')
CORS(app)
firebase_admin.initialize_app(credentials.Certificate(os.getenv('FIREBASE_CREDENTIALS', 'serviceAccountKey.json')),
{'databaseURL': os.getenv('FIREBASE_DATABASE_URL', 'https://nrhours-d92cf-default-rtdb.firebaseio.com')})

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
  except (ValueError, exceptions.InvalidArgumentError):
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
  return {'success': True, 'uid': user.uid}
  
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
def task_hours_total(hour_entries):
  total_hours = 0
  if isinstance(hour_entries, dict):
    for entry in hour_entries.values():
      if isinstance(entry, dict):
        try:
          total_hours += float(entry.get('hours', 0))
        except (ValueError, TypeError):
          continue
  return round(total_hours, 2)

TASK_STATUSES = {'backlog', 'in_progress', 'review', 'completed'}
LEGACY_TASK_STATUSES = {
  'ideas': 'backlog',
  'planned': 'in_progress',
  'progress': 'review',
  'done': 'completed'
}
def normalize_task_status(status):
  if not isinstance(status, str):
    return 'backlog'
  if status in LEGACY_TASK_STATUSES:
    return LEGACY_TASK_STATUSES[status]
  return status if status in TASK_STATUSES else 'backlog'

@app.route('/api/tasks', methods=['GET', 'POST'])
def api_tasks():
  user = current_session_user()
  if not user: 
    return {'error': 'Usuário não autenticado.'}, 401
  tasks_ref = db.reference(f"projects/{user['uid']}") 
  if request.method == 'GET':
    try:
      stored_tasks = tasks_ref.get()
      task_list = []
      if isinstance(stored_tasks, dict):
        for task_id, task_record in stored_tasks.items():
          if not isinstance(task_record, dict):
            continue
          hour_entries = task_record.get('tasks') or {}  
          task_list.append({
            'id': task_id,
            'name': task_record.get('name', 'Tarefa sem nome'),
            'description': task_record.get('description', ''),
            'status': normalize_task_status(task_record.get('status')),
            'created_at': task_record.get('created_at', ''),
            'completed_at': task_record.get('completed_at', ''),
            'hours_count': len(hour_entries) if isinstance(hour_entries, dict) else 0,
            'total_hours': task_hours_total(hour_entries),
          })
      task_list.sort(key=lambda item: item['created_at'], reverse=True)
      return {'tasks': task_list}
    except Exception:
      app.logger.exception('Não foi possível recuperar as tarefas.')
      return {'error': 'Não foi possível recuperar as tarefas.'}, 500
    
  data = request.get_json(silent=True)
  if not isinstance(data, dict):
    return {'error': 'Dados inválidos.'}, 400
  name = data.get('name')
  description = data.get('description', '')
  status = data.get('status', 'backlog')
  if not isinstance(name, str) or not name.strip() or len(name.strip()) > 100:
      return {'error': 'O nome da tarefa é obrigatório e deve ter até 100 caracteres.'}, 400
  if not isinstance(description, str) or len(description.strip()) > 250:
      return {'error': 'A descrição da tarefa deve ter até 100 caracteres.'}, 400
  if not isinstance(status, str) or status not in TASK_STATUSES:
    return {'error': 'Escolha uma coluna válida para a tarefa.'}, 400
  created_at = datetime.now(timezone.utc).isoformat(timespec='seconds')
  task_record = {
    'name': name.strip(),
    'description': description.strip(),
    'status': status,
    'created_at': created_at,
    'completed_at': created_at if status == 'completed' else '',
    'tasks': {} 
  }
  task_ref = tasks_ref.push()
  try:
    task_ref.set(task_record)
    return {'task': {
      'id': task_ref.key,
      'name': task_record['name'],
      'description': task_record['description'],
      'status': task_record['status'],
      'created_at': task_record['created_at'],
      'completed_at': task_record['completed_at'],
      'hours_count': 0,
      'total_hours': 0
    }}, 201
  except Exception:
    app.logger.exception('Não foi possível criar a tarefa.')
    return {'error': 'Não foi possível criar a tarefa.'}, 500

@app.route('/api/tasks/<task_id>', methods=['GET', 'PATCH', 'DELETE'])
def api_task(task_id):
  user = current_session_user()
  if not user:
    return {'error': 'Sua sessão expirou. Entre novamente.'}, 401
  
  if request.method == 'PATCH':
    data = request.get_json(silent=True)
    status = data.get('status') if isinstance(data, dict) else None
    if not isinstance(status, str) or status not in TASK_STATUSES:
      return {'error': 'Escolha uma coluna válida para a tarefa.'}, 400
    task_ref = db.reference(f'projects/{user["uid"]}/{task_id}')
    try:
      task_record = task_ref.get()
      if not isinstance(task_record, dict):
        return {'error': 'Tarefa não encontrada.'}, 404
      if normalize_task_status(task_record.get('status')) == 'completed':
        return {'error': 'Tarefas concluídas estão bloqueadas e só podem ser excluídas.'}, 409
      updates = {'status': status}
      if status == 'completed':
        updates['completed_at'] = datetime.now(timezone.utc).isoformat(timespec='seconds')
      task_ref.update(updates)
      task_record['status'] = status
      if status == 'completed':
        task_record['completed_at'] = updates['completed_at']
      return {'task': {
        'id': task_id,
        'name': task_record.get('name', 'Tarefa sem nome'),
        'description': task_record.get('description', ''),
        'status': normalize_task_status(task_record.get('status'))
      }}
    except Exception:
      app.logger.exception('Não foi possível atualizar o status da tarefa.')
      return {'error': 'Não foi possível atualizar o status da tarefa.'}, 500
    
  if request.method == 'DELETE':
    task_ref = db.reference(f'projects/{user["uid"]}/{task_id}')
    try:
      if not isinstance(task_ref.get(), dict):
        return {'error': 'Tarefa não encontrada.'}, 404
      task_ref.delete()
      return {'message': 'Tarefa excluída com sucesso.'}
    except Exception:
      app.logger.exception('Não foi possível excluir a tarefa.')
      return {'error': 'Não foi possível excluir a tarefa.'}, 500
    
  try:
    task_record = db.reference(f'projects/{user["uid"]}/{task_id}').get()
  except Exception:
    app.logger.exception('Não foi possível recuperar a tarefa.')
    return {'error': 'Não foi possível recuperar a tarefa.'}, 500
  if not isinstance(task_record, dict):
    return {'error': 'Tarefa não encontrada.'}, 404
  stored_hours = task_record.get('tasks') or {}
  hour_entries = []
  if isinstance(stored_hours, dict):
    for entry_id, entry in stored_hours.items():
        if isinstance(entry, dict):
            hour_entries.append({'id': entry_id, **entry})
  hour_entries.sort(key=lambda item: item.get('created_at', ''), reverse=True)
  return{
    'task': {
      'id': task_id,
      'name': task_record.get('name', 'Tarefa sem nome'),
      'description': task_record.get('description', ''),
      'status': normalize_task_status(task_record.get('status')),
      'hours': hour_entries,
      'hours_count': len(hour_entries),
      'total_hours': task_hours_total(stored_hours)
      }
    }
 
@app.route('/api/tasks/<task_id>/hours', methods=['POST'])
def api_task_hours(task_id):
  user = current_session_user()
  if not user:
    return {'error': 'Sua sessão expirou. Entre novamente.'}, 401
  data = request.get_json(silent=True)
  if not isinstance(data, dict):
    return {'error': 'Dados das horas inválidos.'}, 400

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

  task_ref = db.reference(f'projects/{user["uid"]}/{task_id}')
  try:
    task_record = task_ref.get()
    if not isinstance(task_record, dict):
      return {'error': 'Tarefa não encontrada.'}, 404
    if normalize_task_status(task_record.get('status')) == 'completed':
      return {'error': 'Tarefas concluídas estão bloqueadas para alterações.'}, 409
    hours_ref = task_ref.child('tasks')  
    hour_ref = hours_ref.push()
    hour_entry = {
      'description': description.strip(),
      'date': task_date,
      'hours': round(hours, 2),
      'created_at': datetime.now(timezone.utc).isoformat(timespec='seconds')
    }
    hour_ref.set(hour_entry)
    saved_hours = hours_ref.get() or {}
    return {
      'hour': {'id': hour_ref.key, **hour_entry},
      'total_hours': task_hours_total(saved_hours)
    }, 201
  except Exception:
    app.logger.exception('Erro ao salvar horas registradas na tarefa.')
    return {'error': 'Não foi possível salvar as horas registradas.'}, 500

@app.route('/api/tasks/<task_id>/hours/<hour_id>', methods=['DELETE'])
def delete_task_hour(task_id, hour_id):
  user = current_session_user()
  if not user:
    return {'error': 'Sua sessão expirou. Entre novamente.'}, 401

  task_ref = db.reference(f'projects/{user["uid"]}/{task_id}')
  try:
    task_record = task_ref.get()
    if not isinstance(task_record, dict):
      return {'error': 'Tarefa não encontrada.'}, 404
    if normalize_task_status(task_record.get('status')) == 'completed':
      return {'error': 'Tarefas concluídas estão bloqueadas para alterações.'}, 409

    hours_ref = task_ref.child('tasks')
    hour_ref = hours_ref.child(hour_id)
    if not isinstance(hour_ref.get(), dict):
      return {'error': 'Registro de horas não encontrado.'}, 404

    hour_ref.delete()
    remaining_hours = hours_ref.get() or {}
    return {
      'message': 'Registro de horas excluído com sucesso.',
      'hours_count': len(remaining_hours) if isinstance(remaining_hours, dict) else 0,
      'total_hours': task_hours_total(remaining_hours)
    }
  except Exception:
    app.logger.exception('Não foi possível excluir o registro de horas.')
    return {'error': 'Não foi possível excluir o registro de horas.'}, 500
 
@app.route('/logout', methods=['POST'])
def logout():
    response = make_response(render_template('index.html', nome='login'))
    response.delete_cookie('session')
    return response

if __name__ == '__main__':
  app.run(debug=True)
