import cv2
import numpy as np
from typing import Tuple, Optional, Dict, List
from datetime import datetime, timedelta

try:
    import face_recognition
    HAS_FACE_RECOGNITION = True
except ImportError:
    HAS_FACE_RECOGNITION = False


class LivenessDetector:
    BLINK_THRESHOLD = 0.25
    BLINK_CONSEC_FRAMES = 3
    MOTION_THRESHOLD = 20.0
    TEXTURE_THRESHOLD = 0.15
    
    def __init__(self, enable_blink: bool = True, enable_motion: bool = True,
                 enable_texture: bool = True, blink_threshold: float = None,
                 motion_threshold: float = None, texture_threshold: float = None):
        self.enable_blink = enable_blink and HAS_FACE_RECOGNITION
        self.enable_motion = enable_motion
        self.enable_texture = enable_texture
        
        self.blink_threshold = blink_threshold if blink_threshold else self.BLINK_THRESHOLD
        self.motion_threshold = motion_threshold if motion_threshold else self.MOTION_THRESHOLD
        self.texture_threshold = texture_threshold if texture_threshold else self.TEXTURE_THRESHOLD
        
        self.blink_counter = 0
        self.total_blinks = 0
        self.prev_frame = None
        self.prev_face_location = None
        self.motion_history = []
        self.liveness_score = 0.0
        self.verification_start_time = None
        self.blink_detected = False
        self.motion_detected = False
    
    def reset(self):
        self.blink_counter = 0
        self.total_blinks = 0
        self.prev_frame = None
        self.prev_face_location = None
        self.motion_history = []
        self.liveness_score = 0.0
        self.verification_start_time = None
        self.blink_detected = False
        self.motion_detected = False
    
    def detect_eye_aspect_ratio(self, landmarks: Dict) -> float:
        if not landmarks or 'left_eye' not in landmarks or 'right_eye' not in landmarks:
            return 0.3
        
        def eye_aspect_ratio(eye_points):
            if len(eye_points) < 6:
                return 0.3
            
            A = np.linalg.norm(np.array(eye_points[1]) - np.array(eye_points[5]))
            B = np.linalg.norm(np.array(eye_points[2]) - np.array(eye_points[4]))
            C = np.linalg.norm(np.array(eye_points[0]) - np.array(eye_points[3]))
            
            ear = (A + B) / (2.0 * C)
            return ear
        
        left_ear = eye_aspect_ratio(landmarks['left_eye'])
        right_ear = eye_aspect_ratio(landmarks['right_eye'])
        
        avg_ear = (left_ear + right_ear) / 2.0
        return avg_ear
    
    def detect_blink(self, landmarks: Dict) -> Tuple[bool, float]:
        if not self.enable_blink or not landmarks:
            return False, 0.3
        
        ear = self.detect_eye_aspect_ratio(landmarks)
        
        if ear < self.blink_threshold:
            self.blink_counter += 1
        else:
            if self.blink_counter >= self.BLINK_CONSEC_FRAMES:
                self.total_blinks += 1
                self.blink_detected = True
            self.blink_counter = 0
        
        return self.blink_counter >= self.BLINK_CONSEC_FRAMES, ear
    
    def detect_motion(self, frame: np.ndarray, face_location: Tuple) -> Tuple[bool, float]:
        if not self.enable_motion:
            return False, 0.0
        
        if self.prev_frame is None or face_location is None:
            self.prev_frame = frame.copy()
            self.prev_face_location = face_location
            return False, 0.0
        
        if self.prev_face_location is None:
            self.prev_face_location = face_location
            return False, 0.0
        
        top, right, bottom, left = face_location
        prev_top, prev_right, prev_bottom, prev_left = self.prev_face_location
        
        center_x = (left + right) / 2
        center_y = (top + bottom) / 2
        prev_center_x = (prev_left + prev_right) / 2
        prev_center_y = (prev_top + prev_bottom) / 2
        
        movement = np.sqrt((center_x - prev_center_x) ** 2 + (center_y - prev_center_y) ** 2)
        
        self.motion_history.append(movement)
        if len(self.motion_history) > 10:
            self.motion_history.pop(0)
        
        avg_motion = np.mean(self.motion_history) if self.motion_history else 0
        
        if avg_motion > self.motion_threshold:
            self.motion_detected = True
        
        self.prev_face_location = face_location
        self.prev_frame = frame.copy()
        
        return avg_motion > self.motion_threshold, avg_motion
    
    def detect_texture_variance(self, face_roi: np.ndarray) -> Tuple[bool, float]:
        if not self.enable_texture or face_roi.size == 0:
            return False, 0.0
        
        if len(face_roi.shape) == 3:
            gray = cv2.cvtColor(face_roi, cv2.COLOR_BGR2GRAY)
        else:
            gray = face_roi
        
        laplacian = cv2.Laplacian(gray, cv2.CV_64F)
        variance = laplacian.var()
        
        normalized_variance = min(variance / 1000.0, 1.0)
        
        is_real = normalized_variance > self.texture_threshold
        
        return is_real, normalized_variance
    
    def get_face_roi(self, frame: np.ndarray, face_location: Tuple) -> Optional[np.ndarray]:
        if face_location is None:
            return None
        
        top, right, bottom, left = face_location
        
        height, width = frame.shape[:2]
        top = max(0, top)
        bottom = min(height, bottom)
        left = max(0, left)
        right = min(width, right)
        
        if top >= bottom or left >= right:
            return None
        
        return frame[top:bottom, left:right]
    
    def verify_liveness(self, frame: np.ndarray, face_location: Tuple = None,
                        landmarks: Dict = None) -> Dict:
        if self.verification_start_time is None:
            self.verification_start_time = datetime.now()
        
        result = {
            'is_live': False,
            'score': 0.0,
            'details': {
                'blink_detected': False,
                'motion_detected': False,
                'texture_valid': False,
                'blink_count': self.total_blinks,
                'blink_ear': 0.0,
                'motion_amount': 0.0,
                'texture_variance': 0.0
            }
        }
        
        score_components = []
        
        if self.enable_blink and landmarks:
            blink_detected, ear = self.detect_blink(landmarks)
            result['details']['blink_ear'] = ear
            result['details']['blink_detected'] = self.blink_detected
            
            if self.blink_detected:
                score_components.append(0.4)
                result['details']['blink_detected'] = True
        
        if self.enable_motion and face_location:
            motion_detected, motion_amount = self.detect_motion(frame, face_location)
            result['details']['motion_amount'] = motion_amount
            result['details']['motion_detected'] = self.motion_detected
            
            if self.motion_detected:
                score_components.append(0.3)
        
        if self.enable_texture and face_location:
            face_roi = self.get_face_roi(frame, face_location)
            if face_roi is not None:
                texture_valid, variance = self.detect_texture_variance(face_roi)
                result['details']['texture_variance'] = variance
                result['details']['texture_valid'] = texture_valid
                
                if texture_valid:
                    score_components.append(0.3)
        
        total_score = sum(score_components) if score_components else 0.0
        result['score'] = total_score
        
        if total_score >= 0.5:
            result['is_live'] = True
        
        elapsed_time = (datetime.now() - self.verification_start_time).total_seconds()
        result['elapsed_seconds'] = elapsed_time
        
        return result
    
    def is_verified(self, min_score: float = 0.5, require_blink: bool = True,
                     require_motion: bool = False) -> bool:
        if self.liveness_score >= min_score:
            return True
        
        if require_blink and not self.blink_detected:
            return False
        
        if require_motion and not self.motion_detected:
            return False
        
        return self.blink_detected or self.motion_detected


