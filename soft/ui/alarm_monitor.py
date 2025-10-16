from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QTableWidget, 
                            QTableWidgetItem, QPushButton, QLabel, QHeaderView,
                            QMessageBox, QGroupBox, QDateEdit, QComboBox,
                            QSplitter, QTextEdit)
from PyQt5.QtCore import QTimer, Qt, QDate
from PyQt5.QtGui import QFont, QColor, QBrush
from datetime import datetime, timedelta

class AlarmMonitor(QWidget):
    def __init__(self, alarm_service):
        super().__init__()
        self.alarm_service = alarm_service
        self.init_ui()
        self.setup_timer()
        
    def init_ui(self):
        main_layout = QVBoxLayout()
        
        # 标题栏
        title_layout = QHBoxLayout()
        title_label = QLabel("报警监控系统")
        title_label.setFont(QFont("Arial", 16, QFont.Bold))
        title_layout.addWidget(title_label)
        title_layout.addStretch()
        
        # 系统状态
        self.system_status = QLabel("系统状态: 正常")
        self.system_status.setStyleSheet("color: green; font-weight: bold;")
        title_layout.addWidget(self.system_status)
        
        main_layout.addLayout(title_layout)
        
        # 创建分割器
        splitter = QSplitter(Qt.Horizontal)
        
        # 左侧：当前报警
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
        
        current_alarm_group = QGroupBox("当前报警列表")
        current_layout = QVBoxLayout(current_alarm_group)
        
        # 报警操作按钮
        alarm_buttons = QHBoxLayout()
        self.btn_ack_all = QPushButton("全部确认")
        self.btn_ack_selected = QPushButton("确认选中")
        self.btn_clear_all = QPushButton("清除全部")
        self.btn_refresh_alarms = QPushButton("刷新")
        
        alarm_buttons.addWidget(self.btn_ack_all)
        alarm_buttons.addWidget(self.btn_ack_selected)
        alarm_buttons.addWidget(self.btn_clear_all)
        alarm_buttons.addStretch()
        alarm_buttons.addWidget(self.btn_refresh_alarms)
        
        current_layout.addLayout(alarm_buttons)
        
        # 当前报警表格
        self.current_alarm_table = QTableWidget()
        self.current_alarm_table.setColumnCount(6)
        self.current_alarm_table.setHorizontalHeaderLabels([
            "报警ID", "级别", "类型", "描述", "发生时间", "状态"
        ])
        self.current_alarm_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.current_alarm_table.setSelectionBehavior(QTableWidget.SelectRows)
        
        current_layout.addWidget(self.current_alarm_table)
        left_layout.addWidget(current_alarm_group)
        
        # 右侧：历史报警查询
        right_widget = QWidget()
        right_layout = QVBoxLayout(right_widget)
        
        # 查询条件组
        query_group = QGroupBox("历史报警查询")
        query_layout = QVBoxLayout(query_group)
        
        # 查询条件
        query_conditions = QHBoxLayout()
        
        query_conditions.addWidget(QLabel("开始时间:"))
        self.start_date = QDateEdit()
        self.start_date.setDate(QDate.currentDate().addDays(-7))
        self.start_date.setCalendarPopup(True)
        query_conditions.addWidget(self.start_date)
        
        query_conditions.addWidget(QLabel("结束时间:"))
        self.end_date = QDateEdit()
        self.end_date.setDate(QDate.currentDate())
        self.end_date.setCalendarPopup(True)
        query_conditions.addWidget(self.end_date)
        
        query_conditions.addWidget(QLabel("报警级别:"))
        self.level_filter = QComboBox()
        self.level_filter.addItems(["全部", "紧急", "重要", "一般", "提示"])
        query_conditions.addWidget(self.level_filter)
        
        self.btn_query = QPushButton("查询")
        query_conditions.addWidget(self.btn_query)
        
        query_layout.addLayout(query_conditions)
        
        # 历史报警表格
        self.history_alarm_table = QTableWidget()
        self.history_alarm_table.setColumnCount(7)
        self.history_alarm_table.setHorizontalHeaderLabels([
            "报警ID", "级别", "类型", "描述", "发生时间", "确认时间", "确认人员"
        ])
        self.history_alarm_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        
        query_layout.addWidget(self.history_alarm_table)
        right_layout.addWidget(query_group)
        
        # 报警详情
        detail_group = QGroupBox("报警详情")
        detail_layout = QVBoxLayout(detail_group)
        
        self.alarm_detail = QTextEdit()
        self.alarm_detail.setReadOnly(True)
        self.alarm_detail.setMaximumHeight(150)
        detail_layout.addWidget(self.alarm_detail)
        
        right_layout.addWidget(detail_group)
        
        # 添加到分割器
        splitter.addWidget(left_widget)
        splitter.addWidget(right_widget)
        splitter.setSizes([500, 500])
        
        main_layout.addWidget(splitter)
        self.setLayout(main_layout)
        
        # 连接信号
        self.connect_signals()
        
        # 初始加载数据
        self.load_current_alarms()
        self.load_history_alarms()
        
    def connect_signals(self):
        self.btn_ack_all.clicked.connect(self.acknowledge_all_alarms)
        self.btn_ack_selected.clicked.connect(self.acknowledge_selected_alarm)
        self.btn_clear_all.clicked.connect(self.clear_all_alarms)
        self.btn_refresh_alarms.clicked.connect(self.load_current_alarms)
        self.btn_query.clicked.connect(self.load_history_alarms)
        self.current_alarm_table.itemSelectionChanged.connect(self.on_alarm_selected)
        self.history_alarm_table.itemSelectionChanged.connect(self.on_history_alarm_selected)
        
    def setup_timer(self):
        self.update_timer = QTimer()
        self.update_timer.timeout.connect(self.update_display)
        self.update_timer.start(1000)  # 1秒更新一次
        
    def load_current_alarms(self):
        try:
            alarms = self.alarm_service.get_current_alarms()
            self.update_current_alarm_table(alarms)
            self.update_system_status(alarms)
        except Exception as e:
            QMessageBox.warning(self, "错误", f"加载当前报警失败: {str(e)}")
            
    def load_history_alarms(self):
        try:
            start_date = self.start_date.date().toString("yyyy-MM-dd")
            end_date = self.end_date.date().toString("yyyy-MM-dd")
            level_filter = self.level_filter.currentText()
            
            alarms = self.alarm_service.get_history_alarms(start_date, end_date, level_filter)
            self.update_history_alarm_table(alarms)
        except Exception as e:
            QMessageBox.warning(self, "错误", f"加载历史报警失败: {str(e)}")
            
    def update_current_alarm_table(self, alarms):
        self.current_alarm_table.setRowCount(len(alarms))
        
        for row, alarm in enumerate(alarms):
            self.current_alarm_table.setItem(row, 0, QTableWidgetItem(alarm.get('alarm_id', '')))
            
            level_item = QTableWidgetItem(alarm.get('level', ''))
            level = alarm.get('level', '')
            if level == '紧急':
                level_item.setBackground(QBrush(QColor(255, 0, 0)))  # 红色
            elif level == '重要':
                level_item.setBackground(QBrush(QColor(255, 165, 0)))  # 橙色
            elif level == '一般':
                level_item.setBackground(QBrush(QColor(255, 255, 0)))  # 黄色
            else:
                level_item.setBackground(QBrush(QColor(0, 255, 0)))  # 绿色
            self.current_alarm_table.setItem(row, 1, level_item)
            
            self.current_alarm_table.setItem(row, 2, QTableWidgetItem(alarm.get('type', '')))
            self.current_alarm_table.setItem(row, 3, QTableWidgetItem(alarm.get('description', '')))
            self.current_alarm_table.setItem(row, 4, QTableWidgetItem(alarm.get('timestamp', '')))
            
            status_item = QTableWidgetItem(alarm.get('status', '未确认'))
            if alarm.get('status') == '已确认':
                status_item.setBackground(QBrush(QColor(0, 255, 0)))  # 绿色
            else:
                status_item.setBackground(QBrush(QColor(255, 0, 0)))  # 红色
            self.current_alarm_table.setItem(row, 5, status_item)
            
    def update_history_alarm_table(self, alarms):
        self.history_alarm_table.setRowCount(len(alarms))
        
        for row, alarm in enumerate(alarms):
            self.history_alarm_table.setItem(row, 0, QTableWidgetItem(alarm.get('alarm_id', '')))
            
            level_item = QTableWidgetItem(alarm.get('level', ''))
            level = alarm.get('level', '')
            if level == '紧急':
                level_item.setBackground(QBrush(QColor(255, 0, 0)))
            elif level == '重要':
                level_item.setBackground(QBrush(QColor(255, 165, 0)))
            elif level == '一般':
                level_item.setBackground(QBrush(QColor(255, 255, 0)))
            else:
                level_item.setBackground(QBrush(QColor(0, 255, 0)))
            self.history_alarm_table.setItem(row, 1, level_item)
            
            self.history_alarm_table.setItem(row, 2, QTableWidgetItem(alarm.get('type', '')))
            self.history_alarm_table.setItem(row, 3, QTableWidgetItem(alarm.get('description', '')))
            self.history_alarm_table.setItem(row, 4, QTableWidgetItem(alarm.get('timestamp', '')))
            self.history_alarm_table.setItem(row, 5, QTableWidgetItem(alarm.get('ack_time', '')))
            self.history_alarm_table.setItem(row, 6, QTableWidgetItem(alarm.get('ack_by', '')))
            
    def update_system_status(self, alarms):
        urgent_alarms = [alarm for alarm in alarms if alarm.get('level') == '紧急' and alarm.get('status') == '未确认']
        
        if urgent_alarms:
            self.system_status.setText("系统状态: 紧急报警")
            self.system_status.setStyleSheet("color: red; font-weight: bold;")
        else:
            important_alarms = [alarm for alarm in alarms if alarm.get('level') == '重要' and alarm.get('status') == '未确认']
            if important_alarms:
                self.system_status.setText("系统状态: 重要报警")
                self.system_status.setStyleSheet("color: orange; font-weight: bold;")
            else:
                self.system_status.setText("系统状态: 正常")
                self.system_status.setStyleSheet("color: green; font-weight: bold;")
                
    def on_alarm_selected(self):
        selected_items = self.current_alarm_table.selectedItems()
        if selected_items:
            alarm_id = selected_items[0].text()
            self.show_alarm_detail(alarm_id)
            
    def on_history_alarm_selected(self):
        selected_items = self.history_alarm_table.selectedItems()
        if selected_items:
            alarm_id = selected_items[0].text()
            self.show_alarm_detail(alarm_id)
            
    def show_alarm_detail(self, alarm_id):
        try:
            alarm_detail = self.alarm_service.get_alarm_detail(alarm_id)
            detail_text = f"""
报警ID: {alarm_detail.get('alarm_id', '')}
级别: {alarm_detail.get('level', '')}
类型: {alarm_detail.get('type', '')}
描述: {alarm_detail.get('description', '')}
发生时间: {alarm_detail.get('timestamp', '')}
状态: {alarm_detail.get('status', '')}
确认时间: {alarm_detail.get('ack_time', 'N/A')}
确认人员: {alarm_detail.get('ack_by', 'N/A')}
解决方案: {alarm_detail.get('solution', 'N/A')}
            """
            self.alarm_detail.setText(detail_text.strip())
        except Exception as e:
            self.alarm_detail.setText(f"获取报警详情失败: {str(e)}")
            
    def acknowledge_selected_alarm(self):
        selected_items = self.current_alarm_table.selectedItems()
        if not selected_items:
            QMessageBox.warning(self, "警告", "请先选择要确认的报警")
            return
            
        alarm_id = selected_items[0].text()
        try:
            self.alarm_service.acknowledge_alarm(alarm_id, "操作员")
            self.load_current_alarms()
            QMessageBox.information(self, "成功", f"报警 {alarm_id} 已确认")
        except Exception as e:
            QMessageBox.warning(self, "错误", f"确认报警失败: {str(e)}")
            
    def acknowledge_all_alarms(self):
        reply = QMessageBox.question(self, "确认全部", 
                                   "确定要确认所有未确认的报警吗？",
                                   QMessageBox.Yes | QMessageBox.No)
        
        if reply == QMessageBox.Yes:
            try:
                self.alarm_service.acknowledge_all_alarms("操作员")
                self.load_current_alarms()
                QMessageBox.information(self, "成功", "所有报警已确认")
            except Exception as e:
                QMessageBox.warning(self, "错误", f"确认全部报警失败: {str(e)}")
                
    def clear_all_alarms(self):
        reply = QMessageBox.question(self, "确认清除", 
                                   "确定要清除所有已确认的报警吗？",
                                   QMessageBox.Yes | QMessageBox.No)
        
        if reply == QMessageBox.Yes:
            try:
                self.alarm_service.clear_acknowledged_alarms()
                self.load_current_alarms()
                QMessageBox.information(self, "成功", "已清除所有已确认的报警")
            except Exception as e:
                QMessageBox.warning(self, "错误", f"清除报警失败: {str(e)}")
                
    def update_display(self):
        self.load_current_alarms()
        
    def closeEvent(self, event):
        self.update_timer.stop()
        super().closeEvent(event)
