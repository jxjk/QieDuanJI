"""
报警服务
负责报警检测和处理、报警历史记录、报警通知机制
"""
import logging
import threading
import smtplib
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Callable
from enum import Enum
from dataclasses import dataclass
from ..models.alarm import Alarm, AlarmLevel, AlarmStatus

@dataclass
class NotificationConfig:
    """报警通知配置"""
    email_enabled: bool = False
    sms_enabled: bool = False
    sound_enabled: bool = True
    auto_acknowledge: bool = False
    email_recipients: List[str] = None
    
    def __post_init__(self):
        if self.email_recipients is None:
            self.email_recipients = []

class AlarmService:
    """报警服务类"""
    
    def __init__(self, db_interface, plc_interface):
        self.logger = logging.getLogger(__name__)
        self.db_interface = db_interface
        self.plc_interface = plc_interface
        
        # 报警状态
        self.active_alarms: List[Alarm] = []
        self.alarm_history: List[Alarm] = []
        self._alarm_callbacks: List[Callable] = []
        
        # 配置
        self.notification_config = NotificationConfig()
        self.auto_clear_intervals = {
            AlarmLevel.INFO: timedelta(hours=1),
            AlarmLevel.WARNING: timedelta(hours=2),
            AlarmLevel.ERROR: timedelta(days=1),
            AlarmLevel.CRITICAL: None  # 不自动清除
        }
        
        self._lock = threading.RLock()
        self._monitoring = False
        self._monitor_thread: Optional[threading.Thread] = None
        
        # 初始化报警规则
        self._init_alarm_rules()
    
    def _init_alarm_rules(self):
        """初始化报警规则"""
        self.alarm_rules = {
            'emergency_stop': {
                'level': AlarmLevel.CRITICAL,
                'message': '急停按钮被按下',
                'auto_clear': False
            },
            'safety_door_open': {
                'level': AlarmLevel.ERROR,
                'message': '安全门未关闭',
                'auto_clear': True
            },
            'over_temperature': {
                'level': AlarmLevel.WARNING,
                'message': '设备温度过高',
                'auto_clear': True
            },
            'servo_fault': {
                'level': AlarmLevel.ERROR,
                'message': '伺服驱动器故障',
                'auto_clear': False
            },
            'limit_switch_triggered': {
                'level': AlarmLevel.ERROR,
                'message': '限位开关触发',
                'auto_clear': False
            },
            'communication_timeout': {
                'level': AlarmLevel.ERROR,
                'message': '通信超时',
                'auto_clear': True
            },
            'low_material': {
                'level': AlarmLevel.WARNING,
                'message': '材料不足',
                'auto_clear': True
            }
        }
    
    def start_monitoring(self):
        """开始报警监控"""
        with self._lock:
            if self._monitoring:
                self.logger.warning("报警监控已在运行")
                return
            
            self._monitoring = True
            self._monitor_thread = threading.Thread(
                target=self._monitor_loop,
                daemon=True,
                name="AlarmMonitor"
            )
            self._monitor_thread.start()
            self.logger.info("报警监控已启动")
    
    def stop_monitoring(self):
        """停止报警监控"""
        with self._lock:
            self._monitoring = False
            if self._monitor_thread:
                self._monitor_thread.join(timeout=5)
            self.logger.info("报警监控已停止")
    
    def _monitor_loop(self):
        """报警监控循环"""
        while self._monitoring:
            try:
                self._check_alarm_conditions()
                self._check_auto_clear()
                threading.Event().wait(1)  # 1秒检查一次
            except Exception as e:
                self.logger.error(f"报警监控循环异常: {str(e)}")
                threading.Event().wait(5)  # 异常时等待5秒
    
    def _check_alarm_conditions(self):
        """检查报警条件"""
        try:
            # 读取PLC状态
            plc_status = self.plc_interface.read_status()
            
            # 检查急停
            if plc_status.get('emergency_stop', False):
                self.trigger_alarm('emergency_stop')
            else:
                self.clear_alarm('emergency_stop')
            
            # 检查安全门
            if not plc_status.get('safety_door_closed', True):
                self.trigger_alarm('safety_door_open')
            else:
                self.clear_alarm('safety_door_open')
            
            # 检查温度
            temperature = plc_status.get('temperature', 0)
            if temperature > 80:  # 假设80度为高温阈值
                self.trigger_alarm('over_temperature')
            else:
                self.clear_alarm('over_temperature')
            
            # 检查伺服状态
            if plc_status.get('servo_fault', False):
                self.trigger_alarm('servo_fault')
            else:
                self.clear_alarm('servo_fault')
            
            # 检查限位开关
            if any(plc_status.get('limit_switches', {}).values()):
                self.trigger_alarm('limit_switch_triggered')
            else:
                self.clear_alarm('limit_switch_triggered')
                
        except Exception as e:
            self.trigger_alarm('communication_timeout', {'error': str(e)})
    
    def trigger_alarm(self, alarm_code: str, additional_data: Dict = None) -> Alarm:
        """
        触发报警
        
        Args:
            alarm_code: 报警代码
            additional_data: 附加数据
            
        Returns:
            报警对象
        """
        with self._lock:
            # 检查是否已存在相同报警
            for alarm in self.active_alarms:
                if alarm.code == alarm_code and alarm.status == AlarmStatus.ACTIVE:
                    return alarm
            
            # 获取报警规则
            rule = self.alarm_rules.get(alarm_code)
            if not rule:
                self.logger.warning(f"未知的报警代码: {alarm_code}")
                rule = {
                    'level': AlarmLevel.WARNING,
                    'message': f'未知报警: {alarm_code}',
                    'auto_clear': True
                }
            
            # 创建报警对象
            alarm = Alarm(
                code=alarm_code,
                level=rule['level'],
                message=rule['message'],
                timestamp=datetime.now(),
                additional_data=additional_data or {}
            )
            
            # 添加到活动报警列表
            self.active_alarms.append(alarm)
            
            # 保存到历史记录
            self.alarm_history.append(alarm)
            self.db_interface.save_alarm(alarm)
            
            # 发送通知
            self._send_notification(alarm)
            
            # 触发回调
            self._trigger_callbacks(alarm, 'triggered')
            
            self.logger.warning(f"报警触发: {alarm.code} - {alarm.message}")
            
            return alarm
    
    def clear_alarm(self, alarm_code: str, clear_reason: str = "自动清除") -> bool:
        """
        清除报警
        
        Args:
            alarm_code: 报警代码
            clear_reason: 清除原因
            
        Returns:
            是否成功清除
        """
        with self._lock:
            for i, alarm in enumerate(self.active_alarms):
                if alarm.code == alarm_code and alarm.status == AlarmStatus.ACTIVE:
                    alarm.status = AlarmStatus.CLEARED
                    alarm.clear_time = datetime.now()
                    alarm.clear_reason = clear_reason
                    
                    # 从活动报警移除
                    self.active_alarms.pop(i)
                    
                    # 更新数据库
                    self.db_interface.update_alarm(alarm)
                    
                    # 触发回调
                    self._trigger_callbacks(alarm, 'cleared')
                    
                    self.logger.info(f"报警清除: {alarm.code} - {clear_reason}")
                    return True
            
            return False
    
    def acknowledge_alarm(self, alarm_code: str, user: str = "System") -> bool:
        """
        确认报警
        
        Args:
            alarm_code: 报警代码
            user: 确认用户
            
        Returns:
            是否成功确认
        """
        with self._lock:
            for alarm in self.active_alarms:
                if alarm.code == alarm_code and alarm.status == AlarmStatus.ACTIVE:
                    alarm.acknowledged = True
                    alarm.acknowledge_time = datetime.now()
                    alarm.acknowledged_by = user
                    
                    # 更新数据库
                    self.db_interface.update_alarm(alarm)
                    
                    # 触发回调
                    self._trigger_callbacks(alarm, 'acknowledged')
                    
                    self.logger.info(f"报警确认: {alarm.code} by {user}")
                    return True
            
            return False
    
    def _check_auto_clear(self):
        """检查自动清除条件"""
        current_time = datetime.now()
        
        for alarm in self.active_alarms[:]:  # 创建副本用于迭代
            if alarm.auto_clear:
                clear_interval = self.auto_clear_intervals.get(alarm.level)
                if clear_interval and current_time - alarm.timestamp > clear_interval:
                    self.clear_alarm(alarm.code, "自动超时清除")
    
    def _send_notification(self, alarm: Alarm):
        """发送报警通知"""
        try:
            # 声音通知
            if self.notification_config.sound_enabled:
                self._play_alarm_sound(alarm.level)
            
            # 邮件通知 (仅限严重报警)
            if (self.notification_config.email_enabled and 
                alarm.level in [AlarmLevel.ERROR, AlarmLevel.CRITICAL]):
                self._send_email_notification(alarm)
            
            # 自动确认
            if (self.notification_config.auto_acknowledge and 
                alarm.level == AlarmLevel.INFO):
                self.acknowledge_alarm(alarm.code)
                
        except Exception as e:
            self.logger.error(f"报警通知发送失败: {str(e)}")
    
    def _play_alarm_sound(self, level: AlarmLevel):
        """播放报警声音"""
        # 这里可以实现声音播放逻辑
        # 根据报警级别播放不同的声音
        pass
    
    def _send_email_notification(self, alarm: Alarm):
        """发送邮件通知"""
        try:
            # 这里实现邮件发送逻辑
            # 需要配置SMTP服务器等信息
            subject = f"棒材切断机报警 - {alarm.level.value}"
            body = f"""
            报警信息:
            代码: {alarm.code}
            级别: {alarm.level.value}
            消息: {alarm.message}
            时间: {alarm.timestamp.strftime('%Y-%m-%d %H:%M:%S')}
            """
            
            # 实际实现中需要配置SMTP
            # with smtplib.SMTP('smtp.server.com') as server:
            #     server.send_message(...)
            
            self.logger.info(f"邮件通知已发送: {alarm.code}")
            
        except Exception as e:
            self.logger.error(f"邮件发送失败: {str(e)}")
    
    def _trigger_callbacks(self, alarm: Alarm, action: str):
        """触发回调函数"""
        for callback in self._alarm_callbacks:
            try:
                callback(alarm, action)
            except Exception as e:
                self.logger.error(f"报警回调执行失败: {str(e)}")
    
    def register_callback(self, callback: Callable):
        """注册报警回调函数"""
        with self._lock:
            if callback not in self._alarm_callbacks:
                self._alarm_callbacks.append(callback)
    
    def unregister_callback(self, callback: Callable):
        """注销报警回调函数"""
        with self._lock:
            if callback in self._alarm_callbacks:
                self._alarm_callbacks.remove(callback)
    
    def get_active_alarms(self) -> List[Alarm]:
        """获取活动报警列表"""
        with self._lock:
            return self.active_alarms.copy()
    
    def get_alarm_history(self, hours: int = 24) -> List[Alarm]:
        """获取报警历史"""
        with self._lock:
            cutoff_time = datetime.now() - timedelta(hours=hours)
            return [
                alarm for alarm in self.alarm_history 
                if alarm.timestamp >= cutoff_time
            ]
    
    def get_alarm_statistics(self) -> Dict:
        """获取报警统计"""
        with self._lock:
            total_count = len(self.alarm_history)
            active_count = len(self.active_alarms)
            
            level_count = {level: 0 for level in AlarmLevel}
            for alarm in self.alarm_history:
                level_count[alarm.level] += 1
            
            return {
                'total_alarms': total_count,
                'active_alarms': active_count,
                'by_level': level_count,
                'acknowledged_count': sum(1 for a in self.active_alarms if a.acknowledged)
            }
