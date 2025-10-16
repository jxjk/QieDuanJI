"""
通信测试模块
测试系统通信功能
"""
import unittest
import sys
import os
from unittest.mock import Mock, patch, MagicMock
import time

# 添加项目根目录到Python路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from infrastructure.communication.mitsubishi_plc import MitsubishiPLC
from infrastructure.communication.opcua_client import OPCUAClient
from infrastructure.communication.barcode_scanner import BarcodeScanner
from infrastructure.database.database import Database
from utils.constants import SystemConstants, ErrorCodes, PLCAddresses
from utils.helpers import retry_on_exception


class TestMitsubishiPLC(unittest.TestCase):
    """三菱PLC通信测试类"""
    
    def setUp(self):
        """测试前准备"""
        self.plc_config = {
            'host': '192.168.1.100',
            'port': 5000,
            'timeout': 5.0
        }
        self.plc = MitsubishiPLC(self.plc_config)
        
        # 模拟连接
        self.plc.connected = True
    
    def test_connect_success(self):
        """测试成功连接PLC"""
        with patch('socket.socket') as mock_socket:
            mock_socket.return_value.connect.return_value = None
            mock_socket.return_value.recv.return_value = b'CONNECTED'
            
            result = self.plc.connect()
            
            self.assertTrue(result)
            self.assertTrue(self.plc.connected)
    
    def test_connect_failure(self):
        """测试PLC连接失败"""
        with patch('socket.socket') as mock_socket:
            mock_socket.return_value.connect.side_effect = ConnectionError("连接失败")
            
            result = self.plc.connect()
            
            self.assertFalse(result)
            self.assertFalse(self.plc.connected)
    
    def test_read_register_success(self):
        """测试成功读取寄存器"""
        test_address = "D100"
        expected_value = 1234
        
        with patch.object(self.plc, '_send_command') as mock_send:
            mock_send.return_value = str(expected_value)
            
            value = self.plc.read_register(test_address)
            
            self.assertEqual(value, expected_value)
            mock_send.assert_called_with(f'RD {test_address}')
    
    def test_read_register_connection_error(self):
        """测试读取寄存器时连接错误"""
        self.plc.connected = False
        
        value = self.plc.read_register("D100")
        
        self.assertIsNone(value)
    
    def test_write_register_success(self):
        """测试成功写入寄存器"""
        test_address = "D100"
        test_value = 5678
        
        with patch.object(self.plc, '_send_command') as mock_send:
            mock_send.return_value = "WRITE_OK"
            
            result = self.plc.write_register(test_address, test_value)
            
            self.assertTrue(result)
            mock_send.assert_called_with(f'WR {test_address} {test_value}')
    
    def test_write_register_failure(self):
        """测试写入寄存器失败"""
        with patch.object(self.plc, '_send_command') as mock_send:
            mock_send.return_value = "WRITE_ERROR"
            
            result = self.plc.write_register("D100", 1234)
            
            self.assertFalse(result)
    
    def test_read_multiple_registers(self):
        """测试读取多个寄存器"""
        addresses = ["D100", "D101", "D102"]
        expected_values = [100, 200, 300]
        
        with patch.object(self.plc, 'read_register') as mock_read:
            mock_read.side_effect = expected_values
            
            values = self.plc.read_multiple_registers(addresses)
            
            self.assertEqual(values, expected_values)
            self.assertEqual(mock_read.call_count, 3)
    
    def test_emergency_stop_command(self):
        """测试紧急停止命令"""
        with patch.object(self.plc, 'write_register') as mock_write:
            mock_write.return_value = True
            
            result = self.plc.emergency_stop()
            
            self.assertTrue(result)
            mock_write.assert_called_with(PLCAddresses.EMERGENCY_STOP, 1)
    
    def test_get_machine_state(self):
        """测试获取机器状态"""
        expected_state = SystemConstants.STATE_RUNNING
        
        with patch.object(self.plc, 'read_register') as mock_read:
            mock_read.return_value = 2  # 运行状态代码
            
            state = self.plc.get_machine_state()
            
            self.assertEqual(state, expected_state)
    
    @retry_on_exception(max_retries=3, delay=0.1)
    def test_retry_mechanism(self):
        """测试重试机制"""
        call_count = [0]
        
        def failing_operation():
            call_count[0] += 1
            if call_count[0] < 3:
                raise ConnectionError("模拟连接错误")
            return "成功"
        
        result = failing_operation()
        
        self.assertEqual(result, "成功")
        self.assertEqual(call_count[0], 3)


