"""
条码扫描器接口模块
支持USB和RS232通信的条码扫描器
实现订单信息解析和错误处理
"""
import serial
import threading
import time
import logging
import re
import json
from typing import Optional, Dict, Any, Callable, List
from enum import Enum

logger = logging.getLogger(__name__)

class ScannerInterface(Enum):
    """扫描器接口类型"""
    USB = "USB"
    RS232 = "RS232"

class BarcodeScanner:
    """条码扫描器类"""
    
    def __init__(self, 
                 interface: ScannerInterface = ScannerInterface.USB,
                 port: Optional[str] = None,
                 baudrate: int = 9600,
                 timeout: float = 1.0):
        """
        初始化条码扫描器
        
        Args:
            interface: 接口类型
            port: 串口端口(RS232)或设备路径(USB)
            baudrate: 波特率(RS232)
            timeout: 超时时间
        """
        self.interface = interface
        self.port = port
        self.baudrate = baudrate
        self.timeout = timeout
        self.serial_conn: Optional[serial.Serial] = None
        self.is_connected = False
        self.is_scanning = False
        self.scan_callback: Optional[Callable] = None
        self.scan_thread: Optional[threading.Thread] = None
        self.max_retries = 3
        self.retry_delay = 1.0
        
        # 条码格式配置
        self.barcode_patterns = {
            'order': re.compile(r'^ORD\d{8}\d{4}$'),  # 订单号格式: ORD202410150001
            'material': re.compile(r'^MAT[A-Z]{2}\d{3}$'),  # 材料编码格式: MATST025
            'batch': re.compile(r'^BAT\d{10}$')  # 批次号格式: BAT2024101501
        }
        
    def connect(self) -> bool:
        """
        连接条码扫描器
        
        Returns:
            bool: 连接是否成功
        """
        for attempt in range(self.max_retries):
            try:
                if self.interface == ScannerInterface.RS232:
                    if not self.port:
                        raise ValueError("RS232接口需要指定端口")
                    
                    self.serial_conn = serial.Serial(
                        port=self.port,
                        baudrate=self.baudrate,
                        timeout=self.timeout,
                        parity=serial.PARITY_NONE,
                        stopbits=serial.STOPBITS_ONE,
                        bytesize=serial.EIGHTBITS
                    )
                    
                elif self.interface == ScannerInterface.USB:
                    # USB HID设备，通常通过虚拟串口或HID接口
                    if self.port:
                        self.serial_conn = serial.Serial(
                            port=self.port,
                            baudrate=115200,  # USB通常使用更高波特率
                            timeout=self.timeout
                        )
                    else:
                        # 尝试自动检测USB设备
                        self.serial_conn = self._auto_detect_usb_device()
                
                if self.serial_conn and self.serial_conn.is_open:
                    self.is_connected = True
                    logger.info(f"成功连接到条码扫描器: {self.interface.value} {self.port}")
                    return True
                else:
                    raise ConnectionError("无法打开扫描器连接")
                    
            except Exception as e:
                logger.warning(f"条码扫描器连接尝试 {attempt + 1}/{self.max_retries} 失败: {e}")
                if attempt < self.max_retries - 1:
                    time.sleep(self.retry_delay)
                    continue
                else:
                    logger.error(f"条码扫描器连接失败，已重试{self.max_retries}次")
                    self.is_connected = False
                    return False
    
    def _auto_detect_usb_device(self) -> Optional[serial.Serial]:
        """
        自动检测USB条码扫描器
        
        Returns:
            Optional[serial.Serial]: 串口连接对象
        """
        # 常见USB虚拟串口设备
        common_ports = ['/dev/ttyUSB0', '/dev/ttyUSB1', '/dev/ttyACM0', '/dev/ttyACM1']
        
        if sys.platform.startswith('win'):
            common_ports = [f'COM{i}' for i in range(1, 10)]
        
        for port in common_ports:
            try:
                ser = serial.Serial(port, 115200, timeout=1.0)
                # 发送测试命令
                ser.write(b'\r')
                time.sleep(0.1)
                response = ser.read_all()
                if response:
                    logger.info(f"检测到USB扫描器在端口: {port}")
                    return ser
                else:
                    ser.close()
            except (serial.SerialException, OSError):
                continue
        
        logger.warning("未找到可用的USB条码扫描器")
        return None
    
    def disconnect(self):
        """断开条码扫描器连接"""
        self.stop_continuous_scan()
        
        if self.serial_conn:
            try:
                self.serial_conn.close()
            except Exception as e:
                logger.error(f"断开扫描器连接时出错: {e}")
            finally:
                self.serial_conn = None
        
        self.is_connected = False
        logger.info("条码扫描器连接已断开")
    
    def read_barcode(self, timeout: Optional[float] = None) -> Optional[str]:
        """
        读取单个条码
        
        Args:
            timeout: 读取超时时间，None使用默认超时
            
        Returns:
            Optional[str]: 读取到的条码，超时或失败返回None
        """
        if not self.is_connected or not self.serial_conn:
            raise ConnectionError("条码扫描器未连接")
        
        try:
            read_timeout = timeout if timeout is not None else self.timeout
            original_timeout = self.serial_conn.timeout
            
            # 临时设置超时
            self.serial_conn.timeout = read_timeout
            
            # 读取数据
            data = self.serial_conn.readline().decode('utf-8', errors='ignore').strip()
            
            # 恢复原始超时设置
            self.serial_conn.timeout = original_timeout
            
            if data:
                logger.info(f"读取到条码: {data}")
                return data
            else:
                return None
                
        except Exception as e:
            logger.error(f"读取条码失败: {e}")
            return None
    
    def _continuous_scan_loop(self):
        """连续扫描循环"""
        logger.info("开始连续扫描")
        
        while self.is_scanning and self.is_connected:
            try:
                barcode = self.read_barcode(timeout=0.1)
                if barcode and self.scan_callback:
                    # 在新线程中执行回调，避免阻塞扫描
                    callback_thread = threading.Thread(
                        target=self._execute_callback,
                        args=(barcode,)
                    )
                    callback_thread.daemon = True
                    callback_thread.start()
                
            except Exception as e:
                logger.error(f"连续扫描过程中出错: {e}")
                if self.is_scanning:  # 如果仍然在扫描状态，稍后重试
                    time.sleep(0.1)
    
    def _execute_callback(self, barcode: str):
        """执行回调函数"""
        try:
            parsed_data = self.parse_order_info(barcode)
            self.scan_callback(barcode, parsed_data)
        except Exception as e:
            logger.error(f"执行扫描回调时出错: {e}")
    
    def start_continuous_scan(self, callback: Callable):
        """
        开始连续扫描模式
        
        Args:
            callback: 扫描到条码时的回调函数
        """
        if not self.is_connected:
            raise ConnectionError("条码扫描器未连接")
        
        if self.is_scanning:
            logger.warning("连续扫描已在运行")
            return
        
        self.scan_callback = callback
        self.is_scanning = True
        
        self.scan_thread = threading.Thread(target=self._continuous_scan_loop)
        self.scan_thread.daemon = True
        self.scan_thread.start()
        
        logger.info("连续扫描模式已启动")
    
    def stop_continuous_scan(self):
        """停止连续扫描模式"""
        self.is_scanning = False
        self.scan_callback = None
        
        if self.scan_thread and self.scan_thread.is_alive():
            self.scan_thread.join(timeout=2.0)
            self.scan_thread = None
        
        logger.info("连续扫描模式已停止")
    
    def parse_order_info(self, barcode_data: str) -> Dict[str, Any]:
        """
        解析条码中的订单信息
        
        Args:
            barcode_data: 条码数据
            
        Returns:
            Dict[str, Any]: 解析后的订单信息
            
        Raises:
            ValueError: 条码格式错误时抛出
        """
        # 清理数据
        clean_data = barcode_data.strip()
        
        # 检查条码格式
        barcode_type = self._identify_barcode_type(clean_data)
        
        if barcode_type == 'order':
            return self._parse_order_barcode(clean_data)
        elif barcode_type == 'material':
            return self._parse_material_barcode(clean_data)
        elif barcode_type == 'batch':
            return self._parse_batch_barcode(clean_data)
        else:
            # 尝试解析为JSON格式
            try:
                return json.loads(clean_data)
            except json.JSONDecodeError:
                # 尝试其他自定义格式
                return self._parse_custom_format(clean_data)
    
    def _identify_barcode_type(self, barcode: str) -> str:
        """
        识别条码类型
        
        Args:
            barcode: 条码数据
            
        Returns:
            str: 条码类型 ('order', 'material', 'batch', 'unknown')
        """
        for barcode_type, pattern in self.barcode_patterns.items():
            if pattern.match(barcode):
                return barcode_type
        return 'unknown'
    
    def _parse_order_barcode(self, barcode: str) -> Dict[str, Any]:
        """
        解析订单条码
        
        Args:
            barcode: 订单条码
            
        Returns:
            Dict[str, Any]: 订单信息
        """
        # 示例格式: ORD202410150001
        try:
            order_info = {
                'barcode_type': 'order',
                'order_id': barcode,
                'order_date': f"{barcode[3:7]}-{barcode[7:9]}-{barcode[9:11]}",  # 提取日期
                'order_sequence': int(barcode[11:15]),
                'material_type': None,  # 需要从系统查询
                'diameter': None,
                'length': None,
                'quantity': None
            }
            logger.debug(f"解析订单条码: {order_info}")
            return order_info
            
        except Exception as e:
            logger.error(f"解析订单条码失败: {e}")
            raise ValueError(f"无效的订单条码格式: {barcode}")
    
    def _parse_material_barcode(self, barcode: str) -> Dict[str, Any]:
        """
        解析材料条码
        
        Args:
            barcode: 材料条码
            
        Returns:
            Dict[str, Any]: 材料信息
        """
        # 示例格式: MATST025 (材料类型ST, 直径25mm)
        try:
            material_type = barcode[3:5]
            diameter = int(barcode[5:8])
            
            material_info = {
                'barcode_type': 'material',
                'material_code': barcode,
                'material_type': material_type,
                'diameter': diameter,
                'description': self._get_material_description(material_type)
            }
            logger.debug(f"解析材料条码: {material_info}")
            return material_info
            
        except Exception as e:
            logger.error(f"解析材料条码失败: {e}")
            raise ValueError(f"无效的材料条码格式: {barcode}")
    
    def _parse_batch_barcode(self, barcode: str) -> Dict[str, Any]:
        """
        解析批次条码
        
        Args:
            barcode: 批次条码
            
        Returns:
            Dict[str, Any]: 批次信息
        """
        # 示例格式: BAT2024101501
        try:
            batch_info = {
                'barcode_type': 'batch',
                'batch_id': barcode,
                'production_date': f"{barcode[3:7]}-{barcode[7:9]}-{barcode[9:11]}",
                'batch_number': int(barcode[11:13]),
                'material_lot': None  # 需要从系统查询
            }
            logger.debug(f"解析批次条码: {batch_info}")
            return batch_info
            
        except Exception as e:
            logger.error(f"解析批次条码失败: {e}")
            raise ValueError(f"无效的批次条码格式: {barcode}")
    
    def _parse_custom_format(self, barcode: str) -> Dict[str, Any]:
        """
        解析自定义格式条码
        
        Args:
            barcode: 条码数据
            
        Returns:
            Dict[str, Any]: 解析后的信息
        """
        # 支持分隔符格式: TYPE|VALUE1|VALUE2|...
        if '|' in barcode:
            parts = barcode.split('|')
            if len(parts) >= 2:
                return {
                    'barcode_type': 'custom',
                    'format_type': parts[0],
                    'values': parts[1:],
                    'raw_data': barcode
                }
        
        # 支持键值对格式: key1=value1;key2=value2
        if '=' in barcode and ';' in barcode:
            result = {'barcode_type': 'key_value', 'raw_data': barcode}
            pairs = barcode.split(';')
            for pair in pairs:
                if '=' in pair:
                    key, value = pair.split('=', 1)
                    result[key.strip()] = value.strip()
            return result
        
        # 默认返回原始数据
        return {
            'barcode_type': 'unknown',
            'raw_data': barcode
        }
    
    def _get_material_description(self, material_type: str) -> str:
        """
        获取材料类型描述
        
        Args:
            material_type: 材料类型代码
            
        Returns:
            str: 材料描述
        """
        material_descriptions = {
            'ST': '碳钢',
            'SS': '不锈钢',
            'AL': '铝合金',
            'CU': '铜合金'
        }
        return material_descriptions.get(material_type, '未知材料')
    
    def test_scanning(self, duration: int = 10) -> List[str]:
        """
        测试扫描功能
        
        Args:
            duration: 测试持续时间(秒)
            
        Returns:
            List[str]: 扫描到的条码列表
        """
        if not self.is_connected:
            self.connect()
            if not self.is_connected:
                return []
        
        scanned_codes = []
        start_time = time.time()
        
        logger.info(f"开始扫描测试，持续时间: {duration}秒")
        
        def test_callback(barcode: str, parsed_data: Dict[str, Any]):
            scanned_codes.append(barcode)
            print(f"扫描到条码: {barcode}")
            print(f"解析结果: {parsed_data}")
        
        try:
            self.start_continuous_scan(test_callback)
            time.sleep(duration)
            
        finally:
            self.stop_continuous_scan()
        
        logger.info(f"扫描测试完成，共扫描到 {len(scanned_codes)} 个条码")
        return scanned_codes
    
    def __enter__(self):
        """上下文管理器入口"""
        self.connect()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """上下文管理器出口"""
        self.disconnect()

# 使用示例
if __name__ == "__main__":
    import sys
    
    # 示例用法
    scanner = BarcodeScanner(ScannerInterface.USB, "COM3")
    
    with scanner:
        # 测试扫描
        codes = scanner.test_scanning(5)
        print(f"测试扫描结果: {codes}")
        
        # 单次扫描
        barcode = scanner.read_barcode(timeout=5)
        if barcode:
            order_info = scanner.parse_order_info(barcode)
            print(f"解析的订单信息: {order_info}")
