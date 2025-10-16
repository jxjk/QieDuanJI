"""
服务层测试模块
测试核心业务服务的功能
"""
import unittest
import sys
import os
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime
import json

# 添加项目根目录到Python路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.services.order_service import OrderService
from core.services.material_service import MaterialService
from core.services.motion_service import MotionService
from core.services.alarm_service import AlarmService
from core.services.report_service import ReportService
from core.models.order import Order
from core.models.material import Material
from core.models.machine_state import MachineState
from core.models.alarm import Alarm
from utils.validators import DataValidators
from utils.constants import SystemConstants, ErrorCodes


class TestOrderService(unittest.TestCase):
    """订单服务测试类"""
    
    def setUp(self):
        """测试前准备"""
        self.mock_db = Mock()
        self.mock_plc = Mock()
        self.order_service = OrderService(self.mock_db, self.mock_plc)
        
        # 测试数据
        self.valid_order_data = {
            'order_id': 'ORD2024001',
            'material_type': 'A',
            'diameter': 50.0,
            'length': 6000.0,
            'quantity': 100
        }
        
        self.invalid_order_data = {
            'order_id': 'INVALID',
            'material_type': 'Z',  # 无效材料类型
            'diameter': -10,  # 无效直径
            'length': 0,  # 无效长度
            'quantity': -5  # 无效数量
        }
    
    def test_validate_order_valid_data(self):
        """测试验证有效订单数据"""
        is_valid, errors = self.order_service.validate_order(self.valid_order_data)
        self.assertTrue(is_valid)
        self.assertEqual(len(errors), 0)
    
    def test_validate_order_invalid_data(self):
        """测试验证无效订单数据"""
        is_valid, errors = self.order_service.validate_order(self.invalid_order_data)
        self.assertFalse(is_valid)
        self.assertGreater(len(errors), 0)
    
    def test_process_order_success(self):
        """测试成功处理订单"""
        # 模拟数据库操作
        self.mock_db.save_order.return_value = True
        self.mock_plc.send_order_data.return_value = True
        
        result = self.order_service.process_order(self.valid_order_data)
        
        self.assertTrue(result['success'])
        self.mock_db.save_order.assert_called_once()
        self.mock_plc.send_order_data.assert_called_once()
    
    def test_process_order_database_failure(self):
        """测试数据库失败时的订单处理"""
        self.mock_db.save_order.return_value = False
        
        result = self.order_service.process_order(self.valid_order_data)
        
        self.assertFalse(result['success'])
        self.assertIn('数据库', result['error'])
    
    def test_process_order_plc_failure(self):
        """测试PLC通信失败时的订单处理"""
        self.mock_db.save_order.return_value = True
        self.mock_plc.send_order_data.return_value = False
        
        result = self.order_service.process_order(self.valid_order_data)
        
        self.assertFalse(result['success'])
        self.assertIn('PLC', result['error'])
    
    def test_get_order_status(self):
        """测试获取订单状态"""
        test_order_id = "ORD2024001"
        expected_status = {
            'order_id': test_order_id,
            'status': 'PROCESSING',
            'progress': 50
        }
        
        self.mock_db.get_order_status.return_value = expected_status
        
        status = self.order_service.get_order_status(test_order_id)
        
        self.assertEqual(status, expected_status)
        self.mock_db.get_order_status.assert_called_with(test_order_id)
    
    def test_order_queue_management(self):
        """测试订单队列管理"""
        # 添加多个订单
        orders = [
            {'order_id': 'ORD001', 'priority': 1},
            {'order_id': 'ORD002', 'priority': 3},
            {'order_id': 'ORD003', 'priority': 2}
        ]
        
        for order_data in orders:
            self.order_service.add_to_queue(order_data)
        
        # 测试队列排序（按优先级）
        queue = self.order_service.get_queue()
        priorities = [order['priority'] for order in queue]
        self.assertEqual(priorities, [3, 2, 1])  # 优先级从高到低