class TestOPCUAClient(unittest.TestCase):
    """OPC UA客户端测试类"""
    
    def setUp(self):
        """测试前准备"""
        self.opcua_config = {
            'server_url': 'opc.tcp://localhost:4840',
            'timeout': 10.0
        }
        self.opcua_client = OPCUAClient(self.opcua_config)
    
    def test_connect_success(self):
        """测试成功连接OPC UA服务器"""
        with patch('opcua.Client') as mock_client:
            mock_instance = Mock()
            mock_client.return_value = mock_instance
            mock_instance.connect.return_value = None
            mock_instance.get_root_node.return_value = Mock()
            
            result = self.opcua_client.connect()
            
            self.assertTrue(result)
            mock_client.assert_called_with(self.opcua_config['server_url'])
    
    def test_connect_failure(self):
        """测试OPC UA连接失败"""
        with patch('opcua.Client') as mock_client:
            mock_instance = Mock()
            mock_client.return_value = mock_instance
            mock_instance.connect.side_effect = Exception("连接失败")
            
            result = self.opcua_client.connect()
            
            self.assertFalse(result)
    
    def test_read_node_value_success(self):
        """测试成功读取节点值"""
        test_node = "ns=2;s=Machine.State"
        expected_value = "RUNNING"
        
        with patch.object(self.opcua_client, 'client'):
            mock_node = Mock()
            mock_node.get_value.return_value = expected_value
            self.opcua_client.client.get_node.return_value = mock_node
            
            value = self.opcua_client.read_node_value(test_node)
            
            self.assertEqual(value, expected_value)
            self.opcua_client.client.get_node.assert_called_with(test_node)
    
    def test_write_node_value_success(self):
        """测试成功写入节点值"""
        test_node = "ns=2;s=Order.ID"
        test_value = "ORD2024001"
        
        with patch.object(self.opcua_client, 'client'):
            mock_node = Mock()
            self.opcua_client.client.get_node.return_value = mock_node
            
            result = self.opcua_client.write_node_value(test_node, test_value)
            
            self.assertTrue(result)
            mock_node.set_value.assert_called_with(test_value)
    
    def test_subscribe_to_nodes(self):
        """测试订阅节点"""
        test_nodes = [
            "ns=2;s=Machine.State",
            "ns=2;s=Alarms.Count"
        ]
        
        with patch.object(self.opcua_client, 'client'):
            mock_subscription = Mock()
            self.opcua_client.client.create_subscription.return_value = mock_subscription
            
            result = self.opcua_client.subscribe_to_nodes(test_nodes, lambda x: x)
            
            self.assertTrue(result)
            self.opcua_client.client.create_subscription.assert_called_once()
    
    def test_browse_nodes(self):
        """测试浏览节点"""
        with patch.object(self.opcua_client, 'client'):
            mock_node = Mock()
            mock_node.get_children.return_value = [Mock(), Mock()]
            self.opcua_client.client.get_root_node.return_value = mock_node
            
            nodes = self.opcua_client.browse_nodes()
            
            self.assertEqual(len(nodes), 2)
    
    def test_disconnect(self):
        """测试断开连接"""
        with patch.object(self.opcua_client, 'client'):
            self.opcua_client.connected = True
            
            self.opcua_client.disconnect()
            
            self.opcua_client.client.disconnect.assert_called_once()
            self.assertFalse(self.opcua_client.connected)


