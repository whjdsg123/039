import os
import sys
from datetime import datetime

from database import DatabaseManager
from registration import RegistrationSystem
from face_recognition_system import FaceRecognitionSystem

def clear_screen():
    os.system('cls' if os.name == 'nt' else 'clear')

def print_header():
    print("=" * 60)
    print("           人脸识别考勤系统 v1.0")
    print("=" * 60)
    print()

def print_menu():
    print("\n请选择操作:")
    print("-" * 40)
    print("1. 用户注册 - 采集人脸并注册新用户")
    print("2. 重新注册 - 更新已有用户的人脸特征")
    print("3. 删除用户 - 从系统中移除用户")
    print("4. 查看所有用户 - 显示已注册用户列表")
    print("-" * 40)
    print("5. 自动考勤模式 - 先签到后签退")
    print("6. 签到模式 - 仅进行签到操作")
    print("7. 签退模式 - 仅进行签退操作")
    print("-" * 40)
    print("8. 查看今日考勤记录")
    print("9. 查看考勤历史记录")
    print("-" * 40)
    print("0. 退出系统")
    print("-" * 40)

def handle_registration(registration_system):
    print("\n" + "=" * 40)
    print("用户注册")
    print("=" * 40)
    
    name = input("请输入用户姓名: ").strip()
    if not name:
        print("错误：姓名不能为空")
        return
    
    employee_id = input("请输入用户工号: ").strip()
    if not employee_id:
        print("错误：工号不能为空")
        return
    
    if registration_system.check_employee_id_exists(employee_id):
        print(f"错误：工号 {employee_id} 已存在")
        return
    
    print("\n准备开始人脸采集...")
    print("请确保光线充足，面部清晰可见")
    input("按回车键开始采集...")
    
    success, message, user_id = registration_system.register_user_with_preview(name, employee_id)
    
    print("\n" + "-" * 40)
    print(message)
    print("-" * 40)
    
    if success:
        print(f"用户ID: {user_id}")
        print(f"姓名: {name}")
        print(f"工号: {employee_id}")
    else:
        print("注册失败，请重试")

def handle_re_registration(registration_system):
    print("\n" + "=" * 40)
    print("重新注册用户")
    print("=" * 40)
    
    employee_id = input("请输入要重新注册的用户工号: ").strip()
    if not employee_id:
        print("错误：工号不能为空")
        return
    
    user_info = registration_system.get_user_info(employee_id)
    if not user_info:
        print(f"错误：未找到工号为 {employee_id} 的用户")
        return
    
    print(f"\n当前用户信息:")
    print(f"  姓名: {user_info['name']}")
    print(f"  工号: {user_info['employee_id']}")
    print(f"  注册时间: {user_info['created_at']}")
    
    change_name = input("\n是否修改姓名? (y/n): ").strip().lower()
    new_name = None
    
    if change_name == 'y':
        new_name = input("请输入新姓名: ").strip()
        if not new_name:
            print("错误：姓名不能为空")
            return
    
    print("\n准备开始重新采集人脸...")
    print("请确保光线充足，面部清晰可见")
    input("按回车键开始采集...")
    
    success, message, user_id = registration_system.re_register_user(employee_id, new_name)
    
    print("\n" + "-" * 40)
    print(message)
    print("-" * 40)

def handle_delete_user(registration_system):
    print("\n" + "=" * 40)
    print("删除用户")
    print("=" * 40)
    
    users = registration_system.list_all_users()
    
    if not users:
        print("系统中没有注册用户")
        return
    
    print("\n当前注册用户列表:")
    print("-" * 40)
    for i, user in enumerate(users, 1):
        print(f"{i}. 姓名: {user['name']}, 工号: {user['employee_id']}")
    print("-" * 40)
    
    employee_id = input("\n请输入要删除的用户工号 (输入 'q' 取消): ").strip()
    
    if employee_id.lower() == 'q':
        print("已取消删除操作")
        return
    
    if not employee_id:
        print("错误：工号不能为空")
        return
    
    confirm = input(f"确认要删除工号为 {employee_id} 的用户吗? (y/n): ").strip().lower()
    
    if confirm != 'y':
        print("已取消删除操作")
        return
    
    success, message = registration_system.delete_user(employee_id)
    
    print("\n" + "-" * 40)
    print(message)
    print("-" * 40)

def handle_list_users(registration_system):
    print("\n" + "=" * 60)
    print("已注册用户列表")
    print("=" * 60)
    
    users = registration_system.list_all_users()
    
    if not users:
        print("\n系统中没有注册用户")
        return
    
    print(f"\n共找到 {len(users)} 个注册用户:\n")
    print("-" * 60)
    print(f"{'序号':<4} {'姓名':<15} {'工号':<15} {'注册时间':<25}")
    print("-" * 60)
    
    for i, user in enumerate(users, 1):
        print(f"{i:<4} {user['name']:<15} {user['employee_id']:<15} {user['created_at']:<25}")
    
    print("-" * 60)

