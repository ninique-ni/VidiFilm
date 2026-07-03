import json
import os
import random
import smtplib
from datetime import datetime
from email.mime.text import MIMEText
from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from werkzeug.utils import secure_filename
from modelos import Filme, Usuario

app = Flask(__name__)
app.secret_key = "chave_secreta_vidifilms_completo_2026"

# Configurações de Emails 
CONFIG_EMAIL_REMETENTE = "suporte.vidifilms@gmail.com"
CONFIG_SENHA_APP = "feszavtnmpqxxybg" 

# Diretórios de Upload
UPLOAD_CAPAS = os.path.join('static', 'uploads', 'capas')
UPLOAD_PERFIS = os.path.join('static', 'uploads', 'perfis')
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'webp', 'gif'}

app.config['UPLOAD_CAPAS'] = UPLOAD_CAPAS
app.config['UPLOAD_PERFIS'] = UPLOAD_PERFIS

os.makedirs(UPLOAD_CAPAS, exist_ok=True)
os.makedirs(UPLOAD_PERFIS, exist_ok=True)

# Definição do Administrador do Sistema
ADMIN_USERNAME = "admin"

# --- GERENCIADORES DE BANCOS JSON ---
def carregar_json(arquivo):
    if os.path.exists(arquivo):
        try:
            with open(arquivo, "r", encoding="utf-8") as f: 
                return json.load(f)
        except json.JSONDecodeError: 
            return {} if "usuarios" in arquivo else []
    return {} if "usuarios" in arquivo else []

def salvar_json(arquivo, dados):
    with open(arquivo, "w", encoding="utf-8") as f:
        json.dump(dados, f, indent=4, ensure_ascii=False)

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def extrair_id_youtube(url):
    if not url: return None
    if "youtu.be/" in url:
        return url.split("youtu.be/")[1].split("?")[0]
    elif "v=" in url:
        return url.split("v=")[1].split("&")[0]
    return None

def enviar_email_verificacao(email_destino, codigo):
    try:
        msg = MIMEText(f"Seu código de verificação para o VidiFilms é: {codigo}", "plain", "utf-8")
        msg['Subject'] = "Código de Verificação - VidiFilms"
        msg['From'] = CONFIG_EMAIL_REMETENTE
        msg['To'] = email_destino

        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as servidor:
            servidor.login(CONFIG_EMAIL_REMETENTE, CONFIG_SENHA_APP)
            servidor.sendmail(CONFIG_EMAIL_REMETENTE, email_destino, msg.as_string())
        return True
    except Exception as e:
        print(f"Erro ao enviar e-mail: {e}")
        return False

# --- ROTAS DE AUTENTICAÇÃO ---
@app.route('/login', methods=['GET', 'POST'])
def login():
    if 'username' in session: return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()
        dados = carregar_json("usuarios.json")

        if username in dados and dados[username]['senha'] == password:
            if not dados[username].get('verificado', False):
                session['usuario_pendente'] = username
                flash("Por favor, verifique seu e-mail para ativar a conta.", "error")
                return redirect(url_for('verificar'))
            
            session['username'] = username
            flash(f"Bem-vindo de volta, {username}!", "success")
            return redirect(url_for('dashboard'))
        else:
            flash("Usuário ou senha incorretos.", "error")
            
    return render_template('login.html')

@app.route('/cadastro', methods=['GET', 'POST'])
def cadastro():
    if request.method == 'POST':
        username = request.form.get('username', '').strip().lower()
        senha = request.form.get('password', '').strip()
        nome_completo = request.form.get('nome_completo', '').strip()
        email = request.form.get('email', '').strip()
        genero = request.form.get('genero')
        data_nasc = request.form.get('data_nascimento')
        
        dados = carregar_json("usuarios.json")

        if username in dados:
            flash("Este nome de usuário já está em uso.", "error")
            return redirect(url_for('cadastro'))

        foto_nome = None
        if 'foto_perfil' in request.files:
            file = request.files['foto_perfil']
            if file and file.filename != '' and allowed_file(file.filename):
                ext = file.filename.rsplit('.', 1)[1].lower()
                foto_nome = f"perfil_{username}.{ext}"
                file.save(os.path.join(app.config['UPLOAD_PERFIS'], foto_nome))

        codigo = str(random.randint(100000, 999999))
        
        novo_user = Usuario(username, senha, nome_completo, email, genero, data_nasc, foto_perfil=foto_nome, verificado=False, codigo_verificacao=codigo)
        dados[username] = novo_user.to_dict()
        salvar_json("usuarios.json", dados)

        enviar_email_verificacao(email, codigo)
        session['usuario_pendente'] = username
        flash("Conta pré-criada! Digite o código enviado ao seu e-mail.", "success")
        return redirect(url_for('verificar'))

    return render_template('cadastro.html')

