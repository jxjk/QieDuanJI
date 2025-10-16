"""
棒材切断机自动化上料系统 - 应用配置
版本: 1.0
日期: 2024-10-15
"""

import os
import logging
from pathlib import Path
from typing import Dict, Any

# 基础路径配置
BASE_DIR = Path(__file__).parent.parent
LOG_DIR = BASE_DIR / "logs"
DATA_DIR = BASE_DIR / "data"
CONFIG_DIR = BASE_DIR / "config"

# 确保目录存在
LOG_DIR.mkdir(exist_ok=True)
DATA_DIR.mkdir(exist_ok=True)

class SystemConfig:
    """系统参数配置"""
    
    # 系统基本信息
    SYSTEM_NAME = "棒材切断机自动化上料系统"
    VERSION = "V10.0"
    COMPANY = "智能制造有限公司"
    
    # 性能参数
    MAX_ORDERS_PER_HOUR = 30  # 最大订单处理能力
    SYSTEM_RESPONSE_TIMEOUT = 2.0  # 系统响应超时时间(秒)
    POSITION_UPDATE_INTERVAL = 0.1  # 位置更新间隔(秒)
    
    # 定位精度要求
    X_AXIS_PRECISION = 0.5  # X轴定位精度(mm)
    Z_AXIS_PRECISION = 0.2  # Z轴定位精度(mm)
    
    # 系统可用性目标
    SYSTEM_AVAILABILITY = 0.995  # 99.5%


class CommunicationConfig:
    """通信配置"""
    
    # PLC通信配置
    PLC_CONFIG = {
        'host': '192.168.1.10',
        'port': 502,
        'timeout': 5.0,
        'retry_count': 3,
        'retry_interval': 1.0
    }
    
    # OPC UA通信配置
    OPCUA_CONFIG = {
        'server_url': 'opc.tcp://192.168.1.20:4840',
        'timeout': 10.0,
        'security_policy': None,
        'username': None,
        'password': None,
        'reconnect_interval': 5.0
    }
    
    # 条码扫描器配置
    BARCODE_SCANNER_CONFIG = {
        'port': 'COM3',
        'baudrate': 9600,
        'timeout': 2.0,
        'parity': 'N',
        'stopbits': 1
    }
    
    # 数据库配置
    DATABASE_CONFIG = {
        'dialect': 'mysql',
        'driver': 'pymysql',
        'host': 'localhost',
        'port': 3306,
        'database': 'cutting_machine',
        'username': 'operator',
        'password': 'secure_password',
        'echo': False,
        'pool_size': 10,
        'max_overflow': 20
    }


class MotionControlConfig:
    """运动控制配置"""
    
    # X轴伺服参数
    X_AXIS_CONFIG = {
        'max_velocity': 1000,  # mm/s
        'max_acceleration': 2000,  # mm/s²
        'max_deceleration': 2000,  # mm/s²
        'travel_limit': 5000,  # mm
        'soft_limit_forward': 4900,  # mm
        'soft_limit_reverse': 100,  # mm
        'home_position': 0,  # mm
        'backlash_compensation': 0.1  # mm
    }
    
    # Z轴伺服参数
    Z_AXIS_CONFIG = {
        'max_velocity': 500,  # mm/s
        'max_acceleration': 1000,  # mm/s²
        'max_deceleration': 1000,  # mm/s²
        'travel_limit': 1000,  # mm
        'soft_limit_upper': 950,  # mm
        'soft_limit_lower': 50,  # mm
        'home_position': 0,  # mm
        'load_capacity': 300  # kg
    }
    
    # 路径规划参数
    PATH_PLANNING_CONFIG = {
        'max_calculation_time': 1.0,  # 秒
        'optimization_target': 'distance',  # distance/time/energy
        'collision_margin': 10.0  # mm
    }


