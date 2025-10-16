"""
OPC UA客户端模块
实现与切断机的OPC UA通信，支持参数传输和数据订阅
"""
import asyncio
import logging
from typing import Optional, Dict, Any, Callable, List
from datetime import datetime
import threading
import time

try:
    from asyncua import Client, Node
    from asyncua.ua import VariantType, DataValue
except ImportError:
    raise ImportError("请安装asyncua库: pip install asyncua")

logger = logging.getLogger(__name__)

class OPCUAClient:
    """OPC UA客户端类"""
    
    def __init__(self, endpoint: str, timeout: int = 10):
        """
        初始化OPC UA客户端
        
        Args:
            endpoint: OPC UA服务器端点
            timeout: 连接超时时间(秒)
        """
        self.endpoint = endpoint
        self.timeout = timeout
        self.client: Optional[Client] = None
        self.is_connected = False
        self.subscription_handlers = {}
        self._monitor_thread: Optional[threading.Thread] = None
        self._monitor_running = False
        self.max_retries = 3
        self.retry_delay = 2.0
        
    async def connect(self) -> bool:
        """
        连接OPC UA服务器
        
        Returns:
            bool: 连接是否成功
        """
        for attempt in range(self.max_retries):
            try:
                self.client = Client(self.endpoint, timeout=self.timeout)
                await self.client.connect()
                self.is_connected = True
                logger.info(f"成功连接到OPC UA服务器: {self.endpoint}")
                return True
                
            except Exception as e:
                logger.warning(f"OPC UA连接尝试 {attempt + 1}/{self.max_retries} 失败: {e}")
                if attempt < self.max_retries - 1:
                    await asyncio.sleep(self.retry_delay)
                    continue
                else:
                    logger.error(f"OPC UA连接失败，已重试{self.max_retries}次")
                    self.is_connected = False
                    return False
    
    async def disconnect(self):
        """断开OPC UA连接"""
        try:
            await self.stop_monitoring()
            if self.client:
                await self.client.disconnect()
                self.client = None
            self.is_connected = False
            logger.info("OPC UA连接已断开")
        except Exception as e:
            logger.error(f"断开OPC UA连接时出错: {e}")
    
    async def read_node_value(self, node_id: str) -> Any:
        """
        读取节点值
        
        Args:
            node_id: 节点ID
            
        Returns:
            Any: 节点值
            
        Raises:
            ConnectionError: 未连接时抛出
        """
        if not self.is_connected or not self.client:
            raise ConnectionError("OPC UA客户端未连接")
        
        try:
            node = self.client.get_node(node_id)
            value = await node.read_value()
            logger.debug(f"读取节点 {node_id} 值: {value}")
            return value
        except Exception as e:
            logger.error(f"读取节点 {node_id} 失败: {e}")
            raise
    
    async def write_node_value(self, node_id: str, value: Any, value_type: Optional[VariantType] = None) -> bool:
        """
        写入节点值
        
        Args:
            node_id: 节点ID
            value: 要写入的值
            value_type: 值类型，如果为None则自动推断
            
        Returns:
            bool: 写入是否成功
            
        Raises:
            ConnectionError: 未连接时抛出
        """
        if not self.is_connected or not self.client:
            raise ConnectionError("OPC UA客户端未连接")
        
        try:
            node = self.client.get_node(node_id)
            if value_type:
                await node.write_value(value, value_type)
            else:
                await node.write_value(value)
            logger.debug(f"写入节点 {node_id} 值: {value}")
            return True
        except Exception as e:
            logger.error(f"写入节点 {node_id} 失败: {e}")
            return False
    
    async def browse_nodes(self, node_id: str = "i=84") -> List[Dict[str, Any]]:
        """
        浏览节点
        
        Args:
            node_id: 起始节点ID，默认为根对象
            
        Returns:
            List[Dict]: 节点信息列表
        """
        if not self.is_connected or not self.client:
            raise ConnectionError("OPC UA客户端未连接")
        
        try:
            node = self.client.get_node(node_id)
            children = await node.get_children()
            
            nodes_info = []
            for child in children:
                try:
                    browse_name = await child.read_browse_name()
                    display_name = await child.read_display_name()
                    node_class = await child.read_node_class()
                    
                    nodes_info.append({
                        'node_id': child.nodeid.to_string(),
                        'browse_name': browse_name.Name,
                        'display_name': display_name.Text,
                        'node_class': str(node_class)
                    })
                except Exception as e:
                    logger.warning(f"获取节点信息失败: {e}")
                    continue
            
            return nodes_info
        except Exception as e:
            logger.error(f"浏览节点失败: {e}")
            raise
    
    async def transfer_cutting_parameters(self, order_data: Dict[str, Any]) -> bool:
        """
        传输切割参数到切断机
        
        Args:
            order_data: 订单数据，包含材料规格、长度、数量等
            
        Returns:
            bool: 传输是否成功
        """
        try:
            # 根据需求规格说明书中的JSON格式传输参数
            cutting_params = {
                "order_id": order_data.get("order_id", ""),
                "material_type": order_data.get("material_type", ""),
                "diameter": float(order_data.get("diameter", 0)),
                "length": float(order_data.get("length", 0)),
                "quantity": int(order_data.get("quantity", 0))
            }
            
            # 写入切割参数到对应节点
            # 这里需要根据实际的OPC UA服务器节点配置进行调整
            success = True
            
            # 写入订单ID
            if not await self.write_node_value("ns=2;s=OrderID", cutting_params["order_id"]):
                success = False
            
            # 写入材料类型
            if not await self.write_node_value("ns=2;s=MaterialType", cutting_params["material_type"]):
                success = False
            
            # 写入直径
            if not await self.write_node_value("ns=2;s=Diameter", cutting_params["diameter"]):
                success = False
            
            # 写入长度
            if not await self.write_node_value("ns=2;s=Length", cutting_params["length"]):
                success = False
            
            # 写入数量
            if not await self.write_node_value("ns=2;s=Quantity", cutting_params["quantity"]):
                success = False
            
            if success:
                logger.info(f"成功传输切割参数: 订单{cutting_params['order_id']}")
            else:
                logger.error(f"传输切割参数失败: 订单{cutting_params['order_id']}")
            
            return success
            
        except Exception as e:
            logger.error(f"传输切割参数时发生错误: {e}")
            return False
    
    async def subscribe_to_node(self, node_id: str, callback: Callable, sampling_interval: int = 1000) -> Optional[int]:
        """
        订阅节点数据变化
        
        Args:
            node_id: 节点ID
            callback: 数据变化时的回调函数
            sampling_interval: 采样间隔(毫秒)
            
        Returns:
            Optional[int]: 订阅句柄，失败返回None
        """
        if not self.is_connected or not self.client:
            raise ConnectionError("OPC UA客户端未连接")
        
        try:
            # 创建订阅
            subscription = await self.client.create_subscription(sampling_interval, callback)
            
            # 添加监视项
            node = self.client.get_node(node_id)
            handle = await subscription.subscribe_data_change(node)
            
            self.subscription_handlers[handle] = subscription
            logger.info(f"成功订阅节点: {node_id}")
            
            return handle
            
        except Exception as e:
            logger.error(f"订阅节点 {node_id} 失败: {e}")
            return None
    
    async def unsubscribe(self, handle: int) -> bool:
        """
        取消订阅
        
        Args:
            handle: 订阅句柄
            
        Returns:
            bool: 取消是否成功
        """
        try:
            if handle in self.subscription_handlers:
                subscription = self.subscription_handlers[handle]
                await subscription.unsubscribe(handle)
                await subscription.delete()
                del self.subscription_handlers[handle]
                logger.info(f"成功取消订阅: {handle}")
                return True
            return False
        except Exception as e:
            logger.error(f"取消订阅失败: {e}")
            return False
    
    async def start_monitoring_machine_status(self, status_callback: Callable) -> bool:
        """
        开始监控机器状态
        
        Args:
            status_callback: 状态变化回调函数
            
        Returns:
            bool: 启动是否成功
        """
        try:
            # 订阅关键状态节点
            status_nodes = [
                "ns=2;s=MachineState",
                "ns=2;s=CurrentMaterial",
                "ns=2;s=RemainingQty",
                "ns=2;s=CuttingProgress"
            ]
            
            for node_id in status_nodes:
                await self.subscribe_to_node(node_id, status_callback)
            
            logger.info("机器状态监控已启动")
            return True
            
        except Exception as e:
            logger.error(f"启动机器状态监控失败: {e}")
            return False
    
    async def stop_monitoring(self):
        """停止所有监控"""
        try:
            handles = list(self.subscription_handlers.keys())
            for handle in handles:
                await self.unsubscribe(handle)
            logger.info("所有监控已停止")
        except Exception as e:
            logger.error(f"停止监控时出错: {e}")
    
    def _monitoring_loop(self):
        """监控循环（同步版本）"""
        asyncio.run(self._async_monitoring_loop())
    
    async def _async_monitoring_loop(self):
        """异步监控循环"""
        while self._monitor_running:
            try:
                if not self.is_connected:
                    await self.connect()
                
                # 这里可以添加定期读取状态等逻辑
                await asyncio.sleep(5)
                
            except Exception as e:
                logger.error(f"监控循环出错: {e}")
                await asyncio.sleep(self.retry_delay)
    
    def start_background_monitoring(self):
        """启动后台监控线程"""
        if self._monitor_thread and self._monitor_thread.is_alive():
            logger.warning("监控线程已在运行")
            return
        
        self._monitor_running = True
        self._monitor_thread = threading.Thread(target=self._monitoring_loop, daemon=True)
        self._monitor_thread.start()
        logger.info("后台监控线程已启动")
    
    def stop_background_monitoring(self):
        """停止后台监控线程"""
        self._monitor_running = False
        if self._monitor_thread:
            self._monitor_thread.join(timeout=5.0)
            self._monitor_thread = None
        logger.info("后台监控线程已停止")
    
    async def __aenter__(self):
        """异步上下文管理器入口"""
        await self.connect()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """异步上下文管理器出口"""
        await self.disconnect()

# 使用示例
async def example_usage():
    # 示例用法
    async with OPCUAClient("opc.tcp://localhost:4840") as client:
        # 读取机器状态
        machine_state = await client.read_node_value("ns=2;s=MachineState")
        print(f"机器状态: {machine_state}")
        
        # 传输切割参数
        order_data = {
            "order_id": "ORD20241015001",
            "material_type": "Steel",
            "diameter": 25.0,
            "length": 6000.0,
            "quantity": 100
        }
        success = await client.transfer_cutting_parameters(order_data)
        print(f"参数传输: {'成功' if success else '失败'}")
        
        # 定义数据变化回调
        def data_change_callback(node: Node, val, data: DataValue):
            print(f"节点 {node} 值变为: {val}")
        
        # 订阅数据变化
        await client.subscribe_to_node("ns=2;s=MachineState", data_change_callback)

if __name__ == "__main__":
    # 运行示例
    asyncio.run(example_usage())
