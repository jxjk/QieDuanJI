from datetime import datetime
from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field, validator


class MachineRunningState(str, Enum):
    """机器运行状态枚举"""
    IDLE = "idle"  # 空闲
    HOMING = "homing"  # 回零
    MOVING = "moving"  # 移动中
    LOADING = "loading"  # 上料中
    CUTTING = "cutting"  # 切割中
    ERROR = "error"  # 错误
    EMERGENCY_STOP = "emergency_stop"  # 急停


class MachineState(BaseModel):
    """机器状态模型"""
    machine_id: str = Field(default="cutting_machine_001", description="机器ID")
    running_state: MachineRunningState = Field(default=MachineRunningState.IDLE, description="运行状态")
    
    # 位置坐标 (单位: mm)
    current_x: float = Field(default=0.0, description="X轴当前位置", ge=0)
    current_z: float = Field(default=0.0, description="Z轴当前位置", ge=0)
    target_x: Optional[float] = Field(None, description="X轴目标位置", ge=0)
    target_z: Optional[float] = Field(None, description="Z轴目标位置", ge=0)
    
    # 当前加载的材料
    current_material_id: Optional[str] = Field(None, description="当前材料ID")
    current_material_type: Optional[str] = Field(None, description="当前材料类型")
    remaining_quantity: int = Field(default=0, description="剩余数量", ge=0)
    
    # 状态时间戳
    state_changed_time: datetime = Field(default_factory=datetime.now, description="状态变更时间")
    last_update_time: datetime = Field(default_factory=datetime.now, description="最后更新时间")
    
    # 性能指标
    total_orders_processed: int = Field(default=0, description="总处理订单数", ge=0)
    uptime_hours: float = Field(default=0.0, description="运行时长(小时)", ge=0)
    
    # 验证器
    @validator('current_x', 'current_z', 'target_x', 'target_z')
    def validate_position(cls, v):
        if v is not None and v < 0:
            raise ValueError('位置坐标不能为负数')
        return round(v, 2) if v is not None else v
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class Position(BaseModel):
    """位置坐标模型"""
    x: float = Field(..., description="X轴坐标", ge=0)
    z: float = Field(..., description="Z轴坐标", ge=0)
    
    @validator('x', 'z')
    def validate_coordinates(cls, v):
        return round(v, 2)
