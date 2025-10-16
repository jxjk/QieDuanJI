"""
订单管理服务
负责订单扫描、解析、队列管理、优先级排序和状态跟踪
"""
import logging
import threading
from datetime import datetime
from typing import List, Dict, Optional
from enum import Enum
from ..models.order import Order, OrderStatus
from ..interfaces.database_interface import DatabaseInterface
from ..interfaces.opcua_interface import OPCUAInterface

class OrderPriority(Enum):
    URGENT = 1
    HIGH = 2
    NORMAL = 3
    LOW = 4

class OrderService:
    """订单管理服务类"""
    
    def __init__(self, db_interface: DatabaseInterface, opcua_interface: OPCUAInterface):
        self.logger = logging.getLogger(__name__)
        self.db_interface = db_interface
        self.opcua_interface = opcua_interface
        self.order_queue: List[Order] = []
        self.current_order: Optional[Order] = None
        self._lock = threading.RLock()
        
        # 配置参数
        self.max_queue_size = 20
        self.scan_timeout = 5  # 秒
        
    def scan_order(self, barcode_data: str) -> Dict:
        """
        扫描并解析订单条码
        
        Args:
            barcode_data: 条码扫描数据
            
        Returns:
            解析结果字典
        """
        try:
            self.logger.info(f"开始扫描订单条码: {barcode_data}")
            
            # 验证条码格式
            if not self._validate_barcode_format(barcode_data):
                raise ValueError("无效的条码格式")
            
            # 解析条码数据
            order_data = self._parse_barcode(barcode_data)
            
            # 创建订单对象
            order = Order(
                order_id=order_data['order_id'],
                material_type=order_data['material_type'],
                diameter=order_data['diameter'],
                length=order_data['length'],
                quantity=order_data['quantity'],
                priority=OrderPriority(order_data.get('priority', 3)),
                scan_time=datetime.now()
            )
            
            # 添加到队列
            success = self._add_to_queue(order)
            
            if success:
                self.logger.info(f"订单 {order.order_id} 扫描成功并添加到队列")
                return {
                    'success': True,
                    'order_id': order.order_id,
                    'message': '订单扫描成功'
                }
            else:
                raise Exception("订单队列已满，无法添加新订单")
                
        except Exception as e:
            self.logger.error(f"订单扫描失败: {str(e)}")
            return {
                'success': False,
                'error': str(e),
                'message': f'订单扫描失败: {str(e)}'
            }
    
    def _validate_barcode_format(self, barcode_data: str) -> bool:
        """验证条码格式"""
        # 基本的条码格式验证
        if not barcode_data or len(barcode_data) < 10:
            return False
            
        # 这里可以根据实际条码格式添加更复杂的验证
        return True
    
    def _parse_barcode(self, barcode_data: str) -> Dict:
        """
        解析条码数据
        
        假设条码格式: ORDERID_MATERIAL_DIAMETER_LENGTH_QUANTITY_PRIORITY
        例如: ORD001_STEEL_25.0_6000_100_2
        """
        try:
            parts = barcode_data.split('_')
            if len(parts) < 5:
                raise ValueError("条码数据格式不正确")
            
            return {
                'order_id': parts[0],
                'material_type': parts[1],
                'diameter': float(parts[2]),
                'length': float(parts[3]),
                'quantity': int(parts[4]),
                'priority': int(parts[5]) if len(parts) > 5 else 3
            }
        except (ValueError, IndexError) as e:
            raise ValueError(f"条码解析失败: {str(e)}")
    
    def _add_to_queue(self, order: Order) -> bool:
        """添加订单到队列"""
        with self._lock:
            if len(self.order_queue) >= self.max_queue_size:
                return False
                
            self.order_queue.append(order)
            self._sort_queue_by_priority()
            return True
    
    def _sort_queue_by_priority(self):
        """按优先级排序订单队列"""
        self.order_queue.sort(key=lambda x: x.priority.value)
    
    def get_next_order(self) -> Optional[Order]:
        """获取下一个待处理的订单"""
        with self._lock:
            if not self.order_queue:
                return None
                
            next_order = self.order_queue[0]
            
            # 验证订单状态
            if self._validate_order_for_processing(next_order):
                self.current_order = next_order
                self.order_queue.pop(0)
                self.current_order.status = OrderStatus.PROCESSING
                self.current_order.start_time = datetime.now()
                
                # 保存到数据库
                self.db_interface.save_order(self.current_order)
                
                return self.current_order
            else:
                self.logger.warning(f"订单 {next_order.order_id} 不满足处理条件")
                return None
    
    def _validate_order_for_processing(self, order: Order) -> bool:
        """验证订单是否满足处理条件"""
        # 检查材料库存
        material_available = self._check_material_availability(
            order.material_type, order.diameter
        )
        
        # 检查设备状态
        machine_ready = self.opcua_interface.get_machine_status() == "READY"
        
        return material_available and machine_ready
    
    def _check_material_availability(self, material_type: str, diameter: float) -> bool:
        """检查材料可用性"""
        # 这里调用材料服务检查库存
        # 暂时返回True，实际实现中需要集成材料服务
        return True
    
    def complete_current_order(self, success: bool = True):
        """完成当前订单"""
        with self._lock:
            if self.current_order:
                self.current_order.status = (
                    OrderStatus.COMPLETED if success else OrderStatus.FAILED
                )
                self.current_order.end_time = datetime.now()
                self.current_order = None
    
    def cancel_order(self, order_id: str) -> bool:
        """取消指定订单"""
        with self._lock:
            # 如果是当前订单
            if self.current_order and self.current_order.order_id == order_id:
                self.current_order.status = OrderStatus.CANCELLED
                self.current_order = None
                return True
            
            # 如果在队列中
            for i, order in enumerate(self.order_queue):
                if order.order_id == order_id:
                    order.status = OrderStatus.CANCELLED
                    self.order_queue.pop(i)
                    return True
            
            return False
    
    def get_queue_status(self) -> Dict:
        """获取队列状态"""
        with self._lock:
            return {
                'current_order': self.current_order.to_dict() if self.current_order else None,
                'queue_length': len(self.order_queue),
                'queue_orders': [order.to_dict() for order in self.order_queue],
                'max_queue_size': self.max_queue_size
            }
    
    def clear_queue(self):
        """清空订单队列"""
        with self._lock:
            self.order_queue.clear()
            if self.current_order:
                self.current_order.status = OrderStatus.CANCELLED
                self.current_order = None