def handle_face_recognition(face_recognition_system, mode='auto'):
    mode_names = {
        'auto': '自动考勤模式',
        'check_in': '签到模式',
        'check_out': '签退模式'
    }
    
    print("\n" + "=" * 40)
    print(f"启动 {mode_names.get(mode, '识别模式')}")
    print("=" * 40)
    print("\n操作说明:")
    print("- 系统将实时识别摄像头中的人脸")
    print("- 识别成功后自动处理考勤")
    print("- 按 'q' 键退出识别模式")
    print("- 按 'r' 键刷新人脸特征库")
    print("\n注意: 请确保光线充足，面部清晰可见")
    
    input("\n按回车键开始识别...")
    
    face_recognition_system.start_real_time_recognition(action=mode)
    
    print("\n" + "-" * 40)
    print("识别模式已结束")
    print("-" * 40)

def handle_today_attendance(db_manager):
    print("\n" + "=" * 60)
    print("今日考勤记录")
    print("=" * 60)
    
    today = datetime.now().strftime('%Y-%m-%d')
    
    records = db_manager.get_attendance_history(start_date=today, end_date=today)
    
    if not records:
        print(f"\n{today} 暂无考勤记录")
        return
    
    print(f"\n日期: {today}")
    print(f"共 {len(records)} 条考勤记录:\n")
    print("-" * 60)
    print(f"{'姓名':<12} {'工号':<12} {'签到时间':<20} {'签退时间':<20}")
    print("-" * 60)
    
    for record in records:
        check_in = record['check_in_time'] if record['check_in_time'] else '未签到'
        check_out = record['check_out_time'] if record['check_out_time'] else '未签退'
        print(f"{record['name']:<12} {record['employee_id']:<12} {check_in:<20} {check_out:<20}")
    
    print("-" * 60)

def handle_attendance_history(db_manager):
    print("\n" + "=" * 60)
    print("考勤历史记录")
    print("=" * 60)
    
    print("\n查询选项:")
    print("1. 查看所有记录")
    print("2. 按日期范围查询")
    print("3. 按用户查询")
    print("4. 返回主菜单")
    
    choice = input("\n请选择查询方式 (1-4): ").strip()
    
    if choice == '4':
        return
    
    records = []
    
    if choice == '1':
        records = db_manager.get_attendance_history()
    elif choice == '2':
        start_date = input("请输入开始日期 (格式: YYYY-MM-DD): ").strip()
        end_date = input("请输入结束日期 (格式: YYYY-MM-DD): ").strip()
        
        if not start_date or not end_date:
            print("错误：日期不能为空")
            return
        
        records = db_manager.get_attendance_history(start_date=start_date, end_date=end_date)
    elif choice == '3':
        employee_id = input("请输入用户工号: ").strip()
        
        if not employee_id:
            print("错误：工号不能为空")
            return
        
        user = db_manager.get_user_by_employee_id(employee_id)
        if not user:
            print(f"错误：未找到工号为 {employee_id} 的用户")
            return
        
        records = db_manager.get_attendance_history(user_id=user['id'])
    else:
        print("无效的选择")
        return
    
    if not records:
        print("\n暂无考勤记录")
        return
    
    print(f"\n共找到 {len(records)} 条考勤记录:\n")
    print("-" * 80)
    print(f"{'日期':<12} {'姓名':<10} {'工号':<10} {'签到时间':<20} {'签退时间':<20}")
    print("-" * 80)
    
    for record in records:
        check_in = record['check_in_time'] if record['check_in_time'] else '未签到'
        check_out = record['check_out_time'] if record['check_out_time'] else '未签退'
        print(f"{record['date']:<12} {record['name']:<10} {record['employee_id']:<10} {check_in:<20} {check_out:<20}")
    
    print("-" * 80)

def main():
    db_manager = DatabaseManager()
    registration_system = RegistrationSystem(db_manager=db_manager)
    face_recognition_system = FaceRecognitionSystem(db_manager=db_manager)
    
    while True:
        clear_screen()
        print_header()
        print_menu()
        
        choice = input("\n请输入选项 (0-9): ").strip()
        
        if choice == '0':
            print("\n感谢使用人脸识别考勤系统！")
            print("再见！")
            break
        
        elif choice == '1':
            handle_registration(registration_system)
            face_recognition_system.refresh_known_features()
        
        elif choice == '2':
            handle_re_registration(registration_system)
            face_recognition_system.refresh_known_features()
        
        elif choice == '3':
            handle_delete_user(registration_system)
            face_recognition_system.refresh_known_features()
        
        elif choice == '4':
            handle_list_users(registration_system)
        
        elif choice == '5':
            handle_face_recognition(face_recognition_system, mode='auto')
        
        elif choice == '6':
            handle_face_recognition(face_recognition_system, mode='check_in')
        
        elif choice == '7':
            handle_face_recognition(face_recognition_system, mode='check_out')
        
        elif choice == '8':
            handle_today_attendance(db_manager)
        
        elif choice == '9':
            handle_attendance_history(db_manager)
        
        else:
            print("\n无效的选项，请重新选择")
        
        input("\n按回车键继续...")

if __name__ == "__main__":
    main()
