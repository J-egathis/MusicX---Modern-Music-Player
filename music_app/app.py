# app.py - Main Flask Application
import os
import sqlite3
from functools import wraps
from flask import Flask, render_template, request, jsonify, session, redirect, url_for
from flask_cors import CORS
from werkzeug.security import generate_password_hash, check_password_hash
from dotenv import load_dotenv
import re

load_dotenv()

app = Flask(__name__, static_folder='static', static_url_path='/static')
app.secret_key = os.getenv('SECRET_KEY', 'your-secret-key-change-in-production')
app.config['SEND_FILE_MAX_AGE_DEFAULT'] = 0  # Disable caching
CORS(app)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE = os.path.join(BASE_DIR, 'database.db')

def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

def seed_sample_songs(conn):
    cursor = conn.execute("SELECT COUNT(*) FROM songs")
    if cursor.fetchone()[0] == 0:
        sample_songs = [
            ('Vaathi Coming', 'Anirudh Ravichander', '/static/images/vaathi.jpg', '/static/songs/vaathi.mp3', '3:45'),
            ('Arabic Kuthu', 'Anirudh, Jonita Gandhi', '/static/images/arabic.jpg', '/static/songs/arabic.mp3', '4:15'),
            ('Enjoy Enjaami', 'Dhee, Arivu', '/static/images/enjoy.jpg', '/static/songs/enjoy.mp3', '4:15'),
            ('Rowdy Baby', 'Dhanush, Dhee', '/static/images/rowdy.jpg', '/static/songs/rowdy.mp3', '4:45'),
            ('Megham Karukatha', 'Anirudh, Dhee', '/static/images/megham.jpg', '/static/songs/megham.mp3', '3:50')
        ]
        for song in sample_songs:
            conn.execute('INSERT INTO songs (title, artist, image_url, file_url, duration) VALUES (?, ?, ?, ?, ?)', song)

def create_schema():
    conn = get_db()
    try:
        conn.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        conn.execute('''
            CREATE TABLE IF NOT EXISTS songs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                artist TEXT NOT NULL,
                image_url TEXT,
                file_url TEXT,
                duration TEXT
            )
        ''')
        conn.execute('''
            CREATE TABLE IF NOT EXISTS playlists (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        ''')
        conn.execute('''
            CREATE TABLE IF NOT EXISTS playlist_songs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                playlist_id INTEGER NOT NULL,
                song_id INTEGER NOT NULL,
                FOREIGN KEY (playlist_id) REFERENCES playlists (id),
                FOREIGN KEY (song_id) REFERENCES songs (id)
            )
        ''')
        conn.execute('''
            CREATE TABLE IF NOT EXISTS favorites (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                song_id INTEGER NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users (id),
                FOREIGN KEY (song_id) REFERENCES songs (id)
            )
        ''')
        conn.execute('''
            CREATE TABLE IF NOT EXISTS recently_played (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                song_id INTEGER NOT NULL,
                played_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (id),
                FOREIGN KEY (song_id) REFERENCES songs (id)
            )
        ''')
        seed_sample_songs(conn)
        conn.commit()
    finally:
        conn.close()

def backup_invalid_database():
    if not os.path.exists(DATABASE):
        return None

    backup_path = f"{DATABASE}.invalid"
    suffix = 1
    while os.path.exists(backup_path):
        backup_path = f"{DATABASE}.invalid.{suffix}"
        suffix += 1

    os.replace(DATABASE, backup_path)
    return backup_path

def init_db():
    try:
        create_schema()
    except sqlite3.DatabaseError:
        backup_invalid_database()
        create_schema()

init_db()

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return jsonify({'error': 'Authentication required'}), 401
        return f(*args, **kwargs)
    return decorated_function

def validate_email(email):
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None

# Routes
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/login')
def login_page():
    return render_template('login.html')

@app.route('/signup')
def signup_page():
    return render_template('signup.html')

@app.route('/dashboard')
def dashboard_page():
    if 'user_id' not in session:
        return redirect(url_for('login_page'))
    return render_template('dashboard.html')

# API Routes
@app.route('/api/register', methods=['POST'])
def register():
    data = request.get_json()
    username = data.get('username', '').strip()
    email = data.get('email', '').strip()
    password = data.get('password', '')
    
    if not username or not email or not password:
        return jsonify({'error': 'All fields are required'}), 400
    
    if len(username) < 3:
        return jsonify({'error': 'Username must be at least 3 characters'}), 400
    
    if not validate_email(email):
        return jsonify({'error': 'Invalid email format'}), 400
    
    if len(password) < 6:
        return jsonify({'error': 'Password must be at least 6 characters'}), 400
    
    hashed_password = generate_password_hash(password)
    
    try:
        with get_db() as conn:
            conn.execute('INSERT INTO users (username, email, password) VALUES (?, ?, ?)',
                        (username, email, hashed_password))
            conn.commit()
        return jsonify({'message': 'Registration successful'}), 201
    except sqlite3.IntegrityError:
        return jsonify({'error': 'Username or email already exists'}), 409

