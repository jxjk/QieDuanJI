"""
数据库ORM模型定义
"""

from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, Boolean, Text, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship, sessionmaker
from datetime import datetime
import enum

Base = declarative_base()

class OrderStatus(enum.Enum):
    """订单状态枚举"""
    PENDING = "pending"      # 待处理
    PROCESSING = "processing" # 处理中
    COMPLETED = "completed"  # 已完成
    CANCELLED = "cancelled"  # 已取消
    ERROR = "error"          # 错误

class MaterialStatus(enum.Enum):
    """材料状态枚举"""
    AVAILABLE = "available"      # 可用
    IN_USE = "in_use"           # 使用中
    DEPLETED = "depleted"       # 耗尽
    RESERVED = "reserved"       # 已预定

class MachineState(enum.Enum):
    """机器状态枚举"""
    IDLE = "idle"               # 空闲
    RUNNING = "running"         # 运行中
    PAUSED = "paused"           # 暂停
    EMERGENCY_STOP = "emergency_stop" # 急停
    ERROR = "error"             # 错误
    MAINTENANCE = "maintenance" # 维护

class AlarmLevel(enum.Enum):
    """报警级别枚举"""
    INFO = "info"               # 信息
    WARNING = "warning"         # 警告
    ERROR = "error"             # 错误
    CRITICAL = "critical"       # 严重

class Order(Base):
    """订单表"""
    __tablename__ = 'orders'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    order_id = Column(String(50), unique=True, nullable=False, index=True)
    material_type = Column(String(50), nullable=False)
    diameter = Column(Float, nullable=False)
    length = Column(Float, nullable=False)
    quantity = Column(Integer, nullable=False)
    status = Column(String(20), default=OrderStatus.PENDING.value)
    priority = Column(Integer, default=1)
    created_time = Column(DateTime, default=datetime.now)
    start_time = Column(DateTime)
    completed_time = Column(DateTime)
    error_message = Column(Text)
    
    # 关系
    material_usages = relationship("MaterialUsage", back_populates="order")
    
    def __repr__(self):
        return f"<Order(id={self.id}, order_id='{self.order_id}', status='{self.status}')>"

class Material(Base):
    """材料表"""
    __tablename__ = 'materials'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    material_code = Column(String(50), unique=True, nullable=False, index=True)
    material_type = Column(String(50), nullable=False)
    diameter = Column(Float, nullable=False)
    length = Column(Float, nullable=False)
    quantity = Column(Integer, nullable=False)
    current_quantity = Column(Integer, nullable=False)
    rack_position = Column(String(20), nullable=False)
    status = Column(String(20), default=MaterialStatus.AVAILABLE.value)
    last_updated = Column(DateTime, default=datetime.now, onupdate=datetime.now)
    
    # 关系
    material_usages = relationship("MaterialUsage", back_populates="material")
    
    def __repr__(self):
        return f"<Material(id={self.id}, code='{self.material_code}', quantity={self.current_quantity})>"

class MaterialUsage(Base):
    """材料使用记录表"""
    __tablename__ = 'material_usage'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    order_id = Column(Integer, ForeignKey('orders.id'), nullable=False)
    material_id = Column(Integer, ForeignKey('materials.id'), nullable=False)
    used_quantity = Column(Integer, nullable=False)
    usage_time = Column(DateTime, default=datetime.now)
    operator = Column(String(50))
    
    # 关系
    order = relationship("Order", back_populates="material_usages")
    material = relationship("Material", back_populates="material_usages")
    
    def __repr__(self):
        return f"<MaterialUsage(id={self.id}, order={self.order_id}, material={self.material_id})>"

class MachineStatus(Base):
    """机器状态记录表"""
    __tablename__ = 'machine_status'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    state = Column(String(20), nullable=False)
    current_material = Column(String(50))
    current_order_id = Column(String(50))
    x_position = Column(Float)
    z_position = Column(Float)
    remaining_quantity = Column(Integer)
    timestamp = Column(DateTime, default=datetime.now, index=True)
    
    def __repr__(self):
        return f"<MachineStatus(id={self.id}, state='{self.state}', time={self.timestamp})>"

class Alarm(Base):
    """报警记录表"""
    __tablename__ = 'alarms'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    alarm_code = Column(String(50), nullable=False, index=True)
    alarm_level = Column(String(20), nullable=False)
    alarm_message = Column(Text, nullable=False)
    source_module = Column(String(50))
    is_acknowledged = Column(Boolean, default=False)
    is_resolved = Column(Boolean, default=False)
    created_time = Column(DateTime, default=datetime.now, index=True)
    acknowledged_time = Column(DateTime)
    resolved_time = Column(DateTime)
    
    def __repr__(self):
        return f"<Alarm(id={self.id}, code='{self.alarm_code}', level='{self.alarm_level}')>"

class ProductionRecord(Base):
    """生产记录表"""
    __tablename__ = 'production_records'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    shift = Column(String(20), nullable=False)  # 班次
    order_id = Column(String(50), nullable=False)
    material_code = Column(String(50), nullable=False)
    produced_quantity = Column(Integer, nullable=False)
    good_quantity = Column(Integer, nullable=False)
    start_time = Column(DateTime, nullable=False)
    end_time = Column(DateTime)
    material_utilization = Column(Float)  # 材料利用率
    operator = Column(String(50))
    
    def __repr__(self):
        return f"<ProductionRecord(id={self.id}, shift='{self.shift}', quantity={self.produced_quantity})>"

class SystemLog(Base):
    """系统日志表"""
    __tablename__ = 'system_logs'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    level = Column(String(20), nullable=False)
    module = Column(String(100), nullable=False)
    message = Column(Text, nullable=False)
    timestamp = Column(DateTime, default=datetime.now, index=True)
    extra_data = Column(Text)  # JSON格式的额外数据
    
    def __repr__(self):
        return f"<SystemLog(id={self.id}, level='{self.level}', module='{self.module}')>"
