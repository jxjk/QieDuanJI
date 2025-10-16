"""
数据验证函数模块
提供系统数据验证功能
"""
import re
from typing import Any, Dict, List, Optional, Tuple
from decimal import Decimal

from .helpers import HelperFunctions


class DataValidators:
    """数据验证器类"""
    
    # 常量定义
    MATERIAL_TYPES = ['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H', 'I', 'J', 'K', 'L',
                     'M', 'N', 'O', 'P', 'Q', 'R', 'S', 'T', 'U', 'V', 'W', 'X']
    
    MACHINE_STATES = ['IDLE', 'RUNNING', 'PAUSED', 'ALARM', 'MAINTENANCE', 'SETUP']
    
    # 坐标限制 (根据实际设备调整)
    X_AXIS_LIMITS = (0.0, 5000.0)  # mm
    Z_AXIS_LIMITS = (0.0, 1000.0)  # mm
    
    @staticmethod
    def validate_order_data(order_data: Dict[str, Any]) -> Tuple[bool, List[str]]:
        """
        验证订单数据
        
        Args:
            order_data: 订单数据字典
            
        Returns:
            (是否有效, 错误信息列表)
        """
        errors = []
        
        # 验证必填字段
        required_fields = ['order_id', 'material_type', 'diameter', 'length', 'quantity']
        for field in required_fields:
            if field not in order_data or not order_data[field]:
                errors.append(f"缺少必填字段: {field}")
        
        if errors:
            return False, errors
        
        # 验证订单ID格式
        order_id = str(order_data['order_id']).strip()
        if not re.match(r'^ORD\d{6,8}$', order_id):
            errors.append("订单ID格式不正确，应为ORD+6-8位数字")
        
        # 验证材料类型
        material_type = str(order_data['material_type']).upper()
        if material_type not in DataValidators.MATERIAL_TYPES:
            errors.append(f"材料类型无效，应为: {DataValidators.MATERIAL_TYPES}")
        
        # 验证直径
        try:
            diameter = HelperFunctions.safe_float_conversion(order_data['diameter'])
            if diameter <= 0 or diameter > 500:  # 假设最大直径500mm
                errors.append("直径必须在0-500mm范围内")
        except (ValueError, TypeError):
            errors.append("直径必须是有效数字")
        
        # 验证长度
        try:
            length = HelperFunctions.safe_float_conversion(order_data['length'])
            if length <= 0 or length > 12000:  # 假设最大长度12m
                errors.append("长度必须在0-12000mm范围内")
        except (ValueError, TypeError):
            errors.append("长度必须是有效数字")
        
        # 验证数量
        try:
            quantity = HelperFunctions.safe_int_conversion(order_data['quantity'])
            if quantity <= 0 or quantity > 1000:  # 假设最大数量1000
                errors.append("数量必须在1-1000范围内")
        except (ValueError, TypeError):
            errors.append("数量必须是有效整数")
        
        return len(errors) == 0, errors
    
    @staticmethod
    def validate_machine_state(state_data: Dict[str, Any]) -> Tuple[bool, List[str]]:
        """
        验证机器状态数据
        
        Args:
            state_data: 机器状态数据
            
        Returns:
            (是否有效, 错误信息列表)
        """
        errors = []
        
        # 验证机器状态
        machine_state = state_data.get('machine_state', '').upper()
        if machine_state not in DataValidators.MACHINE_STATES:
            errors.append(f"机器状态无效，应为: {DataValidators.MACHINE_STATES}")
        
        # 验证坐标数据
        x_pos = state_data.get('x_position')
        z_pos = state_data.get('z_position')
        
        if x_pos is not None:
            try:
                x_pos = HelperFunctions.safe_float_conversion(x_pos)
                if not DataValidators.X_AXIS_LIMITS[0] <= x_pos <= DataValidators.X_AXIS_LIMITS[1]:
                    errors.append(f"X轴坐标超出范围: {DataValidators.X_AXIS_LIMITS}")
            except (ValueError, TypeError):
                errors.append("X轴坐标必须是有效数字")
        
        if z_pos is not None:
            try:
                z_pos = HelperFunctions.safe_float_conversion(z_pos)
                if not DataValidators.Z_AXIS_LIMITS[0] <= z_pos <= DataValidators.Z_AXIS_LIMITS[1]:
                    errors.append(f"Z轴坐标超出范围: {DataValidators.Z_AXIS_LIMITS}")
            except (ValueError, TypeError):
                errors.append("Z轴坐标必须是有效数字")
        
        return len(errors) == 0, errors
    
    @staticmethod
    def validate_material_data(material_data: Dict[str, Any]) -> Tuple[bool, List[str]]:
        """
        验证材料数据
        
        Args:
            material_data: 材料数据
            
        Returns:
            (是否有效, 错误信息列表)
        """
        errors = []
        
        # 验证材料类型
        material_type = str(material_data.get('material_type', '')).upper()
        if material_type not in DataValidators.MATERIAL_TYPES:
            errors.append(f"材料类型无效，应为: {DataValidators.MATERIAL_TYPES}")
        
        # 验证库存数量
        stock_quantity = material_data.get('stock_quantity')
        if stock_quantity is not None:
            try:
                stock_quantity = HelperFunctions.safe_int_conversion(stock_quantity)
                if stock_quantity < 0:
                    errors.append("库存数量不能为负数")
            except (ValueError, TypeError):
                errors.append("库存数量必须是有效整数")
        
        # 验证位置信息
        position = material_data.get('position')
        if position is not None:
            if not isinstance(position, (int, str)) or not str(position).strip():
                errors.append("位置信息不能为空")
        
        return len(errors) == 0, errors
    
    @staticmethod
    def validate_alarm_data(alarm_data: Dict[str, Any]) -> Tuple[bool, List[str]]:
        """
        验证报警数据
        
        Args:
            alarm_data: 报警数据
            
        Returns:
            (是否有效, 错误信息列表)
        """
        errors = []
        
        required_fields = ['alarm_code', 'alarm_level', 'description']
        for field in required_fields:
            if field not in alarm_data or not alarm_data[field]:
                errors.append(f"报警数据缺少必填字段: {field}")
        
        if errors:
            return False, errors
        
        # 验证报警级别
        alarm_level = alarm_data['alarm_level'].upper()
        if alarm_level not in ['ERROR', 'WARNING', 'INFO']:
            errors.append("报警级别必须是ERROR、WARNING或INFO")
        
        # 验证报警代码格式
        alarm_code = alarm_data['alarm_code']
        if not re.match(r'^(ERR|WARN|INFO)_[A-Z]+_\d{4}$', alarm_code):
            errors.append("报警代码格式不正确")
        
        return len(errors) == 0, errors
    
    @staticmethod
    def validate_coordinates(x: float, z: float) -> Tuple[bool, List[str]]:
        """
        验证坐标值
        
        Args:
            x: X轴坐标
            z: Z轴坐标
            
        Returns:
            (是否有效, 错误信息列表)
        """
        errors = []
        
        if not isinstance(x, (int, float)) or not isinstance(z, (int, float)):
            errors.append("坐标值必须是数字")
            return False, errors
        
        if not DataValidators.X_AXIS_LIMITS[0] <= x <= DataValidators.X_AXIS_LIMITS[1]:
            errors.append(f"X轴坐标超出允许范围 {DataValidators.X_AXIS_LIMITS}")
        
        if not DataValidators.Z_AXIS_LIMITS[0] <= z <= DataValidators.Z_AXIS_LIMITS[1]:
            errors.append(f"Z轴坐标超出允许范围 {DataValidators.Z_AXIS_LIMITS}")
        
        return len(errors) == 0, errors
    
    @staticmethod
    def validate_barcode_data(barcode_data: str) -> Tuple[bool, List[str]]:
        """
        验证条码数据
        
        Args:
            barcode_data: 条码数据字符串
            
        Returns:
            (是否有效, 错误信息列表)
        """
        errors = []
        
        if not barcode_data or not barcode_data.strip():
            errors.append("条码数据不能为空")
            return False, errors
        
        # 检查最小长度
        if len(barcode_data.strip()) < 5:
            errors.append("条码数据长度不足")
        
        # 尝试解析条码数据
        try:
            parsed_data = HelperFunctions.parse_barcode_data(barcode_data)
            # 验证解析后的数据
            is_valid, data_errors = DataValidators.validate_order_data(parsed_data)
            if not is_valid:
                errors.extend(data_errors)
        except ValueError as e:
            errors.append(f"条码数据解析失败: {e}")
        
        return len(errors) == 0, errors


def validate_plc_address(address: str) -> bool:
    """
    验证PLC地址格式
    
    Args:
        address: PLC地址字符串
        
    Returns:
        是否有效
    """
    # 三菱PLC地址格式: D100, X0, Y10, M100 等
    pattern = r'^[DXYM][0-9]+$'
    return bool(re.match(pattern, address.upper()))


def validate_opcua_node_id(node_id: str) -> bool:
    """
    验证OPC UA节点ID格式
    
    Args:
        node_id: 节点ID字符串
        
    Returns:
        是否有效
    """
    # OPC UA节点ID基本格式验证
    pattern = r'^ns=[0-9]+;[isgb]=[0-9a-zA-Z_:]+$'
    return bool(re.match(pattern, node_id))
