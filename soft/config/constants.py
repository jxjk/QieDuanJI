"""
棒材切断机自动化上料系统 - 常量定义
版本: 1.0
日期: 2024-10-15
"""

from enum import Enum, IntEnum, StrEnum
from typing import Dict, Tuple, Final

# 系统常量
class SystemConstants:
    """系统级常量"""
    
    # 性能指标
    MAX_THROUGHPUT: Final[int] = 30  # 订单/小时
    TARGET_AVAILABILITY: Final[float] = 0.995  # 99.5%
    MAX_RESPONSE_TIME: Final[float] = 2.0  # 秒
    
    # 定位精度
    X_AXIS_ACCURACY: Final[float] = 0.5  # mm
    Z_AXIS_ACCURACY: Final[float] = 0.2  # mm
    
    # 载重能力
    MAX_LOAD_CAPACITY: Final[int] = 300  # kg


class MachineState(IntEnum):
    """机器状态枚举"""
    
    UNKNOWN = 0
    INITIALIZING = 1
    READY = 2
    RUNNING = 3
    PAUSED = 4
    STOPPED = 5
    ERROR = 6
    EMERGENCY_STOP = 7
    MAINTENANCE = 8
    
    @classmethod
    def get_display_name(cls, state: int) -> str:
        """获取状态显示名称"""
        names = {
            cls.UNKNOWN: "未知",
            cls.INITIALIZING: "初始化中",
            cls.READY: "就绪",
            cls.RUNNING: "运行中",
            cls.PAUSED: "暂停",
            cls.STOPPED: "停止",
            cls.ERROR: "故障",
            cls.EMERGENCY_STOP: "急停",
            cls.MAINTENANCE: "维护中"
        }
        return names.get(state, "未知状态")


class OrderStatus(StrEnum):
    """订单状态枚举"""
    
    PENDING = "pending"
    SCANNED = "scanned"
    PROCESSING = "processing"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    ERROR = "error"
    
    @classmethod
    def get_next_states(cls, current_state: str) -> Tuple[str, ...]:
        """获取允许的下一状态"""
        state_transitions = {
            cls.PENDING: (cls.SCANNED, cls.CANCELLED),
            cls.SCANNED: (cls.PROCESSING, cls.CANCELLED),
            cls.PROCESSING: (cls.COMPLETED, cls.ERROR, cls.CANCELLED),
            cls.COMPLETED: (),
            cls.CANCELLED: (),
            cls.ERROR: (cls.PENDING, cls.CANCELLED)
        }
        return state_transitions.get(current_state, ())


class MaterialType(IntEnum):
    """材料类型枚举"""
    
    # 24种标准材料类型
    CARBON_STEEL_1 = 1
    CARBON_STEEL_2 = 2
    CARBON_STEEL_3 = 3
    STAINLESS_STEEL_304 = 4
    STAINLESS_STEEL_316 = 5
    ALUMINUM_6061 = 6
    ALUMINUM_7075 = 7
    COPPER_C110 = 8
    BRASS_C360 = 9
    BRONZE_C510 = 10
    TITANIUM_GR2 = 11
    TITANIUM_GR5 = 12
    ALLOY_STEEL_4140 = 13
    ALLOY_STEEL_4340 = 14
    TOOL_STEEL_D2 = 15
    TOOL_STEEL_H13 = 16
    MILD_STEEL_Q235 = 17
    SPRING_STEEL_65MN = 18
    BEARING_STEEL_GCr15 = 19
    WEAR_RESISTANT_STEEL = 20
    HIGH_SPEED_STEEL = 21
    MAGNESIUM_ALLOW = 22
    NICKEL_ALLOW = 23
    ZINC_ALLOW = 24
    
    @classmethod
    def get_material_name(cls, material_type: int) -> str:
        """获取材料名称"""
        names = {
            cls.CARBON_STEEL_1: "碳钢 #1",
            cls.CARBON_STEEL_2: "碳钢 #2",
            cls.CARBON_STEEL_3: "碳钢 #3",
            cls.STAINLESS_STEEL_304: "不锈钢304",
            cls.STAINLESS_STEEL_316: "不锈钢316",
            cls.ALUMINUM_6061: "铝合金6061",
            cls.ALUMINUM_7075: "铝合金7075",
            cls.COPPER_C110: "紫铜C110",
            cls.BRASS_C360: "黄铜C360",
            cls.BRONZE_C510: "青铜C510",
            cls.TITANIUM_GR2: "钛合金GR2",
            cls.TITANIUM_GR5: "钛合金GR5",
            cls.ALLOY_STEEL_4140: "合金钢4140",
            cls.ALLOY_STEEL_4340: "合金钢4340",
            cls.TOOL_STEEL_D2: "工具钢D2",
            cls.TOOL_STEEL_H13: "工具钢H13",
            cls.MILD_STEEL_Q235: "低碳钢Q235",
            cls.SPRING_STEEL_65MN: "弹簧钢65Mn",
            cls.BEARING_STEEL_GCr15: "轴承钢GCr15",
            cls.WEAR_RESISTANT_STEEL: "耐磨钢",
            cls.HIGH_SPEED_STEEL: "高速钢",
            cls.MAGNESIUM_ALLOW: "镁合金",
            cls.NICKEL_ALLOW: "镍合金",
            cls.ZINC_ALLOW: "锌合金"
        }
        return names.get(material_type, "未知材料")


