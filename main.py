import os
import sys
from datetime import datetime, timedelta
from typing import Optional, List, Dict

from database import DatabaseManager
from registration import RegistrationSystem
from face_recognition_system import FaceRecognitionSystem
from face_capture import FaceCapture
from config import ConfigManager, get_config
from attendance_exporter import AttendanceExporter, UserImporter

try:
    from liveness_detection import AdvancedLivenessDetector
    HAS_LIVENESS = True
except ImportError:
    HAS_LIVENESS = False


def clear_screen():
    os.system('cls' if os.name == 'nt' else 'clear')

def print_header():
    print("=" * 70)
    print("           人脸识别考勤系统 v2.0")
    print("=" * 70)
    print()

def print_main_menu():
    print("\n请选择操作:")
    print("-" * 60)
    print("【用户管理】")
    print("  1. 用户注册 - 采集人脸并注册新用户")
    print("  2. 编辑用户 - 修改用户基本信息")
    print("  3. 重新注册 - 更新已有用户的人脸特征")
    print("  4. 删除用户 - 从系统中移除用户")
    print("  5. 查看所有用户 - 显示已注册用户列表")
    print("  6. 批量导入用户 - 从文件批量导入用户信息")
    print("-" * 60)
    print("【考勤管理】")
    print("  7. 自动考勤模式 - 先签到后签退")
    print("  8. 签到模式 - 仅进行签到操作")
    print("  9. 签退模式 - 仅进行签退操作")
    print("  10. 手动补签 - 补录签到/签退记录")
    print("  11. 修改记录 - 编辑已有考勤记录")
    print("-" * 60)
    print("【查询与报表】")
    print("  12. 查看今日考勤记录")
    print("  13. 查看考勤历史记录")
    print("  14. 导出考勤报表 - 导出为Excel或CSV")
    print("  15. 查看考勤统计 - 迟到/早退/正常统计")
    print("-" * 60)
    print("【系统管理】")
    print("  16. 查看操作日志")
    print("  17. 数据库备份")
    print("  18. 数据库恢复")
    print("  19. 摄像头设置 - 切换摄像头")
    print("  20. 系统设置 - 查看/修改配置")
    print("-" * 60)
    print("0. 退出系统")
    print("-" * 60)

def parse_date(date_str: str) -> Optional[str]:
    formats = ['%Y-%m-%d', '%Y/%m/%d', '%Y%m%d']
    for fmt in formats:
        try:
            return datetime.strptime(date_str, fmt).strftime('%Y-%m-%d')
        except ValueError:
            continue
    return None

def parse_datetime(datetime_str: str) -> Optional[str]:
    formats = ['%Y-%m-%d %H:%M:%S', '%Y-%m-%d %H:%M', '%Y/%m/%d %H:%M:%S']
    for fmt in formats:
        try:
            return datetime.strptime(datetime_str, fmt).strftime('%Y-%m-%d %H:%M:%S')
        except ValueError:
            continue
    return None

def handle_registration(registration_system, config: ConfigManager):
    print("\n" + "=" * 60)
    print("用户注册")
    print("=" * 60)
    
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
    
    department = input("请输入部门 (可选): ").strip() or None
    position = input("请输入职位 (可选): ").strip() or None
    email = input("请输入邮箱 (可选): ").strip() or None
    phone = input("请输入电话 (可选): ").strip() or None
    
    db = registration_system.db_manager
    user_id = db.add_user(name, employee_id, department, position, email, phone)
    
    if not user_id:
        print("错误：创建用户失败")
        return
    
    print(f"\n用户信息已保存，用户ID: {user_id}")
    print("\n准备开始人脸采集...")
    print("请确保光线充足，面部清晰可见")
    input("按回车键开始采集...")
    
    success, message, _ = registration_system.register_user_with_preview(name, employee_id)
    
    print("\n" + "-" * 60)
    print(message)
    print("-" * 60)

