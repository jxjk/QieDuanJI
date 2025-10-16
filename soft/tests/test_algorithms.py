"""
算法测试模块
测试核心算法的功能
"""
import unittest
import sys
import os
from unittest.mock import Mock, patch
import math

# 添加项目根目录到Python路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.algorithms.path_planning import PathPlanning
from core.algorithms.order_optimization import OrderOptimization
from core.algorithms.material_selection import MaterialSelection
from utils.constants import SystemConstants


class TestPathPlanning(unittest.TestCase):
    """路径规划算法测试类"""
    
    def setUp(self):
        """测试前准备"""
        self.path_planner = PathPlanning()
        
        # 测试坐标
        self.start_pos = (0, 0)
        self.end_pos = (1000, 200)
        self.obstacles = [(500, 100), (600, 150)]
    
    def test_calculate_distance(self):
        """测试距离计算"""
        distance = self.path_planner.calculate_distance(self.start_pos, self.end_pos)
        expected_distance = math.sqrt(1000**2 + 200**2)
        self.assertAlmostEqual(distance, expected_distance, places=2)
    
    def test_plan_direct_path_no_obstacles(self):
        """测试无障碍物的直接路径规划"""
        path = self.path_planner.plan_direct_path(self.start_pos, self.end_pos)
        
        self.assertEqual(len(path), 2)
        self.assertEqual(path[0], self.start_pos)
        self.assertEqual(path[1], self.end_pos)
    
    def test_plan_optimized_path_with_obstacles(self):
        """测试带障碍物的优化路径规划"""
        path = self.path_planner.plan_optimized_path(
            self.start_pos, self.end_pos, self.obstacles)
        
        self.assertGreater(len(path), 2)  # 应该包含避障点
        self.assertEqual(path[0], self.start_pos)
        self.assertEqual(path[-1], self.end_pos)
        
        # 验证路径不经过障碍物
        for point in path:
            self.assertNotIn(point, self.obstacles)
    
    def test_path_smoothing(self):
        """测试路径平滑"""
        rough_path = [(0, 0), (200, 50), (400, 80), (600, 120), (800, 180), (1000, 200)]
        
        smooth_path = self.path_planner.smooth_path(rough_path)
        
        self.assertLessEqual(len(smooth_path), len(rough_path))
        self.assertEqual(smooth_path[0], rough_path[0])
        self.assertEqual(smooth_path[-1], rough_path[-1])
    
    def test_collision_detection(self):
        """测试碰撞检测"""
        # 测试无碰撞
        path = [(0, 0), (1000, 200)]
        has_collision = self.path_planner.check_collision(path, self.obstacles)
        self.assertTrue(has_collision)  # 直接路径应该与障碍物碰撞
        
        # 测试无碰撞路径
        safe_path = [(0, 0), (300, 300), (1000, 200)]
        has_collision = self.path_planner.check_collision(safe_path, self.obstacles)
        self.assertFalse(has_collision)
    
    def test_calculate_movement_time(self):
        """测试移动时间计算"""
        path = [(0, 0), (500, 100), (1000, 200)]
        speed = 100  # mm/s
        
        movement_time = self.path_planner.calculate_movement_time(path, speed)
        
        total_distance = (math.sqrt(500**2 + 100**2) + 
                         math.sqrt(500**2 + 100**2))
        expected_time = total_distance / speed
        
        self.assertAlmostEqual(movement_time, expected_time, places=2)
    
    def test_optimize_for_speed(self):
        """测试速度优化"""
        path = [(0, 0), (200, 50), (400, 80), (600, 120), (800, 180), (1000, 200)]
        
        optimized_path = self.path_planner.optimize_for_speed(path)
        
        # 优化后的路径应该更短或点数更少
        self.assertLessEqual(len(optimized_path), len(path))
        
        # 验证起点和终点不变
        self.assertEqual(optimized_path[0], path[0])
        self.assertEqual(optimized_path[-1], path[-1])