class AlarmCode(IntEnum):
    """报警代码枚举"""
    
    # 系统报警 (1000-1999)
    SYSTEM_INIT_FAILED = 1001
    CONFIG_LOAD_ERROR = 1002
    DATABASE_CONNECTION_FAILED = 1003
    COMMUNICATION_ERROR = 1004
    
    # 安全报警 (2000-2999)
    EMERGENCY_STOP_ACTIVATED = 2001
    SAFETY_DOOR_OPEN = 2002
    HARD_LIMIT_TRIGGERED = 2003
    SOFT_LIMIT_EXCEEDED = 2004
    SAFETY_CIRCUIT_FAILURE = 2005
    
    # 运动控制报警 (3000-3999)
    SERVO_DRIVE_FAULT = 3001
    POSITION_ERROR_EXCEEDED = 3002
    OVERLOAD_ALARM = 3003
    OVERHEAT_ALARM = 3004
    ENCODER_ERROR = 3005
    HOMING_FAILED = 3006
    
    # 传感器报警 (4000-4999)
    BARCODE_SCANNER_ERROR = 4001
    LASER_SENSOR_ERROR = 4002
    PHOTOELECTRIC_SENSOR_ERROR = 4003
    ENCODER_SENSOR_ERROR = 4004
    
    # 订单处理报警 (5000-5999)
    ORDER_SCAN_FAILED = 5001
    ORDER_PARSE_ERROR = 5002
    MATERIAL_NOT_FOUND = 5003
    INSUFFICIENT_MATERIAL = 5004
    
    @classmethod
    def get_alarm_info(cls, alarm_code: int) -> Dict[str, str]:
        """获取报警详细信息"""
        alarm_info = {
            cls.SYSTEM_INIT_FAILED: {
                "description": "系统初始化失败",
                "severity": "HIGH",
                "action": "检查系统配置和硬件连接"
            },
            cls.EMERGENCY_STOP_ACTIVATED: {
                "description": "急停按钮被按下",
                "severity": "HIGH",
                "action": "检查急停按钮并复位"
            },
            cls.SERVO_DRIVE_FAULT: {
                "description": "伺服驱动器故障",
                "severity": "HIGH",
                "action": "检查伺服驱动器和电机"
            },
            cls.BARCODE_SCANNER_ERROR: {
                "description": "条码扫描器故障",
                "severity": "MEDIUM",
                "action": "检查扫描器连接和配置"
            },
            cls.ORDER_SCAN_FAILED: {
                "description": "订单扫描失败",
                "severity": "LOW",
                "action": "重新扫描订单条码"
            }
        }
        return alarm_info.get(alarm_code, {
            "description": "未知报警",
            "severity": "UNKNOWN",
            "action": "联系技术支持"
        })