class TestMaterialService(unittest.TestCase):
    """材料服务测试类"""
    
    def setUp(self):
        """测试前准备"""
        self.mock_db = Mock()
        self.material_service = MaterialService(self.mock_db)
        
        # 模拟材料数据
        self.mock_materials = [
            Material('A', 100, 'P001'),
            Material('B', 50, 'P002'),
            Material('C', 0, 'P003')  # 库存为0
        ]
        
        self.mock_db.get_all_materials.return_value = self.mock_materials
        self.mock_db.get_material.return_value = self.mock_materials[0]
    
    def test_get_material_info_success(self):
        """测试成功获取材料信息"""
        material_type = 'A'
        material = self.material_service.get_material_info(material_type)
        
        self.assertIsNotNone(material)
        self.assertEqual(material.type, material_type)
        self.mock_db.get_material.assert_called_with(material_type)
    
    def test_get_material_info_not_found(self):
        """测试获取不存在的材料信息"""
        self.mock_db.get_material.return_value = None
        
        material = self.material_service.get_material_info('INVALID')
        
        self.assertIsNone(material)
    
    def test_check_stock_availability_sufficient(self):
        """测试检查充足库存"""
        material_type = 'A'
        required_quantity = 50
        
        is_available = self.material_service.check_stock_availability(
            material_type, required_quantity)
        
        self.assertTrue(is_available)
    
    def test_check_stock_availability_insufficient(self):
        """测试检查不足库存"""
        material_type = 'A'
        required_quantity = 150  # 超过库存
        
        is_available = self.material_service.check_stock_availability(
            material_type, required_quantity)
        
        self.assertFalse(is_available)
    
    def test_check_stock_availability_zero_stock(self):
        """测试检查零库存"""
        material_type = 'C'  # 库存为0
        required_quantity = 1
        
        is_available = self.material_service.check_stock_availability(
            material_type, required_quantity)
        
        self.assertFalse(is_available)
    
    def test_update_material_stock(self):
        """测试更新材料库存"""
        material_type = 'A'
        new_quantity = 80
        
        result = self.material_service.update_material_stock(material_type, new_quantity)
        
        self.assertTrue(result)
        self.mock_db.update_material_stock.assert_called_with(material_type, new_quantity)
    
    def test_get_all_materials(self):
        """测试获取所有材料信息"""
        materials = self.material_service.get_all_materials()
        
        self.assertEqual(len(materials), 3)
        self.mock_db.get_all_materials.assert_called_once()


class TestMotionService(unittest.TestCase):
    """运动控制服务测试类"""
    
    def setUp(self):
        """测试前准备"""
        self.mock_plc = Mock()
        self.mock_safety = Mock()
        self.motion_service = MotionService(self.mock_plc, self.mock_safety)
        
        # 模拟安全系统正常
        self.mock_safety.is_safe_to_move.return_value = True
    
    def test_move_to_position_success(self):
        """测试成功移动到指定位置"""
        target_x = 1000.0
        target_z = 200.0
        
        self.mock_plc.move_to_position.return_value = True
        self.mock_plc.get_current_position.return_value = (target_x, target_z)
        
        result = self.motion_service.move_to_position(target_x, target_z)
        
        self.assertTrue(result['success'])
        self.mock_plc.move_to_position.assert_called_with(target_x, target_z)
    
    def test_move_to_position_safety_violation(self):
        """测试安全系统阻止移动"""
        self.mock_safety.is_safe_to_move.return_value = False
        
        result = self.motion_service.move_to_position(1000, 200)
        
        self.assertFalse(result['success'])
        self.assertIn('安全', result['error'])
    
    def test_move_to_position_out_of_range(self):
        """测试移动到超出范围的位置"""
        target_x = 6000.0  # 超出X轴范围
        target_z = 200.0
        
        result = self.motion_service.move_to_position(target_x, target_z)
        
        self.assertFalse(result['success'])
        self.assertIn('范围', result['error'])
    
    def test_move_to_position_plc_failure(self):
        """测试PLC移动失败"""
        self.mock_plc.move_to_position.return_value = False
        
        result = self.motion_service.move_to_position(1000, 200)
        
        self.assertFalse(result['success'])
        self.assertIn('PLC', result['error'])
    
    def test_home_sequence_success(self):
        """测试回零序列成功"""
        self.mock_plc.execute_home_sequence.return_value = True
        
        result = self.motion_service.execute_home_sequence()
        
        self.assertTrue(result['success'])
        self.mock_plc.execute_home_sequence.assert_called_once()
    
    def test_get_current_position(self):
        """测试获取当前位置"""
        expected_position = (1500.5, 300.2)
        self.mock_plc.get_current_position.return_value = expected_position
        
        position = self.motion_service.get_current_position()
        
        self.assertEqual(position, expected_position)
    
    def test_emergency_stop(self):
        """测试紧急停止"""
        self.mock_plc.emergency_stop.return_value = True
        
        result = self.motion_service.emergency_stop()
        
        self.assertTrue(result)
        self.mock_plc.emergency_stop.assert_called_once()


