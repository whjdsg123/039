import os
import json
import configparser
from typing import Dict, Any, Optional
from datetime import datetime, time

class ConfigManager:
    def __init__(self, config_file='config.ini', json_config_file='config.json'):
        self.config_file = config_file
        self.json_config_file = json_config_file
        self.config = configparser.ConfigParser()
        self._load_defaults()
        self._load_config()
    
    def _load_defaults(self):
        self.config['DEFAULT'] = {
            'db_path': 'attendance_system.db',
            'camera_index': '0',
            'frame_width': '640',
            'frame_height': '480',
            'recognition_tolerance': '0.6',
            'recognition_cooldown': '3',
            'num_face_samples': '5',
            'face_detection_model': 'hog',
            'num_jitters': '1'
        }
        
        self.config['ATTENDANCE'] = {
            'work_start_time': '09:00',
            'work_end_time': '18:00',
            'late_threshold_minutes': '30',
            'early_leave_threshold_minutes': '30',
            'work_days': '1,2,3,4,5'
        }
        
        self.config['SECURITY'] = {
            'enable_liveness_detection': 'false',
            'liveness_threshold': '0.5',
            'blink_detection_enabled': 'false',
            'head_pose_detection_enabled': 'false',
            'max_attempts_per_minute': '5'
        }
        
        self.config['EXPORT'] = {
            'default_format': 'excel',
            'export_path': 'exports',
            'include_headers': 'true',
            'date_format': '%Y-%m-%d',
            'time_format': '%H:%M:%S'
        }
        
        self.config['LOGGING'] = {
            'enabled': 'true',
            'log_level': 'INFO',
            'log_file': 'app.log',
            'max_log_size_mb': '10',
            'backup_count': '5',
            'log_to_console': 'true'
        }
        
        self.config['BACKUP'] = {
            'auto_backup_enabled': 'false',
            'backup_interval_hours': '24',
            'backup_path': 'backups',
            'max_backup_count': '10'
        }
        
        self.config['UI'] = {
            'window_title': '人脸识别考勤系统',
            'font_scale': '1.0',
            'show_fps': 'false',
            'show_confidence': 'true'
        }
    
    def _load_config(self):
        if os.path.exists(self.config_file):
            self.config.read(self.config_file, encoding='utf-8')
        
        if os.path.exists(self.json_config_file):
            try:
                with open(self.json_config_file, 'r', encoding='utf-8') as f:
                    json_config = json.load(f)
                    self._merge_json_config(json_config)
            except Exception as e:
                print(f"读取JSON配置文件时出错: {e}")
    
    def _merge_json_config(self, json_config: Dict):
        for section, values in json_config.items():
            if section not in self.config:
                self.config[section] = {}
            if isinstance(values, dict):
                for key, value in values.items():
                    self.config[section][key] = str(value)
    
    def save_config(self):
        with open(self.config_file, 'w', encoding='utf-8') as f:
            self.config.write(f)
        
        json_config = {}
        for section in self.config.sections():
            json_config[section] = dict(self.config[section])
        json_config['DEFAULT'] = dict(self.config['DEFAULT'])
        
        with open(self.json_config_file, 'w', encoding='utf-8') as f:
            json.dump(json_config, f, ensure_ascii=False, indent=2)
    
    def get(self, section: str, key: str, fallback: Any = None) -> Any:
        if section in self.config and key in self.config[section]:
            return self.config[section][key]
        return fallback
    
    def getint(self, section: str, key: str, fallback: int = 0) -> int:
        try:
            value = self.get(section, key)
            return int(value) if value is not None else fallback
        except (ValueError, TypeError):
            return fallback
    
    def getfloat(self, section: str, key: str, fallback: float = 0.0) -> float:
        try:
            value = self.get(section, key)
            return float(value) if value is not None else fallback
        except (ValueError, TypeError):
            return fallback
    
    def getboolean(self, section: str, key: str, fallback: bool = False) -> bool:
        try:
            value = self.get(section, key)
            if value is None:
                return fallback
            if isinstance(value, bool):
                return value
            return value.lower() in ('true', 'yes', '1', 'on')
        except (ValueError, TypeError, AttributeError):
            return fallback
    
    def get_work_start_time(self) -> time:
        time_str = self.get('ATTENDANCE', 'work_start_time', '09:00')
        try:
            hour, minute = map(int, time_str.split(':'))
            return time(hour, minute)
        except (ValueError, AttributeError):
            return time(9, 0)
    
    def get_work_end_time(self) -> time:
        time_str = self.get('ATTENDANCE', 'work_end_time', '18:00')
        try:
            hour, minute = map(int, time_str.split(':'))
            return time(hour, minute)
        except (ValueError, AttributeError):
            return time(18, 0)
    
    def get_work_days(self) -> list:
        days_str = self.get('ATTENDANCE', 'work_days', '1,2,3,4,5')
        try:
            return [int(d.strip()) for d in days_str.split(',')]
        except (ValueError, AttributeError):
            return [1, 2, 3, 4, 5]
    
    def set(self, section: str, key: str, value: Any):
        if section not in self.config:
            self.config[section] = {}
        self.config[section][key] = str(value)
    
    def get_all_sections(self) -> list:
        return self.config.sections()
    
    def get_section_items(self, section: str) -> dict:
        if section in self.config:
            return dict(self.config[section])
        return {}
    
    def reset_to_defaults(self):
        self._load_defaults()
        self.save_config()

_config_instance = None

def get_config() -> ConfigManager:
    global _config_instance
    if _config_instance is None:
        _config_instance = ConfigManager()
    return _config_instance

def reload_config():
    global _config_instance
    _config_instance = ConfigManager()
    return _config_instance