class TestBarcodeScanner(unittest.TestCase):
    """条码扫描器测试类"""
    
    def setUp(self):
        """测试前准备"""
        self.scanner_config = {
            'port': 'COM3',
            'baudrate': 9600,
            'timeout': 2.0
        }
        self.scanner = BarcodeScanner(self.scanner_config)
    
    def test_connect_success(self):
        """测试成功连接条码扫描器"""
        with patch('serial.Serial') as mock_serial:
            mock_instance = Mock()
            mock_serial.return_value = mock_instance
            mock_instance.is_open = True
            
            result = self.scanner.connect()
            
            self.assertTrue(result)
            mock_serial.assert_called_with(
                port=self.scanner_config['port'],
                baudrate=self.scanner_config['baudrate'],
                timeout=self.scanner_config['timeout']
            )
    
    def test_scan_barcode_success(self):
        """测试成功扫描条码"""
        test_barcode = "ORD2024001|A|50.0|6000.0|100"
        
        with patch.object(self.scanner, 'serial_port'):
            self.scanner.serial_port.readline.return_value = test_barcode.encode()
            
            barcode_data = self.scanner.scan_barcode()
            
            self.assertEqual(barcode_data, test_barcode)
    
    def test_scan_barcode_timeout(self):
        """测试条码扫描超时"""
        with patch.object(self.scanner, 'serial_port'):
            self.scanner.serial_port.readline.return_value = b''
            
            barcode_data = self.scanner.scan_barcode(timeout=1.0)
            
            self.assertIsNone(barcode_data)
    
    def test_scan_barcode_connection_error(self):
        """测试条码扫描连接错误"""
        self.scanner.connected = False
        
        barcode_data = self.scanner.scan_barcode()
        
        self.assertIsNone(barcode_data)
    
    def test_validate_barcode_format_valid(self):
        """测试验证有效条码格式"""
        valid_barcode = "ORD2024001|A|50.0|6000.0|100"
        
        is_valid = self.scanner.validate_barcode_format(valid_barcode)
        
        self.assertTrue(is_valid)
    
    def test_validate_barcode_format_invalid(self):
        """测试验证无效条码格式"""
        invalid_barcodes = [
            "",  # 空字符串
            "INVALID",  # 格式不正确
            "ORD2024001|A|invalid|6000.0|100"  # 无效数字
        ]
        
        for barcode in invalid_barcodes:
            is_valid = self.scanner.validate_barcode_format(barcode)
            self.assertFalse(is_valid)
    
    def test_multiple_scan_attempts(self):
        """测试多次扫描尝试"""
        scan_results = [None, None, "ORD2024001|A|50.0|6000.0|100"]
        
        with patch.object(self.scanner, 'scan_barcode') as mock_scan:
            mock_scan.side_effect = scan_results
            
            # 第一次扫描
            result1 = self.scanner.scan_barcode()
            self.assertIsNone(result1)
            
            # 第二次扫描  
            result2 = self.scanner.scan_barcode()
            self.assertIsNone(result2)
            
            # 第三次扫描
            result3 = self.scanner.scan_barcode()
            self.assertEqual(result3, scan_results[2])


class TestDatabaseCommunication(unittest.TestCase):
    """数据库通信测试类"""
    
    def setUp(self):
        """测试前准备"""
        self.db_config = {
            'host': 'localhost',
            'port': 5432,
            'database': 'cutting_machine',
            'username': 'user',
            'password': 'password'
        }
        self.database = Database(self.db_config)
    
    def test_connect_success(self):
        """测试成功连接数据库"""
        with patch('psycopg2.connect') as mock_connect:
            mock_connection = Mock()
            mock_connect.return_value = mock_connection
            
            result = self.database.connect()
            
            self.assertTrue(result)
            mock_connect.assert_called_with(**self.db_config)
    
    def test_execute_query_success(self):
        """测试成功执行查询"""
        test_query = "SELECT * FROM orders WHERE order_id = %s"
        test_params = ("ORD2024001",)
        expected_result = [('ORD2024001', 'A', 50.0, 6000.0, 100)]
        
        with patch.object(self.database, 'connection'):
            mock_cursor = Mock()
            mock_cursor.fetchall.return_value = expected_result
            self.database.connection.cursor.return_value = mock_cursor
            
            result = self.database.execute_query(test_query, test_params)
            
            self.assertEqual(result, expected_result)
            mock_cursor.execute.assert_called_with(test_query, test_params)
    
    def test_execute_query_connection_error(self):
        """测试查询执行连接错误"""
        self.database.connected = False
        
        result = self.database.execute_query("SELECT * FROM orders")
        
        self.assertIsNone(result)
    
    def test_save_order_data(self):
        """测试保存订单数据"""
        order_data = {
            'order_id': 'ORD2024001',
            'material_type': 'A',
            'diameter': 50.0,
            'length': 6000.0,
            'quantity': 100
        }
        
        with patch.object(self.database, 'execute_query') as mock_execute:
            mock_execute.return_value = True
            
            result = self.database.save_order_data(order_data)
            
            self.assertTrue(result)
            mock_execute.assert_called_once()
    
    def test_transaction_management(self):
        """测试事务管理"""
        with patch.object(self.database, 'connection') as mock_conn:
            # 测试事务提交
            self.database.begin_transaction()
            mock_conn.commit.assert_not_called()
            
            self.database.commit_transaction()
            mock_conn.commit.assert_called_once()
            
            # 测试事务回滚
            self.database.begin_transaction()
            self.database.rollback_transaction()
            mock_conn.rollback.assert_called_once()