@app.route('/api/login', methods=['POST'])
def login():
    data = request.get_json()
    email = data.get('email', '').strip()
    password = data.get('password', '')
    
    with get_db() as conn:
        user = conn.execute('SELECT * FROM users WHERE email = ?', (email,)).fetchone()
        
        if user and check_password_hash(user['password'], password):
            session['user_id'] = user['id']
            session['username'] = user['username']
            return jsonify({
                'message': 'Login successful',
                'user': {
                    'id': user['id'],
                    'username': user['username'],
                    'email': user['email']
                }
            }), 200
        else:
            return jsonify({'error': 'Invalid email or password'}), 401

@app.route('/api/logout', methods=['POST'])
def logout():
    session.clear()
    return jsonify({'message': 'Logged out successfully'}), 200

@app.route('/api/songs', methods=['GET'])
def get_songs():
    with get_db() as conn:
        songs = conn.execute('SELECT * FROM songs').fetchall()
        return jsonify([dict(song) for song in songs]), 200

@app.route('/api/playlist', methods=['GET'])
@login_required
def get_playlists():
    user_id = session['user_id']
    with get_db() as conn:
        playlists = conn.execute('SELECT * FROM playlists WHERE user_id = ?', (user_id,)).fetchall()
        result = []
        for playlist in playlists:
            songs = conn.execute('''
                SELECT s.* FROM songs s
                JOIN playlist_songs ps ON ps.song_id = s.id
                WHERE ps.playlist_id = ?
            ''', (playlist['id'],)).fetchall()
            result.append({
                'id': playlist['id'],
                'name': playlist['name'],
                'songs': [dict(song) for song in songs]
            })
        return jsonify(result), 200

@app.route('/api/playlist', methods=['POST'])
@login_required
def create_playlist():
    data = request.get_json()
    name = data.get('name', '').strip()
    
    if not name:
        return jsonify({'error': 'Playlist name is required'}), 400
    
    with get_db() as conn:
        conn.execute('INSERT INTO playlists (user_id, name) VALUES (?, ?)',
                    (session['user_id'], name))
        conn.commit()
        playlist_id = conn.execute('SELECT last_insert_rowid()').fetchone()[0]
        return jsonify({'id': playlist_id, 'name': name, 'message': 'Playlist created'}), 201

@app.route('/api/playlist/<int:playlist_id>/add', methods=['POST'])
@login_required
def add_to_playlist(playlist_id):
    data = request.get_json()
    song_id = data.get('song_id')
    
    with get_db() as conn:
        playlist = conn.execute('SELECT * FROM playlists WHERE id = ? AND user_id = ?',
                               (playlist_id, session['user_id'])).fetchone()
        if not playlist:
            return jsonify({'error': 'Playlist not found'}), 404
        
        try:
            conn.execute('INSERT INTO playlist_songs (playlist_id, song_id) VALUES (?, ?)',
                        (playlist_id, song_id))
            conn.commit()
            return jsonify({'message': 'Song added to playlist'}), 200
        except sqlite3.IntegrityError:
            return jsonify({'error': 'Song already in playlist'}), 409

@app.route('/api/favorite', methods=['GET'])
@login_required
def get_favorites():
    with get_db() as conn:
        favorites = conn.execute('''
            SELECT s.* FROM songs s
            JOIN favorites f ON f.song_id = s.id
            WHERE f.user_id = ?
        ''', (session['user_id'],)).fetchall()
        return jsonify([dict(song) for song in favorites]), 200

@app.route('/api/favorite', methods=['POST'])
@login_required
def add_favorite():
    data = request.get_json()
    song_id = data.get('song_id')
    
    with get_db() as conn:
        try:
            conn.execute('INSERT INTO favorites (user_id, song_id) VALUES (?, ?)',
                        (session['user_id'], song_id))
            conn.commit()
            return jsonify({'message': 'Added to favorites'}), 200
        except sqlite3.IntegrityError:
            return jsonify({'error': 'Already in favorites'}), 409

@app.route('/api/favorite/<int:song_id>', methods=['DELETE'])
@login_required
def remove_favorite(song_id):
    with get_db() as conn:
        conn.execute('DELETE FROM favorites WHERE user_id = ? AND song_id = ?',
                    (session['user_id'], song_id))
        conn.commit()
        return jsonify({'message': 'Removed from favorites'}), 200

@app.route('/api/recent', methods=['POST'])
@login_required
def add_recent():
    data = request.get_json()
    song_id = data.get('song_id')
    
    with get_db() as conn:
        conn.execute('INSERT INTO recently_played (user_id, song_id) VALUES (?, ?)',
                    (session['user_id'], song_id))
        conn.commit()
        return jsonify({'message': 'Added to recently played'}), 200

@app.route('/api/recent', methods=['GET'])
@login_required
def get_recent():
    with get_db() as conn:
        recent = conn.execute('''
            SELECT DISTINCT s.* FROM songs s
            JOIN recently_played rp ON rp.song_id = s.id
            WHERE rp.user_id = ?
            ORDER BY rp.played_at DESC LIMIT 10
        ''', (session['user_id'],)).fetchall()
        return jsonify([dict(song) for song in recent]), 200

if __name__ == '__main__':
    app.run(debug=True, port=5000)