def handle_edit_user(db_manager: DatabaseManager):
    print("\n" + "=" * 60)
    print("编辑用户信息")
    print("=" * 60)
    
    users = db_manager.get_all_users()
    
    if not users:
        print("系统中没有注册用户")
        return
    
    print("\n当前注册用户列表:")
    print("-" * 60)
    for i, user in enumerate(users, 1):
        dept = f", 部门: {user.get('department', '-')}" if user.get('department') else ""
        pos = f", 职位: {user.get('position', '-')}" if user.get('position') else ""
        print(f"{i}. 姓名: {user['name']}, 工号: {user['employee_id']}{dept}{pos}")
    print("-" * 60)
    
    employee_id = input("\n请输入要编辑的用户工号 (输入 'q' 取消): ").strip()
    
    if employee_id.lower() == 'q':
        print("已取消操作")
        return
    
    if not employee_id:
        print("错误：工号不能为空")
        return
    
    user = db_manager.get_user_by_employee_id(employee_id)
    if not user:
        print(f"错误：未找到工号为 {employee_id} 的用户")
        return
    
    print(f"\n当前用户信息:")
    print(f"  姓名: {user['name']}")
    print(f"  工号: {user['employee_id']}")
    print(f"  部门: {user.get('department', '-')}")
    print(f"  职位: {user.get('position', '-')}")
    print(f"  邮箱: {user.get('email', '-')}")
    print(f"  电话: {user.get('phone', '-')}")
    print(f"  状态: {user.get('status', 'active')}")
    print(f"  注册时间: {user['created_at']}")
    
    print("\n请输入新的值 (直接回车保持不变, 输入 'clear' 清空):")
    
    updates = {}
    
    new_name = input(f"姓名 [{user['name']}]: ").strip()
    if new_name:
        if new_name.lower() == 'clear':
            print("错误：姓名不能清空")
        else:
            updates['name'] = new_name
    
    new_employee_id = input(f"工号 [{user['employee_id']}]: ").strip()
    if new_employee_id:
        if new_employee_id.lower() == 'clear':
            print("错误：工号不能清空")
        else:
            updates['employee_id'] = new_employee_id
    
    for field, display_name in [('department', '部门'), ('position', '职位'), 
                                 ('email', '邮箱'), ('phone', '电话')]:
        current = user.get(field, '-')
        new_val = input(f"{display_name} [{current}]: ").strip()
        if new_val:
            if new_val.lower() == 'clear':
                updates[field] = None
            else:
                updates[field] = new_val
    
    if updates:
        confirm = input(f"\n确认更新用户信息? (y/n): ").strip().lower()
        if confirm == 'y':
            success, message = db_manager.update_user(user['id'], **updates)
            print(f"\n{message}")
        else:
            print("已取消操作")
    else:
        print("\n没有需要更新的字段")

def handle_re_registration(registration_system):
    print("\n" + "=" * 60)
    print("重新注册用户")
    print("=" * 60)
    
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
    
    print("\n" + "-" * 60)
    print(message)
    print("-" * 60)

def handle_delete_user(registration_system):
    print("\n" + "=" * 60)
    print("删除用户")
    print("=" * 60)
    
    users = registration_system.list_all_users()
    
    if not users:
        print("系统中没有注册用户")
        return
    
    print("\n当前注册用户列表:")
    print("-" * 60)
    for i, user in enumerate(users, 1):
        print(f"{i}. 姓名: {user['name']}, 工号: {user['employee_id']}")
    print("-" * 60)
    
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
    
    print("\n" + "-" * 60)
    print(message)
    print("-" * 60)

def handle_list_users(registration_system):
    print("\n" + "=" * 80)
    print("已注册用户列表")
    print("=" * 80)
    
    users = registration_system.list_all_users()
    
    if not users:
        print("\n系统中没有注册用户")
        return
    
    print(f"\n共找到 {len(users)} 个注册用户:\n")
    print("-" * 80)
    print(f"{'序号':<4} {'姓名':<12} {'工号':<12} {'部门':<12} {'职位':<10} {'状态':<8} {'注册时间':<20}")
    print("-" * 80)
    
    for i, user in enumerate(users, 1):
        dept = user.get('department', '-') or '-'
        pos = user.get('position', '-') or '-'
        status = user.get('status', 'active') or 'active'
        print(f"{i:<4} {user['name']:<12} {user['employee_id']:<12} {dept:<12} {pos:<10} {status:<8} {user['created_at']:<20}")
    
    print("-" * 80)

def handle_batch_import(db_manager: DatabaseManager):
    print("\n" + "=" * 60)
    print("批量导入用户")
    print("=" * 60)
    
    print("\n支持格式: CSV (.csv) 或 Excel (.xlsx)")
    print("文件格式: 姓名, 工号, 部门, 职位, 邮箱, 电话")
    print("前两列为必填项，其余为可选")
    
    generate = input("\n是否生成导入模板? (y/n): ").strip().lower()
    if generate == 'y':
        importer = UserImporter(db_manager)
        template_path = 'user_import_template.xlsx'
        success, message = importer.generate_import_template(template_path)
        if success:
            print(f"\n模板已生成: {message}")
        else:
            print(f"\n生成模板失败: {message}")
        return
    
    filepath = input("\n请输入导入文件路径: ").strip()
    
    if not filepath:
        print("错误：文件路径不能为空")
        return
    
    if not os.path.exists(filepath):
        print(f"错误：文件不存在: {filepath}")
        return
    
    importer = UserImporter(db_manager)
    
    if filepath.endswith('.csv'):
        has_header = input("文件是否包含表头? (y/n, 默认y): ").strip().lower() != 'n'
        success, message, results = importer.import_from_csv(filepath, has_header)
    elif filepath.endswith('.xlsx'):
        sheet_name = input("工作表名称 (留空使用默认): ").strip() or None
        has_header = input("文件是否包含表头? (y/n, 默认y): ").strip().lower() != 'n'
        success, message, results = importer.import_from_excel(filepath, sheet_name, has_header)
    else:
        print("错误：不支持的文件格式，请使用 .csv 或 .xlsx")
        return
    
    print("\n" + "-" * 60)
    print(message)
    print(f"  成功: {results.get('success', 0)}")
    print(f"  失败: {results.get('failed', 0)}")
    print(f"  跳过: {results.get('skipped', 0)}")
    
    if results.get('errors'):
        print("\n错误详情:")
        for error in results['errors'][:10]:
            print(f"  - {error}")
        if len(results['errors']) > 10:
            print(f"  ... 还有 {len(results['errors']) - 10} 条错误")
    
    print("-" * 60)

