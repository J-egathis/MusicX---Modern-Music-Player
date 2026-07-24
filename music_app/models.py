# models.py - Database Models
import sqlite3
from contextlib import contextmanager

DATABASE = 'database.db'

@contextmanager
def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()

class User:
    @staticmethod
    def create(username, email, password):
        with get_db() as conn:
            cursor = conn.execute(
                'INSERT INTO users (username, email, password) VALUES (?, ?, ?)',
                (username, email, password)
            )
            return cursor.lastrowid

    @staticmethod
    def find_by_email(email):
        with get_db() as conn:
            return conn.execute('SELECT * FROM users WHERE email = ?', (email,)).fetchone()

    @staticmethod
    def find_by_id(user_id):
        with get_db() as conn:
            return conn.execute('SELECT * FROM users WHERE id = ?', (user_id,)).fetchone()

class Song:
    @staticmethod
    def get_all():
        with get_db() as conn:
            return conn.execute('SELECT * FROM songs').fetchall()

    @staticmethod
    def find_by_id(song_id):
        with get_db() as conn:
            return conn.execute('SELECT * FROM songs WHERE id = ?', (song_id,)).fetchone()

class Playlist:
    @staticmethod
    def create(user_id, name):
        with get_db() as conn:
            cursor = conn.execute(
                'INSERT INTO playlists (user_id, name) VALUES (?, ?)',
                (user_id, name)
            )
            return cursor.lastrowid

    @staticmethod
    def get_user_playlists(user_id):
        with get_db() as conn:
            return conn.execute('SELECT * FROM playlists WHERE user_id = ?', (user_id,)).fetchall()

    @staticmethod
    def add_song(playlist_id, song_id):
        with get_db() as conn:
            conn.execute(
                'INSERT INTO playlist_songs (playlist_id, song_id) VALUES (?, ?)',
                (playlist_id, song_id)
            )