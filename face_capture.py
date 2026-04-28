import cv2
import numpy as np
from typing import List, Tuple, Optional, Dict

class FaceCapture:
    def __init__(self, camera_index=0, resize_width=640, resize_height=480):
        self.camera_index = camera_index
        self.resize_width = resize_width
        self.resize_height = resize_height
        self.cap = None
        self.available_cameras = {}
        self._scan_cameras()
    
    def _scan_cameras(self, max_check=5) -> Dict[int, str]:
        self.available_cameras = {}
        
        for i in range(max_check):
            cap = cv2.VideoCapture(i)
            if cap.isOpened():
                ret, _ = cap.read()
                if ret:
                    self.available_cameras[i] = f'摄像头 {i}'
                cap.release()
        
        return self.available_cameras
    
    def get_available_cameras(self) -> Dict[int, str]:
        return self.available_cameras.copy()
    
    def switch_camera(self, new_index: int) -> Tuple[bool, str]:
        if new_index == self.camera_index and self.cap is not None and self.cap.isOpened():
            return True, '当前摄像头已在使用中'
        
        if new_index not in self.available_cameras:
            return False, f'摄像头 {new_index} 不可用'
        
        if self.cap is not None:
            self.cap.release()
            self.cap = None
        
        old_index = self.camera_index
        self.camera_index = new_index
        
        if self.start_camera():
            return True, f'已从摄像头 {old_index} 切换到摄像头 {new_index}'
        else:
            self.camera_index = old_index
            return False, f'无法打开摄像头 {new_index}'
    
    def get_current_camera_info(self) -> Dict:
        return {
            'index': self.camera_index,
            'is_open': self.cap is not None and self.cap.isOpened(),
            'available_cameras': self.available_cameras.copy()
        }
    
    def start_camera(self):
        if self.cap is not None and self.cap.isOpened():
            return True
        
        self.cap = cv2.VideoCapture(self.camera_index)
        
        if not self.cap.isOpened():
            print(f"无法打开摄像头 {self.camera_index}")
            return False
        
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.resize_width)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.resize_height)
        
        return True
    
    def stop_camera(self):
        if self.cap is not None:
            self.cap.release()
            self.cap = None
        cv2.destroyAllWindows()
    
    def capture_frame(self) -> Tuple[bool, Optional[np.ndarray]]:
        if self.cap is None or not self.cap.isOpened():
            if not self.start_camera():
                return False, None
        
        ret, frame = self.cap.read()
        
        if not ret:
            return False, None
        
        return True, frame
    
    def draw_face_rectangle(self, frame, face_location, name=None, status=None):
        top, right, bottom, left = face_location
        
        cv2.rectangle(frame, (left, top), (right, bottom), (0, 255, 0), 2)
        
        if name:
            cv2.rectangle(frame, (left, bottom - 35), (right, bottom), (0, 255, 0), cv2.FILLED)
            font = cv2.FONT_HERSHEY_DUPLEX
            cv2.putText(frame, name, (left + 6, bottom - 6), font, 1.0, (255, 255, 255), 1)
        
        if status:
            status_y = top - 10 if top > 40 else bottom + 30
            cv2.putText(frame, status, (left, status_y), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
        
        return frame
    
    def draw_capture_progress(self, frame, current_count, total_count, status_message=None):
        height, width = frame.shape[:2]
        
        progress_text = f"进度: {current_count}/{total_count}"
        cv2.putText(frame, progress_text, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 255, 0), 2)
        
        bar_start = (10, 50)
        bar_end = (width - 10, 70)
        cv2.rectangle(frame, bar_start, bar_end, (200, 200, 200), -1)
        
        progress = current_count / total_count
        fill_end = (int(bar_start[0] + (bar_end[0] - bar_start[0]) * progress), bar_end[1])
        cv2.rectangle(frame, bar_start, fill_end, (0, 255, 0), -1)
        
        if status_message:
            cv2.putText(frame, status_message, (10, 100), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 0, 0), 2)
        
        instruction = "按 'c' 键采集人脸，按 'q' 键退出"
        cv2.putText(frame, instruction, (10, height - 20), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 1)
        
        return frame
    
    def draw_recognition_status(self, frame, name, status, confidence=None):
        height, width = frame.shape[:2]
        
        cv2.rectangle(frame, (10, 10), (width - 10, 80), (0, 0, 0), -1)
        cv2.rectangle(frame, (10, 10), (width - 10, 80), (0, 255, 0), 2)
        
        name_text = f"姓名: {name}"
        cv2.putText(frame, name_text, (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (255, 255, 255), 2)
        
        status_text = f"状态: {status}"
        cv2.putText(frame, status_text, (20, 70), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
        
        if confidence is not None:
            conf_text = f"置信度: {confidence:.2f}"
            cv2.putText(frame, conf_text, (width - 200, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)
        
        instruction = "按 'q' 键退出识别模式"
        cv2.putText(frame, instruction, (10, height - 20), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 1)
        
        return frame
    
    def capture_face_samples(self, num_samples=5, delay_ms=500) -> Tuple[bool, List[np.ndarray]]:
        if not self.start_camera():
            return False, []
        
        samples = []
        sample_count = 0
        last_capture_time = 0
        status_message = "请面向摄像头，准备开始采集"
        
        print(f"开始采集人脸样本，共需 {num_samples} 张")
        print("请面向摄像头，保持自然表情")
        print("按 'c' 键手动采集，按 'q' 键退出")
        
        while sample_count < num_samples:
            ret, frame = self.capture_frame()
            
            if not ret:
                print("无法捕获帧")
                break
            
            current_time = cv2.getTickCount()
            time_since_last_capture = (current_time - last_capture_time) / cv2.getTickFrequency() * 1000
            
            frame = self.draw_capture_progress(frame, sample_count, num_samples, status_message)
            
            cv2.imshow('人脸采集', frame)
            
            key = cv2.waitKey(1) & 0xFF
            
            if key == ord('q'):
                print("用户取消采集")
                break
            
            if key == ord('c') or time_since_last_capture > delay_ms and last_capture_time > 0:
                if key == ord('c') or (last_capture_time == 0 and sample_count == 0):
                    pass
                else:
                    samples.append(frame.copy())
                    sample_count += 1
                    last_capture_time = current_time
                    status_message = f"已采集第 {sample_count} 张"
                    print(f"已采集第 {sample_count} 张人脸样本")
                    
                    if sample_count >= num_samples:
                        status_message = "采集完成！"
                        break
            
            if last_capture_time == 0 and sample_count == 0:
                last_capture_time = current_time
        
        cv2.destroyWindow('人脸采集')
        
        if len(samples) == num_samples:
            print(f"成功采集 {num_samples} 张人脸样本")
            return True, samples
        else:
            print(f"采集中断，仅采集到 {len(samples)} 张")
            return False, samples
    
    def capture_face_samples_interactive(self, num_samples=5) -> Tuple[bool, List[np.ndarray]]:
        if not self.start_camera():
            return False, []
        
        samples = []
        sample_count = 0
        status_message = "请面向摄像头，按 'c' 键开始采集"
        
        print(f"开始交互式人脸采集，共需 {num_samples} 张")
        print("每次按 'c' 键采集一张，按 'q' 键退出")
        
        while sample_count < num_samples:
            ret, frame = self.capture_frame()
            
            if not ret:
                print("无法捕获帧")
                break
            
            frame = self.draw_capture_progress(frame, sample_count, num_samples, status_message)
            
            cv2.imshow('人脸采集', frame)
            
            key = cv2.waitKey(1) & 0xFF
            
            if key == ord('q'):
                print("用户取消采集")
                break
            
            if key == ord('c'):
                samples.append(frame.copy())
                sample_count += 1
                status_message = f"已采集第 {sample_count} 张，请调整姿势"
                print(f"已采集第 {sample_count} 张人脸样本")
                
                if sample_count >= num_samples:
                    status_message = "采集完成！"
                    cv2.imshow('人脸采集', self.draw_capture_progress(frame, sample_count, num_samples, status_message))
                    cv2.waitKey(1000)
                    break
        
        cv2.destroyWindow('人脸采集')
        
        if len(samples) == num_samples:
            print(f"成功采集 {num_samples} 张人脸样本")
            return True, samples
        else:
            print(f"采集中断，仅采集到 {len(samples)} 张")
            return False, samples
    
    def get_frame_for_recognition(self) -> Tuple[bool, Optional[np.ndarray]]:
        return self.capture_frame()
    
    def preprocess_frame(self, frame, scale=0.5):
        small_frame = cv2.resize(frame, (0, 0), fx=scale, fy=scale)
        rgb_small_frame = small_frame[:, :, ::-1]
        return rgb_small_frame
