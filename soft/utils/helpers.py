"""
通用辅助函数模块
提供系统常用的工具函数
"""
import json
import logging
import time
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Union
from decimal import Decimal, ROUND_HALF_UP


class HelperFunctions:
    """辅助函数类"""
    
    @staticmethod
    def format_decimal(value: Union[float, str, int], precision: int = 2) -> Decimal:
        """
        格式化小数，避免浮点数精度问题
        
        Args:
            value: 输入值
            precision: 精度位数
            
        Returns:
            格式化后的Decimal值
        """
        try:
            if isinstance(value, str):
                value = float(value)
            decimal_value = Decimal(str(value))
            return decimal_value.quantize(Decimal(f'0.{"0" * precision}'), rounding=ROUND_HALF_UP)
        except (ValueError, TypeError):
            return Decimal('0')
    
    @staticmethod
    def calculate_cycle_time(start_time: datetime, end_time: datetime) -> float:
        """
        计算周期时间
        
        Args:
            start_time: 开始时间
            end_time: 结束时间
            
        Returns:
            周期时间（秒）
        """
        if not isinstance(start_time, datetime) or not isinstance(end_time, datetime):
            raise ValueError("start_time和end_time必须是datetime类型")
        
        duration = end_time - start_time
        return round(duration.total_seconds(), 2)
    
    @staticmethod
    def validate_coordinates(x: float, z: float, x_limit: tuple, z_limit: tuple) -> bool:
        """
        验证坐标是否在允许范围内
        
        Args:
            x: X轴坐标
            z: Z轴坐标
            x_limit: X轴限制范围 (min, max)
            z_limit: Z轴限制范围 (min, max)
            
        Returns:
            是否在有效范围内
        """
        return (x_limit[0] <= x <= x_limit[1] and 
                z_limit[0] <= z <= z_limit[1])
    
    @staticmethod
    def parse_barcode_data(barcode_data: str) -> Dict[str, Any]:
        """
        解析条码数据
        
        Args:
            barcode_data: 条码字符串数据
            
        Returns:
            解析后的订单数据字典
        """
        try:
            # 尝试JSON解析
            if barcode_data.strip().startswith('{'):
                return json.loads(barcode_data)
            
            # 简单分隔符解析 (格式: 订单ID|材料类型|直径|长度|数量)
            parts = barcode_data.split('|')
            if len(parts) >= 5:
                return {
                    'order_id': parts[0],
                    'material_type': parts[1],
                    'diameter': float(parts[2]),
                    'length': float(parts[3]),
                    'quantity': int(parts[4])
                }
            else:
                raise ValueError(f"条码数据格式不正确: {barcode_data}")
                
        except (json.JSONDecodeError, ValueError, IndexError) as e:
            logging.error(f"条码数据解析失败: {e}")
            raise ValueError(f"条码数据解析失败: {barcode_data}")
    
    @staticmethod
    def generate_alarm_code(level: str, category: str, sequence: int) -> str:
        """
        生成报警代码
        
        Args:
            level: 报警级别 (E: 错误, W: 警告, I: 信息)
            category: 报警类别
            sequence: 序列号
            
        Returns:
            报警代码
        """
        level_map = {'E': 'ERR', 'W': 'WARN', 'I': 'INFO'}
        level_code = level_map.get(level.upper(), 'UNKN')
        return f"{level_code}_{category}_{sequence:04d}"
    
    @staticmethod
    def calculate_material_usage(original_length: float, used_length: float) -> Dict[str, float]:
        """
        计算材料利用率
        
        Args:
            original_length: 原始长度
            used_length: 已使用长度
            
        Returns:
            利用率统计字典
        """
        if original_length <= 0:
            return {'usage_rate': 0.0, 'waste_rate': 0.0, 'waste_length': 0.0}
        
        usage_rate = (used_length / original_length) * 100
        waste_rate = 100 - usage_rate
        waste_length = original_length - used_length
        
        return {
            'usage_rate': round(usage_rate, 2),
            'waste_rate': round(waste_rate, 2),
            'waste_length': round(waste_length, 2)
        }
    
    @staticmethod
    def safe_float_conversion(value: Any, default: float = 0.0) -> float:
        """
        安全浮点数转换
        
        Args:
            value: 输入值
            default: 转换失败时的默认值
            
        Returns:
            转换后的浮点数
        """
        try:
            return float(value)
        except (ValueError, TypeError):
            return default
    
    @staticmethod
    def safe_int_conversion(value: Any, default: int = 0) -> int:
        """
        安全整数转换
        
        Args:
            value: 输入值
            default: 转换失败时的默认值
            
        Returns:
            转换后的整数
        """
        try:
            return int(value)
        except (ValueError, TypeError):
            return default


def retry_on_exception(max_retries: int = 3, delay: float = 1.0, 
                      exceptions: tuple = (Exception,)):
    """
    异常重试装饰器
    
    Args:
        max_retries: 最大重试次数
        delay: 重试延迟（秒）
        exceptions: 需要重试的异常类型
    """
    def decorator(func):
        def wrapper(*args, **kwargs):
            last_exception = None
            for attempt in range(max_retries):
                try:
                    return func(*args, **kwargs)
                except exceptions as e:
                    last_exception = e
                    logging.warning(f"函数 {func.__name__} 第 {attempt + 1} 次执行失败: {e}")
                    if attempt < max_retries - 1:
                        time.sleep(delay)
            raise last_exception
        return wrapper
    return decorator


class PerformanceTimer:
    """性能计时器"""
    
    def __init__(self, name: str = "操作"):
        self.name = name
        self.start_time = None
        self.end_time = None
    
    def __enter__(self):
        self.start_time = time.time()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.end_time = time.time()
        duration = self.end_time - self.start_time
        logging.info(f"{self.name} 耗时: {duration:.3f}秒")
    
    def get_duration(self) -> float:
        """获取持续时间"""
        if self.start_time and self.end_time:
            return self.end_time - self.start_time
        return 0.0