def handle_face_recognition(face_recognition_system, mode='auto'):
    mode_names = {
        'auto': '自动考勤模式',
        'check_in': '签到模式',
        'check_out': '签退模式'
    }
    
    print("\n" + "=" * 60)
    print(f"启动 {mode_names.get(mode, '识别模式')}")
    print("=" * 60)
    print("\n操作说明:")
    print("- 系统将实时识别摄像头中的人脸")
    print("- 识别成功后自动处理考勤")
    print("- 按 'q' 键退出识别模式")
    print("- 按 'r' 键刷新人脸特征库")
    print("- 按 's' 键切换摄像头")
    print("\n注意: 请确保光线充足，面部清晰可见")
    
    input("\n按回车键开始识别...")
    
    face_recognition_system.start_real_time_recognition(action=mode)
    
    print("\n" + "-" * 60)
    print("识别模式已结束")
    print("-" * 60)

def handle_manual_check(db_manager: DatabaseManager):
    print("\n" + "=" * 60)
    print("手动补签")
    print("=" * 60)
    
    print("\n请选择操作类型:")
    print("1. 补签签到")
    print("2. 补签签退")
    print("3. 取消")
    
    choice = input("\n请选择 (1-3): ").strip()
    
    if choice == '3':
        print("已取消操作")
        return
    
    if choice not in ['1', '2']:
        print("无效的选择")
        return
    
    is_check_in = choice == '1'
    action_type = "签到" if is_check_in else "签退"
    
    employee_id = input(f"\n请输入用户工号: ").strip()
    if not employee_id:
        print("错误：工号不能为空")
        return
    
    user = db_manager.get_user_by_employee_id(employee_id)
    if not user:
        print(f"错误：未找到工号为 {employee_id} 的用户")
        return
    
    print(f"\n用户: {user['name']} ({employee_id})")
    
    date_input = input(f"请输入日期 (格式: YYYY-MM-DD, 默认今天): ").strip()
    if date_input:
        date = parse_date(date_input)
        if not date:
            print("错误：日期格式无效")
            return
    else:
        date = datetime.now().strftime('%Y-%m-%d')
    
    time_input = input(f"请输入{action_type}时间 (格式: YYYY-MM-DD HH:MM:SS, 默认当前时间): ").strip()
    if time_input:
        full_datetime = parse_datetime(time_input)
        if not full_datetime:
            print("错误：时间格式无效")
            return
    else:
        full_datetime = f"{date} {datetime.now().strftime('%H:%M:%S')}"
    
    remark = input("请输入备注 (可选): ").strip() or ""
    
    confirm = input(f"\n确认补{action_type}?\n  用户: {user['name']}\n  时间: {full_datetime}\n  备注: {remark}\n\n确认? (y/n): ").strip().lower()
    
    if confirm != 'y':
        print("已取消操作")
        return
    
    if is_check_in:
        result = db_manager.check_in(user['id'], full_datetime, is_manual=True, remark=remark)
    else:
        result = db_manager.check_out(user['id'], full_datetime, is_manual=True, remark=remark)
    
    print("\n" + "-" * 60)
    if result['status'] == 'success':
        print(f"补{action_type}成功！时间: {full_datetime}")
    else:
        print(f"补{action_type}失败: {result.get('status', '未知错误')}")
    print("-" * 60)

