from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QTableWidget, 
                            QTableWidgetItem, QPushButton, QLabel, QHeaderView,
                            QMessageBox, QGroupBox, QGridLayout, QLineEdit,
                            QDialog, QDialogButtonBox, QFormLayout, QSpinBox,
                            QDoubleSpinBox)
from PyQt5.QtCore import QTimer, Qt
from PyQt5.QtGui import QFont, QColor, QBrush
import json

class MaterialEditDialog(QDialog):
    def __init__(self, material_data=None, parent=None):
        super().__init__(parent)
        self.material_data = material_data or {}
        self.init_ui()
        
    def init_ui(self):
        self.setWindowTitle("编辑材料信息")
        self.setModal(True)
        
        layout = QFormLayout()
        
        self.material_id = QLineEdit()
        self.material_id.setText(self.material_data.get('material_id', ''))
        self.material_id.setReadOnly(bool(self.material_data.get('material_id')))
        layout.addRow("材料ID:", self.material_id)
        
        self.material_type = QLineEdit()
        self.material_type.setText(self.material_data.get('material_type', ''))
        layout.addRow("材料类型:", self.material_type)
        
        self.diameter = QDoubleSpinBox()
        self.diameter.setRange(0.1, 1000.0)
        self.diameter.setValue(self.material_data.get('diameter', 0.0))
        self.diameter.setSuffix(" mm")
        layout.addRow("直径:", self.diameter)
        
        self.length = QDoubleSpinBox()
        self.length.setRange(100, 20000)
        self.length.setValue(self.material_data.get('length', 0.0))
        self.length.setSuffix(" mm")
        layout.addRow("长度:", self.length)
        
        self.quantity = QSpinBox()
        self.quantity.setRange(0, 10000)
        self.quantity.setValue(self.material_data.get('quantity', 0))
        layout.addRow("数量:", self.quantity)
        
        self.rack_position = QLineEdit()
        self.rack_position.setText(self.material_data.get('rack_position', ''))
        layout.addRow("料架位置:", self.rack_position)
        
        # 按钮
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addRow(buttons)
        
        self.setLayout(layout)
        
    def get_material_data(self):
        return {
            'material_id': self.material_id.text(),
            'material_type': self.material_type.text(),
            'diameter': self.diameter.value(),
            'length': self.length.value(),
            'quantity': self.quantity.value(),
            'rack_position': self.rack_position.text()
        }

