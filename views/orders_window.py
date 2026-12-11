import os
from PyQt5.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel,
                             QPushButton, QTableWidget, QTableWidgetItem,
                             QMessageBox, QHeaderView, QFrame)
from PyQt5.QtGui import QIcon

RES_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "resources")


class OrdersWindow(QDialog):
    def __init__(self, db_manager, user_info):
        super().__init__()

        self.db = db_manager
        self.user_info = user_info
        self.role = user_info[2]

        self.setWindowTitle("Обувной магазин — Заказы")
        self.resize(900, 600)
        self.setStyleSheet("background-color: #FFFFFF; font-family: 'Calibri';")

        icon_path = os.path.join(RES_PATH, "icon.ico")
        if os.path.exists(icon_path):
            self.setWindowIcon(QIcon(icon_path))

        self.setup_ui()
        self.load_orders()

    def setup_ui(self):
        main_layout = QVBoxLayout(self)

        # Шапка
        header = QFrame()
        header.setStyleSheet("background-color: #D2F6E7; border-radius: 5px;")
        header.setFixedHeight(60)
        header_layout = QHBoxLayout(header)

        title = QLabel("Список заказов")
        title.setStyleSheet("font-size: 20px; font-weight: bold; color: #333;")
        header_layout.addWidget(title)
        header_layout.addStretch()

        user_lbl = QLabel(f"{self.user_info[1]} ({self.role})")
        user_lbl.setStyleSheet("font-size: 14px; color: #333;")
        header_layout.addWidget(user_lbl)

        main_layout.addWidget(header)

        # Таблица
        self.table = QTableWidget()
        self.table.setColumnCount(4)
        self.table.setHorizontalHeaderLabels(["ID", "Дата заказа", "ФИО клиента", "Сумма"])
        self.table.setColumnHidden(0, True)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeToContents)
        self.table.setStyleSheet(
            "QTableWidget { border: 1px solid #BDC3C7; font-size: 14px; } QHeaderView::section { background-color: #D2F6E7; font-weight: bold; }")
        main_layout.addWidget(self.table)

        # Кнопки
        btn_layout = QHBoxLayout()

        self.back_btn = QPushButton("← Назад")
        self.back_btn.setStyleSheet(
            "background-color: #D2F6E7; color: #333; border: 1px solid #70B2AF; border-radius: 5px; padding: 8px;")
        self.back_btn.clicked.connect(self.accept)

        self.view_btn = QPushButton("Открыть заказ")
        self.view_btn.setStyleSheet(
            "background-color: #70B2AF; color: white; border-radius: 5px; padding: 8px; font-weight: bold;")
        self.view_btn.clicked.connect(self.open_order)

        self.delete_btn = QPushButton("Удалить заказ")
        self.delete_btn.setStyleSheet(
            "background-color: #FF8080; color: white; border-radius: 5px; padding: 8px; font-weight: bold;")
        self.delete_btn.clicked.connect(self.delete_order)
        self.delete_btn.setVisible(self.role == "Администратор")

        btn_layout.addWidget(self.back_btn)
        btn_layout.addStretch()
        btn_layout.addWidget(self.delete_btn)
        btn_layout.addWidget(self.view_btn)

        main_layout.addLayout(btn_layout)

    def load_orders(self):
        self.table.setRowCount(0)
        try:
            orders = self.db.get_all_orders()
        except Exception as e:
            QMessageBox.critical(self, "Ошибка БД", f"{e}")
            return

        for row, order in enumerate(orders):
            oid, date, client = order
            try:
                details = self.db.get_order_details(oid)
                total = sum(float(d[6]) for d in details)
            except Exception:
                total = 0.0
            self.table.insertRow(row)
            self.table.setItem(row, 0, QTableWidgetItem(str(oid)))
            self.table.setItem(row, 1, QTableWidgetItem(str(date)))
            self.table.setItem(row, 2, QTableWidgetItem(str(client)))
            self.table.setItem(row, 3, QTableWidgetItem(f"{total:.2f} ₽"))

    def open_order(self):
        selected = self.table.selectedItems()
        if not selected:
            QMessageBox.warning(self, "Внимание", "Выберите заказ.")
            return
        row = selected[0].row()
        oid = int(self.table.item(row, 0).text())

        from views.order_detail import OrderDetail
        detail_win = OrderDetail(self.db, oid, self.user_info)
        detail_win.exec_()
        self.load_orders()

    def delete_order(self):
        selected = self.table.selectedItems()
        if not selected: return
        row = selected[0].row()
        oid = int(self.table.item(row, 0).text())
        reply = QMessageBox.question(self, "Удаление", f"Удалить заказ №{oid}?", QMessageBox.Yes | QMessageBox.No)
        if reply == QMessageBox.Yes:
            try:
                self.db.delete_full_order(oid)
                self.load_orders()
            except Exception as e:
                QMessageBox.critical(self, "Ошибка", f"{e}")