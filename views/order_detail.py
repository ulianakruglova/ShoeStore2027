import os
from PyQt5 import uic
from PyQt5.QtWidgets import QDialog, QTableWidgetItem, QMessageBox
from PyQt5.QtGui import QIcon

RES_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "resources")


class OrderDetail(QDialog):
    def __init__(self, db_manager, order_id, user_info):
        super().__init__()
        try:
            uic.loadUi("views/order_detail.ui", self)
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось загрузить интерфейс:\n{e}")
            return

        self.db = db_manager
        self.order_id = order_id
        self.user_info = user_info
        self.role = user_info[2]

        self.setWindowTitle(f"Обувной магазин — Заказ №{order_id}")
        icon_path = os.path.join(RES_PATH, "icon.ico")
        if os.path.exists(icon_path):
            self.setWindowIcon(QIcon(icon_path))

        self.setup_table()

        self.closeButton.clicked.connect(self.accept)
        self.deleteItemButton.clicked.connect(self.delete_item)

        # Удалять позиции может только Админ
        self.deleteItemButton.setVisible(self.role == "Администратор")

        self.load_items()  # Загружаем в конце

    def setup_table(self):
        self.itemsTable.setColumnCount(5)
        self.itemsTable.setHorizontalHeaderLabels(["Товар", "Размер", "Кол-во", "Цена", "Сумма"])
        self.itemsTable.horizontalHeader().setStretchLastSection(True)

    def load_items(self):
        """Загрузка состава заказа"""
        self.itemsTable.setRowCount(0)
        try:
            items = self.db.get_order_details(self.order_id)
        except Exception as e:
            QMessageBox.critical(self, "Ошибка БД", f"Не удалось загрузить состав:\n{e}")
            return

        total = 0.0
        for row, item in enumerate(items):
            name, manuf, size, qty, price, summ = item
            total += float(summ)

            model_name = f"{name} ({manuf})"
            self.itemsTable.insertRow(row)
            self.itemsTable.setItem(row, 0, QTableWidgetItem(model_name))
            self.itemsTable.setItem(row, 1, QTableWidgetItem(str(size)))
            self.itemsTable.setItem(row, 2, QTableWidgetItem(str(qty)))
            self.itemsTable.setItem(row, 3, QTableWidgetItem(f"{float(price):.2f} ₽"))
            self.itemsTable.setItem(row, 4, QTableWidgetItem(f"{float(summ):.2f} ₽"))

        self.totalLabel.setText(f"Итого: {total:.2f} ₽")
        self.infoLabel.setText(f"Заказ №{self.order_id}")

    def delete_item(self):
        QMessageBox.information(self, "Внимание", "Удаление позиций будет добавлено на следующем шаге.")