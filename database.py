import sqlite3
import os
import json
import shutil
from datetime import datetime, time, timedelta
from typing import Optional, List, Dict, Any, Tuple

class DatabaseManager:
    LOG_LEVEL_DEBUG = 'DEBUG'
    LOG_LEVEL_INFO = 'INFO'
    LOG_LEVEL_WARNING = 'WARNING'
    LOG_LEVEL_ERROR = 'ERROR'
    
    LOG_ACTION_REGISTER = 'USER_REGISTER'
    LOG_ACTION_UPDATE = 'USER_UPDATE'
    LOG_ACTION_DELETE = 'USER_DELETE'
    LOG_ACTION_CHECK_IN = 'CHECK_IN'
    LOG_ACTION_CHECK_OUT = 'CHECK_OUT'
    LOG_ACTION_MANUAL_CHECK_IN = 'MANUAL_CHECK_IN'
    LOG_ACTION_MANUAL_CHECK_OUT = 'MANUAL_CHECK_OUT'
    LOG_ACTION_UPDATE_RECORD = 'UPDATE_RECORD'
    LOG_ACTION_DELETE_RECORD = 'DELETE_RECORD'
    LOG_ACTION_EXPORT = 'DATA_EXPORT'
    LOG_ACTION_IMPORT = 'DATA_IMPORT'
    LOG_ACTION_BACKUP = 'DATABASE_BACKUP'
    LOG_ACTION_RESTORE = 'DATABASE_RESTORE'
    LOG_ACTION_CONFIG_CHANGE = 'CONFIG_CHANGE'
    
    STATUS_NORMAL = 'normal'
    STATUS_LATE = 'late'
    STATUS_EARLY_LEAVE = 'early_leave'
    STATUS_ABSENT = 'absent'
    STATUS_LEAVE = 'leave'
    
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
                department TEXT,
                position TEXT,
                email TEXT,
                phone TEXT,
                status TEXT DEFAULT 'active',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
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
                status TEXT DEFAULT 'normal',
                work_duration_minutes INTEGER DEFAULT 0,
                is_manual INTEGER DEFAULT 0,
                remark TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users (id),
                UNIQUE(user_id, date)
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS operation_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                level TEXT NOT NULL,
                action TEXT NOT NULL,
                user_id INTEGER,
                employee_id TEXT,
                user_name TEXT,
                description TEXT,
                details TEXT,
                ip_address TEXT,
                created_at TEXT NOT NULL
            )
        ''')
        
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_attendance_date ON attendance_records (date)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_users_employee_id ON users (employee_id)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_logs_created_at ON operation_logs (created_at)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_logs_action ON operation_logs (action)')
        
        try:
            cursor.execute('ALTER TABLE users ADD COLUMN department TEXT')
        except sqlite3.OperationalError:
            pass
        
        try:
            cursor.execute('ALTER TABLE users ADD COLUMN position TEXT')
        except sqlite3.OperationalError:
            pass
        
        try:
            cursor.execute('ALTER TABLE users ADD COLUMN email TEXT')
        except sqlite3.OperationalError:
            pass
        
        try:
            cursor.execute('ALTER TABLE users ADD COLUMN phone TEXT')
        except sqlite3.OperationalError:
            pass
        
        try:
            cursor.execute('ALTER TABLE users ADD COLUMN status TEXT DEFAULT "active"')
        except sqlite3.OperationalError:
            pass
        
        try:
            cursor.execute('ALTER TABLE users ADD COLUMN updated_at TEXT')
        except sqlite3.OperationalError:
            pass
        
        try:
            cursor.execute('ALTER TABLE attendance_records ADD COLUMN status TEXT DEFAULT "normal"')
        except sqlite3.OperationalError:
            pass
        
        try:
            cursor.execute('ALTER TABLE attendance_records ADD COLUMN work_duration_minutes INTEGER DEFAULT 0')
        except sqlite3.OperationalError:
            pass
        
        try:
            cursor.execute('ALTER TABLE attendance_records ADD COLUMN is_manual INTEGER DEFAULT 0')
        except sqlite3.OperationalError:
            pass
        
        try:
            cursor.execute('ALTER TABLE attendance_records ADD COLUMN remark TEXT')
        except sqlite3.OperationalError:
            pass
        
        try:
            cursor.execute('ALTER TABLE attendance_records ADD COLUMN updated_at TEXT')
        except sqlite3.OperationalError:
            pass
        
        conn.commit()
        conn.close()
    
    def log_operation(self, level: str, action: str, user_id: Optional[int] = None,
                       employee_id: Optional[str] = None, user_name: Optional[str] = None,
                       description: str = '', details: Optional[Dict] = None,
                       ip_address: Optional[str] = None) -> int:
        conn = self._get_connection()
        cursor = conn.cursor()
        
        created_at = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        details_json = json.dumps(details, ensure_ascii=False) if details else None
        
        cursor.execute('''
            INSERT INTO operation_logs 
            (level, action, user_id, employee_id, user_name, description, details, ip_address, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (level, action, user_id, employee_id, user_name, description, details_json, ip_address, created_at))
        
        log_id = cursor.lastrowid
        conn.commit()
        conn.close()
        
        return log_id
    
    def get_operation_logs(self, action: Optional[str] = None, level: Optional[str] = None,
                            user_id: Optional[int] = None, start_date: Optional[str] = None,
                            end_date: Optional[str] = None, limit: int = 100) -> List[Dict]:
        conn = self._get_connection()
        cursor = conn.cursor()
        
        query = 'SELECT * FROM operation_logs WHERE 1=1'
        conditions = []
        params = []
        
        if action:
            conditions.append('action = ?')
            params.append(action)
        
        if level:
            conditions.append('level = ?')
            params.append(level)
        
        if user_id:
            conditions.append('user_id = ?')
            params.append(user_id)
        
        if start_date:
            conditions.append('date(created_at) >= ?')
            params.append(start_date)
        
        if end_date:
            conditions.append('date(created_at) <= ?')
            params.append(end_date)
        
        if conditions:
            query += ' AND ' + ' AND '.join(conditions)
        
        query += ' ORDER BY created_at DESC LIMIT ?'
        params.append(limit)
        
        cursor.execute(query, params)
        logs = cursor.fetchall()
        conn.close()
        
        result = []
        for log in logs:
            log_dict = dict(log)
            if log_dict['details']:
                try:
                    log_dict['details'] = json.loads(log_dict['details'])
                except:
                    pass
            result.append(log_dict)
        
        return result
    
    def add_user(self, name: str, employee_id: str, department: Optional[str] = None,
                 position: Optional[str] = None, email: Optional[str] = None,
                 phone: Optional[str] = None) -> Optional[int]:
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            
            cursor.execute('''
                INSERT INTO users 
                (name, employee_id, department, position, email, phone, status, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, 'active', ?, ?)
            ''', (name, employee_id, department, position, email, phone, now, now))
            
            user_id = cursor.lastrowid
            conn.commit()
            conn.close()
            
            self.log_operation(
                level=self.LOG_LEVEL_INFO,
                action=self.LOG_ACTION_REGISTER,
                user_id=user_id,
                employee_id=employee_id,
                user_name=name,
                description=f'注册新用户: {name} ({employee_id})',
                details={
                    'department': department,
                    'position': position,
                    'email': email,
                    'phone': phone
                }
            )
            
            return user_id
        except sqlite3.IntegrityError:
            conn.close()
            return None
    
    def update_user(self, user_id: int, **kwargs) -> Tuple[bool, str]:
        conn = self._get_connection()
        cursor = conn.cursor()
        
        user = self.get_user_by_id(user_id)
        if not user:
            conn.close()
            return False, '用户不存在'
        
        allowed_fields = ['name', 'employee_id', 'department', 'position', 'email', 'phone', 'status']
        update_fields = []
        update_values = []
        
        for key, value in kwargs.items():
            if key in allowed_fields:
                update_fields.append(f'{key} = ?')
                update_values.append(value)
        
        if not update_fields:
            conn.close()
            return False, '没有可更新的字段'
        
        update_fields.append('updated_at = ?')
        update_values.append(datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
        update_values.append(user_id)
        
        try:
            cursor.execute(
                f'UPDATE users SET {", ".join(update_fields)} WHERE id = ?',
                update_values
            )
            
            conn.commit()
            conn.close()
            
            self.log_operation(
                level=self.LOG_LEVEL_INFO,
                action=self.LOG_ACTION_UPDATE,
                user_id=user_id,
                employee_id=user.get('employee_id'),
                user_name=user.get('name'),
                description=f'更新用户信息: {user.get("name")}',
                details=kwargs
            )
            
            return True, '用户信息更新成功'
        except sqlite3.IntegrityError:
            conn.close()
            return False, '工号已存在'
        except Exception as e:
            conn.close()
            return False, f'更新失败: {str(e)}'
    
    def get_user_by_employee_id(self, employee_id: str) -> Optional[Dict]:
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
    
    def get_user_by_id(self, user_id: int) -> Optional[Dict]:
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
    
    def add_face_feature(self, user_id: int, feature_vector, sample_index: int) -> Optional[int]:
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
    
    def get_all_face_features(self) -> List[Dict]:
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT ff.user_id, ff.feature_vector, u.name, u.employee_id
            FROM face_features ff
            JOIN users u ON ff.user_id = u.id
            WHERE u.status = 'active'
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
    
    def get_user_face_features(self, user_id: int) -> List[Dict]:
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
    
    def _calculate_work_duration(self, check_in_time: str, check_out_time: str) -> int:
        try:
            check_in = datetime.strptime(check_in_time, '%Y-%m-%d %H:%M:%S')
            check_out = datetime.strptime(check_out_time, '%Y-%m-%d %H:%M:%S')
            duration = check_out - check_in
            return int(duration.total_seconds() // 60)
        except:
            return 0
    
    def check_in(self, user_id: int, check_in_time: Optional[str] = None, 
                 is_manual: bool = False, remark: str = '') -> Dict:
        conn = self._get_connection()
        cursor = conn.cursor()
        
        now = datetime.now()
        today = now.strftime('%Y-%m-%d')
        
        if check_in_time:
            check_in_datetime = datetime.strptime(check_in_time, '%Y-%m-%d %H:%M:%S')
            today = check_in_datetime.strftime('%Y-%m-%d')
        else:
            check_in_time = now.strftime('%Y-%m-%d %H:%M:%S')
        
        created_at = check_in_time
        updated_at = check_in_time
        
        cursor.execute(
            'SELECT * FROM attendance_records WHERE user_id = ? AND date = ?',
            (user_id, today)
        )
        
        existing_record = cursor.fetchone()
        
        if existing_record and existing_record['check_in_time']:
            conn.close()
            return {'status': 'already_checked_in', 'record': dict(existing_record)}
        
        user = self.get_user_by_id(user_id)
        user_name = user.get('name') if user else None
        employee_id = user.get('employee_id') if user else None
        
        if existing_record:
            cursor.execute(
                'UPDATE attendance_records SET check_in_time = ?, is_manual = ?, remark = ?, updated_at = ? WHERE id = ?',
                (check_in_time, 1 if is_manual else 0, remark, updated_at, existing_record['id'])
            )
            record_id = existing_record['id']
        else:
            cursor.execute('''
                INSERT INTO attendance_records 
                (user_id, check_in_time, date, is_manual, remark, status, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, 'normal', ?, ?)
            ''', (user_id, check_in_time, today, 1 if is_manual else 0, remark, created_at, updated_at))
            record_id = cursor.lastrowid
        
        conn.commit()
        conn.close()
        
        action = self.LOG_ACTION_MANUAL_CHECK_IN if is_manual else self.LOG_ACTION_CHECK_IN
        description = f'手动补签签到: {user_name}' if is_manual else f'自动签到: {user_name}'
        
        self.log_operation(
            level=self.LOG_LEVEL_INFO,
            action=action,
            user_id=user_id,
            employee_id=employee_id,
            user_name=user_name,
            description=description,
            details={'check_in_time': check_in_time, 'is_manual': is_manual, 'remark': remark}
        )
        
        return {
            'status': 'success',
            'record': {
                'id': record_id,
                'user_id': user_id,
                'check_in_time': check_in_time,
                'check_out_time': None,
                'date': today,
                'is_manual': is_manual,
                'remark': remark
            }
        }
    
    def check_out(self, user_id: int, check_out_time: Optional[str] = None,
                  is_manual: bool = False, remark: str = '') -> Dict:
        conn = self._get_connection()
        cursor = conn.cursor()
        
        now = datetime.now()
        today = now.strftime('%Y-%m-%d')
        
        if check_out_time:
            check_out_datetime = datetime.strptime(check_out_time, '%Y-%m-%d %H:%M:%S')
            today = check_out_datetime.strftime('%Y-%m-%d')
        else:
            check_out_time = now.strftime('%Y-%m-%d %H:%M:%S')
        
        updated_at = check_out_time
        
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
        
        work_duration = self._calculate_work_duration(existing_record['check_in_time'], check_out_time)
        
        cursor.execute(
            '''UPDATE attendance_records 
               SET check_out_time = ?, work_duration_minutes = ?, is_manual = ?, remark = ?, updated_at = ? 
               WHERE id = ?''',
            (check_out_time, work_duration, 1 if is_manual or existing_record['is_manual'] else 0, 
             remark, updated_at, existing_record['id'])
        )
        
        conn.commit()
        conn.close()
        
        user = self.get_user_by_id(user_id)
        user_name = user.get('name') if user else None
        employee_id = user.get('employee_id') if user else None
        
        action = self.LOG_ACTION_MANUAL_CHECK_OUT if is_manual else self.LOG_ACTION_CHECK_OUT
        description = f'手动补签签退: {user_name}' if is_manual else f'自动签退: {user_name}'
        
        self.log_operation(
            level=self.LOG_LEVEL_INFO,
            action=action,
            user_id=user_id,
            employee_id=employee_id,
            user_name=user_name,
            description=description,
            details={
                'check_out_time': check_out_time,
                'work_duration_minutes': work_duration,
                'is_manual': is_manual,
                'remark': remark
            }
        )
        
        updated_record = dict(existing_record)
        updated_record['check_out_time'] = check_out_time
        updated_record['work_duration_minutes'] = work_duration
        updated_record['is_manual'] = 1 if is_manual or existing_record['is_manual'] else 0
        updated_record['remark'] = remark
        
        return {
            'status': 'success',
            'record': updated_record
        }
    
    def update_attendance_record(self, record_id: int, **kwargs) -> Tuple[bool, str]:
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute('SELECT * FROM attendance_records WHERE id = ?', (record_id,))
        record = cursor.fetchone()
        
        if not record:
            conn.close()
            return False, '记录不存在'
        
        allowed_fields = ['check_in_time', 'check_out_time', 'status', 'remark']
        update_fields = []
        update_values = []
        
        for key, value in kwargs.items():
            if key in allowed_fields:
                update_fields.append(f'{key} = ?')
                update_values.append(value)
        
        if not update_fields:
            conn.close()
            return False, '没有可更新的字段'
        
        check_in = kwargs.get('check_in_time', record['check_in_time'])
        check_out = kwargs.get('check_out_time', record['check_out_time'])
        
        if check_in and check_out:
            work_duration = self._calculate_work_duration(check_in, check_out)
            update_fields.append('work_duration_minutes = ?')
            update_values.append(work_duration)
        
        update_fields.append('is_manual = ?')
        update_values.append(1)
        
        update_fields.append('updated_at = ?')
        update_values.append(datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
        
        update_values.append(record_id)
        
        try:
            cursor.execute(
                f'UPDATE attendance_records SET {", ".join(update_fields)} WHERE id = ?',
                update_values
            )
            
            conn.commit()
            conn.close()
            
            user = self.get_user_by_id(record['user_id'])
            
            self.log_operation(
                level=self.LOG_LEVEL_WARNING,
                action=self.LOG_ACTION_UPDATE_RECORD,
                user_id=record['user_id'],
                employee_id=user.get('employee_id') if user else None,
                user_name=user.get('name') if user else None,
                description=f'修改考勤记录 ID: {record_id}',
                details=kwargs
            )
            
            return True, '记录更新成功'
        except Exception as e:
            conn.close()
            return False, f'更新失败: {str(e)}'
    
    def delete_attendance_record(self, record_id: int) -> Tuple[bool, str]:
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute('SELECT * FROM attendance_records WHERE id = ?', (record_id,))
        record = cursor.fetchone()
        
        if not record:
            conn.close()
            return False, '记录不存在'
        
        user = self.get_user_by_id(record['user_id'])
        
        try:
            cursor.execute('DELETE FROM attendance_records WHERE id = ?', (record_id,))
            conn.commit()
            conn.close()
            
            self.log_operation(
                level=self.LOG_LEVEL_WARNING,
                action=self.LOG_ACTION_DELETE_RECORD,
                user_id=record['user_id'],
                employee_id=user.get('employee_id') if user else None,
                user_name=user.get('name') if user else None,
                description=f'删除考勤记录 ID: {record_id}',
                details={
                    'date': record['date'],
                    'check_in_time': record['check_in_time'],
                    'check_out_time': record['check_out_time']
                }
            )
            
            return True, '记录删除成功'
        except Exception as e:
            conn.close()
            return False, f'删除失败: {str(e)}'
    
    def update_attendance_status(self, record_id: int, status: str) -> Tuple[bool, str]:
        valid_statuses = [self.STATUS_NORMAL, self.STATUS_LATE, self.STATUS_EARLY_LEAVE, 
                          self.STATUS_ABSENT, self.STATUS_LEAVE]
        
        if status not in valid_statuses:
            return False, f'无效的状态值，有效值为: {", ".join(valid_statuses)}'
        
        return self.update_attendance_record(record_id, status=status)
    
    def get_today_attendance(self, user_id: int) -> Optional[Dict]:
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
    
    def get_attendance_by_date(self, date: str) -> List[Dict]:
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT ar.*, u.name, u.employee_id, u.department
            FROM attendance_records ar
            JOIN users u ON ar.user_id = u.id
            WHERE ar.date = ?
            ORDER BY ar.check_in_time
        ''', (date,))
        
        records = cursor.fetchall()
        conn.close()
        
        return [dict(r) for r in records]
    
    def get_attendance_history(self, user_id: Optional[int] = None, start_date: Optional[str] = None,
                                end_date: Optional[str] = None, status: Optional[str] = None) -> List[Dict]:
        conn = self._get_connection()
        cursor = conn.cursor()
        
        query = '''
            SELECT ar.*, u.name, u.employee_id, u.department
            FROM attendance_records ar
            JOIN users u ON ar.user_id = u.id
            WHERE 1=1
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
        
        if status:
            conditions.append('ar.status = ?')
            params.append(status)
        
        if conditions:
            query += ' AND ' + ' AND '.join(conditions)
        
        query += ' ORDER BY ar.date DESC'
        
        cursor.execute(query, params)
        records = cursor.fetchall()
        conn.close()
        
        return [dict(r) for r in records]
    
    def get_attendance_statistics(self, user_id: Optional[int] = None, 
                                   start_date: Optional[str] = None,
                                   end_date: Optional[str] = None) -> Dict:
        records = self.get_attendance_history(user_id, start_date, end_date)
        
        stats = {
            'total_days': len(records),
            'normal_days': 0,
            'late_days': 0,
            'early_leave_days': 0,
            'absent_days': 0,
            'leave_days': 0,
            'total_work_minutes': 0,
            'manual_records': 0
        }
        
        for record in records:
            status = record.get('status', 'normal')
            if status == self.STATUS_NORMAL:
                stats['normal_days'] += 1
            elif status == self.STATUS_LATE:
                stats['late_days'] += 1
            elif status == self.STATUS_EARLY_LEAVE:
                stats['early_leave_days'] += 1
            elif status == self.STATUS_ABSENT:
                stats['absent_days'] += 1
            elif status == self.STATUS_LEAVE:
                stats['leave_days'] += 1
            
            if record.get('work_duration_minutes'):
                stats['total_work_minutes'] += record['work_duration_minutes']
            
            if record.get('is_manual'):
                stats['manual_records'] += 1
        
        stats['average_work_hours'] = round(stats['total_work_minutes'] / 60 / stats['total_days'], 2) if stats['total_days'] > 0 else 0
        
        return stats
    
    def get_all_users(self) -> List[Dict]:
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute('SELECT * FROM users ORDER BY created_at DESC')
        users = cursor.fetchall()
        conn.close()
        
        result = []
        for user in users:
            result.append(dict(user))
        
        return result
    
    def get_active_users(self) -> List[Dict]:
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute("SELECT * FROM users WHERE status = 'active' ORDER BY created_at DESC")
        users = cursor.fetchall()
        conn.close()
        
        return [dict(u) for u in users]
    
    def delete_user(self, user_id: int) -> bool:
        conn = self._get_connection()
        cursor = conn.cursor()
        
        user = self.get_user_by_id(user_id)
        if not user:
            conn.close()
            return False
        
        try:
            cursor.execute('DELETE FROM face_features WHERE user_id = ?', (user_id,))
            cursor.execute('DELETE FROM attendance_records WHERE user_id = ?', (user_id,))
            cursor.execute('DELETE FROM users WHERE id = ?', (user_id,))
            
            conn.commit()
            conn.close()
            
            self.log_operation(
                level=self.LOG_LEVEL_WARNING,
                action=self.LOG_ACTION_DELETE,
                user_id=user_id,
                employee_id=user.get('employee_id'),
                user_name=user.get('name'),
                description=f'删除用户: {user.get("name")} ({user.get("employee_id")})'
            )
            
            return True
        except Exception as e:
            conn.close()
            print(f"删除用户时出错: {e}")
            return False
    
    def backup_database(self, backup_path: Optional[str] = None) -> Tuple[bool, str]:
        if not backup_path:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            backup_dir = 'backups'
            if not os.path.exists(backup_dir):
                os.makedirs(backup_dir)
            backup_path = os.path.join(backup_dir, f'attendance_backup_{timestamp}.db')
        
        try:
            shutil.copy2(self.db_path, backup_path)
            
            self.log_operation(
                level=self.LOG_LEVEL_INFO,
                action=self.LOG_ACTION_BACKUP,
                description=f'数据库备份',
                details={'backup_path': backup_path}
            )
            
            return True, backup_path
        except Exception as e:
            return False, str(e)
    
    def restore_database(self, backup_path: str) -> Tuple[bool, str]:
        if not os.path.exists(backup_path):
            return False, '备份文件不存在'
        
        try:
            if os.path.exists(self.db_path):
                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                shutil.copy2(self.db_path, f'{self.db_path}.{timestamp}.bak')
            
            shutil.copy2(backup_path, self.db_path)
            
            self.log_operation(
                level=self.LOG_LEVEL_WARNING,
                action=self.LOG_ACTION_RESTORE,
                description=f'数据库恢复',
                details={'backup_path': backup_path}
            )
            
            return True, '数据库恢复成功'
        except Exception as e:
            return False, str(e)
    
    def list_backups(self, backup_dir: str = 'backups') -> List[Dict]:
        if not os.path.exists(backup_dir):
            return []
        
        backups = []
        for filename in os.listdir(backup_dir):
            if filename.startswith('attendance_backup_') and filename.endswith('.db'):
                filepath = os.path.join(backup_dir, filename)
                stat = os.stat(filepath)
                backups.append({
                    'filename': filename,
                    'filepath': filepath,
                    'size_mb': round(stat.st_size / (1024 * 1024), 2),
                    'created_time': datetime.fromtimestamp(stat.st_mtime).strftime('%Y-%m-%d %H:%M:%S')
                })
        
        backups.sort(key=lambda x: x['created_time'], reverse=True)
        return backups