class TestOrderOptimization(unittest.TestCase):
    """订单优化算法测试类"""
    
    def setUp(self):
        """测试前准备"""
        self.order_optimizer = OrderOptimization()
        
        # 测试订单数据
        self.orders = [
            {
                'order_id': 'ORD001',
                'material_type': 'A',
                'diameter': 50,
                'length': 6000,
                'quantity': 100,
                'priority': 1,
                'deadline': '2024-01-15'
            },
            {
                'order_id': 'ORD002',
                'material_type': 'B',
                'diameter': 40,
                'length': 5000,
                'quantity': 50,
                'priority': 3,
                'deadline': '2024-01-10'
            },
            {
                'order_id': 'ORD003',
                'material_type': 'A',  # 相同材料
                'diameter': 50,
                'length': 4000,
                'quantity': 80,
                'priority': 2,
                'deadline': '2024-01-12'
            }
        ]
    
    def test_priority_based_sorting(self):
        """测试基于优先级的排序"""
        sorted_orders = self.order_optimizer.sort_by_priority(self.orders)
        
        priorities = [order['priority'] for order in sorted_orders]
        self.assertEqual(priorities, [3, 2, 1])  # 优先级从高到低
    
    def test_material_based_grouping(self):
        """测试基于材料的分组"""
        grouped_orders = self.order_optimizer.group_by_material(self.orders)
        
        self.assertIn('A', grouped_orders)
        self.assertIn('B', grouped_orders)
        self.assertEqual(len(grouped_orders['A']), 2)  # 两个A材料订单
        self.assertEqual(len(grouped_orders['B']), 1)  # 一个B材料订单
    
    def test_calculate_processing_time(self):
        """测试处理时间计算"""
        order = self.orders[0]
        cutting_speed = 10  # 秒/件
        
        processing_time = self.order_optimizer.calculate_processing_time(
            order, cutting_speed)
        
        expected_time = order['quantity'] * cutting_speed
        self.assertEqual(processing_time, expected_time)
    
    def test_optimize_sequence_for_efficiency(self):
        """测试效率优化序列"""
        optimized_sequence = self.order_optimizer.optimize_sequence_for_efficiency(
            self.orders)
        
        # 验证所有订单都在结果中
        order_ids = [order['order_id'] for order in optimized_sequence]
        for order in self.orders:
            self.assertIn(order['order_id'], order_ids)
    
    def test_calculate_total_production_time(self):
        """测试总生产时间计算"""
        cutting_speed = 10  # 秒/件
        changeover_time = 300  # 秒
        
        total_time = self.order_optimizer.calculate_total_production_time(
            self.orders, cutting_speed, changeover_time)
        
        # 基本验证
        self.assertGreater(total_time, 0)
    
    def test_detect_conflicts(self):
        """测试冲突检测"""
        conflicting_orders = [
            {
                'order_id': 'ORD001',
                'material_type': 'A',
                'machine_requirements': 'MACHINE_1'
            },
            {
                'order_id': 'ORD002', 
                'material_type': 'B',
                'machine_requirements': 'MACHINE_1'  # 相同机器需求
            }
        ]
        
        conflicts = self.order_optimizer.detect_conflicts(conflicting_orders)
        
        self.assertGreater(len(conflicts), 0)
    
    def test_optimize_for_minimal_material_waste(self):
        """测试最小材料浪费优化"""
        optimized_orders = self.order_optimizer.optimize_for_minimal_material_waste(
            self.orders)
        
        # 验证优化后仍然包含所有订单
        self.assertEqual(len(optimized_orders), len(self.orders))


