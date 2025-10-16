#!/usr/bin/env python3
"""
棒材切断机自动化上料系统主程序
基于订单驱动的智能上料系统
"""

import sys
import signal
import logging
from typing import Optional

# 添加项目路径
sys.path.append('.')

from config.settings import AppConfig, SystemConfig
from infrastructure.logging.logger import setup_logging
from infrastructure.database.database import DatabaseManager
from core.services.order_service import OrderService
from core.services.motion_service import MotionService
from core.services.alarm_service import AlarmService
from core.services.report_service import ReportService
from infrastructure.communication.mitsubishi_plc import MitsubishiPLC
from infrastructure.communication.opcua_client import OPCUAClient
from ui.main_window import MainWindow

class CuttingMachineSystem:
    """棒材切断机自动化上料系统主类"""
    
    def __init__(self):
        self.config: Optional[AppConfig] = None
        self.db_manager: Optional[DatabaseManager] = None
        self.plc: Optional[MitsubishiPLC] = None
        self.opcua_client: Optional[OPCUAClient] = None
        self.order_service: Optional[OrderService] = None
        self.motion_service: Optional[MotionService] = None
        self.alarm_service: Optional[AlarmService] = None
        self.report_service: Optional[ReportService] = None
        self.main_window: Optional[MainWindow] = None
        
        # 系统状态
        self.is_running = False
        self.system_ready = False
        
    def initialize(self) -> bool:
        """初始化系统所有组件"""
        try:
            # 1. 设置日志系统
            setup_logging()
            self.logger = logging.getLogger(__name__)
            self.logger.info("开始初始化棒材切断机自动化上料系统...")
            
            # 2. 加载配置
            self.config = AppConfig()
            self.logger.info("配置加载完成")
            
            # 3. 初始化数据库
            self.db_manager = DatabaseManager()
            if not self.db_manager.initialize():
                self.logger.error("数据库初始化失败")
                return False
            self.logger.info("数据库初始化完成")
            
            # 4. 初始化PLC通信
            self.plc = MitsubishiPLC(
                host=self.config.plc_host,
                port=self.config.plc_port
            )
            if not self.plc.connect():
                self.logger.error("PLC连接失败")
                return False
            self.logger.info("PLC连接成功")
            
            # 5. 初始化OPC UA客户端
            self.opcua_client = OPCUAClient(
                endpoint=self.config.opcua_endpoint
            )
            if not self.opcua_client.connect():
                self.logger.warning("OPC UA连接失败，将继续运行但部分功能受限")
            
            # 6. 初始化业务服务
            self._initialize_services()
            
            # 7. 初始化用户界面
            self._initialize_ui()
            
            # 8. 启动系统监控
            self._start_system_monitoring()
            
            self.system_ready = True
            self.logger.info("系统初始化完成，准备就绪")
            return True
            
        except Exception as e:
            self.logger.error(f"系统初始化失败: {str(e)}")
            return False
    
    def _initialize_services(self):
        """初始化业务服务"""
        # 报警服务
        self.alarm_service = AlarmService(self.db_manager)
        
        # 订单服务
        self.order_service = OrderService(
            db_manager=self.db_manager,
            alarm_service=self.alarm_service
        )
        
        # 运动控制服务
        self.motion_service = MotionService(
            plc=self.plc,
            alarm_service=self.alarm_service
        )
        
        # 报表服务
        self.report_service = ReportService(self.db_manager)
        
        self.logger.info("业务服务初始化完成")
    
    def _initialize_ui(self):
        """初始化用户界面"""
        try:
            self.main_window = MainWindow(
                order_service=self.order_service,
                motion_service=self.motion_service,
                alarm_service=self.alarm_service,
                report_service=self.report_service,
                config=self.config
            )
            self.logger.info("用户界面初始化完成")
        except Exception as e:
            self.logger.error(f"用户界面初始化失败: {str(e)}")
            raise
    
    def _start_system_monitoring(self):
        """启动系统监控"""
        # 这里可以启动后台线程监控系统状态
        self.logger.info("系统监控已启动")
    
    def run(self):
        """运行系统主循环"""
        if not self.system_ready:
            self.logger.error("系统未就绪，无法启动")
            return
        
        self.is_running = True
        self.logger.info("系统开始运行")
        
        try:
            # 启动用户界面主循环
            if self.main_window:
                self.main_window.run()
            else:
                # 如果没有UI，运行控制台模式
                self._run_console_mode()
                
        except KeyboardInterrupt:
            self.logger.info("接收到中断信号，正在关闭系统...")
        except Exception as e:
            self.logger.error(f"系统运行错误: {str(e)}")
        finally:
            self.shutdown()
    
    def _run_console_mode(self):
        """控制台模式运行"""
        self.logger.info("系统以控制台模式运行，输入 'quit' 退出")
        while self.is_running:
            try:
                command = input("> ").strip().lower()
                if command == 'quit':
                    break
                elif command == 'status':
                    self._show_system_status()
                elif command == 'orders':
                    self._show_orders_status()
                else:
                    print("未知命令")
            except KeyboardInterrupt:
                break
    
    def _show_system_status(self):
        """显示系统状态"""
        status = "系统状态:\n"
        status += f"  - PLC连接: {'已连接' if self.plc and self.plc.is_connected() else '断开'}\n"
        status += f"  - OPC UA连接: {'已连接' if self.opcua_client and self.opcua_client.is_connected() else '断开'}\n"
        status += f"  - 数据库: {'正常' if self.db_manager else '异常'}\n"
        status += f"  - 待处理订单: {len(self.order_service.get_pending_orders()) if self.order_service else 0}\n"
        print(status)
    
    def _show_orders_status(self):
        """显示订单状态"""
        if self.order_service:
            orders = self.order_service.get_pending_orders()
            print(f"待处理订单数量: {len(orders)}")
            for order in orders:
                print(f"  - 订单 {order.order_id}: {order.material_type}, 数量: {order.quantity}")
        else:
            print("订单服务未就绪")
    
    def shutdown(self):
        """关闭系统"""
        self.is_running = False
        self.logger.info("正在关闭系统...")
        
        # 关闭PLC连接
        if self.plc:
            self.plc.disconnect()
        
        # 关闭OPC UA连接
        if self.opcua_client:
            self.opcua_client.disconnect()
        
        # 关闭数据库连接
        if self.db_manager:
            self.db_manager.close()
        
        self.logger.info("系统已安全关闭")

def signal_handler(signum, frame):
    """信号处理函数"""
    print(f"\n接收到信号 {signum}，正在关闭系统...")
    sys.exit(0)

def main():
    """主函数"""
    # 注册信号处理
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    # 创建系统实例
    system = CuttingMachineSystem()
    
    # 初始化系统
    if not system.initialize():
        print("系统初始化失败，程序退出")
        return 1
    
    # 运行系统
    system.run()
    
    return 0

if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)
