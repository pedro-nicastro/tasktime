import os;
import sys;
from datetime import timedelta
import traceback;
from flask import Flask, render_template, request, redirect, url_for, make_response;
import firebase_admin;
from firebase_admin import credentials, auth;

app = Flask(__name__)
firebase_admin.initialize_app(credentials.Certificate("serviceAccountKey.json"))
@app.route('/')
def index():
  return render_template('index.html', nome='login');

@app.route('/register')
def register():
  return render_template('register.html')
@app.route('/api/register', methods=['POST'])
def api_register():
  data = request.json
  name = data.get('name')
  email = data.get('email')
  password = data.get('password')
  print(f'Nome: {name}, Email: {email}, Senha: {password}')
  if not name or not email or not len(password) >= 6:
    print('Erro: preencha todos os campos corretamente')
    return {'error': 'preencha todos os campos corretamente'}
  try:
    user = auth.create_user(
      email=email,
      password=password,
      display_name=name
    )
    db.reference(f'users/{user.uid}').set({
      'name': name,
      'email': email
    })
    print(f'Usuário criado com sucesso: {user.uid}')
    return {'success': True, 'uid': user.uid}
  except Exception as e:
    print(f'Erro ao criar usuário: {e}')
    return {'error': 'erro ao criar usuário'}
  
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
  
