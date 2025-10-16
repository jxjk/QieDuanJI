from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field, validator


class MaterialStatus(str, Enum):
    """材料状态枚举"""
    AVAILABLE = "available"  # 可用
    IN_USE = "in_use"  # 使用中
    EMPTY = "empty"  # 空料
    MAINTENANCE = "maintenance"  # 维护中


class MaterialType(str, Enum):
    """材料类型枚举 - 根据需求规格中的24种材料配置"""
    CARBON_STEEL = "carbon_steel"  # 碳钢
    STAINLESS_STEEL = "stainless_steel"  # 不锈钢
    ALUMINUM = "aluminum"  # 铝
    COPPER = "copper"  # 铜
    BRASS = "brass"  # 黄铜
    # 可根据实际需求添加更多材料类型


class Material(BaseModel):
    """材料数据模型"""
    material_id: str = Field(..., description="材料ID", min_length=1, max_length=20)
    material_type: MaterialType = Field(..., description="材料类型")
    specification: str = Field(..., description="规格描述", min_length=1, max_length=50)
    diameter: float = Field(..., description="直径(mm)", gt=0)
    length: float = Field(..., description="长度(mm)", gt=0)
    stock_quantity: int = Field(..., description="库存数量", ge=0)
    max_capacity: int = Field(..., description="最大容量", gt=0)
    
    rack_position: str = Field(..., description="料架位置", min_length=1, max_length=10)
    status: MaterialStatus = Field(default=MaterialStatus.AVAILABLE, description="材料状态")
    
    # 计算属性
    @property
    def usage_rate(self) -> float:
        """材料使用率"""
        if self.max_capacity == 0:
            return 0.0
        return (self.stock_quantity / self.max_capacity) * 100
    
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
    
    @validator('stock_quantity')
    def validate_stock_quantity(cls, v, values):
        max_capacity = values.get('max_capacity')
        if max_capacity and v > max_capacity:
            raise ValueError('库存数量不能超过最大容量')
        return v


class MaterialCreate(BaseModel):
    """创建材料的输入模型"""
    material_type: MaterialType = Field(..., description="材料类型")
    specification: str = Field(..., description="规格描述", min_length=1, max_length=50)
    diameter: float = Field(..., description="直径(mm)", gt=0)
    length: float = Field(..., description="长度(mm)", gt=0)
    stock_quantity: int = Field(..., description="库存数量", ge=0)
    max_capacity: int = Field(..., description="最大容量", gt=0)
    rack_position: str = Field(..., description="料架位置", min_length=1, max_length=10)


class MaterialUpdate(BaseModel):
    """更新材料的输入模型"""
    stock_quantity: Optional[int] = Field(None, description="库存数量", ge=0)
    status: Optional[MaterialStatus] = Field(None, description="材料状态")
