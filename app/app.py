from flask import Flask, jsonify, render_template, request, redirect, url_for, session
import psycopg2
import psutil
import time
import random
import datetime
import json
import os
from flask import Response
import matplotlib.pyplot as plt
from io import BytesIO
from ping3 import ping
from threading import Thread
from werkzeug.security import generate_password_hash, check_password_hash
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash

# Инициализация приложения Flask
app = Flask(__name__)

# Настройка секретного ключа для защиты сессий пользователя и базы данных для хранения сессий
app.secret_key = 'your_secret_key'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///monitor_server_sql.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Проверяем, работает ли приложение в Docker
is_docker = os.path.exists('/.dockerenv')

# Используем переменную окружения DB_HOST, если она задана
db_host = os.getenv('DB_HOST', 'localhost')

# Если приложение в Docker, используем имя контейнера для PostgreSQL
db_host = 'postgres' if is_docker else db_host

# Инициализация базы данных с использованием SQLAlchemy
db = SQLAlchemy(app)

# Определение модели для хранения данных пользователей в базе данных
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(150), nullable=False)

# Определение модели для хранения сообщений поддержки
class SupportMessage(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(150), nullable=False)
    message = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(50), default='received')

# Создание таблицы, если её нет
with app.app_context():
    db.create_all()

with app.app_context():
    db.create_all()

# Функция для домашней страницы
@app.route('/')
def index():
    if 'user_id' in session:
        return render_template('HomePage.html')
    return redirect(url_for('login'))

# Функция для авторизации
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        user = User.query.filter_by(username=username).first()

        if user and check_password_hash(user.password, password):
            session['user_id'] = user.id
            return redirect(url_for('index'))
        else:
            return 'Неверное имя пользователя или пароль', 401

    return render_template('login.html')

# Функция для выхода
@app.route('/logout')
def logout():
    session.pop('user_id', None)
    return redirect(url_for('login'))

# Функция для регистрации
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        # Проверяем, есть ли уже пользователь с таким именем
        user_exists = User.query.filter_by(username=username).first()
        if user_exists:
            return 'Пользователь с таким именем уже существует', 400

        hashed_password = generate_password_hash(password, method='pbkdf2:sha256')

        new_user = User(username=username, password=hashed_password)
        db.session.add(new_user)
        db.session.commit()

        return redirect(url_for('login'))

    return render_template('register.html')

# Проверка статуса сервера (пинг)
def check_server_status(server_ip):
    try:
        response_time = ping(server_ip)
        if response_time is None:
            return "offline", None  
        else:
            return "online", f"{response_time * 1000:.2f}ms"  
    except Exception as e:
        print(f"Ошибка пинга сервера {server_ip}: {e}")
        return "offline", None

# API для получения статуса серверов
@app.route('/api/server-status')
def server_status():
    server_ips = ["127.0.0.1","8.8.8.8"]  
    servers = []
    for ip in server_ips:
        status, ping_time = check_server_status(ip)
        servers.append({"name": ip, "status": status, "ping": ping_time})

    return jsonify(servers)

#Функция вывода количества соединений
@app.route('/api/get-connection-stats')
def get_connection_stats():
    conn = psycopg2.connect(
        dbname = request.args.get("dbname"),
        user = request.args.get("user"),
        password = request.args.get("password"),
        host = db_host,
        port = request.args.get("port")
    )
    try:
        query = """
            SELECT
                count(*) AS total_connections,
                sum(CASE WHEN state = 'active' THEN 1 ELSE 0 END) AS active_connections,
                sum(CASE WHEN state = 'idle' THEN 1 ELSE 0 END) AS idle_connections
            FROM pg_stat_activity;
        """
        with conn.cursor() as cur:
            cur.execute(query)
            result = cur.fetchone()
            return jsonify({
                "total_connections": result[0],
                "active_connections": result[1],
                "idle_connections": result[2]
            })
    except Exception as e:
        print(f"Ошибка выполнения запроса: {e}")
        return jsonify({"error": "Ошибка выполнения запроса"}), 500
    finally:
        # Закрываем соединение
        conn.close()

# Функция вывода статистики CPU и memory
@app.route('/api/system-usage', methods=['GET'])
def get_system_usage():
    cpu = psutil.cpu_percent(interval=1)
    memory = psutil.virtual_memory().percent
    return {"cpu_usage": cpu,"memory_usage": memory}

#Функция, которая выводит статистику по запросам
@app.route('/api/query-performance')
def query_performance():
    conn = psycopg2.connect(
        dbname = request.args.get("dbname"),
        user = request.args.get("user"),
        password = request.args.get("password"),
        host = db_host,
        port = request.args.get("port")
    )
    if conn:
        try:
            data = get_query_performance(conn)  
            conn.close() 
            return jsonify(data)
        except Exception as e:
            return jsonify({"error": str(e)}), 500
    else:
        return jsonify({"error": "Ошибка подключения к базе данных"}), 500

def get_query_performance(conn):
    query = """
        SELECT
            query,
            calls,
            total_exec_time,
            mean_exec_time
        FROM pg_stat_statements
        ORDER BY total_exec_time DESC
        LIMIT 5;
    """
    try:
        with conn.cursor() as cur:
            cur.execute(query)
            rows = cur.fetchall()
            return [
                {
                    "query": row[0],
                    "calls": row[1],
                    "total_exec_time": row[2],
                    "mean_exec_time": row[3]
                }
                for row in rows
            ]
    except Exception as e:
        print(f"Ошибка выполнения запроса: {e}")
        return []
    
@app.route('/api/download-report')
def download_report():
    report_content = "Отчет о производительности запросов\n"
    report_content += "===============================\n"
    conn = psycopg2.connect(
        dbname="postgres",
        user="postgres",
        password="postgres",
        host=db_host,
        port="5432"
    )
    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT
                    query,
                    calls,
                    total_exec_time,
                    mean_exec_time
                FROM pg_stat_statements
                ORDER BY total_exec_time DESC
                LIMIT 10;
            """)
            rows = cur.fetchall()
            for row in rows:
                report_content += f"Запрос: {row[0]}\n"
                report_content += f"Вызовы: {row[1]}\n"
                report_content += f"Общее время: {row[2]:.2f} мс\n"
                report_content += f"Среднее время: {row[3]:.2f} мс\n\n"
    except Exception as e:
        return jsonify({"error": str(e)}), 500
    finally:
        conn.close()

    return app.response_class(
        report_content,
        mimetype='text/plain',
        headers={"Content-Disposition": "attachment;filename=report.txt"}
    )

@app.route('/api/support', methods=['POST'])
def submit_support_message():
    try:
        # Получаем данные из запроса
        data = request.get_json()

        # Проверка наличия необходимых полей
        if 'email' not in data or 'message' not in data:
            return jsonify({'error': 'Email и сообщение обязательны для отправки'}), 400

        # Создание нового обращения в техподдержку
        new_message = SupportMessage(
            email=data['email'],
            message=data['message']
        )

        # Добавление сообщения в базу данных
        db.session.add(new_message)
        db.session.commit()

        return jsonify({'message': 'Ваш запрос в техподдержку был принят. Мы свяжемся с вами в ближайшее время.'}), 200

    except Exception as e:
        print(f"Ошибка при отправке сообщения: {e}")
        return jsonify({'error': 'Ошибка при отправке сообщения'}), 500

@app.route('/faq')
def faq():
    return render_template('faq.html')

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8080, debug=True)
