import os
from PyQt5 import uic
from PyQt5.QtWidgets import QDialog, QTableWidgetItem, QMessageBox
from PyQt5.QtGui import QIcon

RES_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "resources")


class OrdersWindow(QDialog):
    def __init__(self, db_manager, user_info):
        super().__init__()
        try:
            uic.loadUi("views/orders_window.ui", self)
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось загрузить интерфейс:\n{e}")
            return

        self.db = db_manager
        self.user_info = user_info
        self.role = user_info[2]  # 'Менеджер' или 'Администратор'

        self.setWindowTitle("Обувной магазин — Заказы")
        icon_path = os.path.join(RES_PATH, "icon.ico")
        if os.path.exists(icon_path):
            self.setWindowIcon(QIcon(icon_path))

        self.setup_table()

        self.backButton.clicked.connect(self.reject)
        self.viewButton.clicked.connect(self.open_order)
        self.deleteButton.clicked.connect(self.delete_order)

        # Удалять заказы может только Администратор (по ТЗ)
        self.deleteButton.setVisible(self.role == "Администратор")

        self.load_orders()  # Загружаем заказы в самом конце

    def setup_table(self):
        self.ordersTable.setColumnCount(4)
        self.ordersTable.setHorizontalHeaderLabels(["ID", "Дата заказа", "ФИО клиента", "Сумма"])
        self.ordersTable.setColumnHidden(0, True)
        self.ordersTable.horizontalHeader().setStretchLastSection(True)

    def load_orders(self):
        """Загрузка всех заказов из БД"""
        self.ordersTable.setRowCount(0)
        try:
            orders = self.db.get_all_orders()  # Метод из db_manager
        except Exception as e:
            QMessageBox.critical(self, "Ошибка БД", f"Не удалось загрузить заказы:\n{e}")
            return

        for row, order in enumerate(orders):
            # order: (order_id, order_date, client_name)
            oid, date, client = order

            # Считаем сумму
            try:
                details = self.db.get_order_details(oid)
                total = sum(float(d[5]) for d in details)
            except Exception:
                total = 0.0  # Если не удалось посчитать, ставим 0

            self.ordersTable.insertRow(row)
            self.ordersTable.setItem(row, 0, QTableWidgetItem(str(oid)))
            self.ordersTable.setItem(row, 1, QTableWidgetItem(str(date)))
            self.ordersTable.setItem(row, 2, QTableWidgetItem(str(client)))
            self.ordersTable.setItem(row, 3, QTableWidgetItem(f"{total:.2f} ₽"))

    def open_order(self):
        """Открытие состава заказа"""
        selected = self.ordersTable.selectedItems()
        if not selected:
            QMessageBox.warning(self, "Внимание", "Выберите заказ для просмотра.")
            return

        row = selected[0].row()
        oid = int(self.ordersTable.item(row, 0).text())

        try:
            from views.order_detail import OrderDetail
            detail_win = OrderDetail(self.db, oid, self.user_info)
            detail_win.exec_()
            self.load_orders()  # Обновляем после закрытия
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось открыть заказ:\n{e}")

    def delete_order(self):
        """Удаление заказа (только для админа)"""
        selected = self.ordersTable.selectedItems()
        if not selected:
            QMessageBox.warning(self, "Внимание", "Выберите заказ для удаления.")
            return

        row = selected[0].row()
        oid = int(self.ordersTable.item(row, 0).text())

        reply = QMessageBox.question(self, "Удаление",
                                     f"Вы уверены, что хотите удалить заказ №{oid}?",
                                     QMessageBox.Yes | QMessageBox.No)
        if reply == QMessageBox.Yes:
            try:
                self.db.cursor.execute("DELETE FROM order_items WHERE order_id = %s", (oid,))
                self.db.cursor.execute("DELETE FROM orders WHERE order_id = %s", (oid,))
                self.db.connection.commit()
                QMessageBox.information(self, "Успех", "Заказ удален.")
                self.load_orders()
            except Exception as e:
                self.db.connection.rollback()
                QMessageBox.critical(self, "Ошибка", f"Не удалось удалить заказ:\n{e}")