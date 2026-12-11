import os
from PyQt5 import uic
from PyQt5.QtWidgets import QDialog, QMessageBox, QPushButton
from PyQt5.QtGui import QPixmap, QIcon
from PyQt5.QtCore import Qt

RES_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "resources")


class ProductDetail(QDialog):
    def __init__(self, db_manager, product_id, user_id, final_price):
        super().__init__()
        uic.loadUi("views/product_detail.ui", self)

        self.db = db_manager
        self.product_id = product_id
        self.user_id = user_id
        self.final_price = final_price

        self.setWindowTitle("Обувной магазин — Карточка товара")
        icon_path = os.path.join(RES_PATH, "icon.ico")
        if os.path.exists(icon_path):
            self.setWindowIcon(QIcon(icon_path))

        self.addToCartButton.setText("Добавить в корзину")

        # Добавляем кнопку "Назад"
        self.backButton = QPushButton("← Назад")
        self.backButton.setStyleSheet(
            "background-color: #D2F6E7; color: #333; border: 1px solid #70B2AF; border-radius: 5px; padding: 8px;")
        self.backButton.clicked.connect(self.reject)

        if hasattr(self, 'actionLayout'):
            # Вставляем кнопку "Назад" в самое начало (0-й индекс)
            self.actionLayout.insertWidget(0, self.backButton)

            # --- НАСТРОЙКА ОТСТУПОВ ---
            # Уменьшаем расстояние между элементами (кнопка, текст "Размер:", список и т.д.)
            self.actionLayout.setSpacing(10)

        self.load_data()
        self.addToCartButton.clicked.connect(self.add_to_cart)

        # ПРИ ИЗМЕНЕНИИ РАЗМЕРА МЕНЯЕМ МАКСИМУМ КОЛИЧЕСТВА
        self.sizeComboBox.currentIndexChanged.connect(self.update_max_quantity)

    def load_data(self):
        products = self.db.get_all_products()
        product = next((p for p in products if p[0] == self.product_id), None)

        if not product:
            QMessageBox.critical(self, "Ошибка", "Товар не найден.")
            self.reject()
            return

        name, manufacturer = product[1], product[2]
        composition, description = product[4], product[3]
        img_name, category = product[6], product[7]

        self.titleLabel.setText(f"{manufacturer} | {name}")
        self.categoryLabel.setText(f"Категория: {category}")
        self.compositionLabel.setText(f"Состав: {composition or '—'}")
        self.descriptionLabel.setText(f"Описание: {description or '—'}")
        self.priceLabel.setText(f"{self.final_price:.2f} ₽")

        img_path = os.path.join(RES_PATH, img_name) if "images/" in img_name else os.path.join(RES_PATH, "images",
                                                                                               img_name)
        if not os.path.exists(img_path):
            img_path = os.path.join(RES_PATH, "picture.png")
        if os.path.exists(img_path):
            self.imageLabel.setPixmap(QPixmap(img_path).scaled(290, 290, Qt.KeepAspectRatio, Qt.SmoothTransformation))

        self.sizeComboBox.clear()
        sizes = self.db.get_product_sizes(self.product_id)

        if not sizes:
            self.addToCartButton.setEnabled(False)
            self.sizeComboBox.addItem("Нет в наличии")
        else:
            for s in sizes:
                # Слово "Размер" внутри списка убрано
                self.sizeComboBox.addItem(f"{s[1]} (остаток: {s[2]})", s)
            self.update_max_quantity()

    def update_max_quantity(self):
        """Обновляет максимальное количество в SpinBox в зависимости от остатка"""
        if self.sizeComboBox.count() == 0:
            return

        current_data = self.sizeComboBox.currentData()
        if current_data:
            max_qty = int(current_data[2])
            self.quantitySpinBox.setMaximum(max_qty)
            self.quantitySpinBox.setValue(1)
            self.addToCartButton.setEnabled(max_qty > 0)

    def add_to_cart(self):
        if self.sizeComboBox.count() == 0:
            return

        current_data = self.sizeComboBox.currentData()
        if not current_data:
            return

        stock_item_id = current_data[0]
        quantity = self.quantitySpinBox.value()

        try:
            self.db.add_to_cart(self.user_id, stock_item_id, quantity)
            QMessageBox.information(self, "Успех", "Товар добавлен в корзину!")
            self.accept()
        except Exception as e:
            QMessageBox.critical(self, "Ошибка БД", f"Не удалось добавить товар:\n{e}")