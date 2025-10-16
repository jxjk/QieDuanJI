"""
安全系统模块
负责急停系统监控、限位保护检查和安全联锁处理
"""

import logging
import time
from abc import ABC, abstractmethod
from enum import Enum
from typing import Dict, List, Optional, Callable

logger = logging.getLogger(__name__)


class SafetyEvent(Enum):
    """安全事件类型"""
    EMERGENCY_STOP = "急停"
    X_AXIS_LIMIT = "X轴限位"
    Z_AXIS_LIMIT = "Z轴限位"
    SAFETY_DOOR = "安全门"
    OVERLOAD = "过载"
    OVERTRAVEL = "超程"


class SafetyStatus(Enum):
    """安全状态"""
    NORMAL = "正常"
    WARNING = "警告"
    FAULT = "故障"
    EMERGENCY = "急停"


class SafetySystemInterface(ABC):
    """安全系统接口抽象类"""

    @abstractmethod
    def initialize(self) -> bool:
        """初始化安全系统"""
        pass

    @abstractmethod
    def check_emergency_stop(self) -> bool:
        """检查急停状态"""
        pass

    @abstractmethod
    def check_limit_switches(self) -> Dict[str, bool]:
        """检查限位开关状态"""
        pass

    @abstractmethod
    def check_safety_door(self) -> bool:
        """检查安全门状态"""
        pass

    @abstractmethod
    def get_safety_status(self) -> SafetyStatus:
        """获取安全系统状态"""
        pass

    @abstractmethod
    def reset_safety_system(self) -> bool:
        """复位安全系统"""
        pass

    @abstractmethod
    def add_safety_callback(self, event: SafetyEvent, callback: Callable):
        """添加安全事件回调"""
        pass