class TestMaterialSelection(unittest.TestCase):
    """材料选择算法测试类"""
    
    def setUp(self):
        """测试前准备"""
        self.material_selector = MaterialSelection()
        
        # 测试材料库存
        self.material_stock = {
            'A': {'quantity': 100, 'position': 'P001', 'length': 6000},
            'B': {'quantity': 50, 'position': 'P002', 'length': 5000},
            'C': {'quantity': 0, 'position': 'P003', 'length': 4000},  # 零库存
            'D': {'quantity': 200, 'position': 'P004', 'length': 3000}
        }
        
        # 测试订单需求
        self.order_requirements = {
            'material_type': 'A',
            'diameter': 50,
            'length': 6000,
            'quantity': 10
        }
    
    def test_find_suitable_material_exact_match(self):
        """测试精确匹配材料查找"""
        material_info = self.material_selector.find_suitable_material(
            self.order_requirements, self.material_stock)
        
        self.assertIsNotNone(material_info)
        self.assertEqual(material_info['material_type'], 'A')
        self.assertGreaterEqual(material_info['available_quantity'], 10)
    
    def test_find_suitable_material_no_stock(self):
        """测试无库存材料查找"""
        requirements = self.order_requirements.copy()
        requirements['material_type'] = 'C'  # 零库存材料
        
        material_info = self.material_selector.find_suitable_material(
            requirements, self.material_stock)
        
        self.assertIsNone(material_info)
    
    def test_find_suitable_material_insufficient_stock(self):
        """测试库存不足材料查找"""
        requirements = self.order_requirements.copy()
        requirements['quantity'] = 1000  # 超过库存
        
        material_info = self.material_selector.find_suitable_material(
            requirements, self.material_stock)
        
        self.assertIsNone(material_info)
    
    def test_calculate_material_utilization(self):
        """测试材料利用率计算"""
        original_length = 6000
        used_length = 5500
        
        utilization = self.material_selector.calculate_material_utilization(
            original_length, used_length)
        
        expected_utilization = (used_length / original_length) * 100
        self.assertAlmostEqual(utilization, expected_utilization, places=2)
    
    def test_optimize_cutting_pattern(self):
        """测试切割模式优化"""
        material_length = 6000
        required_lengths = [2000, 1500, 1000, 500]
        
        patterns = self.material_selector.optimize_cutting_pattern(
            material_length, required_lengths)
        
        self.assertIsInstance(patterns, list)
        # 验证模式合理性
        for pattern in patterns:
            total_length = sum(pattern)
            self.assertLessEqual(total_length, material_length)
    
    def test_suggest_alternative_material(self):
        """测试建议替代材料"""
        original_material = 'A'
        alternative = self.material_selector.suggest_alternative_material(
            original_material, self.material_stock)
        
        # 替代材料应该存在且不是原始材料
        if alternative:
            self.assertNotEqual(alternative, original_material)
            self.assertIn(alternative, self.material_stock)
            self.assertGreater(self.material_stock[alternative]['quantity'], 0)
    
    def test_calculate_waste_reduction(self):
        """测试废料减少计算"""
        current_waste = 100  # kg
        optimized_waste = 70  # kg
        
        reduction = self.material_selector.calculate_waste_reduction(
            current_waste, optimized_waste)
        
        expected_reduction = ((current_waste - optimized_waste) / current_waste) * 100
        self.assertAlmostEqual(reduction, expected_reduction, places=2)
    
    def test_validate_material_compatibility(self):
        """测试材料兼容性验证"""
        order_material = 'A'
        available_material = 'A'
        
        is_compatible = self.material_selector.validate_material_compatibility(
            order_material, available_material)
        
        self.assertTrue(is_compatible)
        
        # 测试不兼容情况
        is_compatible = self.material_selector.validate_material_compatibility(
            'A', 'B')
        self.assertFalse(is_compatible)


class TestAlgorithmPerformance(unittest.TestCase):
    """算法性能测试类"""
    
    def test_path_planning_performance(self):
        """测试路径规划算法性能"""
        path_planner = PathPlanning()
        
        # 生成大量测试点
        start_pos = (0, 0)
        end_pos = (5000, 1000)
        obstacles = [(i*100, j*100) for i in range(1, 50) for j in range(1, 10)]
        
        import time
        start_time = time.time()
        
        path = path_planner.plan_optimized_path(start_pos, end_pos, obstacles)
        
        end_time = time.time()
        execution_time = end_time - start_time
        
        # 验证性能要求（路径计算时间<1秒）
        self.assertLess(execution_time, 1.0)
        self.assertIsNotNone(path)
    
    def test_order_optimization_performance(self):
        """测试订单优化算法性能"""
        order_optimizer = OrderOptimization()
        
        # 生成大量测试订单
        large_order_set = []
        for i in range(100):
            large_order_set.append({
                'order_id': f'ORD{i:03d}',
                'material_type': chr(65 + (i % 24)),  # A-X
                'diameter': 10 + (i % 40),
                'length': 1000 + (i % 5000),
                'quantity': 1 + (i % 100),
                'priority': 1 + (i % 5),
                'deadline': f'2024-01-{15 + (i % 15):02d}'
            })
        
        import time
        start_time = time.time()
        
        optimized_sequence = order_optimizer.optimize_sequence_for_efficiency(
            large_order_set)
        
        end_time = time.time()
        execution_time = end_time - start_time
        
        # 验证性能要求
        self.assertLess(execution_time, 2.0)
        self.assertEqual(len(optimized_sequence), len(large_order_set))


if __name__ == '__main__':
    # 运行测试
    unittest.main(verbosity=2)