class SafetyConfig:
    """安全系统配置"""
    
    # 急停系统
    EMERGENCY_STOP_CONFIG = {
        'response_time': 0.5,  # 秒
        'monitor_interval': 0.1  # 秒
    }
    
    # 限位保护
    LIMIT_SWITCH_CONFIG = {
        'hard_limit_response_time': 0.05,  # 秒
        'soft_limit_response_time': 0.1,  # 秒
        'double_check_interval': 0.02  # 秒
    }
    
    # 安全门联锁
    SAFETY_DOOR_CONFIG = {
        'response_time': 0.1,  # 秒
        'monitor_interval': 0.05  # 秒
    }


class LoggingConfig:
    """日志配置"""
    
    # 日志级别
    LOG_LEVEL = logging.INFO
    LOG_FORMAT = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    DATE_FORMAT = '%Y-%m-%d %H:%M:%S'
    
    # 日志文件配置
    LOG_FILE = LOG_DIR / "cutting_machine.log"
    MAX_LOG_SIZE = 10 * 1024 * 1024  # 10MB
    BACKUP_COUNT = 5
    
    # 各模块日志级别
    MODULE_LOG_LEVELS = {
        'core': logging.INFO,
        'infrastructure': logging.DEBUG,
        'ui': logging.INFO,
        'utils': logging.WARNING
    }


class OrderConfig:
    """订单管理配置"""
    
    # 订单处理
    ORDER_PROCESSING_CONFIG = {
        'max_queued_orders': 20,
        'auto_start_delay': 2.0,  # 秒
        'barcode_retry_count': 3,
        'barcode_timeout': 5.0  # 秒
    }
    
    # 材料配置
    MATERIAL_TYPES = 24  # 支持的材料种类数量
    MATERIAL_VALIDATION = {
        'min_diameter': 10.0,  # mm
        'max_diameter': 100.0,  # mm
        'min_length': 500.0,  # mm
        'max_length': 6000.0,  # mm
        'min_quantity': 1,
        'max_quantity': 1000
    }


class UIConfig:
    """用户界面配置"""
    
    # 主窗口配置
    MAIN_WINDOW_CONFIG = {
        'width': 1200,
        'height': 800,
        'min_width': 800,
        'min_height': 600
    }
    
    # 刷新间隔
    REFRESH_INTERVALS = {
        'status_update': 2000,  # 毫秒
        'position_update': 100,  # 毫秒
        'alarm_update': 500,  # 毫秒
        'chart_update': 100  # 毫秒
    }
    
    # 颜色配置
    COLORS = {
        'normal': '#00FF00',
        'warning': '#FFFF00',
        'error': '#FF0000',
        'running': '#0000FF',
        'idle': '#808080'
    }


# 配置文件版本控制
CONFIG_VERSION = "1.0.0"
CONFIG_LAST_UPDATED = "2024-10-15"


def get_database_url() -> str:
    """获取数据库连接URL"""
    db_config = CommunicationConfig.DATABASE_CONFIG
    return (f"{db_config['dialect']}+{db_config['driver']}://"
            f"{db_config['username']}:{db_config['password']}@"
            f"{db_config['host']}:{db_config['port']}/{db_config['database']}")


def validate_config() -> bool:
    """验证配置文件的完整性"""
    try:
        # 检查必要的配置项
        required_settings = [
            SystemConfig.SYSTEM_NAME,
            CommunicationConfig.PLC_CONFIG['host'],
            MotionControlConfig.X_AXIS_CONFIG['travel_limit'],
            SafetyConfig.EMERGENCY_STOP_CONFIG['response_time']
        ]
        
        # 验证路径
        paths_to_check = [LOG_DIR, DATA_DIR, CONFIG_DIR]
        for path in paths_to_check:
            if not path.exists():
                path.mkdir(parents=True, exist_ok=True)
        
        return True
    except Exception as e:
        logging.error(f"配置验证失败: {e}")
        return False


# 初始化时验证配置
if __name__ == "__main__":
    print("配置文件验证中...")
    if validate_config():
        print("✓ 配置文件验证通过")
    else:
        print("✗ 配置文件验证失败")
