"""
传感器接口模块
负责传感器数据采集，包括激光测距仪和光电传感器
"""

import logging
import time
from abc import ABC, abstractmethod
from enum import Enum
from typing import List, Dict, Any, Optional

logger = logging.getLogger(__name__)


class SensorType(Enum):
    """传感器类型"""
    LASER_DISTANCE = "激光测距仪"
    PHOTOELECTRIC = "光电传感器"
    BARCODE_SCANNER = "条码扫描器"


class SensorStatus(Enum):
    """传感器状态"""
    NORMAL = "正常"
    ERROR = "错误"
    OFFLINE = "离线"
    BUSY = "繁忙"


class SensorInterface(ABC):
    """传感器接口抽象类"""

    @abstractmethod
    def read_distance(self) -> Optional[float]:
        """读取激光测距仪距离值"""
        pass

    @abstractmethod
    def read_material_present(self) -> bool:
        """读取光电传感器材料在位状态"""
        pass

    @abstractmethod
    def scan_barcode(self) -> Optional[str]:
        """扫描条码"""
        pass

    @abstractmethod
    def get_sensor_status(self, sensor_type: SensorType) -> SensorStatus:
        """获取传感器状态"""
        pass

    @abstractmethod
    def initialize_sensors(self) -> bool:
        """初始化所有传感器"""
        pass


class HardwareSensorInterface(SensorInterface):
    """硬件传感器接口实现"""

    def __init__(self):
        self._sensor_status = {
            SensorType.LASER_DISTANCE: SensorStatus.OFFLINE,
            SensorType.PHOTOELECTRIC: SensorStatus.OFFLINE,
            SensorType.BARCODE_SCANNER: SensorStatus.OFFLINE
        }
        self._is_initialized = False
        
        # 模拟数据
        self._distance_value = 1500.0  # mm
        self._material_present = False
        self._barcode_data = None

    def initialize_sensors(self) -> bool:
        """初始化所有传感器"""
        try:
            logger.info("开始初始化传感器...")
            
            # 模拟传感器初始化过程
            time.sleep(0.1)
            
            # 初始化激光测距仪
            if self._init_laser_sensor():
                self._sensor_status[SensorType.LASER_DISTANCE] = SensorStatus.NORMAL
            else:
                self._sensor_status[SensorType.LASER_DISTANCE] = SensorStatus.ERROR
                logger.error("激光测距仪初始化失败")

            # 初始化光电传感器
            if self._init_photoelectric_sensor():
                self._sensor_status[SensorType.PHOTOELECTRIC] = SensorStatus.NORMAL
            else:
                self._sensor_status[SensorType.PHOTOELECTRIC] = SensorStatus.ERROR
                logger.error("光电传感器初始化失败")

            # 初始化条码扫描器
            if self._init_barcode_scanner():
                self._sensor_status[SensorType.BARCODE_SCANNER] = SensorStatus.NORMAL
            else:
                self._sensor_status[SensorType.BARCODE_SCANNER] = SensorStatus.ERROR
                logger.error("条码扫描器初始化失败")

            self._is_initialized = all(
                status == SensorStatus.NORMAL 
                for status in self._sensor_status.values()
            )
            
            if self._is_initialized:
                logger.info("所有传感器初始化成功")
            else:
                logger.warning("部分传感器初始化失败")

            return self._is_initialized

        except Exception as e:
            logger.error(f"传感器初始化异常: {e}")
            return False

    def _init_laser_sensor(self) -> bool:
        """初始化激光测距仪"""
        # 模拟激光传感器初始化
        time.sleep(0.05)
        return True

    def _init_photoelectric_sensor(self) -> bool:
        """初始化光电传感器"""
        # 模拟光电传感器初始化
        time.sleep(0.05)
        return True

    def _init_barcode_scanner(self) -> bool:
        """初始化条码扫描器"""
        # 模拟条码扫描器初始化
        time.sleep(0.05)
        return True

    def read_distance(self) -> Optional[float]:
        """读取激光测距仪距离值"""
        if self._sensor_status[SensorType.LASER_DISTANCE] != SensorStatus.NORMAL:
            logger.error("激光测距仪未就绪")
            return None

        try:
            # 模拟读取激光测距仪数据
            # 在实际实现中，这里会通过4-20mA模拟量或通信协议读取距离值
            
            # 添加一些随机波动模拟真实测量
            import random
            fluctuation = random.uniform(-0.1, 0.1)
            measured_distance = self._distance_value + fluctuation
            
            logger.debug(f"激光测距仪读数: {measured_distance:.2f}mm")
            return measured_distance

        except Exception as e:
            logger.error(f"读取激光测距仪数据失败: {e}")
            return None

    def read_material_present(self) -> bool:
        """读取光电传感器材料在位状态"""
        if self._sensor_status[SensorType.PHOTOELECTRIC] != SensorStatus.NORMAL:
            logger.error("光电传感器未就绪")
            return False

        try:
            # 模拟读取光电传感器状态
            # 在实际实现中，这里会读取数字量输入信号
            
            # 模拟材料状态变化
            self._material_present = not self._material_present  # 仅为演示
            
            status = self._material_present
            logger.debug(f"光电传感器材料在位状态: {'有材料' if status else '无材料'}")
            return status

        except Exception as e:
            logger.error(f"读取光电传感器状态失败: {e}")
            return False

    def scan_barcode(self) -> Optional[str]:
        """扫描条码"""
        if self._sensor_status[SensorType.BARCODE_SCANNER] != SensorStatus.NORMAL:
            logger.error("条码扫描器未就绪")
            return None

        try:
            # 模拟条码扫描过程
            self._sensor_status[SensorType.BARCODE_SCANNER] = SensorStatus.BUSY
            
            # 模拟扫描时间
            time.sleep(0.2)
            
            # 模拟扫描结果
            import random
            barcode = f"MAT{random.randint(1000, 9999)}"
            self._barcode_data = barcode
            
            self._sensor_status[SensorType.BARCODE_SCANNER] = SensorStatus.NORMAL
            logger.info(f"条码扫描结果: {barcode}")
            return barcode

        except Exception as e:
            logger.error(f"条码扫描失败: {e}")
            self._sensor_status[SensorType.BARCODE_SCANNER] = SensorStatus.ERROR
            return None

    def get_sensor_status(self, sensor_type: SensorType) -> SensorStatus:
        """获取传感器状态"""
        return self._sensor_status.get(sensor_type, SensorStatus.OFFLINE)

    def get_all_sensor_status(self) -> Dict[SensorType, SensorStatus]:
        """获取所有传感器状态"""
        return self._sensor_status.copy()

    def set_test_distance(self, distance: float):
        """设置测试距离值（仅用于模拟）"""
        self._distance_value = distance

    def set_test_material_present(self, present: bool):
        """设置测试材料状态（仅用于模拟）"""
        self._material_present = present


# 工厂函数
def create_sensor_interface(interface_type: str = "hardware") -> SensorInterface:
    """创建传感器接口实例"""
    if interface_type == "hardware":
        return HardwareSensorInterface()
    elif interface_type == "simulation":
        from .sensor_simulation import SimulationSensorInterface
        return SimulationSensorInterface()
    else:
        raise ValueError(f"不支持的传感器接口类型: {interface_type}")
