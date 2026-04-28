import os
import csv
import json
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional, Tuple

try:
    import openpyxl
    from openpyxl.styles import Font, Alignment, Border, Side, PatternFill
    from openpyxl.utils.dataframe import dataframe_to_rows
    HAS_OPENPYXL = True
except ImportError:
    HAS_OPENPYXL = False

from database import DatabaseManager
from config import ConfigManager, get_config

class AttendanceExporter:
    def __init__(self, db_manager: Optional[DatabaseManager] = None, 
                 config: Optional[ConfigManager] = None):
        self.db = db_manager if db_manager else DatabaseManager()
        self.config = config if config else get_config()
        
        export_path = self.config.get('EXPORT', 'export_path', 'exports')
        self.export_dir = export_path
        if not os.path.exists(self.export_dir):
            os.makedirs(self.export_dir)
    
    def _format_work_duration(self, minutes: int) -> str:
        if minutes <= 0:
            return '--:--'
        hours = minutes // 60
        mins = minutes % 60
        return f'{hours}:{mins:02d}'
    
    def _get_status_text(self, status: str) -> str:
        status_map = {
            'normal': '正常',
            'late': '迟到',
            'early_leave': '早退',
            'absent': '旷工',
            'leave': '请假'
        }
        return status_map.get(status, status)
    
    def export_to_csv(self, records: List[Dict], filename: Optional[str] = None) -> Tuple[bool, str]:
        if not records:
            return False, '没有可导出的数据'
        
        if not filename:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f'attendance_{timestamp}.csv'
        
        filepath = os.path.join(self.export_dir, filename)
        
        try:
            with open(filepath, 'w', newline='', encoding='utf-8-sig') as f:
                if records:
                    fieldnames = list(records[0].keys())
                    writer = csv.DictWriter(f, fieldnames=fieldnames)
                    writer.writeheader()
                    writer.writerows(records)
            
            return True, filepath
        except Exception as e:
            return False, str(e)
    
    def export_to_excel(self, records: List[Dict], filename: Optional[str] = None,
                         title: str = '考勤报表') -> Tuple[bool, str]:
        if not HAS_OPENPYXL:
            return False, '请安装openpyxl库: pip install openpyxl'
        
        if not records:
            return False, '没有可导出的数据'
        
        if not filename:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f'attendance_{timestamp}.xlsx'
        
        filepath = os.path.join(self.export_dir, filename)
        
        try:
            wb = openpyxl.Workbook()
            ws = wb.active
            ws.title = title
            
            header_font = Font(bold=True, size=11)
            header_fill = PatternFill(start_color='4472C4', end_color='4472C4', fill_type='solid')
            header_font_white = Font(bold=True, size=11, color='FFFFFF')
            thin_border = Border(
                left=Side(style='thin'),
                right=Side(style='thin'),
                top=Side(style='thin'),
                bottom=Side(style='thin')
            )
            center_align = Alignment(horizontal='center', vertical='center')
            
            if records:
                first_record = records[0]
                field_display = {
                    'id': 'ID',
                    'user_id': '用户ID',
                    'name': '姓名',
                    'employee_id': '工号',
                    'department': '部门',
                    'date': '日期',
                    'check_in_time': '签到时间',
                    'check_out_time': '签退时间',
                    'work_duration_minutes': '工作时长',
                    'status': '状态',
                    'is_manual': '是否补签',
                    'remark': '备注'
                }
                
                cols = list(first_record.keys())
                display_cols = [field_display.get(c, c) for c in cols]
                
                for col_idx, header in enumerate(display_cols, 1):
                    cell = ws.cell(row=1, column=col_idx, value=header)
                    cell.font = header_font_white
                    cell.fill = header_fill
                    cell.alignment = center_align
                    cell.border = thin_border
                
                for row_idx, record in enumerate(records, 2):
                    for col_idx, key in enumerate(cols, 1):
                        value = record.get(key, '')
                        
                        if key == 'work_duration_minutes':
                            value = self._format_work_duration(value if value else 0)
                        elif key == 'status':
                            value = self._get_status_text(value)
                        elif key == 'is_manual':
                            value = '是' if value else '否'
                        
                        cell = ws.cell(row=row_idx, column=col_idx, value=value)
                        cell.alignment = center_align
                        cell.border = thin_border
                        
                        if key == 'status':
                            if record.get(key) == 'late':
                                cell.font = Font(color='FF0000')
                            elif record.get(key) == 'early_leave':
                                cell.font = Font(color='FF6600')
                            elif record.get(key) == 'absent':
                                cell.font = Font(color='FF0000', bold=True)
                
                for col_idx in range(1, len(cols) + 1):
                    ws.column_dimensions[openpyxl.utils.get_column_letter(col_idx)].width = 15
                
                ws.row_dimensions[1].height = 25
                
                summary_row = len(records) + 3
                stats = self._calculate_statistics(records)
                
                ws.cell(row=summary_row, column=1, value='统计信息:').font = Font(bold=True)
                ws.cell(row=summary_row + 1, column=1, value='总天数:')
                ws.cell(row=summary_row + 1, column=2, value=stats['total_days'])
                ws.cell(row=summary_row + 2, column=1, value='正常天数:')
                ws.cell(row=summary_row + 2, column=2, value=stats['normal_days'])
                ws.cell(row=summary_row + 3, column=1, value='迟到天数:')
                ws.cell(row=summary_row + 3, column=2, value=stats['late_days'])
                ws.cell(row=summary_row + 4, column=1, value='早退天数:')
                ws.cell(row=summary_row + 4, column=2, value=stats['early_leave_days'])
                ws.cell(row=summary_row + 5, column=1, value='旷工天数:')
                ws.cell(row=summary_row + 5, column=2, value=stats['absent_days'])
                ws.cell(row=summary_row + 6, column=1, value='平均工作时长:')
                ws.cell(row=summary_row + 6, column=2, value=f"{stats['average_work_hours']} 小时")
            
            wb.save(filepath)
            return True, filepath
        except Exception as e:
            return False, str(e)
    
    def _calculate_statistics(self, records: List[Dict]) -> Dict:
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
            if status == 'normal':
                stats['normal_days'] += 1
            elif status == 'late':
                stats['late_days'] += 1
            elif status == 'early_leave':
                stats['early_leave_days'] += 1
            elif status == 'absent':
                stats['absent_days'] += 1
            elif status == 'leave':
                stats['leave_days'] += 1
            
            if record.get('work_duration_minutes'):
                stats['total_work_minutes'] += record['work_duration_minutes']
            
            if record.get('is_manual'):
                stats['manual_records'] += 1
        
        stats['average_work_hours'] = round(stats['total_work_minutes'] / 60 / stats['total_days'], 2) if stats['total_days'] > 0 else 0
        
        return stats
    
    def export_attendance_history(self, user_id: Optional[int] = None,
                                    start_date: Optional[str] = None,
                                    end_date: Optional[str] = None,
                                    status: Optional[str] = None,
                                    export_format: str = 'excel') -> Tuple[bool, str]:
        records = self.db.get_attendance_history(user_id, start_date, end_date, status)
        
        if not records:
            return False, '没有找到符合条件的考勤记录'
        
        if export_format == 'csv':
            return self.export_to_csv(records)
        else:
            title = '考勤报表'
            if start_date and end_date:
                title = f'考勤报表 ({start_date} 至 {end_date})'
            return self.export_to_excel(records, title=title)
    
    def export_monthly_report(self, year: int, month: int,
                               user_id: Optional[int] = None,
                               export_format: str = 'excel') -> Tuple[bool, str]:
        start_date = f'{year}-{month:02d}-01'
        
        if month == 12:
            end_date = f'{year + 1}-01-01'
        else:
            end_date = f'{year}-{month + 1:02d}-01'
        
        from datetime import datetime, timedelta
        end_dt = datetime.strptime(end_date, '%Y-%m-%d') - timedelta(days=1)
        end_date = end_dt.strftime('%Y-%m-%d')
        
        return self.export_attendance_history(
            user_id=user_id,
            start_date=start_date,
            end_date=end_date,
            export_format=export_format
        )
    
    def export_today_report(self, export_format: str = 'excel') -> Tuple[bool, str]:
        today = datetime.now().strftime('%Y-%m-%d')
        return self.export_attendance_history(
            start_date=today,
            end_date=today,
            export_format=export_format
        )
    
    def get_export_history(self) -> List[Dict]:
        if not os.path.exists(self.export_dir):
            return []
        
        exports = []
        for filename in os.listdir(self.export_dir):
            if filename.startswith('attendance_') and (filename.endswith('.csv') or filename.endswith('.xlsx')):
                filepath = os.path.join(self.export_dir, filename)
                stat = os.stat(filepath)
                exports.append({
                    'filename': filename,
                    'filepath': filepath,
                    'size_mb': round(stat.st_size / (1024 * 1024), 2),
                    'created_time': datetime.fromtimestamp(stat.st_mtime).strftime('%Y-%m-%d %H:%M:%S'),
                    'format': 'Excel' if filename.endswith('.xlsx') else 'CSV'
                })
        
        exports.sort(key=lambda x: x['created_time'], reverse=True)
        return exports


