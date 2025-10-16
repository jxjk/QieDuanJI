"""
系统常量定义模块
定义系统使用的各种常量
"""


class SystemConstants:
    """系统常量类"""
    
    # 系统配置
    SYSTEM_NAME = "棒材切断机自动化上料系统"
    SYSTEM_VERSION = "V10.0"
    CONFIG_FILE_PATH = "config/settings.json"
    
    # 性能指标
    MAX_ORDER_RATE = 30  # 订单/小时
    MAX_RESPONSE_TIME = 2.0  # 秒
    MAX_COMMUNICATION_DELAY = 0.1  # 秒
    POSITIONING_ACCURACY_X = 0.5  # mm
    POSITIONING_ACCURACY_Z = 0.2  # mm
    
    # 机器状态
    STATE_IDLE = "IDLE"
    STATE_RUNNING = "RUNNING"
    STATE_PAUSED = "PAUSED"
    STATE_ALARM = "ALARM"
    STATE_MAINTENANCE = "MAINTENANCE"
    STATE_SETUP = "SETUP"
    
    # 报警级别
    ALARM_LEVEL_ERROR = "ERROR"
    ALARM_LEVEL_WARNING = "WARNING"
    ALARM_LEVEL_INFO = "INFO"
    
    # 运动控制
    AXIS_X = "X"
    AXIS_Z = "Z"
    DIRECTION_POSITIVE = 1
    DIRECTION_NEGATIVE = -1
    
    # 坐标限制 (单位: mm)
    X_AXIS_MIN = 0.0
    X_AXIS_MAX = 5000.0
    Z_AXIS_MIN = 0.0
    Z_AXIS_MAX = 1000.0
    
    # 材料类型
    MATERIAL_TYPES = [
        'A', 'B', 'C', 'D', 'E', 'F', 'G', 'H', 'I', 'J', 'K', 'L',
        'M', 'N', 'O', 'P', 'Q', 'R', 'S', 'T', 'U', 'V', 'W', 'X'
    ]
    
    # 通信配置
    PLC_COMM_TIMEOUT = 5.0  # 秒
    OPCUA_SERVER_URL = "opc.tcp://localhost:4840"
    DATABASE_CONNECTION_TIMEOUT = 10  # 秒
    
    # 数据库表名
    TABLE_ORDERS = "orders"
    TABLE_MATERIALS = "materials"
    TABLE_MACHINE_STATES = "machine_states"
    TABLE_ALARMS = "alarms"
    TABLE_PRODUCTION_RECORDS = "production_records"
    
    # 文件路径
    LOG_DIRECTORY = "logs"
    BACKUP_DIRECTORY = "backups"
    REPORT_DIRECTORY = "reports"
    
    # 时间常量
    DATA_REFRESH_INTERVAL = 2.0  # 秒
    HEARTBEAT_INTERVAL = 1.0  # 秒
    ALARM_CHECK_INTERVAL = 0.5  # 秒


class ErrorCodes:
    """错误代码常量"""
    
    # 系统错误
    SYSTEM_ERROR = 1000
    CONFIG_ERROR = 1001
    DATABASE_ERROR = 1002
    COMMUNICATION_ERROR = 1003
    
    # 订单管理错误
    ORDER_VALIDATION_ERROR = 2000
    ORDER_PARSING_ERROR = 2001
    ORDER_NOT_FOUND = 2002
    
    # 运动控制错误
    MOTION_CONTROL_ERROR = 3000
    AXIS_MOVEMENT_ERROR = 3001
    POSITION_LIMIT_ERROR = 3002
    SERVO_DRIVE_ERROR = 3003
    
    # 材料管理错误
    MATERIAL_NOT_FOUND = 4000
    MATERIAL_INSUFFICIENT = 4001
    MATERIAL_TYPE_ERROR = 4002
    
    # 通信错误
    PLC_COMM_ERROR = 5000
    OPCUA_COMM_ERROR = 5001
    SCANNER_COMM_ERROR = 5002
    
    # 安全错误
    SAFETY_SYSTEM_ERROR = 6000
    EMERGENCY_STOP_ACTIVE = 6001
    SAFETY_DOOR_OPEN = 6002


class PLCAddresses:
    """PLC地址映射常量"""
    
    # 机器状态地址
    MACHINE_STATE = "D100"
    CURRENT_ORDER = "D101"
    CURRENT_MATERIAL = "D102"
    
    # 运动控制地址
    X_AXIS_POSITION = "D200"
    Z_AXIS_POSITION = "D201"
    X_AXIS_TARGET = "D202"
    Z_AXIS_TARGET = "D203"
    MOVEMENT_COMMAND = "M100"
    
    # 安全系统地址
    EMERGENCY_STOP = "X0"
    SAFETY_DOOR = "X1"
    AXIS_LIMIT_X = "X2"
    AXIS_LIMIT_Z = "X3"
    
    # 报警地址
    ALARM_CODE = "D300"
    ALARM_LEVEL = "D301"
    ALARM_RESET = "M200"


class OPCUANodes:
    """OPC UA节点常量"""
    
    # 订单相关节点
    ORDER_ID = "ns=2;s=Order.ID"
    ORDER_MATERIAL_TYPE = "ns=2;s=Order.MaterialType"
    ORDER_DIAMETER = "ns=2;s=Order.Diameter"
    ORDER_LENGTH = "ns=2;s=Order.Length"
    ORDER_QUANTITY = "ns=2;s=Order.Quantity"
    
    # 机器状态节点
    MACHINE_STATE = "ns=2;s=Machine.State"
    CURRENT_PRODUCTION_COUNT = "ns=2;s=Machine.ProductionCount"
    MACHINE_SPEED = "ns=2;s=Machine.Speed"
    
    # 报警节点
    ALARM_LIST = "ns=2;s=Alarms.List"
    ALARM_COUNT = "ns=2;s=Alarms.Count"


class LogMessages:
    """日志消息常量"""
    
    # 系统消息
    SYSTEM_START = "系统启动"
    SYSTEM_SHUTDOWN = "系统关闭"
    CONFIG_LOADED = "配置文件加载成功"
    
    # 订单管理消息
    ORDER_RECEIVED = "收到新订单: {}"
    ORDER_PROCESSED = "订单处理完成: {}"
    ORDER_REJECTED = "订单被拒绝: {} - {}"
    
    # 运动控制消息
    MOVEMENT_STARTED = "开始移动到位置: X={}, Z={}"
    MOVEMENT_COMPLETED = "移动完成: X={}, Z={}"
    POSITION_REACHED = "到达目标位置"
    
    # 报警消息
    ALARM_TRIGGERED = "报警触发: {} - {}"
    ALARM_CLEARED = "报警清除: {}"
    
    # 通信消息
    PLC_CONNECTED = "PLC连接成功"
    PLC_DISCONNECTED = "PLC连接断开"
    OPCUA_CONNECTED = "OPC UA连接成功"


# 导出常用常量
__all__ = ['SystemConstants', 'ErrorCodes', 'PLCAddresses', 'OPCUANodes', 'LogMessages']
