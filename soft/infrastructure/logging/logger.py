"""
日志系统配置
"""

import logging
import logging.handlers
import os
import sys
from datetime import datetime
from pathlib import Path

def setup_logging(
    log_level: str = "INFO",
    log_file: str = None,
    max_file_size: int = 10 * 1024 * 1024,  # 10MB
    backup_count: int = 5
):
    """
    配置日志系统
    
    Args:
        log_level: 日志级别
        log_file: 日志文件路径
        max_file_size: 单个日志文件最大大小
        backup_count: 备份文件数量
    """
    
    # 如果没有指定日志文件，使用默认路径
    if log_file is None:
        log_dir = Path("logs")
        log_dir.mkdir(exist_ok=True)
        log_file = log_dir / f"cutting_machine_{datetime.now().strftime('%Y%m%d')}.log"
    
    # 创建格式化器
    formatter = logging.Formatter(
        fmt='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    # 配置根日志记录器
    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, log_level.upper()))
    
    # 清除已有的处理器
    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)
    
    # 控制台处理器
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    root_logger.addHandler(console_handler)
    
    # 文件处理器（轮转）
    file_handler = logging.handlers.RotatingFileHandler(
        filename=log_file,
        maxBytes=max_file_size,
        backupCount=backup_count,
        encoding='utf-8'
    )
    file_handler.setFormatter(formatter)
    root_logger.addHandler(file_handler)
    
    # 设置第三方库的日志级别
    logging.getLogger('sqlalchemy.engine').setLevel(logging.WARNING)
    logging.getLogger('opcua').setLevel(logging.WARNING)
    
    # 记录初始化信息
    logger = logging.getLogger(__name__)
    logger.info(f"日志系统初始化完成 - 级别: {log_level}, 文件: {log_file}")

class DatabaseLogHandler(logging.Handler):
    """数据库日志处理器"""
    
    def __init__(self, db_manager):
        super().__init__()
        self.db_manager = db_manager
    
    def emit(self, record):
        """将日志记录写入数据库"""
        try:
            from infrastructure.database.models import SystemLog
            
            # 创建日志记录
            log_entry = SystemLog(
                level=record.levelname,
                module=record.name,
                message=self.format(record),
                timestamp=datetime.fromtimestamp(record.created)
            )
            
            # 保存到数据库
            session = self.db_manager.get_session()
            try:
                session.add(log_entry)
                session.commit()
            except Exception:
                session.rollback()
            finally:
                session.close()
                
        except Exception:
            # 避免日志记录失败导致递归错误
            pass

def get_logger(name: str) -> logging.Logger:
    """
    获取指定名称的日志记录器
    
    Args:
        name: 日志记录器名称
        
    Returns:
        logging.Logger: 配置好的日志记录器
    """
    return logging.getLogger(name)

# 预定义的日志记录器
def get_system_logger():
    """获取系统日志记录器"""
    return get_logger("system")

def get_plc_logger():
    """获取PLC通信日志记录器"""
    return get_logger("plc")

def get_opcua_logger():
    """获取OPC UA通信日志记录器"""
    return get_logger("opcua")

def get_motion_logger():
    """获取运动控制日志记录器"""
    return get_logger("motion")

def get_order_logger():
    """获取订单管理日志记录器"""
    return get_logger("order")

def get_alarm_logger():
    """获取报警管理日志记录器"""
    return get_logger("alarm")