@app.route('/verificar', methods=['GET', 'POST'])
def verificar():
    username = session.get('usuario_pendente')
    if not username: return redirect(url_for('login'))

    if request.method == 'POST':
        codigo_digitado = request.form.get('codigo', '').strip()
        dados = carregar_json("usuarios.json")

        if dados.get(username, {}).get('codigo_verificacao') == codigo_digitado:
            dados[username]['verificado'] = True
            dados[username]['codigo_verificacao'] = None
            salvar_json("usuarios.json", dados)
            session.pop('usuario_pendente', None)
            session['username'] = username
            flash("E-mail verificado com sucesso! Conta ativa.", "success")
            return redirect(url_for('dashboard'))
        else:
            flash("Código incorreto. Tente novamente.", "error")

    return render_template('verificar.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

# --- PAINEL PRINCIPAL E RECOMENDAÇÕES ---
@app.route('/', methods=['GET'])
def dashboard():
    if 'username' not in session: return redirect(url_for('login'))
    
    username = session['username']
    dados = carregar_json("usuarios.json")
    catalogo = carregar_json("catalogo.json")
    
    filmes_usuario = dados.get(username, {}).get("filmes", [])
    
    # Extração de gêneros segura contra inconsistências
    meus_generos = set()
    for f in filmes_usuario:
        if isinstance(f, dict) and 'genero' in f:
            if f.get('favorito') or not any(filme.get('favorito') for filme in filmes_usuario if isinstance(filme, dict)):
                meus_generos.add(f['genero'].lower().strip())

    # Geração da lista de todos os usuários com afinidade
    usuarios_recomendados = []

    for outro_user, info in dados.items():
        if outro_user == username: 
            continue
            
        outros_filmes = info.get('filmes', [])
        generos_outro = set()
        for f in outros_filmes:
            if isinstance(f, dict) and 'genero' in f:
                generos_outro.add(f['genero'].lower().strip())
                
        intersecao = meus_generos.intersection(generos_outro)
        
        if len(intersecao) > 0:
            usuarios_recomendados.append({
                "username": outro_user,
                "nome": info.get('nome_completo'),
                "foto": info.get('foto_perfil'),
                "generos_comum": list(intersecao),
                "afinidade_score": len(intersecao)
            })

    # Ordena do usuário com mais afinidade para o com menos
    usuarios_recomendados = sorted(usuarios_recomendados, key=lambda x: x['afinidade_score'], reverse=True)

    # Filtros da estante pessoal para exibição
    busca = request.args.get('busca', '').strip()
    filmes_filtrados = []
    for i, f in enumerate(filmes_usuario):
        if isinstance(f, dict) and 'titulo' in f:
            if not busca or busca.lower() in f['titulo'].lower():
                filmes_filtrados.append((i, f))

    # Estatísticas
    total = len(filmes_usuario)
    vistos = len([f for f in filmes_usuario if isinstance(f, dict) and f.get('status') == "Já Vi"])
    stats = {"total": total, "vistos": vistos, "quero_ver": total - vistos, "media": 0.0}

    return render_template('index.html', filmes=filmes_filtrados, stats=stats, catalogo=catalogo, recomendados=usuarios_recomendados, es_admin=(username == ADMIN_USERNAME))

# --- ROTA ADMIN: ADICIONAR AO CATÁLOGO GLOBAL ---
@app.route('/admin/adicionar_catalogo', methods=['POST'])
def admin_adicionar():
    if session.get('username') != ADMIN_USERNAME: 
        flash("Apenas o administrador pode cadastrar trailers públicos.", "error")
        return redirect(url_for('dashboard'))

    titulo = request.form.get('titulo').strip()
    genero = request.form.get('genero').strip()
    diretor = request.form.get('diretor').strip()
    link_youtube = request.form.get('trailer').strip()

    id_yt = extrair_id_youtube(link_youtube)
    embed_link = f"https://www.youtube.com/embed/{id_yt}" if id_yt else None

    nome_imagem = None
    if 'imagem' in request.files:
        file = request.files['imagem']
        if file and file.filename != '' and allowed_file(file.filename):
            ext = file.filename.rsplit('.', 1)[1].lower()
            nome_imagem = f"catalogo_{secure_filename(titulo.lower())}.{ext}"
            file.save(os.path.join(app.config['UPLOAD_CAPAS'], nome_imagem))

    catalogo = carregar_json("catalogo.json")
    catalogo.append({
        "titulo": titulo, "genero": genero, "diretor": diretor, "imagem": nome_imagem, "trailer": embed_link
    })
    salvar_json("catalogo.json", catalogo)
    
    flash("Filme com Trailer adicionado ao catálogo global!", "success")
    return redirect(url_for('dashboard'))

# --- ROTAS DO CHAT (API POLLING) ---
@app.route('/chat/enviar', methods=['POST'])
def enviar_msg():
    if 'username' not in session: return jsonify({"status": "erro"}), 403
    
    dados = request.get_json()
    destinatario = dados.get('destinatario')
    texto = dados.get('texto', '').strip()
    
    if not destinatario or not texto: return jsonify({"status": "vazio"}), 400

    mensagens = carregar_json("mensagens.json")
    if isinstance(mensagens, dict): mensagens = []
    
    nova_msg = {
        "remetente": session['username'],
        "destinatario": destinatario,
        "texto": texto,
        "timestamp": datetime.now().strftime("%H:%M")
    }
    mensagens.append(nova_msg)
    salvar_json("mensagens.json", mensagens)
    return jsonify({"status": "sucesso", "msg": nova_msg})

@app.route('/chat/carregar/<destinatario>', methods=['GET'])
def carregar_chat(destinatario):
    if 'username' not in session: return jsonify([]), 403
    
    remetente = session['username']
    todas_msg = carregar_json("mensagens.json")
    if isinstance(todas_msg, dict): todas_msg = []

    conversa = [
        m for m in todas_msg 
        if (m['remetente'] == remetente and m['destinatario'] == destinatario) or 
           (m['remetente'] == destinatario and m['destinatario'] == remetente)
    ]
    return jsonify(conversa)

# --- ROTAS DE OPERAÇÃO DOS FILMES ---
@app.route('/adicionar', methods=['POST'])
def adicionar():
    if 'username' not in session: return redirect(url_for('login'))
    username = session['username']
    titulo = request.form['titulo'].strip()
    genero = request.form['genero'].strip()
    diretor = request.form['diretor'].strip()

    dados = carregar_json("usuarios.json")
    nome_imagem = None
    if 'imagem' in request.files:
        file = request.files['imagem']
        if file and file.filename != '' and allowed_file(file.filename):
            ext = file.filename.rsplit('.', 1)[1].lower()
            nome_imagem = f"{username}_{secure_filename(titulo.lower())}.{ext}"
            file.save(os.path.join(app.config['UPLOAD_CAPAS'], nome_imagem))

    novo = Filme(titulo, genero, diretor, imagem=nome_imagem)
    dados[username]["filmes"].append(novo.to_dict())
    salvar_json("usuarios.json", dados)
    return redirect(url_for('dashboard'))

@app.route('/atualizar/<idx>', methods=['POST'])
def atualizar(idx):
    if 'username' not in session: return redirect(url_for('login'))
    username = session['username']
    dados = carregar_json("usuarios.json")
    
    try:
        idx_int = int(idx)
        filme = dados[username]["filmes"][idx_int]
    except (ValueError, IndexError, KeyError):
        flash("Erro ao localizar o filme na estante.", "error")
        return redirect(url_for('dashboard'))
        
    nota_digitada = request.form.get('nota')
    if nota_digitada and nota_digitada.strip():
        try:
            filme['nota'] = float(nota_digitada)
        except ValueError:
            filme['nota'] = None
    else:
        filme['nota'] = None

    filme['review'] = request.form.get('review', '').strip()
    filme['favorito'] = request.form.get('favorito') == '1'
    filme['status'] = "Já Vi" if filme['nota'] else "Quero Ver"
    
    salvar_json("usuarios.json", dados)
    flash("Estante atualizada com sucesso!", "success")
    return redirect(url_for('dashboard'))

@app.route('/deletar/<idx>', methods=['POST'])
def deletar(idx):
    if 'username' not in session: return redirect(url_for('login'))
    username = session['username']
    dados = carregar_json("usuarios.json")
    
    try:
        idx_int = int(idx)
        if 0 <= idx_int < len(dados[username]["filmes"]):
            dados[username]["filmes"].pop(idx_int)
            salvar_json("usuarios.json", dados)
            flash("Filme removido com sucesso!", "success")
    except Exception:
        flash("Erro ao tentar remover o filme.", "error")
        
    return redirect(url_for('dashboard'))

if __name__ == '__main__':
    app.run(debug=True)