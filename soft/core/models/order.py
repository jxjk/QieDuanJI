from datetime import datetime
from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field, validator


class OrderStatus(str, Enum):
    """订单状态枚举"""
    PENDING = "pending"  # 待处理
    PROCESSING = "processing"  # 处理中
    COMPLETED = "completed"  # 已完成
    CANCELLED = "cancelled"  # 已取消


class OrderPriority(str, Enum):
    """订单优先级枚举"""
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"
    URGENT = "urgent"


class Order(BaseModel):
    """订单数据模型"""
    order_id: str = Field(..., description="订单ID", min_length=1, max_length=50)
    material_type: str = Field(..., description="材料类型", min_length=1, max_length=20)
    diameter: float = Field(..., description="直径(mm)", gt=0)
    length: float = Field(..., description="长度(mm)", gt=0)
    quantity: int = Field(..., description="数量", gt=0)
    
    status: OrderStatus = Field(default=OrderStatus.PENDING, description="订单状态")
    priority: OrderPriority = Field(default=OrderPriority.NORMAL, description="优先级")
    created_time: datetime = Field(default_factory=datetime.now, description="创建时间")
    start_time: Optional[datetime] = Field(None, description="开始处理时间")
    completed_time: Optional[datetime] = Field(None, description="完成时间")
    
    # 验证器
    @validator('diameter')
    def validate_diameter(cls, v):
        if v <= 0:
            raise ValueError('直径必须大于0')
        return round(v, 2)
    
    @validator('length')
    def validate_length(cls, v):
        if v <= 0:
            raise ValueError('长度必须大于0')
        return round(v, 2)
    
    @validator('quantity')
    def validate_quantity(cls, v):
        if v <= 0:
            raise ValueError('数量必须大于0')
        return v
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class OrderCreate(BaseModel):
    """创建订单的输入模型"""
    material_type: str = Field(..., description="材料类型", min_length=1, max_length=20)
    diameter: float = Field(..., description="直径(mm)", gt=0)
    length: float = Field(..., description="长度(mm)", gt=0)
    quantity: int = Field(..., description="数量", gt=0)
    priority: OrderPriority = Field(default=OrderPriority.NORMAL, description="优先级")


class OrderUpdate(BaseModel):
    """更新订单的输入模型"""
    status: Optional[OrderStatus] = Field(None, description="订单状态")
    priority: Optional[OrderPriority] = Field(None, description="优先级")