def handle_modify_record(db_manager: DatabaseManager):
    print("\n" + "=" * 60)
    print("修改考勤记录")
    print("=" * 60)
    
    search_type = input("\n请选择查询方式:\n1. 按日期查询\n2. 按用户查询\n3. 取消\n\n请选择 (1-3): ").strip()
    
    if search_type == '3':
        print("已取消操作")
        return
    
    records = []
    
    if search_type == '1':
        date_input = input("请输入日期 (格式: YYYY-MM-DD): ").strip()
        date = parse_date(date_input)
        if not date:
            print("错误：日期格式无效")
            return
        records = db_manager.get_attendance_by_date(date)
    elif search_type == '2':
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
        print("\n未找到考勤记录")
        return
    
    print(f"\n共找到 {len(records)} 条记录:\n")
    print("-" * 80)
    print(f"{'序号':<4} {'日期':<12} {'姓名':<10} {'工号':<10} {'签到':<20} {'签退':<20} {'状态':<8}")
    print("-" * 80)
    
    for i, record in enumerate(records, 1):
        check_in = record['check_in_time'] or '-'
        check_out = record['check_out_time'] or '-'
        status_map = {'normal': '正常', 'late': '迟到', 'early_leave': '早退', 'absent': '旷工', 'leave': '请假'}
        status = status_map.get(record.get('status', 'normal'), '正常')
        print(f"{i:<4} {record['date']:<12} {record['name']:<10} {record['employee_id']:<10} {check_in:<20} {check_out:<20} {status:<8}")
    
    print("-" * 80)
    
    idx_input = input("\n请输入要修改的记录序号 (输入 'q' 取消): ").strip()
    if idx_input.lower() == 'q':
        print("已取消操作")
        return
    
    try:
        idx = int(idx_input) - 1
        if idx < 0 or idx >= len(records):
            print("错误：序号无效")
            return
    except ValueError:
        print("错误：序号无效")
        return
    
    record = records[idx]
    record_id = record['id']
    
    print(f"\n当前记录:")
    print(f"  日期: {record['date']}")
    print(f"  姓名: {record['name']}")
    print(f"  工号: {record['employee_id']}")
    print(f"  签到时间: {record['check_in_time'] or '-'}")
    print(f"  签退时间: {record['check_out_time'] or '-'}")
    status_map = {'normal': '正常', 'late': '迟到', 'early_leave': '早退', 'absent': '旷工', 'leave': '请假'}
    print(f"  状态: {status_map.get(record.get('status', 'normal'), '正常')}")
    print(f"  备注: {record.get('remark', '-') or '-'}")
    
    print("\n请输入新的值 (直接回车保持不变):")
    
    updates = {}
    
    new_check_in = input(f"签到时间 [{record['check_in_time'] or '-'}]: ").strip()
    if new_check_in:
        dt = parse_datetime(new_check_in)
        if dt:
            updates['check_in_time'] = dt
        else:
            print("警告：时间格式无效，保持原值")
    
    new_check_out = input(f"签退时间 [{record['check_out_time'] or '-'}]: ").strip()
    if new_check_out:
        dt = parse_datetime(new_check_out)
        if dt:
            updates['check_out_time'] = dt
        else:
            print("警告：时间格式无效，保持原值")
    
    print("\n状态选项:")
    print("1. 正常")
    print("2. 迟到")
    print("3. 早退")
    print("4. 旷工")
    print("5. 请假")
    print("6. 保持不变")
    
    status_choice = input("请选择状态: ").strip()
    status_map_input = {'1': 'normal', '2': 'late', '3': 'early_leave', '4': 'absent', '5': 'leave'}
    if status_choice in status_map_input:
        updates['status'] = status_map_input[status_choice]
    
    new_remark = input(f"备注 [{record.get('remark', '-') or '-'}]: ").strip()
    if new_remark:
        updates['remark'] = new_remark
    
    if updates:
        confirm = input(f"\n确认修改记录? (y/n): ").strip().lower()
        if confirm == 'y':
            success, message = db_manager.update_attendance_record(record_id, **updates)
            print(f"\n{message}")
        else:
            print("已取消操作")
    else:
        print("\n没有需要更新的字段")

def handle_today_attendance(db_manager: DatabaseManager):
    print("\n" + "=" * 80)
    print("今日考勤记录")
    print("=" * 80)
    
    today = datetime.now().strftime('%Y-%m-%d')
    
    records = db_manager.get_attendance_history(start_date=today, end_date=today)
    
    if not records:
        print(f"\n{today} 暂无考勤记录")
        return
    
    print(f"\n日期: {today}")
    print(f"共 {len(records)} 条考勤记录:\n")
    print("-" * 80)
    print(f"{'姓名':<10} {'工号':<10} {'部门':<10} {'签到':<20} {'签退':<20} {'状态':<8} {'时长':<10}")
    print("-" * 80)
    
    status_map = {'normal': '正常', 'late': '迟到', 'early_leave': '早退', 'absent': '旷工', 'leave': '请假'}
    
    for record in records:
        check_in = record['check_in_time'] or '未签到'
        check_out = record['check_out_time'] or '未签退'
        status = status_map.get(record.get('status', 'normal'), '正常')
        duration_mins = record.get('work_duration_minutes', 0) or 0
        if duration_mins > 0:
            hours = duration_mins // 60
            mins = duration_mins % 60
            duration = f"{hours}:{mins:02d}"
        else:
            duration = '-'
        dept = record.get('department', '-') or '-'
        print(f"{record['name']:<10} {record['employee_id']:<10} {dept:<10} {check_in:<20} {check_out:<20} {status:<8} {duration:<10}")
    
    print("-" * 80)

