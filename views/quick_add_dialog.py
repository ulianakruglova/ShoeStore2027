import os
from PyQt5.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QTableWidget,
                             QTableWidgetItem, QPushButton, QMessageBox, QHeaderView, QLabel, QComboBox, QSpinBox,
                             QLineEdit)
from PyQt5.QtGui import QIcon
from PyQt5.QtCore import Qt

RES_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "resources")


class QuickAddDialog(QDialog):
    def __init__(self, db_manager, target_id, is_admin_creating=False):
        super().__init__()

        self.db = db_manager
        self.target_id = target_id  # Для корзины - user_id, для заказа - order_id, для создания - user_id клиента
        self.is_admin_creating = is_admin_creating  # Если True, то это менеджер создает заказ на клиента

        self.setWindowTitle("Выбор товара")
        self.resize(900, 600)
        self.setStyleSheet("background-color: #FFFFFF; font-family: 'Calibri'; font-size: 14px;")

        icon_path = os.path.join(RES_PATH, "icon.ico")
        if os.path.exists(icon_path):
            self.setWindowIcon(QIcon(icon_path))

        self.setup_ui()
        self.load_products()

    def setup_ui(self):
        layout = QVBoxLayout(self)

        title = QLabel("Выберите товар для добавления")
        title.setStyleSheet("font-size: 18px; font-weight: bold;")
        layout.addWidget(title)

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Поиск по наименованию...")
        self.search_input.textChanged.connect(self.filter_table)
        layout.addWidget(self.search_input)

        self.table = QTableWidget()
        self.table.setColumnCount(3)
        self.table.setHorizontalHeaderLabels(["ID", "Наименование", "Цена"])
        self.table.setColumnHidden(0, True)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeToContents)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setStyleSheet(
            "QTableWidget { border: 1px solid #BDC3C7; } QHeaderView::section { background-color: #D2F6E7; }")
        layout.addWidget(self.table)

        select_layout = QHBoxLayout()
        select_layout.addWidget(QLabel("Размер:"))
        self.size_combo = QComboBox()
        self.size_combo.setMinimumWidth(150)
        select_layout.addWidget(self.size_combo)

        select_layout.addWidget(QLabel("Кол-во:"))
        self.qty_spin = QSpinBox()
        self.qty_spin.setMinimum(1)
        self.qty_spin.setMaximum(99)
        select_layout.addWidget(self.qty_spin)
        select_layout.addStretch()
        layout.addLayout(select_layout)

        btn_layout = QHBoxLayout()
        self.back_btn = QPushButton("← Назад")
        self.back_btn.setStyleSheet(
            "background-color: #D2F6E7; color: #333; border: 1px solid #70B2AF; border-radius: 5px; padding: 8px 15px; font-weight: bold;")
        self.back_btn.clicked.connect(self.reject)

        self.add_btn = QPushButton("Добавить")
        self.add_btn.setStyleSheet(
            "background-color: #70B2AF; color: white; border-radius: 5px; padding: 8px 15px; font-weight: bold;")
        self.add_btn.clicked.connect(self.add_selected)

        btn_layout.addWidget(self.back_btn)
        btn_layout.addStretch()
        btn_layout.addWidget(self.add_btn)
        layout.addLayout(btn_layout)

        self.table.itemSelectionChanged.connect(self.on_product_selected)

    def load_products(self):
        self.all_products = self.db.get_all_products()
        self.populate_table(self.all_products)

    def populate_table(self, products):
        self.table.setRowCount(0)
        for row, p in enumerate(products):
            prod_id, name, price = p[0], p[1], p[5]
            self.table.insertRow(row)
            self.table.setItem(row, 0, QTableWidgetItem(str(prod_id)))
            self.table.setItem(row, 1, QTableWidgetItem(str(name)))
            self.table.setItem(row, 2, QTableWidgetItem(f"{float(price):.2f} ₽"))

    def filter_table(self):
        text = self.search_input.text().strip().lower()
        if not text:
            self.populate_table(self.all_products)
            return
        filtered = [p for p in self.all_products if text in str(p[1]).lower()]
        self.populate_table(filtered)

    def on_product_selected(self):
        selected = self.table.selectedItems()
        if not selected: return
        row = selected[0].row()
        prod_id = int(self.table.item(row, 0).text())

        self.size_combo.clear()
        sizes = self.db.get_product_sizes(prod_id)
        if not sizes:
            self.size_combo.addItem("Нет в наличии")
            self.add_btn.setEnabled(False)
            return

        self.add_btn.setEnabled(True)
        for s in sizes:
            self.size_combo.addItem(f"{s[1]} (остаток: {s[2]})", s)

    def add_selected(self):
        selected = self.table.selectedItems()
        if not selected:
            QMessageBox.warning(self, "Внимание", "Выберите товар.")
            return

        current_size_data = self.size_combo.currentData()
        if not current_size_data:
            QMessageBox.warning(self, "Внимание", "Выберите размер.")
            return

        stock_item_id = current_size_data[0]
        qty = self.qty_spin.value()

        try:
            if self.is_admin_creating:
                # Если это менеджер создает заказ для клиента, то оформляем заказ сразу на его user_id
                self.db.add_to_cart(self.target_id, stock_item_id, qty)
                self.db.checkout_cart(self.target_id)  # Сразу оформляем, чтобы появилась дата
            elif self.target_id > 100:  # Для корзины (user_id)
                self.db.add_to_cart(self.target_id, stock_item_id, qty)
            else:  # Для существующего заказа (order_id)
                self.db.add_item_to_order(self.target_id, stock_item_id, qty)

            QMessageBox.information(self, "Успех", "Товар добавлен!")
            self.accept()
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"{e}")