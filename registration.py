import cv2
import numpy as np
from typing import Tuple, Optional, List

from database import DatabaseManager
from face_capture import FaceCapture
from face_feature_extractor import FaceFeatureExtractor

class RegistrationSystem:
    def __init__(self, db_manager=None, face_capture=None, feature_extractor=None, num_samples=5):
        self.db_manager = db_manager if db_manager else DatabaseManager()
        self.face_capture = face_capture if face_capture else FaceCapture()
        self.feature_extractor = feature_extractor if feature_extractor else FaceFeatureExtractor()
        self.num_samples = num_samples
    
    def register_user(self, name: str, employee_id: str) -> Tuple[bool, str, Optional[int]]:
        if not name or not employee_id:
            return False, "姓名和工号不能为空", None
        
        existing_user = self.db_manager.get_user_by_employee_id(employee_id)
        if existing_user:
            return False, f"工号 {employee_id} 已存在，用户名为 {existing_user['name']}", None
        
        print(f"\n开始注册用户: {name} (工号: {employee_id})")
        print(f"需要采集 {self.num_samples} 张人脸样本\n")
        
        success, samples = self.face_capture.capture_face_samples_interactive(num_samples=self.num_samples)
        
        if not success or len(samples) < self.num_samples:
            self.face_capture.stop_camera()
            return False, f"人脸采集失败，仅采集到 {len(samples)} 张，需要 {self.num_samples} 张", None
        
        print("\n正在提取人脸特征...")
        
        features, locations = self.feature_extractor.extract_features_from_multiple_samples(samples)
        
        if len(features) < self.num_samples:
            self.face_capture.stop_camera()
            return False, f"特征提取失败，仅提取到 {len(features)} 个有效特征，需要 {self.num_samples} 个", None
        
        print("正在保存用户信息和特征...")
        
        user_id = self.db_manager.add_user(name, employee_id)
        
        if user_id is None:
            self.face_capture.stop_camera()
            return False, "创建用户记录失败", None
        
        for i, feature in enumerate(features):
            feature_id = self.db_manager.add_face_feature(user_id, feature, i)
            if feature_id is None:
                print(f"警告：第 {i+1} 个特征保存失败")
        
        self.face_capture.stop_camera()
        
        return True, f"用户 {name} 注册成功！", user_id
    
    def register_user_with_preview(self, name: str, employee_id: str) -> Tuple[bool, str, Optional[int]]:
        if not name or not employee_id:
            return False, "姓名和工号不能为空", None
        
        existing_user = self.db_manager.get_user_by_employee_id(employee_id)
        if existing_user:
            return False, f"工号 {employee_id} 已存在，用户名为 {existing_user['name']}", None
        
        print(f"\n开始注册用户: {name} (工号: {employee_id})")
        print(f"需要采集 {self.num_samples} 张人脸样本\n")
        print("请面向摄像头，保持自然表情")
        print("按 'c' 键采集一张，按 'p' 键预览，按 'q' 键退出\n")
        
        if not self.face_capture.start_camera():
            return False, "无法启动摄像头", None
        
        samples = []
        sample_count = 0
        status_message = "准备开始采集，按 'c' 键开始"
        
        while sample_count < self.num_samples:
            ret, frame = self.face_capture.capture_frame()
            
            if not ret:
                print("无法捕获帧")
                break
            
            face_locations = self.feature_extractor.detect_faces(frame)
            
            for location in face_locations:
                frame = self.face_capture.draw_face_rectangle(frame, location)
            
            frame = self.face_capture.draw_capture_progress(frame, sample_count, self.num_samples, status_message)
            
            cv2.imshow('用户注册 - 人脸采集', frame)
            
            key = cv2.waitKey(1) & 0xFF
            
            if key == ord('q'):
                print("用户取消注册")
                self.face_capture.stop_camera()
                return False, "用户取消注册", None
            
            if key == ord('c'):
                if len(face_locations) == 0:
                    status_message = "未检测到人脸，请调整位置"
                    print("未检测到人脸，请调整位置")
                    continue
                
                if len(face_locations) > 1:
                    status_message = "检测到多张人脸，请确保只有一人"
                    print("检测到多张人脸，请确保只有一人")
                    continue
                
                samples.append(frame.copy())
                sample_count += 1
                status_message = f"已采集第 {sample_count} 张，请调整姿势"
                print(f"已采集第 {sample_count} 张人脸样本")
                
                if sample_count >= self.num_samples:
                    status_message = "采集完成！正在处理..."
                    cv2.imshow('用户注册 - 人脸采集', self.face_capture.draw_capture_progress(frame, sample_count, self.num_samples, status_message))
                    cv2.waitKey(500)
                    break
            
            if key == ord('p') and samples:
                print("\n--- 已采集样本预览 ---")
                for i, sample in enumerate(samples):
                    preview_frame = sample.copy()
                    face_locations = self.feature_extractor.detect_faces(preview_frame)
                    for location in face_locations:
                        preview_frame = self.face_capture.draw_face_rectangle(preview_frame, location)
                    
                    cv2.imshow(f'样本 {i+1} 预览', preview_frame)
                    cv2.waitKey(1000)
                    cv2.destroyWindow(f'样本 {i+1} 预览')
                print("--- 预览结束 ---\n")
        
        cv2.destroyWindow('用户注册 - 人脸采集')
        
        if len(samples) < self.num_samples:
            self.face_capture.stop_camera()
            return False, f"人脸采集失败，仅采集到 {len(samples)} 张，需要 {self.num_samples} 张", None
        
        print("\n正在提取人脸特征...")
        
        features, locations = self.feature_extractor.extract_features_from_multiple_samples(samples)
        
        if len(features) < self.num_samples:
            self.face_capture.stop_camera()
            return False, f"特征提取失败，仅提取到 {len(features)} 个有效特征，需要 {self.num_samples} 个", None
        
        print("正在保存用户信息和特征...")
        
        user_id = self.db_manager.add_user(name, employee_id)
        
        if user_id is None:
            self.face_capture.stop_camera()
            return False, "创建用户记录失败", None
        
        for i, feature in enumerate(features):
            feature_id = self.db_manager.add_face_feature(user_id, feature, i)
            if feature_id is None:
                print(f"警告：第 {i+1} 个特征保存失败")
        
        self.face_capture.stop_camera()
        
        return True, f"用户 {name} 注册成功！", user_id
    
    def check_employee_id_exists(self, employee_id: str) -> bool:
        user = self.db_manager.get_user_by_employee_id(employee_id)
        return user is not None
    
    def get_user_info(self, employee_id: str) -> Optional[dict]:
        return self.db_manager.get_user_by_employee_id(employee_id)
    
    def delete_user(self, employee_id: str) -> Tuple[bool, str]:
        user = self.db_manager.get_user_by_employee_id(employee_id)
        
        if not user:
            return False, f"未找到工号为 {employee_id} 的用户"
        
        user_id = user['id']
        success = self.db_manager.delete_user(user_id)
        
        if success:
            return True, f"用户 {user['name']} 已成功删除"
        else:
            return False, f"删除用户 {user['name']} 时出错"
    
    def list_all_users(self) -> List[dict]:
        return self.db_manager.get_all_users()
    
    def re_register_user(self, employee_id: str, new_name: str = None) -> Tuple[bool, str, Optional[int]]:
        existing_user = self.db_manager.get_user_by_employee_id(employee_id)
        
        if not existing_user:
            return False, f"未找到工号为 {employee_id} 的用户", None
        
        user_id = existing_user['id']
        name_to_use = new_name if new_name else existing_user['name']
        
        print(f"\n开始重新注册用户: {name_to_use} (工号: {employee_id})")
        print(f"需要采集 {self.num_samples} 张人脸样本\n")
        
        success, samples = self.face_capture.capture_face_samples_interactive(num_samples=self.num_samples)
        
        if not success or len(samples) < self.num_samples:
            self.face_capture.stop_camera()
            return False, f"人脸采集失败，仅采集到 {len(samples)} 张", None
        
        print("\n正在提取人脸特征...")
        
        features, locations = self.feature_extractor.extract_features_from_multiple_samples(samples)
        
        if len(features) < self.num_samples:
            self.face_capture.stop_camera()
            return False, f"特征提取失败，仅提取到 {len(features)} 个有效特征", None
        
        print("正在更新用户信息和特征...")
        
        import sqlite3
        conn = self.db_manager._get_connection()
        cursor = conn.cursor()
        
        cursor.execute('DELETE FROM face_features WHERE user_id = ?', (user_id,))
        
        if new_name:
            from datetime import datetime
            cursor.execute('UPDATE users SET name = ? WHERE id = ?', (new_name, user_id))
        
        conn.commit()
        conn.close()
        
        for i, feature in enumerate(features):
            feature_id = self.db_manager.add_face_feature(user_id, feature, i)
            if feature_id is None:
                print(f"警告：第 {i+1} 个特征保存失败")
        
        self.face_capture.stop_camera()
        
        return True, f"用户 {name_to_use} 重新注册成功！", user_id
