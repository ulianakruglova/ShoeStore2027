import os
from PyQt5 import uic
from PyQt5.QtWidgets import QDialog, QTableWidgetItem, QMessageBox
from PyQt5.QtGui import QIcon
from PyQt5.QtCore import QDate

RES_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "resources")


class OrderDetail(QDialog):
    def __init__(self, db_manager, order_id, user_info):
        super().__init__()
        uic.loadUi("views/order_detail.ui", self)

        self.db = db_manager
        self.order_id = order_id
        self.role = user_info[2]

        self.setWindowTitle(f"Обувной магазин — Заказ №{order_id}")
        icon_path = os.path.join(RES_PATH, "icon.ico")
        if os.path.exists(icon_path):
            self.setWindowIcon(QIcon(icon_path))

        self.setup_table()
        self.load_items()
        self.load_date()

        # ПРАВА ДОСТУПА ПО ТЗ
        is_admin = (self.role == "Администратор")
        is_manager = (self.role == "Менеджер")

        # Админ может менять дату
        self.dateEdit.setEnabled(is_admin)
        self.saveDateButton.setVisible(is_admin)

        # Удалять позиции могут и Менеджер, и Админ
        self.deleteItemButton.setVisible(is_admin or is_manager)

        # Добавлять позиции может ТОЛЬКО Менеджер (по ТЗ Админ только удаляет)
        if hasattr(self, 'addItemButton'):
            self.addItemButton.setVisible(is_manager)
            self.addItemButton.clicked.connect(self.add_item_dialog)

        self.closeButton.setText("← Назад")
        self.closeButton.clicked.connect(self.accept)
        self.deleteItemButton.clicked.connect(self.delete_item)
        self.saveDateButton.clicked.connect(self.save_date)

    def setup_table(self):
        self.itemsTable.setColumnCount(6)
        self.itemsTable.setHorizontalHeaderLabels(["ID", "Товар", "Размер", "Кол-во", "Цена", "Сумма"])
        self.itemsTable.setColumnHidden(0, True)
        self.itemsTable.horizontalHeader().setStretchLastSection(True)

    def load_date(self):
        date_val = self.db.get_order_date(self.order_id)
        if date_val:
            self.dateEdit.setDate(QDate(date_val.year, date_val.month, date_val.day))

    def save_date(self):
        new_date = self.dateEdit.date().toPyDate()
        try:
            self.db.update_order_date(self.order_id, new_date)
            QMessageBox.information(self, "Успех", "Дата заказа обновлена.")
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось сохранить дату:\n{e}")

    def load_items(self):
        self.itemsTable.setRowCount(0)
        items = self.db.get_order_details(self.order_id)
        total = 0.0
        for row, item in enumerate(items):
            oi_id, name, manuf, size, qty, price, summ = item
            total += float(summ)
            model_name = f"{name} ({manuf})"
            self.itemsTable.insertRow(row)
            self.itemsTable.setItem(row, 0, QTableWidgetItem(str(oi_id)))
            self.itemsTable.setItem(row, 1, QTableWidgetItem(model_name))
            self.itemsTable.setItem(row, 2, QTableWidgetItem(str(size)))
            self.itemsTable.setItem(row, 3, QTableWidgetItem(str(qty)))
            self.itemsTable.setItem(row, 4, QTableWidgetItem(f"{float(price):.2f} ₽"))
            self.itemsTable.setItem(row, 5, QTableWidgetItem(f"{float(summ):.2f} ₽"))
        self.totalLabel.setText(f"Итого: {total:.2f} ₽")
        self.infoLabel.setText(f"Заказ №{self.order_id}")

    def add_item_dialog(self):
        """Вызов окна добавления товара с поиском (для Менеджера)"""
        from views.quick_add_dialog import QuickAddDialog
        dialog = QuickAddDialog(self.db, self.order_id,
                                is_admin_creating=False)  # Передаем order_id, флаг что это не админ
        if dialog.exec_() == QDialog.Accepted:
            self.load_items()

    def delete_item(self):
        selected = self.itemsTable.selectedItems()
        if not selected:
            QMessageBox.warning(self, "Внимание", "Выберите позицию.")
            return
        row = selected[0].row()
        oi_id = int(self.itemsTable.item(row, 0).text())
        reply = QMessageBox.question(self, "Удаление", "Удалить эту позицию?", QMessageBox.Yes | QMessageBox.No)
        if reply == QMessageBox.Yes:
            try:
                self.db.delete_order_item(oi_id)
                self.load_items()
            except Exception as e:
                QMessageBox.critical(self, "Ошибка", f"{e}")