def handle_attendance_history(db_manager: DatabaseManager):
    print("\n" + "=" * 80)
    print("考勤历史记录")
    print("=" * 80)
    
    print("\n查询选项:")
    print("1. 查看所有记录")
    print("2. 按日期范围查询")
    print("3. 按用户查询")
    print("4. 按状态查询")
    print("5. 返回主菜单")
    
    choice = input("\n请选择查询方式 (1-5): ").strip()
    
    if choice == '5':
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
        
        start_date = parse_date(start_date)
        end_date = parse_date(end_date)
        
        if not start_date or not end_date:
            print("错误：日期格式无效")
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
    elif choice == '4':
        print("\n状态选项:")
        print("1. 正常")
        print("2. 迟到")
        print("3. 早退")
        print("4. 旷工")
        print("5. 请假")
        
        status_choice = input("请选择状态: ").strip()
        status_map = {'1': 'normal', '2': 'late', '3': 'early_leave', '4': 'absent', '5': 'leave'}
        
        if status_choice not in status_map:
            print("无效的选择")
            return
        
        records = db_manager.get_attendance_history(status=status_map[status_choice])
    else:
        print("无效的选择")
        return
    
    if not records:
        print("\n暂无考勤记录")
        return
    
    print(f"\n共找到 {len(records)} 条考勤记录:\n")
    print("-" * 90)
    print(f"{'日期':<12} {'姓名':<10} {'工号':<10} {'签到':<20} {'签退':<20} {'状态':<8} {'补签':<4}")
    print("-" * 90)
    
    status_map = {'normal': '正常', 'late': '迟到', 'early_leave': '早退', 'absent': '旷工', 'leave': '请假'}
    
    for record in records:
        check_in = record['check_in_time'] or '-'
        check_out = record['check_out_time'] or '-'
        status = status_map.get(record.get('status', 'normal'), '正常')
        is_manual = '是' if record.get('is_manual') else '否'
        print(f"{record['date']:<12} {record['name']:<10} {record['employee_id']:<10} {check_in:<20} {check_out:<20} {status:<8} {is_manual:<4}")
    
    print("-" * 90)

def handle_export_report(db_manager: DatabaseManager, config: ConfigManager):
    print("\n" + "=" * 60)
    print("导出考勤报表")
    print("=" * 60)
    
    print("\n导出格式:")
    print("1. Excel (.xlsx)")
    print("2. CSV (.csv)")
    
    format_choice = input("\n请选择格式 (默认1): ").strip() or '1'
    export_format = 'excel' if format_choice == '1' else 'csv'
    
    print("\n导出范围:")
    print("1. 今日考勤")
    print("2. 本月考勤")
    print("3. 自定义日期范围")
    print("4. 全部考勤记录")
    
    range_choice = input("\n请选择范围 (默认1): ").strip() or '1'
    
    exporter = AttendanceExporter(db_manager, config)
    
    if range_choice == '1':
        success, message = exporter.export_today_report(export_format=export_format)
    elif range_choice == '2':
        now = datetime.now()
        success, message = exporter.export_monthly_report(now.year, now.month, export_format=export_format)
    elif range_choice == '3':
        start_date = input("请输入开始日期 (格式: YYYY-MM-DD): ").strip()
        end_date = input("请输入结束日期 (格式: YYYY-MM-DD): ").strip()
        
        if not start_date or not end_date:
            print("错误：日期不能为空")
            return
        
        start_date = parse_date(start_date)
        end_date = parse_date(end_date)
        
        if not start_date or not end_date:
            print("错误：日期格式无效")
            return
        
        success, message = exporter.export_attendance_history(
            start_date=start_date, end_date=end_date, export_format=export_format
        )
    elif range_choice == '4':
        success, message = exporter.export_attendance_history(export_format=export_format)
    else:
        print("无效的选择")
        return
    
    print("\n" + "-" * 60)
    if success:
        print(f"导出成功！文件: {message}")
    else:
        print(f"导出失败: {message}")
    print("-" * 60)