class UserImporter:
    def __init__(self, db_manager: Optional[DatabaseManager] = None):
        self.db = db_manager if db_manager else DatabaseManager()
    
    def import_from_csv(self, filepath: str, has_header: bool = True) -> Tuple[bool, str, Dict]:
        if not os.path.exists(filepath):
            return False, '文件不存在', {}
        
        results = {
            'success': 0,
            'failed': 0,
            'skipped': 0,
            'errors': []
        }
        
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                reader = csv.reader(f)
                
                if has_header:
                    next(reader, None)
                
                for row_idx, row in enumerate(reader, 2 if has_header else 1):
                    if not row or not any(cell.strip() for cell in row):
                        continue
                    
                    if len(row) < 2:
                        results['failed'] += 1
                        results['errors'].append(f'行 {row_idx}: 数据格式错误，至少需要姓名和工号')
                        continue
                    
                    name = row[0].strip() if len(row) > 0 else ''
                    employee_id = row[1].strip() if len(row) > 1 else ''
                    department = row[2].strip() if len(row) > 2 else None
                    position = row[3].strip() if len(row) > 3 else None
                    email = row[4].strip() if len(row) > 4 else None
                    phone = row[5].strip() if len(row) > 5 else None
                    
                    if not name or not employee_id:
                        results['failed'] += 1
                        results['errors'].append(f'行 {row_idx}: 姓名和工号不能为空')
                        continue
                    
                    existing = self.db.get_user_by_employee_id(employee_id)
                    if existing:
                        results['skipped'] += 1
                        results['errors'].append(f'行 {row_idx}: 工号 {employee_id} 已存在，跳过')
                        continue
                    
                    user_id = self.db.add_user(
                        name=name,
                        employee_id=employee_id,
                        department=department,
                        position=position,
                        email=email,
                        phone=phone
                    )
                    
                    if user_id:
                        results['success'] += 1
                    else:
                        results['failed'] += 1
                        results['errors'].append(f'行 {row_idx}: 添加用户失败')
            
            return True, f'导入完成: 成功 {results["success"]}, 失败 {results["failed"]}, 跳过 {results["skipped"]}', results
            
        except Exception as e:
            return False, str(e), results
    
    def import_from_excel(self, filepath: str, sheet_name: Optional[str] = None,
                          has_header: bool = True) -> Tuple[bool, str, Dict]:
        if not HAS_OPENPYXL:
            return False, '请安装openpyxl库: pip install openpyxl', {}
        
        if not os.path.exists(filepath):
            return False, '文件不存在', {}
        
        results = {
            'success': 0,
            'failed': 0,
            'skipped': 0,
            'errors': []
        }
        
        try:
            wb = openpyxl.load_workbook(filepath, read_only=True)
            
            if sheet_name:
                if sheet_name not in wb.sheetnames:
                    return False, f'工作表 {sheet_name} 不存在', {}
                ws = wb[sheet_name]
            else:
                ws = wb.active
            
            start_row = 2 if has_header else 1
            
            for row_idx in range(start_row, ws.max_row + 1):
                row = [ws.cell(row=row_idx, column=col).value for col in range(1, 7)]
                
                if not row or not any(cell for cell in row if cell):
                    continue
                
                name = str(row[0]).strip() if row[0] else ''
                employee_id = str(row[1]).strip() if row[1] else ''
                department = str(row[2]).strip() if row[2] else None
                position = str(row[3]).strip() if row[3] else None
                email = str(row[4]).strip() if row[4] else None
                phone = str(row[5]).strip() if row[5] else None
                
                if not name or not employee_id:
                    results['failed'] += 1
                    results['errors'].append(f'行 {row_idx}: 姓名和工号不能为空')
                    continue
                
                existing = self.db.get_user_by_employee_id(employee_id)
                if existing:
                    results['skipped'] += 1
                    results['errors'].append(f'行 {row_idx}: 工号 {employee_id} 已存在，跳过')
                    continue
                
                user_id = self.db.add_user(
                    name=name,
                    employee_id=employee_id,
                    department=department,
                    position=position,
                    email=email,
                    phone=phone
                )
                
                if user_id:
                    results['success'] += 1
                else:
                    results['failed'] += 1
                    results['errors'].append(f'行 {row_idx}: 添加用户失败')
            
            wb.close()
            return True, f'导入完成: 成功 {results["success"]}, 失败 {results["failed"]}, 跳过 {results["skipped"]}', results
            
        except Exception as e:
            return False, str(e), results
    
    def generate_import_template(self, filepath: str) -> Tuple[bool, str]:
        if HAS_OPENPYXL:
            return self._generate_excel_template(filepath)
        else:
            return self._generate_csv_template(filepath)
    
    def _generate_csv_template(self, filepath: str) -> Tuple[bool, str]:
        try:
            with open(filepath, 'w', newline='', encoding='utf-8-sig') as f:
                writer = csv.writer(f)
                writer.writerow(['姓名', '工号', '部门', '职位', '邮箱', '电话'])
                writer.writerow(['张三', 'EMP001', '技术部', '工程师', 'zhangsan@example.com', '13800138001'])
                writer.writerow(['李四', 'EMP002', '市场部', '经理', 'lisi@example.com', '13800138002'])
            
            return True, filepath
        except Exception as e:
            return False, str(e)
    
    def _generate_excel_template(self, filepath: str) -> Tuple[bool, str]:
        try:
            wb = openpyxl.Workbook()
            ws = wb.active
            ws.title = '用户导入模板'
            
            headers = ['姓名', '工号', '部门', '职位', '邮箱', '电话']
            
            header_font = Font(bold=True, size=11, color='FFFFFF')
            header_fill = PatternFill(start_color='4472C4', end_color='4472C4', fill_type='solid')
            thin_border = Border(
                left=Side(style='thin'),
                right=Side(style='thin'),
                top=Side(style='thin'),
                bottom=Side(style='thin')
            )
            center_align = Alignment(horizontal='center', vertical='center')
            
            for col_idx, header in enumerate(headers, 1):
                cell = ws.cell(row=1, column=col_idx, value=header)
                cell.font = header_font
                cell.fill = header_fill
                cell.alignment = center_align
                cell.border = thin_border
                ws.column_dimensions[openpyxl.utils.get_column_letter(col_idx)].width = 15
            
            sample_data = [
                ['张三', 'EMP001', '技术部', '工程师', 'zhangsan@example.com', '13800138001'],
                ['李四', 'EMP002', '市场部', '经理', 'lisi@example.com', '13800138002']
            ]
            
            for row_idx, row_data in enumerate(sample_data, 2):
                for col_idx, value in enumerate(row_data, 1):
                    cell = ws.cell(row=row_idx, column=col_idx, value=value)
                    cell.alignment = center_align
                    cell.border = thin_border
            
            ws.row_dimensions[1].height = 25
            
            note_row = len(sample_data) + 3
            ws.cell(row=note_row, column=1, value='说明:').font = Font(bold=True)
            ws.cell(row=note_row + 1, column=1, value='1. 姓名和工号为必填项')
            ws.cell(row=note_row + 2, column=1, value='2. 部门、职位、邮箱、电话为选填项')
            ws.cell(row=note_row + 3, column=1, value='3. 请删除示例数据后再导入')
            
            wb.save(filepath)
            return True, filepath
        except Exception as e:
            return False, str(e)