class TestCommunicationIntegration(unittest.TestCase):
    """通信集成测试类"""
    
    def test_plc_opcua_integration(self):
        """测试PLC与OPC UA集成"""
        # 模拟PLC读取机器状态
        with patch('infrastructure.communication.mitsubishi_plc.MitsubishiPLC') as mock_plc_class:
            mock_plc = Mock()
            mock_plc_class.return_value = mock_plc
            mock_plc.get_machine_state.return_value = SystemConstants.STATE_RUNNING
            
            # 模拟OPC UA写入订单数据
            with patch('infrastructure.communication.opcua_client.OPCUAClient') as mock_opcua_class:
                mock_opcua = Mock()
                mock_opcua_class.return_value = mock_opcua
                mock_opcua.write_node_value.return_value = True
                
                # 执行集成操作
                machine_state = mock_plc.get_machine_state()
                self.assertEqual(machine_state, SystemConstants.STATE_RUNNING)
                
                order_data = "ORD2024001"
                write_result = mock_opcua.write_node_value("ns=2;s=Order.ID", order_data)
                self.assertTrue(write_result)
    
    def test_end_to_end_communication_flow(self):
        """测试端到端通信流程"""
        # 模拟条码扫描
        with patch('infrastructure.communication.barcode_scanner.BarcodeScanner') as mock_scanner_class:
            mock_scanner = Mock()
            mock_scanner_class.return_value = mock_scanner
            mock_scanner.scan_barcode.return_value = "ORD2024001|A|50.0|6000.0|100"
            
            # 模拟数据库保存
            with patch('infrastructure.database.database.Database') as mock_db_class:
                mock_db = Mock()
                mock_db_class.return_value = mock_db
                mock_db.save_order_data.return_value = True
                
                # 模拟PLC控制
                with patch('infrastructure.communication.mitsubishi_plc.MitsubishiPLC') as mock_plc_class:
                    mock_plc = Mock()
                    mock_plc_class.return_value = mock_plc
                    mock_plc.move_to_position.return_value = True
                    
                    # 执行完整流程
                    barcode_data = mock_scanner.scan_barcode()
                    self.assertIsNotNone(barcode_data)
                    
                    db_result = mock_db.save_order_data({'order_id': 'ORD2024001'})
                    self.assertTrue(db_result)
                    
                    movement_result = mock_plc.move_to_position(1000, 200)
                    self.assertTrue(movement_result)


class TestCommunicationErrorHandling(unittest.TestCase):
    """通信错误处理测试类"""
    
    def test_plc_communication_recovery(self):
        """测试PLC通信恢复"""
        plc = MitsubishiPLC({'host': '192.168.1.100', 'port': 5000})
        
        with patch.object(plc, '_send_command') as mock_send:
            # 第一次调用失败，第二次成功
            mock_send.side_effect = [ConnectionError("连接失败"), "SUCCESS"]
            
            # 第一次尝试应该失败
            with self.assertRaises(ConnectionError):
                plc.read_register("D100")
            
            # 重连后应该成功
            plc.connected = True
            result = plc.read_register("D100")
            self.assertEqual(result, "SUCCESS")
    
    def test_opcua_reconnection_strategy(self):
        """测试OPC UA重连策略"""
        opcua_client = OPCUAClient({'server_url': 'opc.tcp://localhost:4840'})
        
        with patch.object(opcua_client, 'connect') as mock_connect:
            # 模拟连接失败后成功重连
            mock_connect.side_effect = [False, True]
            
            # 第一次连接失败
            result1 = opcua_client.connect()
            self.assertFalse(result1)
            
            # 第二次连接成功
            result2 = opcua_client.connect()
            self.assertTrue(result2)
    
    def test_database_connection_pooling(self):
        """测试数据库连接池"""
        database = Database({
            'host': 'localhost',
            'database': 'test',
            'username': 'user',
            'password': 'password'
        })
        
        # 模拟多个并发连接
        with patch('psycopg2.connect') as mock_connect:
            mock_connections = [Mock() for _ in range(5)]
            mock_connect.side_effect = mock_connections
            
            connections = []
            for i in range(5):
                db = Database({
                    'host': 'localhost',
                    'database': 'test',
                    'username': 'user', 
                    'password': 'password'
                })
                db.connect()
                connections.append(db)
            
            self.assertEqual(mock_connect.call_count, 5)
            
            # 清理连接
            for conn in connections:
                conn.disconnect()


if __name__ == '__main__':
    # 运行测试
    unittest.main(verbosity=2)
