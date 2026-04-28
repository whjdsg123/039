import sqlite3
import os
import json
from datetime import datetime

class DatabaseManager:
    def __init__(self, db_path='attendance_system.db'):
        self.db_path = db_path
        self._init_database()
    
    def _get_connection(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn
    
    def _init_database(self):
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                employee_id TEXT UNIQUE NOT NULL,
                created_at TEXT NOT NULL
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS face_features (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                feature_vector TEXT NOT NULL,
                sample_index INTEGER NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users (id),
                UNIQUE(user_id, sample_index)
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS attendance_records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                check_in_time TEXT,
                check_out_time TEXT,
                date TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        ''')
        
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_attendance_date ON attendance_records (date)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_users_employee_id ON users (employee_id)')
        
        conn.commit()
        conn.close()
    
    def add_user(self, name, employee_id):
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            created_at = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            
            cursor.execute(
                'INSERT INTO users (name, employee_id, created_at) VALUES (?, ?, ?)',
                (name, employee_id, created_at)
            )
            
            user_id = cursor.lastrowid
            conn.commit()
            conn.close()
            return user_id
        except sqlite3.IntegrityError:
            conn.close()
            return None
    
    def get_user_by_employee_id(self, employee_id):
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute(
            'SELECT * FROM users WHERE employee_id = ?',
            (employee_id,)
        )
        
        user = cursor.fetchone()
        conn.close()
        
        if user:
            return dict(user)
        return None
    
    def get_user_by_id(self, user_id):
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute(
            'SELECT * FROM users WHERE id = ?',
            (user_id,)
        )
        
        user = cursor.fetchone()
        conn.close()
        
        if user:
            return dict(user)
        return None
    
    def add_face_feature(self, user_id, feature_vector, sample_index):
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            created_at = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            
            feature_json = json.dumps(feature_vector.tolist() if hasattr(feature_vector, 'tolist') else feature_vector)
            
            cursor.execute(
                'INSERT INTO face_features (user_id, feature_vector, sample_index, created_at) VALUES (?, ?, ?, ?)',
                (user_id, feature_json, sample_index, created_at)
            )
            
            feature_id = cursor.lastrowid
            conn.commit()
            conn.close()
            return feature_id
        except sqlite3.IntegrityError:
            conn.close()
            return None
    
    def get_all_face_features(self):
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT ff.user_id, ff.feature_vector, u.name, u.employee_id
            FROM face_features ff
            JOIN users u ON ff.user_id = u.id
        ''')
        
        features = cursor.fetchall()
        conn.close()
        
        result = []
        for feature in features:
            result.append({
                'user_id': feature['user_id'],
                'name': feature['name'],
                'employee_id': feature['employee_id'],
                'feature_vector': json.loads(feature['feature_vector'])
            })
        
        return result
    
    def get_user_face_features(self, user_id):
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute(
            'SELECT feature_vector, sample_index FROM face_features WHERE user_id = ? ORDER BY sample_index',
            (user_id,)
        )
        
        features = cursor.fetchall()
        conn.close()
        
        result = []
        for feature in features:
            result.append({
                'feature_vector': json.loads(feature['feature_vector']),
                'sample_index': feature['sample_index']
            })
        
        return result
    
    def check_in(self, user_id):
        conn = self._get_connection()
        cursor = conn.cursor()
        
        now = datetime.now()
        today = now.strftime('%Y-%m-%d')
        check_in_time = now.strftime('%Y-%m-%d %H:%M:%S')
        created_at = check_in_time
        
        cursor.execute(
            'SELECT * FROM attendance_records WHERE user_id = ? AND date = ?',
            (user_id, today)
        )
        
        existing_record = cursor.fetchone()
        
        if existing_record:
            conn.close()
            return {'status': 'already_checked_in', 'record': dict(existing_record)}
        
        cursor.execute(
            'INSERT INTO attendance_records (user_id, check_in_time, date, created_at) VALUES (?, ?, ?, ?)',
            (user_id, check_in_time, today, created_at)
        )
        
        record_id = cursor.lastrowid
        conn.commit()
        conn.close()
        
        return {
            'status': 'success',
            'record': {
                'id': record_id,
                'user_id': user_id,
                'check_in_time': check_in_time,
                'check_out_time': None,
                'date': today
            }
        }
    
    def check_out(self, user_id):
        conn = self._get_connection()
        cursor = conn.cursor()
        
        now = datetime.now()
        today = now.strftime('%Y-%m-%d')
        check_out_time = now.strftime('%Y-%m-%d %H:%M:%S')
        
        cursor.execute(
            'SELECT * FROM attendance_records WHERE user_id = ? AND date = ?',
            (user_id, today)
        )
        
        existing_record = cursor.fetchone()
        
        if not existing_record:
            conn.close()
            return {'status': 'no_check_in_record'}
        
        if existing_record['check_out_time']:
            conn.close()
            return {'status': 'already_checked_out', 'record': dict(existing_record)}
        
        cursor.execute(
            'UPDATE attendance_records SET check_out_time = ? WHERE id = ?',
            (check_out_time, existing_record['id'])
        )
        
        conn.commit()
        conn.close()
        
        updated_record = dict(existing_record)
        updated_record['check_out_time'] = check_out_time
        
        return {
            'status': 'success',
            'record': updated_record
        }
    
    def get_today_attendance(self, user_id):
        conn = self._get_connection()
        cursor = conn.cursor()
        
        today = datetime.now().strftime('%Y-%m-%d')
        
        cursor.execute(
            'SELECT * FROM attendance_records WHERE user_id = ? AND date = ?',
            (user_id, today)
        )
        
        record = cursor.fetchone()
        conn.close()
        
        if record:
            return dict(record)
        return None
    
    def get_attendance_history(self, user_id=None, start_date=None, end_date=None):
        conn = self._get_connection()
        cursor = conn.cursor()
        
        query = '''
            SELECT ar.*, u.name, u.employee_id
            FROM attendance_records ar
            JOIN users u ON ar.user_id = u.id
        '''
        conditions = []
        params = []
        
        if user_id:
            conditions.append('ar.user_id = ?')
            params.append(user_id)
        
        if start_date:
            conditions.append('ar.date >= ?')
            params.append(start_date)
        
        if end_date:
            conditions.append('ar.date <= ?')
            params.append(end_date)
        
        if conditions:
            query += ' WHERE ' + ' AND '.join(conditions)
        
        query += ' ORDER BY ar.date DESC'
        
        cursor.execute(query, params)
        records = cursor.fetchall()
        conn.close()
        
        result = []
        for record in records:
            result.append(dict(record))
        
        return result
    
    def get_all_users(self):
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute('SELECT * FROM users ORDER BY created_at DESC')
        users = cursor.fetchall()
        conn.close()
        
        result = []
        for user in users:
            result.append(dict(user))
        
        return result
    
    def delete_user(self, user_id):
        conn = self._get_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute('DELETE FROM face_features WHERE user_id = ?', (user_id,))
            cursor.execute('DELETE FROM attendance_records WHERE user_id = ?', (user_id,))
            cursor.execute('DELETE FROM users WHERE id = ?', (user_id,))
            
            conn.commit()
            conn.close()
            return True
        except Exception as e:
            conn.close()
            print(f"删除用户时出错: {e}")
            return False