class PLCAddress:
    """PLC地址映射常量"""
    
    # 输入地址 (DI)
    EMERGENCY_STOP = "X0"
    SAFETY_DOOR = "X1"
    X_AXIS_HOME = "X2"
    Z_AXIS_HOME = "X3"
    MATERIAL_DETECT = "X4"
    BARCODE_READY = "X5"
    
    # 输出地址 (DO)
    SERVO_ENABLE = "Y0"
    X_AXIS_PULSE = "Y1"
    Z_AXIS_PULSE = "Y2"
    ALARM_INDICATOR = "Y3"
    RUNNING_INDICATOR = "Y4"
    
    # 数据寄存器
    X_AXIS_POSITION = "D100"
    Z_AXIS_POSITION = "D101"
    CURRENT_ORDER = "D102"
    MACHINE_STATUS = "D103"
    ALARM_CODE = "D104"


class CommunicationProtocol:
    """通信协议常量"""
    
    # OPC UA节点地址
    OPCUA_NODES = {
        'order_info': "ns=2;s=OrderInfo",
        'machine_status': "ns=2;s=MachineStatus",
        'cutting_parameters': "ns=2;s=CuttingParameters",
        'production_data': "ns=2;s=ProductionData"
    }
    
    # Modbus寄存器映射
    MODBUS_REGISTERS = {
        'x_axis_position': 100,
        'z_axis_position': 101,
        'machine_state': 102,
        'alarm_status': 103,
        'order_id': 104
    }
    
    # 通信超时设置
    TIMEOUTS = {
        'plc_read': 5.0,
        'plc_write': 5.0,
        'opcua_connect': 10.0,
        'barcode_scan': 5.0
    }


class PathConstants:
    """路径和文件常量"""
    
    # 数据库文件
    DATABASE_FILE = "data/cutting_machine.db"
    
    # 日志文件
    LOG_FILE = "logs/cutting_machine.log"
    
    # 配置文件
    CONFIG_FILE = "config/settings.py"
    MACHINE_CONFIG_FILE = "config/machine_config.py"
    MATERIAL_CONFIG_FILE = "config/material_config.py"
    
    # 备份目录
    BACKUP_DIR = "backups"
    
    @classmethod
    def get_full_path(cls, relative_path: str) -> str:
        """获取完整路径"""
        import os
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        return os.path.join(base_dir, relative_path)


class ErrorCode(IntEnum):
    """错误代码枚举"""
    
    SUCCESS = 0
    UNKNOWN_ERROR = -1
    INVALID_PARAMETER = -2
    COMMUNICATION_ERROR = -3
    TIMEOUT_ERROR = -4
    HARDWARE_ERROR = -5
    CONFIG_ERROR = -6
    DATABASE_ERROR = -7
    PERMISSION_ERROR = -8
    
    @classmethod
    def get_error_message(cls, error_code: int) -> str:
        """获取错误消息"""
        messages = {
            cls.SUCCESS: "操作成功",
            cls.UNKNOWN_ERROR: "未知错误",
            cls.INVALID_PARAMETER: "参数无效",
            cls.COMMUNICATION_ERROR: "通信错误",
            cls.TIMEOUT_ERROR: "操作超时",
            cls.HARDWARE_ERROR: "硬件故障",
            cls.CONFIG_ERROR: "配置错误",
            cls.DATABASE_ERROR: "数据库错误",
            cls.PERMISSION_ERROR: "权限不足"
        }
        return messages.get(error_code, "未知错误")


# 性能监控常量
class PerformanceMetrics:
    """性能指标常量"""
    
    # 订单处理
    ORDERS_PROCESSED = "orders_processed"
    ORDERS_FAILED = "orders_failed"
    AVERAGE_PROCESSING_TIME = "avg_processing_time"
    
    # 运动控制
    X_AXIS_MOVEMENTS = "x_axis_movements"
    Z_AXIS_MOVEMENTS = "z_axis_movements"
    TOTAL_DISTANCE_TRAVELED = "total_distance"
    
    # 系统运行
    SYSTEM_UPTIME = "system_uptime"
    AVAILABILITY_RATE = "availability_rate"
    MEAN_TIME_BETWEEN_FAILURES = "mtbf"
    
    # 材料使用
    MATERIAL_USAGE = "material_usage"
    MATERIAL_WASTAGE = "material_wastage"
    UTILIZATION_RATE = "utilization_rate"


# 导出所有常量
__all__ = [
    'SystemConstants',
    'MachineState', 
    'OrderStatus',
    'MaterialType',
    'AlarmCode',
    'PLCAddress',
    'CommunicationProtocol',
    'PathConstants',
    'ErrorCode',
    'PerformanceMetrics'
]