def handle_attendance_statistics(db_manager: DatabaseManager):
    print("\n" + "=" * 60)
    print("考勤统计")
    print("=" * 60)
    
    print("\n统计范围:")
    print("1. 本月")
    print("2. 自定义日期范围")
    print("3. 全部")
    
    choice = input("\n请选择 (默认1): ").strip() or '1'
    
    start_date = None
    end_date = None
    
    if choice == '1':
        now = datetime.now()
        start_date = f"{now.year}-{now.month:02d}-01"
        if now.month == 12:
            end_date = f"{now.year + 1}-01-01"
        else:
            end_date = f"{now.year}-{now.month + 1:02d}-01"
        from datetime import datetime as dt, timedelta
        end_dt = dt.strptime(end_date, '%Y-%m-%d') - timedelta(days=1)
        end_date = end_dt.strftime('%Y-%m-%d')
    elif choice == '2':
        start_date = input("请输入开始日期 (格式: YYYY-MM-DD): ").strip()
        end_date = input("请输入结束日期 (格式: YYYY-MM-DD): ").strip()
        
        if not start_date or not end_date:
            print("错误：日期不能为空")
            return
        
        start_date = parse_date(start_date)
        end_date = parse_date(end_date)
        
        if not start_date or not end_date:
            print("错误：日期格式无效")
            return
    elif choice != '3':
        print("无效的选择")
        return
    
    stats = db_manager.get_attendance_statistics(start_date=start_date, end_date=end_date)
    
    print(f"\n统计范围: {start_date or '开始'} 至 {end_date or '现在'}")
    print("-" * 60)
    print(f"总考勤天数: {stats['total_days']}")
    print(f"正常天数: {stats['normal_days']}")
    print(f"迟到天数: {stats['late_days']}")
    print(f"早退天数: {stats['early_leave_days']}")
    print(f"旷工天数: {stats['absent_days']}")
    print(f"请假天数: {stats['leave_days']}")
    print(f"手动补签记录: {stats['manual_records']}")
    print(f"平均工作时长: {stats['average_work_hours']} 小时/天")
    print("-" * 60)
    
    if stats['total_days'] > 0:
        attendance_rate = (stats['normal_days'] + stats['leave_days']) / stats['total_days'] * 100
        print(f"出勤率: {attendance_rate:.1f}%")
        
        if stats['late_days'] + stats['early_leave_days'] + stats['absent_days'] > 0:
            print(f"\n异常统计:")
            print(f"  迟到率: {stats['late_days'] / stats['total_days'] * 100:.1f}%")
            print(f"  早退率: {stats['early_leave_days'] / stats['total_days'] * 100:.1f}%")
            print(f"  旷工率: {stats['absent_days'] / stats['total_days'] * 100:.1f}%")

def handle_operation_logs(db_manager: DatabaseManager):
    print("\n" + "=" * 80)
    print("操作日志")
    print("=" * 80)
    
    print("\n查询选项:")
    print("1. 查看最近100条日志")
    print("2. 按操作类型查询")
    print("3. 按日期范围查询")
    print("4. 返回主菜单")
    
    choice = input("\n请选择 (1-4): ").strip()
    
    if choice == '4':
        return
    
    logs = []
    
    if choice == '1':
        logs = db_manager.get_operation_logs(limit=100)
    elif choice == '2':
        print("\n操作类型:")
        print("1. 用户注册")
        print("2. 用户更新")
        print("3. 用户删除")
        print("4. 签到")
        print("5. 签退")
        print("6. 手动补签")
        print("7. 记录修改")
        print("8. 数据库备份/恢复")
        print("9. 数据导出/导入")
        
        type_choice = input("\n请选择类型: ").strip()
        action_map = {
            '1': 'USER_REGISTER',
            '2': 'USER_UPDATE',
            '3': 'USER_DELETE',
            '4': 'CHECK_IN',
            '5': 'CHECK_OUT',
            '6': 'MANUAL_CHECK_IN',
            '7': 'UPDATE_RECORD',
            '8': 'DATABASE_BACKUP',
            '9': 'DATA_EXPORT'
        }
        
        if type_choice not in action_map:
            print("无效的选择")
            return
        
        logs = db_manager.get_operation_logs(action=action_map[type_choice], limit=100)
    elif choice == '3':
        start_date = input("请输入开始日期 (格式: YYYY-MM-DD): ").strip()
        end_date = input("请输入结束日期 (格式: YYYY-MM-DD): ").strip()
        
        if not start_date or not end_date:
            print("错误：日期不能为空")
            return
        
        start_date = parse_date(start_date)
        end_date = parse_date(end_date)
        
        if not start_date or not end_date:
            print("错误：日期格式无效")
            return
        
        logs = db_manager.get_operation_logs(start_date=start_date, end_date=end_date, limit=200)
    else:
        print("无效的选择")
        return
    
    if not logs:
        print("\n暂无操作日志")
        return
    
    print(f"\n共找到 {len(logs)} 条日志:\n")
    print("-" * 100)
    print(f"{'时间':<20} {'级别':<8} {'操作':<20} {'用户':<10} {'描述'}")
    print("-" * 100)
    
    level_map = {'DEBUG': '调试', 'INFO': '信息', 'WARNING': '警告', 'ERROR': '错误'}
    
    for log in logs:
        time_str = log['created_at'][:19] if log['created_at'] else '-'
        level = level_map.get(log.get('level', 'INFO'), '信息')
        action = log.get('action', '-')[:18]
        user = log.get('user_name', '-') or log.get('employee_id', '-') or '-'
        user = str(user)[:8]
        desc = log.get('description', '-')[:40]
        print(f"{time_str:<20} {level:<8} {action:<20} {user:<10} {desc}")
    
    print("-" * 100)

