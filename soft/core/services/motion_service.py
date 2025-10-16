"""
运动控制服务
负责运动控制协调、路径规划调用、位置验证和安全检查
"""
import logging
import threading
import time
from typing import Dict, Optional, Tuple
from enum import Enum
from ..models.machine_state import MachineState, AxisState
from ..algorithms.path_planning import PathPlanner
from ..interfaces.plc_interface import PLCInterface
from ..interfaces.opcua_interface import OPCUAInterface

class MotionStatus(Enum):
    IDLE = "idle"
    MOVING = "moving"
    HOMING = "homing"
    ERROR = "error"
    STOPPED = "stopped"

class MotionService:
    """运动控制服务类"""
    
    def __init__(self, plc_interface: PLCInterface, opcua_interface: OPCUAInterface):
        self.logger = logging.getLogger(__name__)
        self.plc_interface = plc_interface
        self.opcua_interface = opcua_interface
        self.path_planner = PathPlanner()
        
        # 运动状态
        self.motion_status = MotionStatus.IDLE
        self.current_position = {'x': 0.0, 'z': 0.0}
        self.target_position = {'x': 0.0, 'z': 0.0}
        
        # 配置参数
        self.x_axis_tolerance = 0.5  # mm
        self.z_axis_tolerance = 0.2  # mm
        self.max_x_speed = 100.0  # mm/s
        self.max_z_speed = 50.0   # mm/s
        
        self._lock = threading.RLock()
        self._stop_event = threading.Event()
        
    def move_to_position(self, x_target: float, z_target: float, 
                        speed: float = 50.0) -> Dict:
        """
        移动到指定位置
        
        Args:
            x_target: X轴目标位置
            z_target: Z轴目标位置
            speed: 移动速度百分比
            
        Returns:
            移动结果字典
        """
        with self._lock:
            try:
                # 安全检查
                safety_check = self._perform_safety_check()
                if not safety_check['safe']:
                    return {
                        'success': False,
                        'error': safety_check['reason'],
                        'message': '安全检查失败'
                    }
                
                # 位置验证
                if not self._validate_target_position(x_target, z_target):
                    return {
                        'success': False,
                        'error': '目标位置超出安全范围',
                        'message': '位置验证失败'
                    }
                
                # 路径规划
                path_result = self.path_planner.plan_path(
                    start=self.current_position,
                    end={'x': x_target, 'z': z_target},
                    obstacles=[]  # 实际实现中需要获取障碍物信息
                )
                
                if not path_result['success']:
                    return {
                        'success': False,
                        'error': path_result.get('error', '路径规划失败'),
                        'message': '无法规划安全路径'
                    }
                
                # 设置目标位置
                self.target_position = {'x': x_target, 'z': z_target}
                self.motion_status = MotionStatus.MOVING
                self._stop_event.clear()
                
                # 执行移动
                move_success = self._execute_movement(
                    path_result['path'], 
                    min(speed, 100.0)
                )
                
                if move_success:
                    self.current_position = self.target_position
                    self.motion_status = MotionStatus.IDLE
                    return {
                        'success': True,
                        'message': '移动完成',
                        'final_position': self.current_position
                    }
                else:
                    self.motion_status = MotionStatus.ERROR
                    return {
                        'success': False,
                        'error': '移动执行失败',
                        'message': '运动控制异常'
                    }
                    
            except Exception as e:
                self.logger.error(f"移动操作失败: {str(e)}")
                self.motion_status = MotionStatus.ERROR
                return {
                    'success': False,
                    'error': str(e),
                    'message': '移动操作异常'
                }
    
    def _perform_safety_check(self) -> Dict:
        """执行安全检查"""
        try:
            # 检查急停状态
            emergency_stop = self.plc_interface.read_emergency_stop()
            if emergency_stop:
                return {'safe': False, 'reason': '急停按钮被按下'}
            
            # 检查安全门状态
            safety_door = self.plc_interface.read_safety_door()
            if not safety_door:
                return {'safe': False, 'reason': '安全门未关闭'}
            
            # 检查限位开关
            limit_status = self.plc_interface.read_limit_switches()
            if any(limit_status.values()):
                return {'safe': False, 'reason': '限位开关触发'}
            
            # 检查伺服使能状态
            servo_enabled = self.plc_interface.check_servo_enabled()
            if not servo_enabled:
                return {'safe': False, 'reason': '伺服未使能'}
            
            return {'safe': True, 'reason': '所有安全检查通过'}
            
        except Exception as e:
            self.logger.error(f"安全检查异常: {str(e)}")
            return {'safe': False, 'reason': f'安全检查异常: {str(e)}'}
    
    def _validate_target_position(self, x_target: float, z_target: float) -> bool:
        """验证目标位置是否在安全范围内"""
        # X轴范围检查 (根据实际设备调整)
        if not (0 <= x_target <= 6000):  # 假设最大行程6000mm
            return False
        
        # Z轴范围检查
        if not (0 <= z_target <= 1000):  # 假设最大行程1000mm
            return False
            
        return True
    
    def _execute_movement(self, path: List[Dict], speed: float) -> bool:
        """执行实际移动"""
        try:
            # 设置运动参数
            self.plc_interface.set_motion_parameters(speed)
            
            # 按路径点逐个移动
            for point in path:
                if self._stop_event.is_set():
                    self.logger.warning("移动被停止")
                    return False
                
                # 发送位置指令到PLC
                success = self.plc_interface.move_to_point(
                    x_position=point['x'],
                    z_position=point['z']
                )
                
                if not success:
                    self.logger.error(f"移动到点 {point} 失败")
                    return False
                
                # 等待到达目标位置
                if not self._wait_for_position_reached(point, timeout=30):
                    self.logger.error(f"移动到点 {point} 超时")
                    return False
            
            return True
            
        except Exception as e:
            self.logger.error(f"移动执行异常: {str(e)}")
            return False
    
    def _wait_for_position_reached(self, target_point: Dict, timeout: float) -> bool:
        """等待到达目标位置"""
        start_time = time.time()
        
        while time.time() - start_time < timeout:
            if self._stop_event.is_set():
                return False
            
            # 读取实际位置
            current_pos = self.plc_interface.read_actual_position()
            
            # 检查位置误差
            x_error = abs(current_pos['x'] - target_point['x'])
            z_error = abs(current_pos['z'] - target_point['z'])
            
            if x_error <= self.x_axis_tolerance and z_error <= self.z_axis_tolerance:
                return True
            
            time.sleep(0.1)  # 100ms检查一次
        
        return False
    
    def stop_motion(self, emergency: bool = False):
        """停止运动"""
        with self._lock:
            self._stop_event.set()
            
            if emergency:
                # 紧急停止
                self.plc_interface.emergency_stop()
                self.motion_status = MotionStatus.STOPPED
            else:
                # 平滑停止
                self.plc_interface.smooth_stop()
                self.motion_status = MotionStatus.IDLE
            
            self.logger.info("运动已停止" + ("(紧急停止)" if emergency else ""))
    
    def home_all_axes(self) -> Dict:
        """所有轴回零"""
        with self._lock:
            try:
                self.motion_status = MotionStatus.HOMING
                
                # 执行回零
                homing_success = self.plc_interface.home_all_axes()
                
                if homing_success:
                    self.current_position = {'x': 0.0, 'z': 0.0}
                    self.motion_status = MotionStatus.IDLE
                    return {
                        'success': True,
                        'message': '回零完成',
                        'position': self.current_position
                    }
                else:
                    self.motion_status = MotionStatus.ERROR
                    return {
                        'success': False,
                        'error': '回零失败',
                        'message': '轴回零异常'
                    }
                    
            except Exception as e:
                self.logger.error(f"回零操作失败: {str(e)}")
                self.motion_status = MotionStatus.ERROR
                return {
                    'success': False,
                    'error': str(e),
                    'message': '回零操作异常'
                }
    
    def get_motion_status(self) -> Dict:
        """获取运动状态"""
        with self._lock:
            return {
                'status': self.motion_status.value,
                'current_position': self.current_position,
                'target_position': self.target_position,
                'is_moving': self.motion_status == MotionStatus.MOVING,
                'is_homing': self.motion_status == MotionStatus.HOMING,
                'in_error': self.motion_status == MotionStatus.ERROR
            }
    
    def validate_position_accuracy(self) -> Dict:
        """验证位置精度"""
        try:
            # 读取编码器位置
            encoder_pos = self.plc_interface.read_encoder_position()
            
            # 计算误差
            x_error = abs(encoder_pos['x'] - self.current_position['x'])
            z_error = abs(encoder_pos['z'] - self.current_position['z'])
            
            x_ok = x_error <= self.x_axis_tolerance
            z_ok = z_error <= self.z_axis_tolerance
            
            return {
                'success': x_ok and z_ok,
                'x_axis': {
                    'actual': encoder_pos['x'],
                    'expected': self.current_position['x'],
                    'error': x_error,
                    'within_tolerance': x_ok
                },
                'z_axis': {
                    'actual': encoder_pos['z'],
                    'expected': self.current_position['z'],
                    'error': z_error,
                    'within_tolerance': z_ok
                }
            }
            
        except Exception as e:
            self.logger.error(f"位置精度验证失败: {str(e)}")
            return {
                'success': False,
                'error': str(e)
            }