class HardwareSafetySystem(SafetySystemInterface):
    """硬件安全系统实现"""

    def __init__(self):
        self._safety_status = SafetyStatus.NORMAL
        self._emergency_stop_active = False
        self._limit_switches = {
            'x_positive': False,  # X轴正限位
            'x_negative': False,  # X轴负限位  
            'z_positive': False,  # Z轴正限位
            'z_negative': False   # Z轴负限位
        }
        self._safety_door_open = False
        self._callbacks = {}
        self._monitoring = False
        self._monitor_thread = None

    def initialize(self) -> bool:
        """初始化安全系统"""
        try:
            logger.info("初始化安全系统...")
            
            # 模拟安全系统初始化
            time.sleep(0.1)
            
            # 初始化安全继电器
            if not self._init_safety_relay():
                logger.error("安全继电器初始化失败")
                return False

            # 初始化限位开关
            if not self._init_limit_switches():
                logger.error("限位开关初始化失败")
                return False

            # 启动安全监控
            self._start_safety_monitoring()
            
            logger.info("安全系统初始化完成")
            return True

        except Exception as e:
            logger.error(f"安全系统初始化异常: {e}")
            return False

    def _init_safety_relay(self) -> bool:
        """初始化安全继电器"""
        # 模拟安全继电器初始化
        time.sleep(0.05)
        return True

    def _init_limit_switches(self) -> bool:
        """初始化限位开关"""
        # 模拟限位开关初始化
        time.sleep(0.05)
        return True

    def _start_safety_monitoring(self):
        """启动安全监控"""
        self._monitoring = True
        logger.info("安全监控已启动")

    def stop_safety_monitoring(self):
        """停止安全监控"""
        self._monitoring = False
        logger.info("安全监控已停止")

    def check_emergency_stop(self) -> bool:
        """检查急停状态"""
        # 模拟读取急停按钮状态
        # 在实际实现中，这里会读取安全继电器的状态
        
        if self._emergency_stop_active:
            self._safety_status = SafetyStatus.EMERGENCY
            logger.warning("急停按钮被按下")
            self._trigger_callback(SafetyEvent.EMERGENCY_STOP)
        else:
            if self._safety_status == SafetyStatus.EMERGENCY:
                self._safety_status = SafetyStatus.NORMAL
        
        return self._emergency_stop_active

    def check_limit_switches(self) -> Dict[str, bool]:
        """检查限位开关状态"""
        triggered_limits = {}
        
        for axis, triggered in self._limit_switches.items():
            if triggered:
                triggered_limits[axis] = True
                self._safety_status = SafetyStatus.FAULT
                
                # 触发对应的事件回调
                if 'x_' in axis:
                    self._trigger_callback(SafetyEvent.X_AXIS_LIMIT)
                elif 'z_' in axis:
                    self._trigger_callback(SafetyEvent.Z_AXIS_LIMIT)
                
                logger.warning(f"限位开关触发: {axis}")
        
        return triggered_limits

    def check_safety_door(self) -> bool:
        """检查安全门状态"""
        if self._safety_door_open:
            self._safety_status = SafetyStatus.FAULT
            self._trigger_callback(SafetyEvent.SAFETY_DOOR)
            logger.warning("安全门打开")
        
        return self._safety_door_open

    def get_safety_status(self) -> SafetyStatus:
        """获取安全系统状态"""
        # 综合检查所有安全状态
        self.check_emergency_stop()
        self.check_limit_switches()
        self.check_safety_door()
        
        return self._safety_status

    def reset_safety_system(self) -> bool:
        """复位安全系统"""
        try:
            # 复位安全继电器
            self._emergency_stop_active = False
            self._safety_door_open = False
            
            # 复位限位开关状态
            for limit in self._limit_switches:
                self._limit_switches[limit] = False
            
            self._safety_status = SafetyStatus.NORMAL
            logger.info("安全系统复位完成")
            return True
            
        except Exception as e:
            logger.error(f"安全系统复位失败: {e}")
            return False

    def add_safety_callback(self, event: SafetyEvent, callback: Callable):
        """添加安全事件回调"""
        if event not in self._callbacks:
            self._callbacks[event] = []
        self._callbacks[event].append(callback)
        logger.debug(f"为事件 {event.value} 添加回调函数")

    def _trigger_callback(self, event: SafetyEvent):
        """触发事件回调"""
        if event in self._callbacks:
            for callback in self._callbacks[event]:
                try:
                    callback(event)
                except Exception as e:
                    logger.error(f"安全事件回调执行失败: {e}")

    # 测试方法
    def simulate_emergency_stop(self, active: bool):
        """模拟急停状态（仅用于测试）"""
        self._emergency_stop_active = active
        logger.info(f"模拟急停: {'激活' if active else '解除'}")

    def simulate_limit_trigger(self, limit_name: str, triggered: bool):
        """模拟限位触发（仅用于测试）"""
        if limit_name in self._limit_switches:
            self._limit_switches[limit_name] = triggered
            logger.info(f"模拟限位 {limit_name}: {'触发' if triggered else '复位'}")

    def simulate_safety_door(self, open: bool):
        """模拟安全门状态（仅用于测试）"""
        self._safety_door_open = open
        logger.info(f"模拟安全门: {'打开' if open else '关闭'}")

    def get_detailed_status(self) -> Dict[str, any]:
        """获取详细安全状态"""
        return {
            'safety_status': self.get_safety_status(),
            'emergency_stop': self.check_emergency_stop(),
            'limit_switches': self.check_limit_switches(),
            'safety_door': self.check_safety_door(),
            'monitoring_active': self._monitoring
        }


# 工厂函数
def create_safety_system(system_type: str = "hardware") -> SafetySystemInterface:
    """创建安全系统实例"""
    if system_type == "hardware":
        return HardwareSafetySystem()
    elif system_type == "simulation":
        from .safety_simulation import SimulationSafetySystem
        return SimulationSafetySystem()
    else:
        raise ValueError(f"不支持的安全系统类型: {system_type}")