class MaterialManagement(QWidget):
    def __init__(self, material_service):
        super().__init__()
        self.material_service = material_service
        self.selected_material_id = None
        self.init_ui()
        self.setup_timer()
        
    def init_ui(self):
        main_layout = QVBoxLayout()
        
        # 标题栏
        title_layout = QHBoxLayout()
        title_label = QLabel("材料管理系统")
        title_label.setFont(QFont("Arial", 16, QFont.Bold))
        title_layout.addWidget(title_label)
        title_layout.addStretch()
        
        # 库存统计
        self.stock_summary = QLabel("总库存: 0")
        title_layout.addWidget(self.stock_summary)
        
        main_layout.addLayout(title_layout)
        
        # 创建网格布局
        grid_layout = QGridLayout()
        
        # 材料库存表格
        stock_group = QGroupBox("材料库存")
        stock_layout = QVBoxLayout(stock_group)
        
        # 表格操作按钮
        table_buttons = QHBoxLayout()
        self.btn_add_material = QPushButton("添加材料")
        self.btn_edit_material = QPushButton("编辑材料")
        self.btn_delete_material = QPushButton("删除材料")
        self.btn_refresh_materials = QPushButton("刷新")
        
        table_buttons.addWidget(self.btn_add_material)
        table_buttons.addWidget(self.btn_edit_material)
        table_buttons.addWidget(self.btn_delete_material)
        table_buttons.addStretch()
        table_buttons.addWidget(self.btn_refresh_materials)
        
        stock_layout.addLayout(table_buttons)
        
        # 材料表格
        self.material_table = QTableWidget()
        self.material_table.setColumnCount(7)
        self.material_table.setHorizontalHeaderLabels([
            "材料ID", "类型", "直径(mm)", "长度(mm)", "数量", "料架位置", "状态"
        ])
        self.material_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.material_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.material_table.itemSelectionChanged.connect(self.on_material_selected)
        
        stock_layout.addWidget(self.material_table)
        grid_layout.addWidget(stock_group, 0, 0, 2, 1)
        
        # 料架状态监控
        rack_group = QGroupBox("料架状态监控")
        rack_layout = QVBoxLayout(rack_group)
        
        # 创建料架网格显示
        self.rack_widget = RackStatusWidget(self.material_service)
        rack_layout.addWidget(self.rack_widget)
        
        grid_layout.addWidget(rack_group, 0, 1)
        
        # 库存统计图表区域
        stats_group = QGroupBox("库存统计")
        stats_layout = QVBoxLayout(stats_group)
        
        # 这里可以添加图表控件
        self.stats_label = QLabel("库存统计信息将在这里显示")
        self.stats_label.setAlignment(Qt.AlignCenter)
        stats_layout.addWidget(self.stats_label)
        
        grid_layout.addWidget(stats_group, 1, 1)
        
        main_layout.addLayout(grid_layout)
        self.setLayout(main_layout)
        
        # 连接信号
        self.connect_signals()
        
        # 初始加载数据
        self.load_materials()
        
    def connect_signals(self):
        self.btn_add_material.clicked.connect(self.add_material)
        self.btn_edit_material.clicked.connect(self.edit_material)
        self.btn_delete_material.clicked.connect(self.delete_material)
        self.btn_refresh_materials.clicked.connect(self.load_materials)
        
    def setup_timer(self):
        self.update_timer = QTimer()
        self.update_timer.timeout.connect(self.update_display)
        self.update_timer.start(2000)  # 2秒更新一次
        
    def load_materials(self):
        try:
            materials = self.material_service.get_all_materials()
            self.update_material_table(materials)
            self.update_stock_summary(materials)
            self.rack_widget.update_display()
        except Exception as e:
            QMessageBox.warning(self, "错误", f"加载材料数据失败: {str(e)}")
            
    def update_material_table(self, materials):
        self.material_table.setRowCount(len(materials))
        
        for row, material in enumerate(materials):
            self.material_table.setItem(row, 0, QTableWidgetItem(material.get('material_id', '')))
            self.material_table.setItem(row, 1, QTableWidgetItem(material.get('material_type', '')))
            self.material_table.setItem(row, 2, QTableWidgetItem(str(material.get('diameter', 0))))
            self.material_table.setItem(row, 3, QTableWidgetItem(str(material.get('length', 0))))
            self.material_table.setItem(row, 4, QTableWidgetItem(str(material.get('quantity', 0))))
            self.material_table.setItem(row, 5, QTableWidgetItem(material.get('rack_position', '')))
            
            status_item = QTableWidgetItem(material.get('status', '正常'))
            quantity = material.get('quantity', 0)
            if quantity == 0:
                status_item.setText("缺货")
                status_item.setBackground(QBrush(QColor(255, 0, 0)))  # 红色
            elif quantity < 10:
                status_item.setText("库存低")
                status_item.setBackground(QBrush(QColor(255, 255, 0)))  # 黄色
            else:
                status_item.setBackground(QBrush(QColor(0, 255, 0)))  # 绿色
                
            self.material_table.setItem(row, 6, status_item)
            
    def update_stock_summary(self, materials):
        total_quantity = sum(material.get('quantity', 0) for material in materials)
        total_types = len(materials)
        low_stock = sum(1 for material in materials if material.get('quantity', 0) < 10)
        
        summary_text = f"总库存: {total_quantity} | 材料种类: {total_types} | 低库存: {low_stock}"
        self.stock_summary.setText(summary_text)
        
    def on_material_selected(self):
        selected_items = self.material_table.selectedItems()
        if selected_items:
            self.selected_material_id = selected_items[0].text()
            
    def add_material(self):
        dialog = MaterialEditDialog()
        if dialog.exec_() == QDialog.Accepted:
            material_data = dialog.get_material_data()
            try:
                self.material_service.add_material(material_data)
                self.load_materials()
                QMessageBox.information(self, "成功", "材料添加成功")
            except Exception as e:
                QMessageBox.warning(self, "错误", f"添加材料失败: {str(e)}")
                
    def edit_material(self):
        if not self.selected_material_id:
            QMessageBox.warning(self, "警告", "请先选择要编辑的材料")
            return
            
        try:
            material_data = self.material_service.get_material(self.selected_material_id)
            dialog = MaterialEditDialog(material_data, self)
            if dialog.exec_() == QDialog.Accepted:
                updated_data = dialog.get_material_data()
                self.material_service.update_material(self.selected_material_id, updated_data)
                self.load_materials()
                QMessageBox.information(self, "成功", "材料更新成功")
        except Exception as e:
            QMessageBox.warning(self, "错误", f"编辑材料失败: {str(e)}")
            
    def delete_material(self):
        if not self.selected_material_id:
            QMessageBox.warning(self, "警告", "请先选择要删除的材料")
            return
            
        reply = QMessageBox.question(self, "确认删除", 
                                   f"确定要删除材料 {self.selected_material_id} 吗？",
                                   QMessageBox.Yes | QMessageBox.No)
        
        if reply == QMessageBox.Yes:
            try:
                self.material_service.delete_material(self.selected_material_id)
                self.selected_material_id = None
                self.load_materials()
            except Exception as e:
                QMessageBox.warning(self, "错误", f"删除材料失败: {str(e)}")
                
    def update_display(self):
        self.load_materials()

class RackStatusWidget(QWidget):
    def __init__(self, material_service):
        super().__init__()
        self.material_service = material_service
        self.init_ui()
        
    def init_ui(self):
        layout = QGridLayout()
        self.setLayout(layout)
        
        # 创建24个料架状态显示
        self.rack_labels = []
        for i in range(24):
            row = i // 6
            col = i % 6
            rack_label = QLabel(f"料架 {i+1}")
            rack_label.setAlignment(Qt.AlignCenter)
            rack_label.setMinimumSize(80, 60)
            rack_label.setStyleSheet("border: 1px solid black; background-color: lightgray;")
            layout.addWidget(rack_label, row, col)
            self.rack_labels.append(rack_label)
            
    def update_display(self):
        try:
            rack_status = self.material_service.get_rack_status()
            for i, label in enumerate(self.rack_labels):
                rack_id = i + 1
                status = rack_status.get(str(rack_id), {'has_material': False, 'material_id': None})
                
                if status['has_material']:
                    label.setStyleSheet("border: 2px solid green; background-color: lightgreen;")
                    label.setToolTip(f"料架 {rack_id}: 有料\n材料: {status.get('material_id', '未知')}")
                else:
                    label.setStyleSheet("border: 1px solid black; background-color: lightgray;")
                    label.setToolTip(f"料架 {rack_id}: 空")
                    
        except Exception as e:
            print(f"更新料架状态失败: {str(e)}")
