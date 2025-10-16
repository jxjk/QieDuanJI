import sys
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
                            QLabel, QPushButton, QFrame, QTabWidget, QGridLayout, 
                            QGroupBox, QTextEdit, QSplitter, QStatusBar)
from PyQt5.QtCore import Qt, QTimer, pyqtSignal
from PyQt5.QtGui import QFont, QPalette, QColor, QIcon
import datetime

class StatusIndicator(QLabel):
    """状态指示灯控件"""
    def __init__(self, size=20):
        super().__init__()
        self.setFixedSize(size, size)
        self.set_status("off")
        
    def set_status(self, status):
        """设置状态: on, off, warning, error"""
        self.status = status
        if status == "on":
            self.setStyleSheet("background-color: #00FF00; border-radius: 10px; border: 2px solid #FFFFFF;")
        elif status == "off":
            self.setStyleSheet("background-color: #666666; border-radius: 10px; border: 2px solid #FFFFFF;")
        elif status == "warning":
            self.setStyleSheet("background-color: #FFFF00; border-radius: 10px; border: 2px solid #FFFFFF;")
        elif status == "error":
            self.setStyleSheet("background-color: #FF0000; border-radius: 10px; border: 2px solid #FFFFFF;")

class MainWindow(QMainWindow):
    """系统主窗口"""
    
    # 信号定义
    show_manual_control = pyqtSignal()
    show_order_management = pyqtSignal()
    show_material_management = pyqtSignal()
    show_alarm_monitor = pyqtSignal()
    
    def __init__(self):
        super().__init__()
        self.init_ui()
        self.setup_timer()
        
    def init_ui(self):
        """初始化用户界面"""
        self.setWindowTitle("棒材切断机自动化上料系统")
        self.setGeometry(100, 100, 1200, 800)
        
        # 设置工业风格
        self.set_industrial_style()
        
        # 创建中央部件
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # 主布局
        main_layout = QHBoxLayout(central_widget)
        
        # 左侧导航菜单
        nav_frame = self.create_navigation_menu()
        main_layout.addWidget(nav_frame, 1)
        
        # 右侧内容区域
        content_frame = self.create_content_area()
        main_layout.addWidget(content_frame, 4)
        
        # 状态栏
        self.setup_status_bar()
        
    def set_industrial_style(self):
        """设置工业风格样式"""
        self.setStyleSheet("""
            QMainWindow {
                background-color: #2b2b2b;
                color: #ffffff;
            }
            QFrame {
                background-color: #3c3c3c;
                border: 1px solid #555555;
                border-radius: 5px;
            }
            QPushButton {
                background-color: #4a4a4a;
                color: white;
                border: 1px solid #555555;
                border-radius: 3px;
                padding: 8px 15px;
                font-size: 12px;
                min-height: 25px;
            }
            QPushButton:hover {
                background-color: #5a5a5a;
            }
            QPushButton:pressed {
                background-color: #1a1a1a;
            }
            QPushButton:checked {
                background-color: #0066cc;
            }
            QLabel {
                color: #ffffff;
                font-size: 12px;
            }
            QGroupBox {
                color: #ffffff;
                border: 2px solid #555555;
                border-radius: 5px;
                margin-top: 1ex;
                font-weight: bold;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px 0 5px;
                color: #ffffff;
            }
            QTextEdit {
                background-color: #1a1a1a;
                color: #00ff00;
                border: 1px solid #555555;
                border-radius: 3px;
                font-family: Consolas, Monaco, monospace;
            }
            QTabWidget::pane {
                border: 1px solid #555555;
                background-color: #3c3c3c;
            }
            QTabBar::tab {
                background-color: #4a4a4a;
                color: white;
                padding: 8px 15px;
                border: 1px solid #555555;
                border-bottom: none;
                border-top-left-radius: 4px;
                border-top-right-radius: 4px;
            }
            QTabBar::tab:selected {
                background-color: #0066cc;
            }
            QTabBar::tab:!selected {
                margin-top: 2px;
            }
        """)
        
    def create_navigation_menu(self):
        """创建导航菜单"""
        nav_frame = QFrame()
        nav_layout = QVBoxLayout(nav_frame)
        
        # 系统标题
        title_label = QLabel("自动化上料系统")
        title_label.setAlignment(Qt.AlignCenter)
        title_label.setStyleSheet("""
            QLabel {
                font-size: 18px;
                font-weight: bold;
                color: #00a8ff;
                padding: 15px;
                border-bottom: 2px solid #555555;
            }
        """)
        nav_layout.addWidget(title_label)
        
        # 导航按钮
        nav_buttons = [
            ("手动控制", self.show_manual_control),
            ("订单管理", self.show_order_management),
            ("材料管理", self.show_material_management),
            ("报警监控", self.show_alarm_monitor),
            ("报表统计", lambda: print("打开报表统计")),
            ("系统设置", lambda: print("打开系统设置"))
        ]
        
        for text, slot in nav_buttons:
            btn = QPushButton(text)
            btn.setFixedHeight(40)
            if slot:
                btn.clicked.connect(slot)
            nav_layout.addWidget(btn)
        
        nav_layout.addStretch()
        
        # 系统信息
        info_group = QGroupBox("系统信息")
        info_layout = QVBoxLayout(info_group)
        
        info_labels = [
            ("版本", "V10.0"),
            ("运行时间", "72小时"),
            ("处理订单", "156单"),
            ("系统状态", "正常运行")
        ]
        
        for name, value in info_labels:
            h_layout = QHBoxLayout()
            h_layout.addWidget(QLabel(f"{name}:"))
            h_layout.addWidget(QLabel(value))
            info_layout.addLayout(h_layout)
        
        nav_layout.addWidget(info_group)
        
        return nav_frame
        
    def create_content_area(self):
        """创建内容区域"""
        content_frame = QFrame()
        content_layout = QVBoxLayout(content_frame)
        
        # 状态栏
        status_bar = self.create_status_bar()
        content_layout.addWidget(status_bar)
        
        # 主内容区域 - 选项卡
        tab_widget = QTabWidget()
        
        # 首页选项卡
        home_tab = self.create_home_tab()
        tab_widget.addTab(home_tab, "系统概览")
        
        # 实时数据选项卡
        data_tab = self.create_data_tab()
        tab_widget.addTab(data_tab, "实时数据")
        
        content_layout.addWidget(tab_widget)
        
        return content_frame
        
    def create_status_bar(self):
        """创建顶部状态栏"""
        status_frame = QFrame()
        status_layout = QHBoxLayout(status_frame)
        
        # 系统状态
        status_group = QGroupBox("系统状态")
        status_group_layout = QGridLayout(status_group)
        
        status_items = [
            ("PLC连接", "connected"),
            ("伺服状态", "ready"),
            ("安全回路", "normal"),
            ("扫描枪", "online"),
            ("材料在位", "yes"),
            ("机器状态", "running")
        ]
        
        row, col = 0, 0
        for name, status in status_items:
            h_layout = QHBoxLayout()
            h_layout.addWidget(QLabel(name))
            indicator = StatusIndicator(15)
            indicator.set_status("on" if status in ["connected", "ready", "normal", "online", "yes", "running"] else "off")
            h_layout.addWidget(indicator)
            status_group_layout.addLayout(h_layout, row, col)
            col += 1
            if col > 2:
                col = 0
                row += 1
        
        status_layout.addWidget(status_group)
        
        # 生产统计
        stats_group = QGroupBox("生产统计")
        stats_layout = QHBoxLayout(stats_group)
        
        stats_items = [
            ("今日产量", "45"),
            ("本月产量", "892"),
            ("材料利用率", "96.5%"),
            ("设备效率", "88.2%")
        ]
        
        for name, value in stats_items:
            v_layout = QVBoxLayout()
            v_layout.addWidget(QLabel(value, alignment=Qt.AlignCenter))
            v_layout.addWidget(QLabel(name, alignment=Qt.AlignCenter))
            stats_layout.addLayout(v_layout)
        
        status_layout.addWidget(stats_group)
        
        return status_frame
        
    def create_home_tab(self):
        """创建首页选项卡"""
        home_tab = QWidget()
        layout = QVBoxLayout(home_tab)
        
        # 分割器
        splitter = QSplitter(Qt.Vertical)
        
        # 上部：当前订单信息
        order_group = QGroupBox("当前订单")
        order_layout = QVBoxLayout(order_group)
        
        self.order_text = QTextEdit()
        self.order_text.setPlainText("""
订单ID: ORD20241015001
材料类型: 45#钢
直径: 25.0mm
长度: 6000mm
数量: 100根
状态: 执行中
进度: 45/100
        """)
        self.order_text.setMaximumHeight(120)
        order_layout.addWidget(self.order_text)
        
        # 下部：实时日志
        log_group = QGroupBox("系统日志")
        log_layout = QVBoxLayout(log_group)
        
        self.log_text = QTextEdit()
        log_layout.addWidget(self.log_text)
        
        splitter.addWidget(order_group)
        splitter.addWidget(log_group)
        splitter.setSizes([150, 450])
        
        layout.addWidget(splitter)
        
        return home_tab
        
    def create_data_tab(self):
        """创建实时数据选项卡"""
        data_tab = QWidget()
        layout = QGridLayout(data_tab)
        
        # 位置信息
        pos_group = QGroupBox("位置信息")
        pos_layout = QGridLayout(pos_group)
        
        pos_data = [
            ("X轴位置", "1250.5 mm"),
            ("Z轴位置", "350.2 mm"),
            ("目标位置", "1250.0 mm"),
            ("定位误差", "0.5 mm")
        ]
        
        for i, (name, value) in enumerate(pos_data):
            pos_layout.addWidget(QLabel(name), i, 0)
            pos_layout.addWidget(QLabel(value), i, 1)
        
        layout.addWidget(pos_group, 0, 0)
        
        # 运动参数
        motion_group = QGroupBox("运动参数")
        motion_layout = QGridLayout(motion_group)
        
        motion_data = [
            ("X轴速度", "500 mm/s"),
            ("Z轴速度", "200 mm/s"),
            ("加速度", "1000 mm/s²"),
            ("当前负载", "150 kg")
        ]
        
        for i, (name, value) in enumerate(motion_data):
            motion_layout.addWidget(QLabel(name), i, 0)
            motion_layout.addWidget(QLabel(value), i, 1)
        
        layout.addWidget(motion_group, 0, 1)
        
        # 材料信息
        material_group = QGroupBox("材料信息")
        material_layout = QGridLayout(material_group)
        
        material_data = [
            ("当前材料", "45#钢"),
            ("材料直径", "25.0 mm"),
            ("剩余数量", "55 根"),
            ("料架位置", "A-03")
        ]
        
        for i, (name, value) in enumerate(material_data):
            material_layout.addWidget(QLabel(name), i, 0)
            material_layout.addWidget(QLabel(value), i, 1)
        
        layout.addWidget(material_group, 1, 0)
        
        # 系统参数
        system_group = QGroupBox("系统参数")
        system_layout = QGridLayout(system_group)
        
        system_data = [
            ("PLC温度", "45°C"),
            ("伺服温度", "52°C"),
            ("输入电压", "380V"),
            ("运行时间", "72h")
        ]
        
        for i, (name, value) in enumerate(system_data):
            system_layout.addWidget(QLabel(name), i, 0)
            system_layout.addWidget(QLabel(value), i, 1)
        
        layout.addWidget(system_group, 1, 1)
        
        return data_tab
        
    def setup_status_bar(self):
        """设置底部状态栏"""
        status_bar = QStatusBar()
        self.setStatusBar(status_bar)
        
        # 添加状态信息
        status_bar.showMessage("系统就绪 - 等待操作")
        
        # 添加时间显示
        self.time_label = QLabel()
        status_bar.addPermanentWidget(self.time_label)
        self.update_time()
        
    def setup_timer(self):
        """设置定时器更新实时数据"""
        self.timer = QTimer()
        self.timer.timeout.connect(self.update_real_time_data)
        self.timer.start(1000)  # 1秒更新一次
        
    def update_real_time_data(self):
        """更新实时数据"""
        self.update_time()
        self.add_log_entry("系统运行正常")
        
    def update_time(self):
        """更新时间显示"""
        current_time = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.time_label.setText(current_time)
        
    def add_log_entry(self, message):
        """添加日志条目"""
        current_time = datetime.datetime.now().strftime("%H:%M:%S")
        log_entry = f"[{current_time}] {message}"
        current_text = self.log_text.toPlainText()
        new_text = log_entry + "\n" + current_text
        # 限制日志行数
        lines = new_text.split('\n')
        if len(lines) > 50:
            new_text = '\n'.join(lines[:50])
        self.log_text.setPlainText(new_text)

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())
