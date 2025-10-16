import sys
from PyQt5.QtWidgets import (QApplication, QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
                            QLabel, QPushButton, QFrame, QGroupBox, QLineEdit, QComboBox,
                            QSlider, QProgressBar, QMessageBox)
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QFont, QPalette, QColor

class EmergencyStopButton(QPushButton):
    """急停按钮控件"""
    emergency_stop_signal = pyqtSignal()
    
    def __init__(self):
        super().__init__("急停")
        self.setFixedSize(120, 120)
        self.set_style_normal()
        self.clicked.connect(self.emergency_stop)
        
    def set_style_normal(self):
        """设置正常样式"""
        self.setStyleSheet("""
            QPushButton {
                background-color: #FF0000;
                color: white;
                border: 3px solid #FFFFFF;
                border-radius: 60px;
                font-size: 18px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #FF4444;
            }
            QPushButton:pressed {
                background-color: #CC0000;
            }
        """)
        
    def set_style_activated(self):
        """设置激活样式"""
        self.setStyleSheet("""
            QPushButton {
                background-color: #990000;
                color: white;
                border: 3px solid #FFFFFF;
                border-radius: 60px;
                font-size: 18px;
                font-weight: bold;
            }
        """)
        
    def emergency_stop(self):
        """急停操作"""
        self.set_style_activated()
        self.emergency_stop_signal.emit()
        QMessageBox.critical(self, "急停", "系统已紧急停止！")

class AxisControlGroup(QGroupBox):
    """单轴控制组"""
    
    # 信号定义
    move_positive_signal = pyqtSignal(str)  # 轴名
    move_negative_signal = pyqtSignal(str)
    stop_signal = pyqtSignal(str)
    set_position_signal = pyqtSignal(str, float)  # 轴名, 位置
    
    def __init__(self, axis_name, min_pos, max_pos, unit="mm"):
        super().__init__(f"{axis_name}轴控制")
        self.axis_name = axis_name
        self.min_pos = min_pos
        self.max_pos = max_pos
        self.unit = unit
        self.init_ui()
        
    def init_ui(self):
        """初始化UI"""
        layout = QVBoxLayout(self)
        
        # 当前位置显示
        pos_layout = QHBoxLayout()
        pos_layout.addWidget(QLabel("当前位置:"))
        self.current_pos_label = QLabel("0.0")
        self.current_pos_label.setStyleSheet("font-size: 16px; font-weight: bold; color: #00FF00;")
        pos_layout.addWidget(self.current_pos_label)
        pos_layout.addWidget(QLabel(self.unit))
        pos_layout.addStretch()
        layout.addLayout(pos_layout)
        
        # 位置进度条
        self.pos_progress = QProgressBar()
        self.pos_progress.setRange(int(self.min_pos), int(self.max_pos))
        self.pos_progress.setValue(0)
        self.pos_progress.setFormat("%v " + self.unit)
        layout.addWidget(self.pos_progress)
        
        # 运动控制按钮
        move_layout = QGridLayout()
        
        # 正方向移动按钮
        self.btn_positive = QPushButton(f"{self.axis_name}+")
        self.btn_positive.setFixedHeight(40)
        self.btn_positive.setStyleSheet("background-color: #4CAF50; color: white;")
        self.btn_positive.pressed.connect(lambda: self.move_positive_signal.emit(self.axis_name))
        self.btn_positive.released.connect(lambda: self.stop_signal.emit(self.axis_name))
        move_layout.addWidget(self.btn_positive, 0, 1)
        
        # 负方向移动按钮
        self.btn_negative = QPushButton(f"{self.axis_name}-")
        self.btn_negative.setFixedHeight(40)
        self.btn_negative.setStyleSheet("background-color: #2196F3; color: white;")
        self.btn_negative.pressed.connect(lambda: self.move_negative_signal.emit(self.axis_name))
        self.btn_negative.released.connect(lambda: self.stop_signal.emit(self.axis_name))
        move_layout.addWidget(self.btn_negative, 2, 1)
        
        # 停止按钮
        self.btn_stop = QPushButton("停止")
        self.btn_stop.setFixedHeight(40)
        self.btn_stop.setStyleSheet("background-color: #FF9800; color: white;")
        self.btn_stop.clicked.connect(lambda: self.stop_signal.emit(self.axis_name))
        move_layout.addWidget(self.btn_stop, 1, 1)
        
        layout.addLayout(move_layout)
        
        # 位置设定
        setpos_layout = QHBoxLayout()
        setpos_layout.addWidget(QLabel("目标位置:"))
        self.target_pos_input = QLineEdit()
        self.target_pos_input.setPlaceholderText(f"{self.min_pos}-{self.max_pos}{self.unit}")
        setpos_layout.addWidget(self.target_pos_input)
        
        self.btn_set_pos = QPushButton("定位")
        self.btn_set_pos.clicked.connect(self.set_position)
        setpos_layout.addWidget(self.btn_set_pos)
        
        layout.addLayout(setpos_layout)
        
        # 速度设置
        speed_layout = QHBoxLayout()
        speed_layout.addWidget(QLabel("速度:"))
        self.speed_combo = QComboBox()
        self.speed_combo.addItems(["低速", "中速", "高速"])
        self.speed_combo.setCurrentText("中速")
        speed_layout.addWidget(self.speed_combo)
        speed_layout.addStretch()
        
        layout.addLayout(speed_layout)
        
    def set_position(self):
        """设置目标位置"""
        try:
            target_pos = float(self.target_pos_input.text())
            if self.min_pos <= target_pos <= self.max_pos:
                self.set_position_signal.emit(self.axis_name, target_pos)
            else:
                QMessageBox.warning(self, "错误", f"位置必须在{self.min_pos}-{self.max_pos}{self.unit}范围内")
        except ValueError:
            QMessageBox.warning(self, "错误", "请输入有效的数字")
            
    def update_position(self, position):
        """更新当前位置显示"""
        self.current_pos_label.setText(f"{position:.1f}")
        self.pos_progress.setValue(int(position))

