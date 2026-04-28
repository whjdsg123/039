import cv2
import numpy as np
from datetime import datetime
from typing import Tuple, Optional, Dict, List

from database import DatabaseManager
from face_capture import FaceCapture
from face_feature_extractor import FaceFeatureExtractor

class FaceRecognitionSystem:
    def __init__(self, db_manager=None, face_capture=None, feature_extractor=None, tolerance=0.6, recognition_cooldown=3):
        self.db_manager = db_manager if db_manager else DatabaseManager()
        self.face_capture = face_capture if face_capture else FaceCapture()
        self.feature_extractor = feature_extractor if feature_extractor else FaceFeatureExtractor(tolerance=tolerance)
        self.tolerance = tolerance
        self.recognition_cooldown = recognition_cooldown
        
        self.known_face_features = {}
        self.last_recognition_time = {}
        self._load_known_features()
    
    def _load_known_features(self):
        all_features = self.db_manager.get_all_face_features()
        
        self.known_face_features = {}
        
        for feature_data in all_features:
            user_id = feature_data['user_id']
            
            if user_id not in self.known_face_features:
                self.known_face_features[user_id] = {
                    'name': feature_data['name'],
                    'employee_id': feature_data['employee_id'],
                    'features': []
                }
            
            self.known_face_features[user_id]['features'].append(
                np.array(feature_data['feature_vector'])
            )
        
        print(f"已加载 {len(self.known_face_features)} 个用户的人脸特征")
    
    def refresh_known_features(self):
        self._load_known_features()
    
    def recognize_face(self, frame) -> Tuple[Optional[int], Optional[str], Optional[str], float, Optional[Tuple]]:
        if not self.known_face_features:
            return None, None, "无注册用户", 0.0, None
        
        rgb_frame = self.face_capture.preprocess_frame(frame, scale=1.0)
        
        face_locations = self.feature_extractor.detect_faces(rgb_frame)
        
        if not face_locations:
            return None, None, "未检测到人脸", 0.0, None
        
        face_encodings, face_locations = self.feature_extractor.extract_features(rgb_frame, face_locations)
        
        if not face_encodings:
            return None, None, "特征提取失败", 0.0, None
        
        unknown_encoding = face_encodings[0]
        face_location = face_locations[0]
        
        best_match_id, best_distance, best_name = self.feature_extractor.find_best_match(
            unknown_encoding, 
            self.known_face_features,
            self.tolerance
        )
        
        if best_match_id is not None:
            confidence = 1.0 - (best_distance / self.tolerance)
            confidence = max(0.0, min(1.0, confidence))
            
            employee_id = self.known_face_features[best_match_id]['employee_id']
            
            return best_match_id, best_name, employee_id, confidence, face_location
        else:
            return None, "未知人员", None, 0.0, face_location
    
    def recognize_multiple_faces(self, frame) -> List[Dict]:
        results = []
        
        if not self.known_face_features:
            return results
        
        rgb_frame = self.face_capture.preprocess_frame(frame, scale=1.0)
        
        face_locations = self.feature_extractor.detect_faces(rgb_frame)
        
        if not face_locations:
            return results
        
        face_encodings, face_locations = self.feature_extractor.extract_features(rgb_frame, face_locations)
        
        if not face_encodings:
            return results
        
        for encoding, location in zip(face_encodings, face_locations):
            best_match_id, best_distance, best_name = self.feature_extractor.find_best_match(
                encoding, 
                self.known_face_features,
                self.tolerance
            )
            
            if best_match_id is not None:
                confidence = 1.0 - (best_distance / self.tolerance)
                confidence = max(0.0, min(1.0, confidence))
                
                employee_id = self.known_face_features[best_match_id]['employee_id']
                
                results.append({
                    'user_id': best_match_id,
                    'name': best_name,
                    'employee_id': employee_id,
                    'confidence': confidence,
                    'distance': best_distance,
                    'location': location
                })
            else:
                results.append({
                    'user_id': None,
                    'name': "未知人员",
                    'employee_id': None,
                    'confidence': 0.0,
                    'distance': best_distance if best_distance != float('inf') else 1.0,
                    'location': location
                })
        
        return results
    
    def _check_cooldown(self, user_id) -> bool:
        if user_id not in self.last_recognition_time:
            return True
        
        current_time = datetime.now()
        time_diff = (current_time - self.last_recognition_time[user_id]).total_seconds()
        
        return time_diff >= self.recognition_cooldown
    
    def _update_cooldown(self, user_id):
        self.last_recognition_time[user_id] = datetime.now()
    
    def process_attendance(self, user_id, employee_id, name, action='auto') -> Dict:
        if not self._check_cooldown(user_id):
            return {
                'status': 'cooldown',
                'message': '识别冷却中，请稍后再试',
                'user_id': user_id,
                'name': name,
                'employee_id': employee_id
            }
        
        today_attendance = self.db_manager.get_today_attendance(user_id)
        
        if action == 'check_in':
            result = self._handle_check_in(user_id, employee_id, name, today_attendance)
        elif action == 'check_out':
            result = self._handle_check_out(user_id, employee_id, name, today_attendance)
        else:
            result = self._handle_auto_attendance(user_id, employee_id, name, today_attendance)
        
        if result['status'] in ['success', 'already_checked_in', 'already_checked_out']:
            self._update_cooldown(user_id)
        
        return result
    
    def _handle_check_in(self, user_id, employee_id, name, today_attendance) -> Dict:
        if today_attendance and today_attendance['check_in_time']:
            return {
                'status': 'already_checked_in',
                'message': f'{name} 今日已签到',
                'user_id': user_id,
                'name': name,
                'employee_id': employee_id,
                'check_in_time': today_attendance['check_in_time']
            }
        
        result = self.db_manager.check_in(user_id)
        
        if result['status'] == 'success':
            return {
                'status': 'success',
                'message': f'{name} 签到成功！',
                'action': 'check_in',
                'user_id': user_id,
                'name': name,
                'employee_id': employee_id,
                'time': result['record']['check_in_time']
            }
        else:
            return {
                'status': 'error',
                'message': f'{name} 签到失败',
                'user_id': user_id,
                'name': name,
                'employee_id': employee_id
            }
    
    def _handle_check_out(self, user_id, employee_id, name, today_attendance) -> Dict:
        if not today_attendance or not today_attendance['check_in_time']:
            return {
                'status': 'no_check_in',
                'message': f'{name} 今日未签到，无法签退',
                'user_id': user_id,
                'name': name,
                'employee_id': employee_id
            }
        
        if today_attendance['check_out_time']:
            return {
                'status': 'already_checked_out',
                'message': f'{name} 今日已签退',
                'user_id': user_id,
                'name': name,
                'employee_id': employee_id,
                'check_out_time': today_attendance['check_out_time']
            }
        
        result = self.db_manager.check_out(user_id)
        
        if result['status'] == 'success':
            return {
                'status': 'success',
                'message': f'{name} 签退成功！',
                'action': 'check_out',
                'user_id': user_id,
                'name': name,
                'employee_id': employee_id,
                'time': result['record']['check_out_time']
            }
        else:
            return {
                'status': 'error',
                'message': f'{name} 签退失败',
                'user_id': user_id,
                'name': name,
                'employee_id': employee_id
            }
    
    def _handle_auto_attendance(self, user_id, employee_id, name, today_attendance) -> Dict:
        if not today_attendance or not today_attendance['check_in_time']:
            return self._handle_check_in(user_id, employee_id, name, today_attendance)
        elif not today_attendance['check_out_time']:
            return self._handle_check_out(user_id, employee_id, name, today_attendance)
        else:
            return {
                'status': 'already_completed',
                'message': f'{name} 今日考勤已完成',
                'user_id': user_id,
                'name': name,
                'employee_id': employee_id,
                'check_in_time': today_attendance['check_in_time'],
                'check_out_time': today_attendance['check_out_time']
            }
    
    def start_real_time_recognition(self, action='auto'):
        if not self.face_capture.start_camera():
            print("无法启动摄像头")
            return False
        
        print(f"\n开始实时人脸识别（{action}模式）")
        print("按 'q' 键退出识别模式")
        print("按 'r' 键刷新人脸特征库\n")
        
        last_status_message = ""
        status_display_time = 0
        
        while True:
            ret, frame = self.face_capture.capture_frame()
            
            if not ret:
                print("无法捕获帧")
                break
            
            recognition_results = self.recognize_multiple_faces(frame)
            
            for result in recognition_results:
                user_id = result['user_id']
                name = result['name']
                employee_id = result['employee_id']
                confidence = result['confidence']
                location = result['location']
                
                if user_id is not None:
                    display_name = f"{name} ({employee_id})"
                    status = f"置信度: {confidence:.2f}"
                    
                    attendance_result = self.process_attendance(user_id, employee_id, name, action)
                    
                    if attendance_result['status'] == 'success':
                        action_text = "签到" if attendance_result['action'] == 'check_in' else "签退"
                        last_status_message = f"{name} {action_text}成功！时间: {attendance_result['time']}"
                        status_display_time = 3
                    elif attendance_result['status'] == 'already_checked_in':
                        last_status_message = f"{name} 今日已签到"
                    elif attendance_result['status'] == 'already_checked_out':
                        last_status_message = f"{name} 今日已签退"
                    elif attendance_result['status'] == 'cooldown':
                        pass
                    
                else:
                    display_name = "未知人员"
                    status = ""
                
                frame = self.face_capture.draw_face_rectangle(
                    frame, location, display_name, status
                )
            
            if last_status_message and status_display_time > 0:
                height, width = frame.shape[:2]
                cv2.putText(frame, last_status_message, (10, 30), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
                status_display_time -= 0.03
            
            instruction = f"模式: {action} | 按 'q' 退出, 'r' 刷新"
            cv2.putText(frame, instruction, (10, frame.shape[0] - 20), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 1)
            
            cv2.imshow('人脸识别考勤系统', frame)
            
            key = cv2.waitKey(1) & 0xFF
            
            if key == ord('q'):
                print("退出识别模式")
                break
            
            if key == ord('r'):
                print("刷新人脸特征库...")
                self.refresh_known_features()
                last_status_message = "人脸特征库已刷新"
                status_display_time = 2
        
        self.face_capture.stop_camera()
        cv2.destroyAllWindows()
        
        return True
    
    def get_user_attendance_status(self, user_id) -> Dict:
        today_attendance = self.db_manager.get_today_attendance(user_id)
        
        if not today_attendance:
            return {
                'status': 'not_checked_in',
                'message': '今日未签到',
                'check_in_time': None,
                'check_out_time': None
            }
        
        check_in_time = today_attendance['check_in_time']
        check_out_time = today_attendance['check_out_time']
        
        if check_in_time and not check_out_time:
            return {
                'status': 'checked_in',
                'message': '已签到，未签退',
                'check_in_time': check_in_time,
                'check_out_time': None
            }
        elif check_in_time and check_out_time:
            return {
                'status': 'completed',
                'message': '考勤已完成',
                'check_in_time': check_in_time,
                'check_out_time': check_out_time
            }
        
        return {
            'status': 'unknown',
            'message': '状态未知',
            'check_in_time': check_in_time,
            'check_out_time': check_out_time
        }
