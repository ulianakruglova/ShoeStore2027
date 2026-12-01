import os
from PyQt5 import uic
from PyQt5.QtWidgets import QDialog, QMessageBox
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
        self.final_price = final_price  # Сохраняем переданную цену со скидкой

        self.setWindowTitle("Обувной магазин — Карточка товара")
        icon_path = os.path.join(RES_PATH, "icon.ico")
        if os.path.exists(icon_path):
            self.setWindowIcon(QIcon(icon_path))

        self.load_data()
        self.addToCartButton.clicked.connect(self.add_to_cart)

    def load_data(self):
        products = self.db.get_all_products()
        product = next((p for p in products if p[0] == self.product_id), None)

        if not product:
            QMessageBox.critical(self, "Ошибка", "Товар не найден в БД.")
            self.reject()
            return

        name, manufacturer = product[1], product[2]
        composition, description = product[4], product[3]
        img_name, category = product[6], product[7]

        self.titleLabel.setText(f"{manufacturer} | {name}")
        self.categoryLabel.setText(f"Категория: {category}")
        self.compositionLabel.setText(f"Состав: {composition or '—'}")
        self.descriptionLabel.setText(f"Описание: {description or '—'}")

        # Выводим цену со скидкой, переданную из каталога
        self.priceLabel.setText(f"{self.final_price:.2f} ₽")

        if img_name:
            img_path = os.path.join(RES_PATH, img_name) if "images/" in img_name else os.path.join(RES_PATH, "images",
                                                                                                   img_name)
        else:
            img_path = os.path.join(RES_PATH, "picture.png")

        if not os.path.exists(img_path):
            img_path = os.path.join(RES_PATH, "picture.png")

        if os.path.exists(img_path):
            self.imageLabel.setPixmap(QPixmap(img_path).scaled(290, 290, Qt.KeepAspectRatio, Qt.SmoothTransformation))

        self.sizeComboBox.clear()
        sizes = self.db.get_product_sizes(self.product_id)

        if not sizes:
            self.addToCartButton.setEnabled(False)
            self.sizeComboBox.addItem("Нет в наличии")
            QMessageBox.warning(self, "Внимание", "Товара нет в наличии.")
        else:
            for s in sizes:
                self.sizeComboBox.addItem(f"Размер {s[1]} (остаток: {s[2]})", s[0])

    def add_to_cart(self):
        if self.sizeComboBox.count() == 0:
            return

        stock_item_id = self.sizeComboBox.currentData()
        quantity = self.quantitySpinBox.value()

        try:
            self.db.add_to_cart(self.user_id, stock_item_id, quantity)
            QMessageBox.information(self, "Успех", f"Товар добавлен в корзину!")
            self.accept()
        except Exception as e:
            QMessageBox.critical(self, "Ошибка БД", f"Не удалось добавить товар:\n{e}")