class AdvancedLivenessDetector:
    def __init__(self, config=None):
        self.config = config
        self.detectors = {
            'blink': LivenessDetector(enable_blink=True, enable_motion=False, enable_texture=False),
            'motion': LivenessDetector(enable_blink=False, enable_motion=True, enable_texture=False),
            'texture': LivenessDetector(enable_blink=False, enable_motion=False, enable_texture=True),
            'combined': LivenessDetector(enable_blink=True, enable_motion=True, enable_texture=True)
        }
        
        self.verification_frames = 0
        self.required_frames = 30
        self.min_liveness_score = 0.6
    
    def reset(self):
        for detector in self.detectors.values():
            detector.reset()
        self.verification_frames = 0
    
    def process_frame(self, frame: np.ndarray, face_location: Tuple = None,
                      landmarks: Dict = None) -> Dict:
        self.verification_frames += 1
        
        combined_result = self.detectors['combined'].verify_liveness(frame, face_location, landmarks)
        
        blink_result = self.detectors['blink'].verify_liveness(frame, face_location, landmarks)
        motion_result = self.detectors['motion'].verify_liveness(frame, face_location, landmarks)
        texture_result = self.detectors['texture'].verify_liveness(frame, face_location, landmarks)
        
        result = {
            'is_live': combined_result['is_live'],
            'overall_score': combined_result['score'],
            'frame_count': self.verification_frames,
            'progress': min(self.verification_frames / self.required_frames * 100, 100),
            'details': {
                'blink': {
                    'detected': blink_result['details']['blink_detected'],
                    'score': blink_result['score'],
                    'ear': blink_result['details']['blink_ear'],
                    'count': blink_result['details']['blink_count']
                },
                'motion': {
                    'detected': motion_result['details']['motion_detected'],
                    'score': motion_result['score'],
                    'amount': motion_result['details']['motion_amount']
                },
                'texture': {
                    'valid': texture_result['details']['texture_valid'],
                    'score': texture_result['score'],
                    'variance': texture_result['details']['texture_variance']
                }
            }
        }
        
        if self.verification_frames >= self.required_frames:
            result['verification_complete'] = True
            result['is_verified'] = combined_result['score'] >= self.min_liveness_score
        else:
            result['verification_complete'] = False
            result['is_verified'] = False
        
        return result
    
    def draw_liveness_indicator(self, frame: np.ndarray, result: Dict) -> np.ndarray:
        height, width = frame.shape[:2]
        
        progress = result.get('progress', 0)
        is_live = result.get('is_live', False)
        is_verified = result.get('is_verified', False)
        overall_score = result.get('overall_score', 0)
        
        bar_start = (10, height - 60)
        bar_end = (width - 10, height - 30)
        
        cv2.rectangle(frame, bar_start, bar_end, (200, 200, 200), -1)
        
        fill_width = int((bar_end[0] - bar_start[0]) * progress / 100)
        fill_end = (bar_start[0] + fill_width, bar_end[1])
        
        if is_verified:
            color = (0, 255, 0)
        elif is_live:
            color = (255, 255, 0)
        else:
            color = (0, 165, 255)
        
        cv2.rectangle(frame, bar_start, fill_end, color, -1)
        cv2.rectangle(frame, bar_start, bar_end, (0, 0, 0), 2)
        
        status_text = f"活体检测: {'通过' if is_verified else '验证中...'} (得分: {overall_score:.2f})"
        cv2.putText(frame, status_text, (10, height - 70), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
        
        details = result.get('details', {})
        blink_info = details.get('blink', {})
        motion_info = details.get('motion', {})
        texture_info = details.get('texture', {})
        
        indicators = [
            f"眨眼: {'✓' if blink_info.get('detected') else '...'}",
            f"动度: {'✓' if motion_info.get('detected') else '...'}",
            f"纹理: {'✓' if texture_info.get('valid') else '...'}"
        ]
        
        for i, indicator in enumerate(indicators):
            cv2.putText(frame, indicator, (10, 30 + i * 25),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
        
        return frame
