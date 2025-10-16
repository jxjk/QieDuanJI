from dataclasses import dataclass
from typing import List
from enum import Enum

class MaterialType(Enum):
    ALUMINUM = "铝材"
    STEEL = "钢材"

@dataclass
class MaterialSpec:
    id: int
    name: str
    material_type: MaterialType
    diameter: float  # mm
    density: float   # g/cm³
    color: str = "#3498db"
    
    @property
    def weight_per_meter(self) -> float:
        """计算每米重量 (kg/m)"""
        radius_m = self.diameter / 2000  # 半径，单位米
        area_m2 = 3.14159 * radius_m * radius_m  # 截面积，平方米
        volume_per_m = area_m2 * 1  # 每米体积，立方米
        weight_kg = volume_per_m * self.density * 1000  # 每米重量，kg
        return weight_kg

class MaterialConfig:
    def __init__(self):
        self.materials: List[MaterialSpec] = self._initialize_materials()
    
    def _initialize_materials(self) -> List[MaterialSpec]:
        """初始化24种材料配置"""
        materials = []
        
        # 12种铝材 (料位1-12)
        aluminum_diameters = [70, 80, 90, 100, 110, 120, 130, 140, 150, 160, 170, 180]
        for i, diameter in enumerate(aluminum_diameters, 1):
            materials.append(MaterialSpec(
                id=i,
                name=f"Φ{diameter}mm铝材",
                material_type=MaterialType.ALUMINUM,
                diameter=diameter,
                density=2.7,  # 铝密度
                color="#3498db"
            ))
        
        # 12种钢材 (料位13-24)
        steel_diameters = [70, 80, 90, 100, 110, 120, 130, 140, 150, 160, 170, 180]
        for i, diameter in enumerate(steel_diameters, 13):
            materials.append(MaterialSpec(
                id=i,
                name=f"Φ{diameter}mm钢材",
                material_type=MaterialType.STEEL,
                diameter=diameter,
                density=7.85,  # 钢密度
                color="#e74c3c"
            ))
        
        return materials
    
    def get_material_by_id(self, material_id: int) -> MaterialSpec:
        """根据ID获取材料规格"""
        for material in self.materials:
            if material.id == material_id:
                return material
        raise ValueError(f"材料ID {material_id} 不存在")
    
    def get_material_by_diameter(self, diameter: float, material_type: MaterialType) -> MaterialSpec:
        """根据直径和材料类型获取材料规格"""
        for material in self.materials:
            if material.diameter == diameter and material.material_type == material_type:
                return material
        raise ValueError(f"直径 {diameter} {material_type.value} 不存在")

# 全局材料配置实例
material_config = MaterialConfig()