def handle_database_backup(db_manager: DatabaseManager):
    print("\n" + "=" * 60)
    print("数据库备份")
    print("=" * 60)
    
    print("\n1. 创建新备份")
    print("2. 查看备份列表")
    print("3. 取消")
    
    choice = input("\n请选择 (1-3): ").strip()
    
    if choice == '3':
        print("已取消操作")
        return
    
    if choice == '1':
        custom_path = input("请输入备份文件路径 (留空使用默认): ").strip()
        
        if custom_path:
            success, message = db_manager.backup_database(custom_path)
        else:
            success, message = db_manager.backup_database()
        
        print("\n" + "-" * 60)
        if success:
            print(f"备份成功！文件: {message}")
        else:
            print(f"备份失败: {message}")
        print("-" * 60)
    elif choice == '2':
        backups = db_manager.list_backups()
        
        if not backups:
            print("\n暂无备份文件")
            return
        
        print(f"\n共找到 {len(backups)} 个备份:\n")
        print("-" * 80)
        print(f"{'序号':<4} {'文件名':<40} {'大小(MB)':<10} {'创建时间':<20}")
        print("-" * 80)
        
        for i, backup in enumerate(backups, 1):
            print(f"{i:<4} {backup['filename']:<40} {backup['size_mb']:<10} {backup['created_time']:<20}")
        
        print("-" * 80)
    else:
        print("无效的选择")

def handle_database_restore(db_manager: DatabaseManager):
    print("\n" + "=" * 60)
    print("数据库恢复")
    print("=" * 60)
    
    print("警告：恢复数据库将覆盖当前所有数据！")
    
    confirm = input("\n确认继续? (y/n): ").strip().lower()
    if confirm != 'y':
        print("已取消操作")
        return
    
    backups = db_manager.list_backups()
    
    if backups:
        print(f"\n找到 {len(backups)} 个备份文件:")
        for i, backup in enumerate(backups, 1):
            print(f"  {i}. {backup['filename']} ({backup['size_mb']} MB, {backup['created_time']})")
        
        print(f"  {len(backups) + 1}. 自定义路径")
        
        choice = input("\n请选择 (输入序号): ").strip()
        
        try:
            idx = int(choice) - 1
            if 0 <= idx < len(backups):
                backup_path = backups[idx]['filepath']
            elif idx == len(backups):
                backup_path = input("请输入备份文件路径: ").strip()
                if not backup_path or not os.path.exists(backup_path):
                    print("错误：文件路径无效")
                    return
            else:
                print("无效的选择")
                return
        except ValueError:
            print("无效的选择")
            return
    else:
        backup_path = input("请输入备份文件路径: ").strip()
        if not backup_path or not os.path.exists(backup_path):
            print("错误：文件路径无效")
            return
    
    confirm = input(f"\n确认从 {backup_path} 恢复数据库?\n这将覆盖当前所有数据！ (yes/no): ").strip().lower()
    
    if confirm != 'yes':
        print("已取消操作")
        return
    
    success, message = db_manager.restore_database(backup_path)
    
    print("\n" + "-" * 60)
    if success:
        print("恢复成功！")
    else:
        print(f"恢复失败: {message}")
    print("-" * 60)

def handle_camera_settings(face_capture: FaceCapture):
    print("\n" + "=" * 60)
    print("摄像头设置")
    print("=" * 60)
    
    available_cameras = face_capture.get_available_cameras()
    current_info = face_capture.get_current_camera_info()
    
    print(f"\n当前摄像头: {current_info['index']}")
    print(f"摄像头状态: {'已打开' if current_info['is_open'] else '已关闭'}")
    
    if available_cameras:
        print(f"\n可用摄像头 ({len(available_cameras)} 个):")
        for idx, name in available_cameras.items():
            marker = " [当前]" if idx == current_info['index'] else ""
            print(f"  {idx}. {name}{marker}")
        
        switch = input("\n是否切换摄像头? (输入摄像头序号, 或 'q' 取消): ").strip()
        
        if switch.lower() == 'q':
            print("已取消操作")
            return
        
        try:
            new_index = int(switch)
            if new_index in available_cameras:
                success, message = face_capture.switch_camera(new_index)
                print(f"\n{message}")
            else:
                print("错误：无效的摄像头序号")
        except ValueError:
            print("错误：无效的输入")
    else:
        print("\n未检测到可用摄像头")

