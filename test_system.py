#!/usr/bin/env python3
"""
人脸识别考勤系统 - 基本功能测试脚本
"""

import sys
import os
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def test_database_module():
    print("=" * 50)
    print("测试数据库模块 (database.py)")
    print("=" * 50)
    
    try:
        from database import DatabaseManager
        
        test_db = 'test_attendance.db'
        if os.path.exists(test_db):
            os.remove(test_db)
        
        db = DatabaseManager(db_path=test_db)
        print("[OK] 数据库初始化成功")
        
        user_id = db.add_user("测试用户", "TEST001")
        if user_id:
            print(f"[OK] 用户添加成功，用户ID: {user_id}")
        else:
            print("[FAIL] 用户添加失败")
            return False
        
        user = db.get_user_by_employee_id("TEST001")
        if user:
            print(f"[OK] 用户查询成功: {user['name']} (工号: {user['employee_id']})")
        else:
            print("[FAIL] 用户查询失败")
            return False
        
        import numpy as np
        test_feature = np.random.rand(128).tolist()
        feature_id = db.add_face_feature(user_id, test_feature, 0)
        if feature_id:
            print(f"[OK] 人脸特征添加成功，特征ID: {feature_id}")
        else:
            print("[FAIL] 人脸特征添加失败")
            return False
        
        features = db.get_all_face_features()
        if features:
            print(f"[OK] 人脸特征查询成功，共 {len(features)} 条特征")
        else:
            print("[FAIL] 人脸特征查询失败")
            return False
        
        check_in_result = db.check_in(user_id)
        if check_in_result['status'] == 'success':
            print(f"[OK] 签到成功: {check_in_result['record']['check_in_time']}")
        else:
            print(f"[FAIL] 签到失败: {check_in_result['status']}")
            return False
        
        check_out_result = db.check_out(user_id)
        if check_out_result['status'] == 'success':
            print(f"[OK] 签退成功: {check_out_result['record']['check_out_time']}")
        else:
            print(f"[FAIL] 签退失败: {check_out_result['status']}")
            return False
        
        today_attendance = db.get_today_attendance(user_id)
        if today_attendance:
            print(f"[OK] 今日考勤查询成功: 签到 - {today_attendance['check_in_time']}, 签退 - {today_attendance['check_out_time']}")
        else:
            print("[FAIL] 今日考勤查询失败")
            return False
        
        history = db.get_attendance_history(user_id=user_id)
        if history:
            print(f"[OK] 考勤历史查询成功，共 {len(history)} 条记录")
        else:
            print("[FAIL] 考勤历史查询失败")
            return False
        
        all_users = db.get_all_users()
        if all_users:
            print(f"[OK] 所有用户查询成功，共 {len(all_users)} 个用户")
        else:
            print("[FAIL] 所有用户查询失败")
            return False
        
        delete_success = db.delete_user(user_id)
        if delete_success:
            print("[OK] 用户删除成功")
        else:
            print("[FAIL] 用户删除失败")
            return False
        
        if os.path.exists(test_db):
            os.remove(test_db)
        
        print("\n[OK] 数据库模块所有测试通过！")
        return True
        
    except Exception as e:
        print(f"\n[FAIL] 数据库模块测试失败: {e}")
        import traceback
        traceback.print_exc()
        if os.path.exists(test_db):
            try:
                os.remove(test_db)
            except:
                pass
        return False

def test_module_imports():
    print("\n" + "=" * 50)
    print("测试模块导入")
    print("=" * 50)
    
    modules_to_test = [
        ('database', 'DatabaseManager'),
        ('face_capture', 'FaceCapture'),
        ('face_feature_extractor', 'FaceFeatureExtractor'),
        ('registration', 'RegistrationSystem'),
        ('face_recognition_system', 'FaceRecognitionSystem'),
    ]
    
    all_success = True
    
    for module_name, class_name in modules_to_test:
        try:
            module = __import__(module_name)
            if hasattr(module, class_name):
                print(f"[OK] 成功导入 {module_name}.{class_name}")
            else:
                print(f"[FAIL] 模块 {module_name} 中未找到类 {class_name}")
                all_success = False
        except ImportError as e:
            print(f"[FAIL] 导入模块 {module_name} 失败: {e}")
            all_success = False
        except Exception as e:
            print(f"[FAIL] 测试模块 {module_name} 时出错: {e}")
            all_success = False
    
    if all_success:
        print("\n[OK] 所有模块导入测试通过！")
    else:
        print("\n[FAIL] 部分模块导入失败")
    
    return all_success

def test_requirements():
    print("\n" + "=" * 50)
    print("检查依赖库")
    print("=" * 50)
    
    required_packages = [
        ('cv2', 'opencv-python'),
        ('numpy', 'numpy'),
        ('PIL', 'Pillow'),
    ]
    
    optional_packages = [
        ('face_recognition', 'face_recognition'),
    ]
    
    print("\n必需依赖:")
    all_required = True
    for import_name, package_name in required_packages:
        try:
            __import__(import_name)
            print(f"[OK] {package_name} 已安装")
        except ImportError:
            print(f"[FAIL] {package_name} 未安装")
            all_required = False
    
    print("\n可选依赖 (用于人脸识别):")
    all_optional = True
    for import_name, package_name in optional_packages:
        try:
            __import__(import_name)
            print(f"[OK] {package_name} 已安装")
        except ImportError:
            print(f"[WARN] {package_name} 未安装 (需要手动安装)")
            all_optional = False
    
    if not all_optional:
        print("\n提示: face_recognition 库需要先安装 dlib 库。")
        print("在 Windows 上，可以使用以下命令安装:")
        print("  pip install dlib")
        print("  pip install face_recognition")
    
    return all_required, all_optional

def main():
    print("\n" + "=" * 60)
    print("      人脸识别考勤系统 - 功能测试")
    print("=" * 60)
    
    test_results = {}
    
    test_results['imports'] = test_module_imports()
    
    test_results['database'] = test_database_module()
    
    required_ok, optional_ok = test_requirements()
    test_results['required_deps'] = required_ok
    test_results['optional_deps'] = optional_ok
    
    print("\n" + "=" * 60)
    print("                  测试结果汇总")
    print("=" * 60)
    
    print(f"\n模块导入测试: {'[OK] 通过' if test_results['imports'] else '[FAIL] 失败'}")
    print(f"数据库模块测试: {'[OK] 通过' if test_results['database'] else '[FAIL] 失败'}")
    print(f"必需依赖检查: {'[OK] 通过' if test_results['required_deps'] else '[FAIL] 失败'}")
    print(f"可选依赖检查: {'[OK] 通过' if test_results['optional_deps'] else '[WARN] 部分缺失'}")
    
    all_pass = (
        test_results['imports'] and 
        test_results['database'] and 
        test_results['required_deps']
    )
    
    if all_pass:
        print("\n" + "=" * 60)
        print("[OK] 所有核心测试通过！系统基本功能正常。")
        print("=" * 60)
        print("\n使用说明:")
        print("1. 安装所有依赖: pip install -r requirements.txt")
        print("2. 运行主程序: python main.py")
        print("3. 按照菜单提示进行用户注册和人脸识别考勤")
        print("\n注意事项:")
        print("- 首次使用需要先注册用户（采集人脸图像）")
        print("- 确保摄像头正常工作")
        print("- 确保光线充足，面部清晰可见")
    else:
        print("\n" + "=" * 60)
        print("[FAIL] 部分测试失败，请检查上述错误信息。")
        print("=" * 60)
    
    return all_pass

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
