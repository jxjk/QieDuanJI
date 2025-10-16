from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QTableWidget, 
                            QTableWidgetItem, QPushButton, QLabel, QHeaderView,
                            QMessageBox, QProgressBar, QGroupBox, QSplitter)
from PyQt5.QtCore import QTimer, Qt, pyqtSignal
from PyQt5.QtGui import QFont, QColor, QBrush
from datetime import datetime
import json

class OrderManagement(QWidget):
    # 信号定义
    order_added = pyqtSignal(dict)
    order_deleted = pyqtSignal(str)
    queue_updated = pyqtSignal(list)
    
    def __init__(self, order_service):
        super().__init__()
        self.order_service = order_service
        self.selected_order_id = None
        self.init_ui()
        self.setup_timer()
        
    def init_ui(self):
        """初始化用户界面"""
        main_layout = QVBoxLayout()
        
        # 标题栏
        title_layout = QHBoxLayout()
        title_label = QLabel("订单管理系统")
        title_label.setFont(QFont("Arial", 16, QFont.Bold))
        title_layout.addWidget(title_label)
        title_layout.addStretch()
        
        # 扫描状态显示
        self.scan_status = QLabel("扫描枪: 未连接")
        self.scan_status.setStyleSheet("color: red; font-weight: bold;")
        title_layout.addWidget(self.scan_status)
        
        main_layout.addLayout(title_layout)
        
        # 创建分割器
        splitter = QSplitter(Qt.Horizontal)
        
        # 左侧：订单列表
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
        
        # 订单列表标题和按钮
        list_header = QHBoxLayout()
        list_header.addWidget(QLabel("订单列表"))
        list_header.addStretch()
        
        self.btn_add = QPushButton("添加订单")
        self.btn_delete = QPushButton("删除订单")
        self.btn_refresh = QPushButton("刷新")
        
        list_header.addWidget(self.btn_add)
        list_header.addWidget(self.btn_delete)
        list_header.addWidget(self.btn_refresh)
        
        left_layout.addLayout(list_header)
        
        # 订单表格
        self.order_table = QTableWidget()
        self.order_table.setColumnCount(6)
        self.order_table.setHorizontalHeaderLabels([
            "订单ID", "材料类型", "直径(mm)", "长度(mm)", "数量", "状态"
        ])
        self.order_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.order_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.order_table.itemSelectionChanged.connect(self.on_order_selected)
        
        left_layout.addWidget(self.order_table)
        
        # 右侧：队列管理和详情
        right_widget = QWidget()
        right_layout = QVBoxLayout(right_widget)
        
        # 队列管理组
        queue_group = QGroupBox("队列管理")
        queue_layout = QVBoxLayout(queue_group)
        
        queue_buttons = QHBoxLayout()
        self.btn_move_up = QPushButton("上移")
        self.btn_move_down = QPushButton("下移")
        self.btn_move_top = QPushButton("置顶")
        self.btn_move_bottom = QPushButton("置底")
        
        queue_buttons.addWidget(self.btn_move_up)
        queue_buttons.addWidget(self.btn_move_down)
        queue_buttons.addWidget(self.btn_move_top)
        queue_buttons.addWidget(self.btn_move_bottom)
        
        queue_layout.addLayout(queue_buttons)
        
        # 当前处理订单
        current_order_group = QGroupBox("当前处理订单")
        current_layout = QVBoxLayout(current_order_group)
        
        self.current_order_label = QLabel("无")
        self.current_order_label.setFont(QFont("Arial", 12, QFont.Bold))
        current_layout.addWidget(self.current_order_label)
        
        # 进度条
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        current_layout.addWidget(self.progress_bar)
        
        right_layout.addWidget(queue_group)
        right_layout.addWidget(current_order_group)
        right_layout.addStretch()
        
        # 添加到分割器
        splitter.addWidget(left_widget)
        splitter.addWidget(right_widget)
        splitter.setSizes([600, 400])
        
        main_layout.addWidget(splitter)
        self.setLayout(main_layout)
        
        # 连接信号
        self.connect_signals()
        
        # 初始加载数据
        self.load_orders()
        
    def connect_signals(self):
        """连接信号和槽"""
        self.btn_add.clicked.connect(self.add_order)
        self.btn_delete.clicked.connect(self.delete_order)
        self.btn_refresh.clicked.connect(self.load_orders)
        self.btn_move_up.clicked.connect(self.move_order_up)
        self.btn_move_down.clicked.connect(self.move_order_down)
        self.btn_move_top.clicked.connect(self.move_order_top)
        self.btn_move_bottom.clicked.connect(self.move_order_bottom)
        
    def setup_timer(self):
        """设置定时器用于实时更新"""
        self.update_timer = QTimer()
        self.update_timer.timeout.connect(self.update_display)
        self.update_timer.start(1000)  # 1秒更新一次
        
    def load_orders(self):
        """加载订单数据"""
        try:
            orders = self.order_service.get_order_queue()
            self.update_order_table(orders)
            
            # 更新当前处理订单
            current_order = self.order_service.get_current_order()
            if current_order:
                order_text = f"{current_order['order_id']} - {current_order['material_type']}"
                self.current_order_label.setText(order_text)
                self.progress_bar.setVisible(True)
            else:
                self.current_order_label.setText("无")
                self.progress_bar.setVisible(False)
                
        except Exception as e:
            QMessageBox.warning(self, "错误", f"加载订单失败: {str(e)}")
            
    def update_order_table(self, orders):
        """更新订单表格"""
        self.order_table.setRowCount(len(orders))
        
        for row, order in enumerate(orders):
            self.order_table.setItem(row, 0, QTableWidgetItem(order.get('order_id', '')))
            self.order_table.setItem(row, 1, QTableWidgetItem(order.get('material_type', '')))
            self.order_table.setItem(row, 2, QTableWidgetItem(str(order.get('diameter', 0))))
            self.order_table.setItem(row, 3, QTableWidgetItem(str(order.get('length', 0))))
            self.order_table.setItem(row, 4, QTableWidgetItem(str(order.get('quantity', 0))))
            
            status_item = QTableWidgetItem(order.get('status', '等待'))
            # 根据状态设置颜色
            if order.get('status') == '处理中':
                status_item.setBackground(QBrush(QColor(255, 255, 0)))  # 黄色
            elif order.get('status') == '完成':
                status_item.setBackground(QBrush(QColor(0, 255, 0)))    # 绿色
            elif order.get('status') == '错误':
                status_item.setBackground(QBrush(QColor(255, 0, 0)))    # 红色
                
            self.order_table.setItem(row, 5, status_item)
            
    def on_order_selected(self):
        """订单选择变化"""
        selected_items = self.order_table.selectedItems()
        if selected_items:
            self.selected_order_id = selected_items[0].text()
            
    def add_order(self):
        """添加新订单"""
        # 模拟扫描添加订单
        from core.models.order import Order
        new_order = {
            'order_id': f"ORD{datetime.now().strftime('%Y%m%d%H%M%S')}",
            'material_type': '碳钢',
            'diameter': 25.0,
            'length': 6000.0,
            'quantity': 100,
            'status': '等待'
        }
        
        try:
            self.order_service.add_order(new_order)
            self.order_added.emit(new_order)
            self.load_orders()
            QMessageBox.information(self, "成功", f"订单 {new_order['order_id']} 添加成功")
        except Exception as e:
            QMessageBox.warning(self, "错误", f"添加订单失败: {str(e)}")
            
    def delete_order(self):
        """删除选中订单"""
        if not self.selected_order_id:
            QMessageBox.warning(self, "警告", "请先选择要删除的订单")
            return
            
        reply = QMessageBox.question(self, "确认删除", 
                                   f"确定要删除订单 {self.selected_order_id} 吗？",
                                   QMessageBox.Yes | QMessageBox.No)
        
        if reply == QMessageBox.Yes:
            try:
                self.order_service.delete_order(self.selected_order_id)
                self.order_deleted.emit(self.selected_order_id)
                self.selected_order_id = None
                self.load_orders()
            except Exception as e:
                QMessageBox.warning(self, "错误", f"删除订单失败: {str(e)}")
                
    def move_order_up(self):
        """上移订单"""
        self.move_order(-1)
        
    def move_order_down(self):
        """下移订单"""
        self.move_order(1)
        
    def move_order_top(self):
        """置顶订单"""
        if self.selected_order_id:
            try:
                self.order_service.move_order_to_top(self.selected_order_id)
                self.queue_updated.emit(self.order_service.get_order_queue())
                self.load_orders()
            except Exception as e:
                QMessageBox.warning(self, "错误", f"移动订单失败: {str(e)}")
                
    def move_order_bottom(self):
        """置底订单"""
        if self.selected_order_id:
            try:
                self.order_service.move_order_to_bottom(self.selected_order_id)
                self.queue_updated.emit(self.order_service.get_order_queue())
                self.load_orders()
            except Exception as e:
                QMessageBox.warning(self, "错误", f"移动订单失败: {str(e)}")
                
    def move_order(self, direction):
        """移动订单"""
        if self.selected_order_id:
            try:
                self.order_service.move_order(self.selected_order_id, direction)
                self.queue_updated.emit(self.order_service.get_order_queue())
                self.load_orders()
            except Exception as e:
                QMessageBox.warning(self, "错误", f"移动订单失败: {str(e)}")
                
    def update_display(self):
        """定时更新显示"""
        # 更新扫描状态
        scanner_status = self.order_service.get_scanner_status()
        if scanner_status.get('connected', False):
            self.scan_status.setText("扫描枪: 已连接")
            self.scan_status.setStyleSheet("color: green; font-weight: bold;")
        else:
            self.scan_status.setText("扫描枪: 未连接")
            self.scan_status.setStyleSheet("color: red; font-weight: bold;")
            
        # 更新进度条
        current_progress = self.order_service.get_current_progress()
        if current_progress >= 0:
            self.progress_bar.setValue(current_progress)
            
    def closeEvent(self, event):
        """关闭事件"""
        self.update_timer.stop()
        super().closeEvent(event)