class ManualControlPanel(QWidget):
    """手动控制面板"""
    
    def __init__(self):
        super().__init__()
        self.init_ui()
        
    def init_ui(self):
        """初始化用户界面"""
        self.setWindowTitle("手动控制面板")
        self.setGeometry(200, 200, 900, 700)
        self.set_industrial_style()
        
        # 主布局
        main_layout = QVBoxLayout(self)
        
        # 标题
        title_label = QLabel("手动控制面板")
        title_label.setAlignment(Qt.AlignCenter)
        title_label.setStyleSheet("""
            QLabel {
                font-size: 24px;
                font-weight: bold;
                color: #00a8ff;
                padding: 10px;
                border-bottom: 2px solid #555555;
                margin-bottom: 10px;
            }
        """)
        main_layout.addWidget(title_label)
        
        # 控制区域
        control_layout = QHBoxLayout()
        
        # 左侧：轴控制
        axis_control_frame = self.create_axis_control()
        control_layout.addWidget(axis_control_frame, 3)
        
        # 右侧：急停和状态
        right_frame = self.create_right_panel()
        control_layout.addWidget(right_frame, 1)
        
        main_layout.addLayout(control_layout)
        
        # 底部：系统控制
        system_control_frame = self.create_system_control()
        main_layout.addWidget(system_control_frame)
        
    def set_industrial_style(self):
        """设置工业风格样式"""
        self.setStyleSheet("""
            QWidget {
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
            QLineEdit {
                background-color: #1a1a1a;
                color: #ffffff;
                border: 1px solid #555555;
                border-radius: 3px;
                padding: 5px;
            }
            QComboBox {
                background-color: #1a1a1a;
                color: #ffffff;
                border: 1px solid #555555;
                border-radius: 3px;
                padding: 5px;
            }
            QProgressBar {
                border: 1px solid #555555;
                border-radius: 3px;
                text-align: center;
                color: white;
            }
            QProgressBar::chunk {
                background-color: #00a8ff;
                border-radius: 2px;
            }
        """)
        
    def create_axis_control(self):
        """创建轴控制区域"""
        frame = QFrame()
        layout = QHBoxLayout(frame)
        
        # X轴控制
        self.x_axis_control = AxisControlGroup("X", 0, 3000, "mm")
        layout.addWidget(self.x_axis_control)
        
        # Z轴控制
        self.z_axis_control = AxisControlGroup("Z", 0, 800, "mm")
        layout.addWidget(self.z_axis_control)
        
        # 连接信号
        self.connect_axis_signals()
        
        return frame
        
    def create_right_panel(self):
        """创建右侧面板"""
        frame = QFrame()
        layout = QVBoxLayout(frame)
        
        # 急停按钮
        emergency_group = QGroupBox("安全控制")
        emergency_layout = QVBoxLayout(emergency_group)
        
        self.emergency_btn = EmergencyStopButton()
        self.emergency_btn.emergency_stop_signal.connect(self.handle_emergency_stop)
        emergency_layout.addWidget(self.emergency_btn, alignment=Qt.AlignCenter)
        
        # 复位按钮
        self.reset_btn = QPushButton("系统复位")
        self.reset_btn.setFixedHeight(40)
        self.reset_btn.clicked.connect(self.system_reset)
        emergency_layout.addWidget(self.reset_btn)
        
        layout.addWidget(emergency_group)
        
        # 状态指示
        status_group = QGroupBox("状态指示")
        status_layout = QVBoxLayout(status_group)
        
        status_items = [
            ("伺服使能", True),
            ("限位正", False),
            ("限位负", False),
            ("原点", True),
            ("报警", False)
        ]
        
        for name, state in status_items:
            h_layout = QHBoxLayout()
            h_layout.addWidget(QLabel(name))
            indicator = QLabel("●" if state else "○")
            indicator.setStyleSheet(f"color: {'#00FF00' if state else '#FF0000'}; font-size: 16px;")
            h_layout.addWidget(indicator)
            h_layout.addStretch()
            status_layout.addLayout(h_layout)
        
        layout.addWidget(status_group)
        
        # 手动操作
        manual_group = QGroupBox("手动操作")
        manual_layout = QGridLayout(manual_group)
        
        manual_ops = [
            ("回原点", self.go_home),
            ("夹紧材料", self.clamp_material),
            ("释放材料", self.release_material),
            ("扫描条码", self.scan_barcode)
        ]
        
        row, col = 0, 0
        for text, slot in manual_ops:
            btn = QPushButton(text)
            btn.setFixedHeight(35)
            btn.clicked.connect(slot)
            manual_layout.addWidget(btn, row, col)
            col += 1
            if col > 1:
                col = 0
                row += 1
        
        layout.addWidget(manual_group)
        
        return frame
        
    def create_system_control(self):
        """创建系统控制区域"""
        frame = QFrame()
        layout = QHBoxLayout(frame)
        
        # 模式选择
        mode_group = QGroupBox("控制模式")
        mode_layout = QHBoxLayout(mode_group)
        
        self.mode_combo = QComboBox()
        self.mode_combo.addItems(["手动模式", "单步模式", "自动模式"])
        self.mode_combo.currentTextChanged.connect(self.change_control_mode)
        mode_layout.addWidget(self.mode_combo)
        
        layout.addWidget(mode_group)
        
        # 系统按钮
        system_buttons = [
            ("保存参数", self.save_parameters),
            ("加载参数", self.load_parameters),
            ("校准传感器", self.calibrate_sensors),
            ("诊断测试", self.diagnostic_test)
        ]
        
        for text, slot in system_buttons:
            btn = QPushButton(text)
            btn.setFixedHeight(35)
            btn.clicked.connect(slot)
            layout.addWidget(btn)
            
        layout.addStretch()
        
        return frame
        
    def connect_axis_signals(self):
        """连接轴控制信号"""
        # X轴信号连接
        self.x_axis_control.move_positive_signal.connect(self.move_x_positive)
        self.x_axis_control.move_negative_signal.connect(self.move_x_negative)
        self.x_axis_control.stop_signal.connect(self.stop_x_axis)
        self.x_axis_control.set_position_signal.connect(self.set_x_position)
        
        # Z轴信号连接
        self.z_axis_control.move_positive_signal.connect(self.move_z_positive)
        self.z_axis_control.move_negative_signal.connect(self.move_z_negative)
        self.z_axis_control.stop_signal.connect(self.stop_z_axis)
        self.z_axis_control.set_position_signal.connect(self.set_z_position)
        
    def handle_emergency_stop(self):
        """处理急停信号"""
        # 停止所有轴运动
        self.stop_x_axis("X")
        self.stop_z_axis("Z")
        
        # 禁用控制按钮
        self.disable_controls()
        
        QMessageBox.critical(self, "急停", "系统已紧急停止！所有运动已中止。")
        
    def system_reset(self):
        """系统复位"""
        reply = QMessageBox.question(self, "系统复位", "确认要执行系统复位吗？",
                                   QMessageBox.Yes | QMessageBox.No)
        if reply == QMessageBox.Yes:
            # 启用控制按钮
            self.enable_controls()
            # 复位急停按钮样式
            self.emergency_btn.set_style_normal()
            QMessageBox.information(self, "系统复位", "系统复位完成")
            
    def disable_controls(self):
        """禁用控制按钮"""
        self.x_axis_control.btn_positive.setEnabled(False)
        self.x_axis_control.btn_negative.setEnabled(False)
        self.z_axis_control.btn_positive.setEnabled(False)
        self.z_axis_control.btn_negative.setEnabled(False)
        
    def enable_controls(self):
        """启用控制按钮"""
        self.x_axis_control.btn_positive.setEnabled(True)
        self.x_axis_control.btn_negative.setEnabled(True)
        self.z_axis_control.btn_positive.setEnabled(True)
        self.z_axis_control.btn_negative.setEnabled(True)
        
    # 轴运动控制方法
    def move_x_positive(self, axis):
        print(f"移动 {axis} 轴正方向")
        
    def move_x_negative(self, axis):
        print(f"移动 {axis} 轴负方向")
        
    def stop_x_axis(self, axis):
        print(f"停止 {axis} 轴")
        
    def set_x_position(self, axis, position):
        print(f"设置 {axis} 轴位置: {position}")
        
    def move_z_positive(self, axis):
        print(f"移动 {axis} 轴正方向")
        
    def move_z_negative(self, axis):
        print(f"移动 {axis} 轴负方向")
        
    def stop_z_axis(self, axis):
        print(f"停止 {axis} 轴")
        
    def set_z_position(self, axis, position):
        print(f"设置 {axis} 轴位置: {position}")
        
    # 手动操作方法
    def go_home(self):
        print("执行回原点操作")
        
    def clamp_material(self):
        print("夹紧材料")
        
    def release_material(self):
        print("释放材料")
        
    def scan_barcode(self):
        print("扫描条码")
        
    # 系统控制方法
    def change_control_mode(self, mode):
        print(f"切换控制模式: {mode}")
        
    def save_parameters(self):
        print("保存参数")
        
    def load_parameters(self):
        print("加载参数")
        
    def calibrate_sensors(self):
        print("校准传感器")
        
    def diagnostic_test(self):
        print("诊断测试")

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = ManualControlPanel()
    window.show()
    sys.exit(app.exec_())
