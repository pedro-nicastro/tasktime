import os;
import sys;
from datetime import timedelta
import traceback;
from flask import Flask, render_template, request, redirect, url_for, make_response;
import firebase_admin;
from firebase_admin import credentials, auth, db;

app = Flask(__name__)
firebase_admin.initialize_app(
  credentials.Certificate("serviceAccountKey.json"),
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
  if len(password) < 6:
    return {'error': 'A senha precisa ter pelo menos 6 caracteres.'}, 400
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
  id_token = data.get('idToken')
  if not id_token:
    return {'error': 'token não validado'}
  try:
    cookie = auth.create_session_cookie(id_token, expires_in=timedelta(minutes=30))
  except Exception:
    return {'error': 'sessão não autorizada'}
  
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
@app.route('/painel')
def painel():
  try:
    user = auth.verify_session_cookie(request.cookies.get('session'), check_revoked=True)
  except Exception:
    return redirect(url_for('home.html'))
   
if __name__ == '__main__':
  app.run(debug=True)
  
