"""
状态管理模块
处理任务状态的保存、加载和恢复
"""
import json
import os
import stat
from datetime import datetime
from config import STATE_FILE, current_job_info
from batch_manager import BatchInferenceManager


def _validate_json_structure(data: dict) -> bool:
    """
    验证JSON数据结构的完整性
    
    Args:
        data: 要验证的字典数据
        
    Returns:
        是否为有效结构
    """
    if not isinstance(data, dict):
        return False
    
    # 验证每个job状态的基本结构
    for job_arn, job_info in data.items():
        if not isinstance(job_arn, str) or not isinstance(job_info, dict):
            return False
        
        # 验证必需的字段存在
        required_fields = ['job_arn', 'output_bucket', 'aws_region', 'timestamp']
        for field in required_fields:
            if field not in job_info:
                return False
    
    return True


def _check_file_permissions(file_path: str) -> tuple:
    """
    检查文件权限是否安全
    
    Args:
        file_path: 文件路径
        
    Returns:
        (is_safe, warning_message)
    """
    try:
        if not os.path.exists(file_path):
            return True, ""
        
        file_stat = os.stat(file_path)
        file_mode = file_stat.st_mode
        
        # Check if file is writable by others (world-writable)
        if file_mode & stat.S_IWOTH:
            return False, "⚠️ 安全警告: 状态文件对所有用户可写，建议修改权限"
        
        # Check if file is readable by others
        if file_mode & stat.S_IROTH:
            return False, "⚠️ 安全警告: 状态文件对所有用户可读，可能包含敏感信息"
        
        return True, ""
    except Exception as e:
        return True, f"无法检查文件权限: {str(e)}"


def save_job_state(job_arn: str, job_info: dict):
    """保存任务状态到文件"""
    try:
        # 读取现有状态
        states = {}
        if os.path.exists(STATE_FILE):
            with open(STATE_FILE, 'r', encoding='utf-8') as f:
                content = f.read()
                
                # 验证JSON内容不为空
                if not content.strip():
                    print("⚠️ 状态文件为空，将创建新的状态文件")
                    states = {}
                else:
                    try:
                        states = json.loads(content)
                        
                        # 验证JSON结构
                        if not _validate_json_structure(states):
                            print("⚠️ 状态文件结构无效，将备份并创建新文件")
                            # 备份损坏的文件
                            backup_file = f"{STATE_FILE}.backup.{datetime.now().strftime('%Y%m%d_%H%M%S')}"
                            os.rename(STATE_FILE, backup_file)
                            states = {}
                    except json.JSONDecodeError as e:
                        print(f"⚠️ JSON解析失败: {e}，将备份并创建新文件")
                        # 备份损坏的文件
                        backup_file = f"{STATE_FILE}.backup.{datetime.now().strftime('%Y%m%d_%H%M%S')}"
                        os.rename(STATE_FILE, backup_file)
                        states = {}
        
        # 更新状态（不保存manager对象）
        states[job_arn] = {
            'job_arn': job_arn,
            'output_bucket': job_info.get('output_bucket'),
            'output_prefix': job_info.get('output_prefix'),
            'aws_region': job_info.get('aws_region'),
            'input_bucket': job_info.get('input_bucket'),
            'input_prefix': job_info.get('input_prefix'),
            'timestamp': datetime.now().isoformat()
        }
        
        # 保存到文件
        with open(STATE_FILE, 'w', encoding='utf-8') as f:
            json.dump(states, f, indent=2, ensure_ascii=False)
        
        # Set secure file permissions (readable/writable by owner only)
        try:
            os.chmod(STATE_FILE, stat.S_IRUSR | stat.S_IWUSR)
        except Exception as e:
            print(f"⚠️ 无法设置文件权限: {e}")
        
        # Check file permissions
        is_safe, warning = _check_file_permissions(STATE_FILE)
        if not is_safe:
            print(warning)
            
    except Exception as e:
        print(f"保存状态失败: {e}")


def load_job_state(job_arn: str = None) -> dict:
    """加载任务状态"""
    try:
        if not os.path.exists(STATE_FILE):
            return None
        
        # Check file permissions before reading
        is_safe, warning = _check_file_permissions(STATE_FILE)
        if not is_safe:
            print(warning)
        
        with open(STATE_FILE, 'r', encoding='utf-8') as f:
            content = f.read()
            
            # 验证文件不为空
            if not content.strip():
                print("⚠️ 状态文件为空")
                return None
            
            try:
                states = json.loads(content)
                
                # 验证JSON结构
                if not _validate_json_structure(states):
                    print("⚠️ 状态文件结构无效")
                    return None
                
            except json.JSONDecodeError as e:
                print(f"⚠️ JSON解析失败: {e}")
                return None
        
        if job_arn:
            return states.get(job_arn)
        else:
            # 返回最新的任务
            if states:
                latest = max(states.values(), key=lambda x: x.get('timestamp', ''))
                return latest
            return None
            
    except Exception as e:
        print(f"加载状态失败: {e}")
        return None


def get_all_job_states() -> list:
    """获取所有任务状态列表"""
    try:
        if not os.path.exists(STATE_FILE):
            return []
        
        # Check file permissions before reading
        is_safe, warning = _check_file_permissions(STATE_FILE)
        if not is_safe:
            print(warning)
        
        with open(STATE_FILE, 'r', encoding='utf-8') as f:
            content = f.read()
            
            # 验证文件不为空
            if not content.strip():
                print("⚠️ 状态文件为空")
                return []
            
            try:
                states = json.loads(content)
                
                # 验证JSON结构
                if not _validate_json_structure(states):
                    print("⚠️ 状态文件结构无效")
                    return []
                
            except json.JSONDecodeError as e:
                print(f"⚠️ JSON解析失败: {e}")
                return []
        
        # 按时间倒序排序
        job_list = sorted(states.values(), key=lambda x: x.get('timestamp', ''), reverse=True)
        return job_list[:10]  # 只返回最近10个任务
        
    except Exception as e:
        print(f"获取任务列表失败: {e}")
        return []


def create_batch_manager(bedrock_region: str = 'us-east-1', s3_region: str = 'us-east-1') -> BatchInferenceManager:
    """创建批处理管理器"""
    return BatchInferenceManager(bedrock_region=bedrock_region, s3_region=s3_region)
