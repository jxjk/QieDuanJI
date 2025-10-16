from datetime import datetime
from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field


class AlarmLevel(str, Enum):
    """报警级别枚举"""
    INFO = "info"  # 信息
    WARNING = "warning"  # 警告
    ERROR = "error"  # 错误
    CRITICAL = "critical"  # 严重


class AlarmCategory(str, Enum):
    """报警类别枚举"""
    SAFETY = "safety"  # 安全
    MECHANICAL = "mechanical"  # 机械
    ELECTRICAL = "electrical"  # 电气
    COMMUNICATION = "communication"  # 通信
    SOFTWARE = "software"  # 软件


class AlarmStatus(str, Enum):
    """报警状态枚举"""
    ACTIVE = "active"  # 活跃
    ACKNOWLEDGED = "acknowledged"  # 已确认
    RESOLVED = "resolved"  # 已解决


class Alarm(BaseModel):
    """报警模型"""
    alarm_code: str = Field(..., description="报警代码", min_length=1, max_length=20)
    alarm_level: AlarmLevel = Field(..., description="报警级别")
    alarm_category: AlarmCategory = Field(..., description="报警类别")
    description: str = Field(..., description="报警描述", min_length=1, max_length=200)
    detailed_message: Optional[str] = Field(None, description="详细信息")
    
    # 时间信息
    occurrence_time: datetime = Field(default_factory=datetime.now, description="发生时间")
    acknowledged_time: Optional[datetime] = Field(None, description="确认时间")
    resolved_time: Optional[datetime] = Field(None, description="解决时间")
    
    # 状态信息
    status: AlarmStatus = Field(default=AlarmStatus.ACTIVE, description="报警状态")
    acknowledged_by: Optional[str] = Field(None, description="确认人")
    
    # 关联信息
    machine_component: Optional[str] = Field(None, description="关联设备组件")
    suggested_action: Optional[str] = Field(None, description="建议处理措施")
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class AlarmCreate(BaseModel):
    """创建报警的输入模型"""
    alarm_code: str = Field(..., description="报警代码", min_length=1, max_length=20)
    alarm_level: AlarmLevel = Field(..., description="报警级别")
    alarm_category: AlarmCategory = Field(..., description="报警类别")
    description: str = Field(..., description="报警描述", min_length=1, max_length=200)
    detailed_message: Optional[str] = Field(None, description="详细信息")
    machine_component: Optional[str] = Field(None, description="关联设备组件")
    suggested_action: Optional[str] = Field(None, description="建议处理措施")


class AlarmUpdate(BaseModel):
    """更新报警的输入模型"""
    status: Optional[AlarmStatus] = Field(None, description="报警状态")
    acknowledged_by: Optional[str] = Field(None, description="确认人")
