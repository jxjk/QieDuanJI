"""
三菱PLC通信模块
实现三菱MC协议通信，支持读写寄存器和线圈
包含连接管理、错误处理和重试机制
"""
import socket
import struct
import time
import logging
from typing import Optional, Union, List
from enum import Enum

logger = logging.getLogger(__name__)

class PLCDeviceType(Enum):
    """三菱PLC设备类型"""
    # 位设备
    X = 0x9C  # 输入继电器
    Y = 0x9D  # 输出继电器
    M = 0x90  # 内部继电器
    B = 0xA0  # 链接继电器
    # 字设备
    D = 0xA8  # 数据寄存器
    W = 0xB4  # 链接寄存器
    R = 0xAF  # 文件寄存器

class MitsubishiPLC:
    """三菱PLC通信类"""
    
    def __init__(self, host: str, port: int = 5000, station_no: int = 0xFF):
        """
        初始化PLC连接
        
        Args:
            host: PLC IP地址
            port: 端口号，默认5000
            station_no: 站号，默认0xFF
        """
        self.host = host
        self.port = port
        self.station_no = station_no
        self.socket: Optional[socket.socket] = None
        self.is_connected = False
        self.timeout = 5.0
        self.max_retries = 3
        self.retry_delay = 1.0
        
    def connect(self) -> bool:
        """
        连接PLC
        
        Returns:
            bool: 连接是否成功
        """
        try:
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.socket.settimeout(self.timeout)
            self.socket.connect((self.host, self.port))
            self.is_connected = True
            logger.info(f"成功连接到PLC: {self.host}:{self.port}")
            return True
        except Exception as e:
            logger.error(f"连接PLC失败: {e}")
            self.is_connected = False
            return False
    
    def disconnect(self):
        """断开PLC连接"""
        if self.socket:
            try:
                self.socket.close()
            except Exception as e:
                logger.error(f"断开PLC连接时出错: {e}")
            finally:
                self.socket = None
        self.is_connected = False
        logger.info("PLC连接已断开")
    
    def _build_read_command(self, device_type: PLCDeviceType, address: int, points: int) -> bytes:
        """
        构建读取命令帧
        
        Args:
            device_type: 设备类型
            address: 起始地址
            points: 读取点数
            
        Returns:
            bytes: 命令帧
        """
        # 副头部
        subheader = b'\x50\x00'
        # 访问路径
        access_path = b'\xFF\xFF\x03\x00'
        # 命令: 批量读取
        command = b'\x01\x04'
        # 子命令
        subcommand = b'\x00\x00'
        
        # 设备信息
        device_code = device_type.value.to_bytes(1, 'big')
        # 地址转为3字节
        address_bytes = address.to_bytes(3, 'big')
        # 设备点数
        points_bytes = points.to_bytes(2, 'big')
        
        # 构建数据部分
        data = device_code + address_bytes + points_bytes
        
        # 构建完整帧
        frame = (subheader + 
                self.station_no.to_bytes(1, 'big') +
                access_path +
                command +
                subcommand +
                len(data).to_bytes(2, 'little') +
                data)
        
        return frame
    
    def _build_write_command(self, device_type: PLCDeviceType, address: int, data: List[int]) -> bytes:
        """
        构建写入命令帧
        
        Args:
            device_type: 设备类型
            address: 起始地址
            data: 写入数据列表
            
        Returns:
            bytes: 命令帧
        """
        # 副头部
        subheader = b'\x50\x00'
        # 访问路径
        access_path = b'\xFF\xFF\x03\x00'
        # 命令: 批量写入
        command = b'\x01\x14'
        # 子命令
        subcommand = b'\x00\x00'
        
        # 设备信息
        device_code = device_type.value.to_bytes(1, 'big')
        address_bytes = address.to_bytes(3, 'big')
        points_bytes = len(data).to_bytes(2, 'big')
        
        # 构建数据部分
        data_bytes = b''
        for value in data:
            if device_type in [PLCDeviceType.X, PLCDeviceType.Y, PLCDeviceType.M, PLCDeviceType.B]:
                # 位设备写入
                data_bytes += value.to_bytes(1, 'big')
            else:
                # 字设备写入
                data_bytes += value.to_bytes(2, 'little')
        
        frame_data = device_code + address_bytes + points_bytes + data_bytes
        
        # 构建完整帧
        frame = (subheader + 
                self.station_no.to_bytes(1, 'big') +
                access_path +
                command +
                subcommand +
                len(frame_data).to_bytes(2, 'little') +
                frame_data)
        
        return frame
    
    def _parse_response(self, response: bytes, is_bit: bool = False) -> List[int]:
        """
        解析PLC响应
        
        Args:
            response: 响应数据
            is_bit: 是否为位数据
            
        Returns:
            List[int]: 解析后的数据列表
        """
        try:
            # 检查响应头
            if len(response) < 11:
                raise ValueError("响应数据长度不足")
            
            # 跳过头部11字节
            data_start = 11
            data_length = len(response) - data_start
            
            if is_bit:
                # 位数据解析
                return list(response[data_start:data_start + data_length])
            else:
                # 字数据解析
                result = []
                for i in range(0, data_length, 2):
                    if i + 1 < data_length:
                        value = struct.unpack('<H', response[data_start+i:data_start+i+2])[0]
                        result.append(value)
                return result
                
        except Exception as e:
            logger.error(f"解析PLC响应失败: {e}")
            raise
    
    def _execute_with_retry(self, operation, *args, **kwargs):
        """
        带重试机制的执行方法
        
        Args:
            operation: 要执行的操作函数
            *args: 位置参数
            **kwargs: 关键字参数
            
        Returns:
            操作结果
        """
        last_exception = None
        
        for attempt in range(self.max_retries):
            try:
                if not self.is_connected and attempt == 0:
                    self.connect()
                
                if self.is_connected:
                    return operation(*args, **kwargs)
                    
            except (socket.timeout, socket.error, ConnectionError) as e:
                last_exception = e
                logger.warning(f"PLC通信尝试 {attempt + 1}/{self.max_retries} 失败: {e}")
                
                # 断开连接以便重连
                self.disconnect()
                
                if attempt < self.max_retries - 1:
                    time.sleep(self.retry_delay)
                    continue
        
        # 所有重试都失败
        error_msg = f"PLC通信失败，已重试{self.max_retries}次"
        logger.error(error_msg)
        if last_exception:
            raise last_exception
        else:
            raise ConnectionError(error_msg)
    
    def read_registers(self, address: int, count: int = 1) -> List[int]:
        """
        读取寄存器数据
        
        Args:
            address: 起始地址
            count: 读取数量
            
        Returns:
            List[int]: 寄存器值列表
        """
        def _read():
            command = self._build_read_command(PLCDeviceType.D, address, count)
            self.socket.send(command)
            response = self.socket.recv(1024)
            return self._parse_response(response, is_bit=False)
        
        return self._execute_with_retry(_read)
    
    def write_registers(self, address: int, values: List[int]) -> bool:
        """
        写入寄存器数据
        
        Args:
            address: 起始地址
            values: 要写入的值列表
            
        Returns:
            bool: 写入是否成功
        """
        def _write():
            command = self._build_write_command(PLCDeviceType.D, address, values)
            self.socket.send(command)
            response = self.socket.recv(1024)
            # 检查写入是否成功
            return len(response) >= 11 and response[9:11] == b'\x00\x00'
        
        return self._execute_with_retry(_write)
    
    def read_coils(self, address: int, count: int = 1) -> List[int]:
        """
        读取线圈状态
        
        Args:
            address: 起始地址
            count: 读取数量
            
        Returns:
            List[int]: 线圈状态列表 (0或1)
        """
        def _read():
            command = self._build_read_command(PLCDeviceType.M, address, count)
            self.socket.send(command)
            response = self.socket.recv(1024)
            return self._parse_response(response, is_bit=True)
        
        return self._execute_with_retry(_read)
    
    def write_coil(self, address: int, value: int) -> bool:
        """
        写入单个线圈
        
        Args:
            address: 地址
            value: 值 (0或1)
            
        Returns:
            bool: 写入是否成功
        """
        return self.write_coils(address, [value])
    
    def write_coils(self, address: int, values: List[int]) -> bool:
        """
        写入多个线圈
        
        Args:
            address: 起始地址
            values: 要写入的值列表 (0或1)
            
        Returns:
            bool: 写入是否成功
        """
        def _write():
            command = self._build_write_command(PLCDeviceType.M, address, values)
            self.socket.send(command)
            response = self.socket.recv(1024)
            return len(response) >= 11 and response[9:11] == b'\x00\x00'
        
        return self._execute_with_retry(_write)
    
    def __enter__(self):
        """上下文管理器入口"""
        self.connect()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """上下文管理器出口"""
        self.disconnect()

# 使用示例
if __name__ == "__main__":
    # 示例用法
    with MitsubishiPLC("192.168.1.100", 5000) as plc:
        # 读取D100开始的2个寄存器
        registers = plc.read_registers(100, 2)
        print(f"寄存器值: {registers}")
        
        # 写入D200寄存器
        plc.write_registers(200, [1234])
        
        # 读取M10开始的5个线圈
        coils = plc.read_coils(10, 5)
        print(f"线圈状态: {coils}")
        
        # 写入M20线圈为ON
        plc.write_coil(20, 1)
