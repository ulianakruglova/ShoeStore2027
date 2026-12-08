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

        self.load_items()

    def setup_table(self):
        # Теперь у нас 6 колонок (добавили скрытый ID)
        self.itemsTable.setColumnCount(6)
        self.itemsTable.setHorizontalHeaderLabels(["ID", "Товар", "Размер", "Кол-во", "Цена", "Сумма"])
        self.itemsTable.setColumnHidden(0, True)  # Скрываем ID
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
            # item: (order_item_id, name, manuf, size, qty, price, sum)
            oi_id, name, manuf, size, qty, price, summ = item
            total += float(summ)

            model_name = f"{name} ({manuf})"
            self.itemsTable.insertRow(row)
            self.itemsTable.setItem(row, 0, QTableWidgetItem(str(oi_id)))  # Скрытый ID
            self.itemsTable.setItem(row, 1, QTableWidgetItem(model_name))
            self.itemsTable.setItem(row, 2, QTableWidgetItem(str(size)))
            self.itemsTable.setItem(row, 3, QTableWidgetItem(str(qty)))
            self.itemsTable.setItem(row, 4, QTableWidgetItem(f"{float(price):.2f} ₽"))
            self.itemsTable.setItem(row, 5, QTableWidgetItem(f"{float(summ):.2f} ₽"))

        self.totalLabel.setText(f"Итого: {total:.2f} ₽")
        self.infoLabel.setText(f"Заказ №{self.order_id}")

    def delete_item(self):
        """Удаление выбранной позиции из заказа (только для Админа)"""
        selected = self.itemsTable.selectedItems()
        if not selected:
            QMessageBox.warning(self, "Внимание", "Выберите позицию для удаления.")
            return

        row = selected[0].row()
        oi_id = int(self.itemsTable.item(row, 0).text())  # Берем ID из скрытой колонки

        reply = QMessageBox.question(self, "Удаление",
                                     "Вы уверены, что хотите удалить эту позицию из заказа?",
                                     QMessageBox.Yes | QMessageBox.No)
        if reply == QMessageBox.Yes:
            try:
                self.db.delete_order_item(oi_id)
                QMessageBox.information(self, "Успех", "Позиция удалена.")
                self.load_items()  # Обновляем таблицу
            except Exception as e:
                QMessageBox.critical(self, "Ошибка", f"Не удалось удалить позицию:\n{e}")