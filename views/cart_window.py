import os
from PyQt5 import uic
from PyQt5.QtWidgets import QDialog, QTableWidgetItem, QMessageBox, QPushButton
from PyQt5.QtGui import QIcon

RES_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "resources")


class CartWindow(QDialog):
    def __init__(self, db_manager, user_info):
        super().__init__()
        uic.loadUi("views/cart_window.ui", self)

        self.db = db_manager
        self.user_info = user_info
        self.user_id = user_info[0]

        self.setWindowTitle("Обувной магазин — Корзина")
        icon_path = os.path.join(RES_PATH, "icon.ico")
        if os.path.exists(icon_path):
            self.setWindowIcon(QIcon(icon_path))

        self.setup_table()
        self.load_cart()

        # Кнопка "Вернуться в каталог"
        self.backButton.setText("← Вернуться в каталог")
        self.backButton.setStyleSheet(
            "background-color: #D2F6E7; color: #333; border: 1px solid #70B2AF; border-radius: 5px; padding: 8px; font-weight: bold;")
        self.backButton.clicked.connect(self.reject)

        # Кнопка "+ Добавить позицию"
        if hasattr(self, 'addItemButton'):
            self.addItemButton.deleteLater()

        self.newAddButton = QPushButton("+ Добавить позицию")
        self.newAddButton.setStyleSheet(
            "background-color: #70B2AF; color: white; border-radius: 5px; padding: 8px 15px; font-weight: bold;")
        self.newAddButton.clicked.connect(self.open_quick_add)  # Вызываем окно выбора
        if hasattr(self, 'bottomLayout'):
            self.bottomLayout.insertWidget(2, self.newAddButton)

        # Кнопка "Удалить"
        self.deleteButton.setStyleSheet(
            "background-color: #FF8080; color: white; border-radius: 5px; padding: 8px; font-weight: bold;")
        self.deleteButton.clicked.connect(self.delete_item)

        # Кнопка "Оформить заказ"
        self.checkoutButton.setStyleSheet(
            "background-color: #70B2AF; color: white; border-radius: 5px; padding: 8px; font-weight: bold;")
        self.checkoutButton.clicked.connect(self.checkout)

    def open_quick_add(self):
        """Открывает окно выбора товара и добавляет в текущую корзину"""
        from views.quick_add_dialog import QuickAddDialog
        dialog = QuickAddDialog(self.db, self.user_id)  # Передаем user_id, а не order_id!
        if dialog.exec_() == QDialog.Accepted:
            self.load_cart()

    def setup_table(self):
        self.cartTable.setColumnCount(5)
        self.cartTable.setHorizontalHeaderLabels(["ID", "Товар", "Размер", "Кол-во", "Цена"])
        self.cartTable.setColumnHidden(0, True)
        self.cartTable.horizontalHeader().setStretchLastSection(True)

    def load_cart(self):
        self.cartTable.setRowCount(0)
        items = self.db.get_cart_items(self.user_id)

        total = 0.0
        for row, item in enumerate(items):
            oi_id, qty, size, name, price, _ = item
            sum_price = float(price) * qty
            total += sum_price
            self.cartTable.insertRow(row)
            self.cartTable.setItem(row, 0, QTableWidgetItem(str(oi_id)))
            self.cartTable.setItem(row, 1, QTableWidgetItem(str(name)))
            self.cartTable.setItem(row, 2, QTableWidgetItem(str(size)))
            self.cartTable.setItem(row, 3, QTableWidgetItem(str(qty)))
            self.cartTable.setItem(row, 4, QTableWidgetItem(f"{sum_price:.2f} ₽"))
        self.totalLabel.setText(f"Итого: {total:.2f} ₽")

    def delete_item(self):
        selected = self.cartTable.selectedItems()
        if not selected:
            QMessageBox.warning(self, "Внимание", "Выберите товар.")
            return
        row = selected[0].row()
        oi_id = int(self.cartTable.item(row, 0).text())
        try:
            self.db.delete_order_item(oi_id)
            self.load_cart()
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"{e}")

    def checkout(self):
        if self.cartTable.rowCount() == 0:
            QMessageBox.warning(self, "Внимание", "Корзина пуста.")
            return
        reply = QMessageBox.question(self, "Оформление", "Оформить заказ?", QMessageBox.Yes | QMessageBox.No)
        if reply == QMessageBox.Yes:
            try:
                order_id = self.db.checkout_cart(self.user_id)
                if order_id:
                    QMessageBox.information(self, "Успех", f"Заказ №{order_id} оформлен!")
                    self.accept()
            except Exception as e:
                QMessageBox.critical(self, "Ошибка", f"{e}")