class TestAlarmService(unittest.TestCase):
    """报警服务测试类"""
    
    def setUp(self):
        """测试前准备"""
        self.mock_db = Mock()
        self.mock_plc = Mock()
        self.alarm_service = AlarmService(self.mock_db, self.mock_plc)
    
    def test_trigger_alarm_success(self):
        """测试成功触发报警"""
        alarm_data = {
            'alarm_code': 'ERR_MOTION_001',
            'alarm_level': 'ERROR',
            'description': '运动控制错误'
        }
        
        self.mock_db.save_alarm.return_value = True
        self.mock_plc.set_alarm.return_value = True
        
        result = self.alarm_service.trigger_alarm(alarm_data)
        
        self.assertTrue(result['success'])
        self.mock_db.save_alarm.assert_called_once()
        self.mock_plc.set_alarm.assert_called_once()
    
    def test_clear_alarm_success(self):
        """测试成功清除报警"""
        alarm_code = 'ERR_MOTION_001'
        
        self.mock_db.clear_alarm.return_value = True
        self.mock_plc.clear_alarm.return_value = True
        
        result = self.alarm_service.clear_alarm(alarm_code)
        
        self.assertTrue(result['success'])
        self.mock_db.clear_alarm.assert_called_with(alarm_code)
        self.mock_plc.clear_alarm.assert_called_with(alarm_code)
    
    def test_get_active_alarms(self):
        """测试获取活动报警"""
        mock_alarms = [
            Alarm('ERR_MOTION_001', 'ERROR', '运动控制错误'),
            Alarm('WARN_TEMP_001', 'WARNING', '温度过高')
        ]
        
        self.mock_db.get_active_alarms.return_value = mock_alarms
        
        alarms = self.alarm_service.get_active_alarms()
        
        self.assertEqual(len(alarms), 2)
        self.mock_db.get_active_alarms.assert_called_once()
    
    def test_alarm_acknowledgment(self):
        """测试报警确认"""
        alarm_code = 'ERR_MOTION_001'
        operator = 'operator1'
        
        self.mock_db.acknowledge_alarm.return_value = True
        
        result = self.alarm_service.acknowledge_alarm(alarm_code, operator)
        
        self.assertTrue(result)
        self.mock_db.acknowledge_alarm.assert_called_with(alarm_code, operator)


class TestReportService(unittest.TestCase):
    """报表服务测试类"""
    
    def setUp(self):
        """测试前准备"""
        self.mock_db = Mock()
        self.report_service = ReportService(self.mock_db)
    
    def test_generate_production_report(self):
        """测试生成生产报表"""
        start_date = datetime(2024, 1, 1)
        end_date = datetime(2024, 1, 31)
        
        # 模拟生产数据
        mock_production_data = {
            'total_orders': 150,
            'total_quantity': 5000,
            'material_usage': 85.5,
            'efficiency': 92.3
        }
        
        self.mock_db.get_production_data.return_value = mock_production_data
        
        report = self.report_service.generate_production_report(start_date, end_date)
        
        self.assertIsNotNone(report)
        self.assertEqual(report['total_orders'], 150)
        self.mock_db.get_production_data.assert_called_with(start_date, end_date)
    
    def test_generate_material_usage_report(self):
        """测试生成材料使用报表"""
        mock_material_data = [
            {'material_type': 'A', 'used_quantity': 1000, 'waste': 50},
            {'material_type': 'B', 'used_quantity': 800, 'waste': 40}
        ]
        
        self.mock_db.get_material_usage_data.return_value = mock_material_data
        
        report = self.report_service.generate_material_usage_report()
        
        self.assertEqual(len(report['materials']), 2)
        self.mock_db.get_material_usage_data.assert_called_once()
    
    def test_generate_alarm_report(self):
        """测试生成报警报表"""
        start_date = datetime(2024, 1, 1)
        end_date = datetime(2024, 1, 31)
        
        mock_alarm_data = [
            {'alarm_code': 'ERR_001', 'count': 5},
            {'alarm_code': 'WARN_001', 'count': 10}
        ]
        
        self.mock_db.get_alarm_statistics.return_value = mock_alarm_data
        
        report = self.report_service.generate_alarm_report(start_date, end_date)
        
        self.assertEqual(len(report['alarms']), 2)
        self.mock_db.get_alarm_statistics.assert_called_with(start_date, end_date)


if __name__ == '__main__':
    # 运行测试
    unittest.main(verbosity=2)
