import face_recognition
import cv2
import numpy as np
from typing import List, Tuple, Optional, Dict

class FaceFeatureExtractor:
    def __init__(self, model='hog', tolerance=0.6, num_jitters=1):
        self.model = model
        self.tolerance = tolerance
        self.num_jitters = num_jitters
    
    def detect_faces(self, image) -> List[Tuple[int, int, int, int]]:
        rgb_image = self._convert_to_rgb(image)
        face_locations = face_recognition.face_locations(rgb_image, model=self.model)
        return face_locations
    
    def detect_faces_with_landmarks(self, image) -> List[Dict]:
        rgb_image = self._convert_to_rgb(image)
        face_locations = face_recognition.face_locations(rgb_image, model=self.model)
        face_landmarks_list = face_recognition.face_landmarks(rgb_image, face_locations)
        
        results = []
        for location, landmarks in zip(face_locations, face_landmarks_list):
            results.append({
                'location': location,
                'landmarks': landmarks
            })
        
        return results
    
    def extract_features(self, image, face_locations=None) -> Tuple[List[np.ndarray], List[Tuple[int, int, int, int]]]:
        rgb_image = self._convert_to_rgb(image)
        
        if face_locations is None:
            face_locations = self.detect_faces(rgb_image)
        
        if not face_locations:
            return [], []
        
        face_encodings = face_recognition.face_encodings(
            rgb_image, 
            known_face_locations=face_locations,
            num_jitters=self.num_jitters
        )
        
        return face_encodings, face_locations
    
    def extract_single_feature(self, image, face_location=None) -> Optional[np.ndarray]:
        features, locations = self.extract_features(image, [face_location] if face_location else None)
        
        if len(features) > 0:
            return features[0]
        return None
    
    def extract_features_from_multiple_samples(self, images) -> Tuple[List[np.ndarray], List[np.ndarray]]:
        all_features = []
        all_locations = []
        
        for i, image in enumerate(images):
            features, locations = self.extract_features(image)
            
            if len(features) == 0:
                print(f"警告：第 {i+1} 张图像中未检测到人脸")
                continue
            
            if len(features) > 1:
                print(f"警告：第 {i+1} 张图像中检测到多张人脸，将使用第一张")
            
            all_features.append(features[0])
            all_locations.append(locations[0])
        
        return all_features, all_locations
    
    def compute_euclidean_distance(self, feature1, feature2) -> float:
        feature1 = np.array(feature1)
        feature2 = np.array(feature2)
        
        if feature1.shape != feature2.shape:
            raise ValueError(f"特征维度不匹配: {feature1.shape} vs {feature2.shape}")
        
        distance = np.linalg.norm(feature1 - feature2)
        return float(distance)
    
    def compute_similarity(self, feature1, feature2) -> float:
        distance = self.compute_euclidean_distance(feature1, feature2)
        similarity = 1.0 / (1.0 + distance)
        return similarity
    
    def compare_features(self, unknown_feature, known_features, tolerance=None) -> Tuple[Optional[int], float, List[float]]:
        if tolerance is None:
            tolerance = self.tolerance
        
        distances = []
        for known_feature in known_features:
            distance = self.compute_euclidean_distance(unknown_feature, known_feature)
            distances.append(distance)
        
        if not distances:
            return None, float('inf'), []
        
        min_distance = min(distances)
        min_index = distances.index(min_distance)
        
        if min_distance <= tolerance:
            return min_index, min_distance, distances
        else:
            return None, min_distance, distances
    
    def compare_with_multiple_samples(self, unknown_feature, known_user_features, tolerance=None) -> Tuple[Optional[int], float, Dict]:
        if tolerance is None:
            tolerance = self.tolerance
        
        best_match_index = None
        best_distance = float('inf')
        user_distances = {}
        
        for user_id, features in known_user_features.items():
            distances = []
            for feature in features:
                distance = self.compute_euclidean_distance(unknown_feature, feature)
                distances.append(distance)
            
            if not distances:
                continue
            
            avg_distance = np.mean(distances)
            min_distance = min(distances)
            
            user_distances[user_id] = {
                'min': min_distance,
                'avg': avg_distance,
                'all': distances
            }
            
            if min_distance < best_distance:
                best_distance = min_distance
                best_match_index = user_id
        
        if best_match_index is not None and best_distance <= tolerance:
            return best_match_index, best_distance, user_distances
        else:
            return None, best_distance, user_distances
    
    def is_match(self, feature1, feature2, tolerance=None) -> bool:
        if tolerance is None:
            tolerance = self.tolerance
        
        distance = self.compute_euclidean_distance(feature1, feature2)
        return distance <= tolerance
    
    def find_best_match(self, unknown_feature, known_features_dict, tolerance=None) -> Tuple[Optional[int], float, str]:
        if tolerance is None:
            tolerance = self.tolerance
        
        best_match = None
        best_distance = float('inf')
        best_name = "未知"
        
        for user_id, user_data in known_features_dict.items():
            features = user_data.get('features', [])
            name = user_data.get('name', '未知')
            
            if not features:
                continue
            
            match_index, distance, _ = self.compare_features(unknown_feature, features, tolerance)
            
            if match_index is not None and distance < best_distance:
                best_distance = distance
                best_match = user_id
                best_name = name
        
        return best_match, best_distance, best_name
    
    def _convert_to_rgb(self, image):
        if len(image.shape) == 3 and image.shape[2] == 3:
            if image.dtype == np.uint8:
                if np.mean(image[:, :, 0]) > np.mean(image[:, :, 2]):
                    return cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
                else:
                    return image
            else:
                return image
        elif len(image.shape) == 2:
            return cv2.cvtColor(image, cv2.COLOR_GRAY2RGB)
        else:
            return image
    
    def draw_face_landmarks(self, image, face_landmarks):
        for landmark_type, points in face_landmarks.items():
            for point in points:
                cv2.circle(image, point, 2, (0, 255, 0), -1)
        
        return image
    
    def preprocess_image(self, image, target_size=(160, 160)):
        if len(image.shape) == 2:
            image = cv2.cvtColor(image, cv2.COLOR_GRAY2RGB)
        elif image.shape[2] == 4:
            image = cv2.cvtColor(image, cv2.COLOR_BGRA2RGB)
        elif image.shape[2] == 3:
            image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        
        image = cv2.resize(image, target_size)
        
        return image