def handle_system_settings(config: ConfigManager):
    print("\n" + "=" * 60)
    print("系统设置")
    print("=" * 60)
    
    print("\n当前设置:")
    print("-" * 60)
    
    print("\n【考勤规则】")
    print(f"  上班时间: {config.get_work_start_time().strftime('%H:%M')}")
    print(f"  下班时间: {config.get_work_end_time().strftime('%H:%M')}")
    print(f"  迟到阈值: {config.getint('ATTENDANCE', 'late_threshold_minutes', 30)} 分钟")
    print(f"  早退阈值: {config.getint('ATTENDANCE', 'early_leave_threshold_minutes', 30)} 分钟")
    print(f"  工作日: {config.get_work_days()} (1=周一, 5=周五)")
    
    print("\n【识别设置】")
    print(f"  识别阈值: {config.getfloat('DEFAULT', 'recognition_tolerance', 0.6)}")
    print(f"  识别冷却: {config.getint('DEFAULT', 'recognition_cooldown', 3)} 秒")
    print(f"  人脸样本数: {config.getint('DEFAULT', 'num_face_samples', 5)}")
    
    print("\n【摄像头设置】")
    print(f"  默认摄像头: {config.getint('DEFAULT', 'camera_index', 0)}")
    print(f"  分辨率: {config.getint('DEFAULT', 'frame_width', 640)}x{config.getint('DEFAULT', 'frame_height', 480)}")
    
    print("\n【安全设置】")
    print(f"  活体检测: {'启用' if config.getboolean('SECURITY', 'enable_liveness_detection', False) else '禁用'}")
    
    print("-" * 60)
    
    modify = input("\n是否修改设置? (y/n): ").strip().lower()
    
    if modify != 'y':
        print("已取消操作")
        return
    
    print("\n请输入新的值 (直接回车保持不变):")
    
    new_work_start = input(f"上班时间 [{config.get_work_start_time().strftime('%H:%M')}]: ").strip()
    if new_work_start:
        config.set('ATTENDANCE', 'work_start_time', new_work_start)
    
    new_work_end = input(f"下班时间 [{config.get_work_end_time().strftime('%H:%M')}]: ").strip()
    if new_work_end:
        config.set('ATTENDANCE', 'work_end_time', new_work_end)
    
    new_late_threshold = input(f"迟到阈值(分钟) [{config.getint('ATTENDANCE', 'late_threshold_minutes', 30)}]: ").strip()
    if new_late_threshold:
        config.set('ATTENDANCE', 'late_threshold_minutes', new_late_threshold)
    
    new_tolerance = input(f"识别阈值 [{config.getfloat('DEFAULT', 'recognition_tolerance', 0.6)}]: ").strip()
    if new_tolerance:
        config.set('DEFAULT', 'recognition_tolerance', new_tolerance)
    
    new_camera = input(f"默认摄像头 [{config.getint('DEFAULT', 'camera_index', 0)}]: ").strip()
    if new_camera:
        config.set('DEFAULT', 'camera_index', new_camera)
    
    config.save_config()
    print("\n设置已保存！")

def main():
    config = get_config()
    db_manager = DatabaseManager(db_path=config.get('DEFAULT', 'db_path', 'attendance_system.db'))
    registration_system = RegistrationSystem(db_manager=db_manager)
    
    camera_index = config.getint('DEFAULT', 'camera_index', 0)
    face_capture = FaceCapture(
        camera_index=camera_index,
        resize_width=config.getint('DEFAULT', 'frame_width', 640),
        resize_height=config.getint('DEFAULT', 'frame_height', 480)
    )
    
    face_recognition_system = FaceRecognitionSystem(
        db_manager=db_manager,
        face_capture=face_capture,
        tolerance=config.getfloat('DEFAULT', 'recognition_tolerance', 0.6),
        recognition_cooldown=config.getint('DEFAULT', 'recognition_cooldown', 3)
    )
    
    while True:
        clear_screen()
        print_header()
        print_main_menu()
        
        choice = input("\n请输入选项 (0-20): ").strip()
        
        if choice == '0':
            print("\n感谢使用人脸识别考勤系统！")
            print("再见！")
            break
        
        elif choice == '1':
            handle_registration(registration_system, config)
            face_recognition_system.refresh_known_features()
        
        elif choice == '2':
            handle_edit_user(db_manager)
        
        elif choice == '3':
            handle_re_registration(registration_system)
            face_recognition_system.refresh_known_features()
        
        elif choice == '4':
            handle_delete_user(registration_system)
            face_recognition_system.refresh_known_features()
        
        elif choice == '5':
            handle_list_users(registration_system)
        
        elif choice == '6':
            handle_batch_import(db_manager)
        
        elif choice == '7':
            handle_face_recognition(face_recognition_system, mode='auto')
        
        elif choice == '8':
            handle_face_recognition(face_recognition_system, mode='check_in')
        
        elif choice == '9':
            handle_face_recognition(face_recognition_system, mode='check_out')
        
        elif choice == '10':
            handle_manual_check(db_manager)
        
        elif choice == '11':
            handle_modify_record(db_manager)
        
        elif choice == '12':
            handle_today_attendance(db_manager)
        
        elif choice == '13':
            handle_attendance_history(db_manager)
        
        elif choice == '14':
            handle_export_report(db_manager, config)
        
        elif choice == '15':
            handle_attendance_statistics(db_manager)
        
        elif choice == '16':
            handle_operation_logs(db_manager)
        
        elif choice == '17':
            handle_database_backup(db_manager)
        
        elif choice == '18':
            handle_database_restore(db_manager)
        
        elif choice == '19':
            handle_camera_settings(face_capture)
        
        elif choice == '20':
            handle_system_settings(config)
        
        else:
            print("\n无效的选项，请重新选择")
        
        input("\n按回车键继续...")

if __name__ == "__main__":
    main()
