import sys
import os
from datetime import date, timedelta
from PyQt5 import uic
from PyQt5.QtWidgets import QDialog, QLabel, QFrame, QHBoxLayout, QVBoxLayout, QMessageBox, QWidget, QPushButton
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QPixmap, QIcon

CALC_DATE = date(2025, 6, 15)
RES_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "resources")


class CatalogWindow(QDialog):
    def __init__(self, db_manager, user_info=None):
        super().__init__()
        uic.loadUi("views/catalog_window.ui", self)

        self.db = db_manager
        self.user_info = user_info
        self.all_products = []

        self.resize(1200, 800)
        self.setWindowTitle("Обувной магазин — Каталог")

        icon_path = os.path.join(RES_PATH, "icon.ico")
        if os.path.exists(icon_path):
            self.setWindowIcon(QIcon(icon_path))

        logo_path = os.path.join(RES_PATH, "logo.png")
        if os.path.exists(logo_path):
            self.logoLabel.setPixmap(QPixmap(logo_path).scaledToHeight(50, Qt.SmoothTransformation))

        if hasattr(self, 'headerLayout'):
            self.headerLayout.setStretch(1, 1)

        # --- КНОПКИ ДЛЯ РОЛЕЙ ---
        if self.user_info is None:
            self.userLabel.setVisible(False)
            self.loginButton.setText("Войти")
            self.loginButton.clicked.connect(self.open_login)
            if hasattr(self, 'filterWidget'):
                self.filterWidget.setVisible(False)
        else:
            self.userLabel.setText(f"{self.user_info[1]} ({self.user_info[2]})")
            self.userLabel.setVisible(True)

            # Кнопка НАЗАД (возврат к авторизации)
            self.back_button = QPushButton("← Назад")
            self.back_button.setMinimumSize(80, 35)
            self.back_button.setStyleSheet(
                "background-color: #D2F6E7; color: #333; border: 1px solid #70B2AF; border-radius: 5px; font-weight: bold;")
            self.back_button.clicked.connect(self.logout)
            self.headerLayout.addWidget(self.back_button)

            if self.user_info[2] in ["Менеджер", "Администратор"]:
                self.ordersButton = QPushButton("Заказы")
                self.ordersButton.setMinimumSize(80, 35)
                self.ordersButton.setStyleSheet(
                    "background-color: #70B2AF; color: white; border-radius: 5px; font-weight: bold;")
                self.ordersButton.clicked.connect(self.open_orders)
                self.headerLayout.insertWidget(self.headerLayout.indexOf(self.loginButton), self.ordersButton)

                # Кнопка "Создать заказ на клиента"
                self.create_order_btn = QPushButton("+ Заказ на клиента")
                self.create_order_btn.setMinimumSize(150, 35)
                self.create_order_btn.setStyleSheet(
                    "background-color: #70B2AF; color: white; border-radius: 5px; font-weight: bold;")
                self.create_order_btn.clicked.connect(self.create_order_for_client)
                self.headerLayout.insertWidget(self.headerLayout.indexOf(self.loginButton), self.create_order_btn)

                self.loginButton.setText("Корзина")
                self.loginButton.clicked.connect(self.open_cart)
            else:
                self.loginButton.setText("Корзина")
                self.loginButton.clicked.connect(self.open_cart)

            if hasattr(self, 'filterWidget'):
                self.filterWidget.setVisible(True)
                self.sortComboBox.clear()
                self.sortComboBox.addItems(["По умолчанию", "Цена ↑", "Цена ↓"])
                self.setup_categories()
                self.searchLineEdit.textChanged.connect(self.apply_filters)
                self.sortComboBox.currentIndexChanged.connect(self.apply_filters)
                if hasattr(self, 'categoryComboBox'):
                    self.categoryComboBox.currentIndexChanged.connect(self.apply_filters)

        if self.productsContainer.layout() is None:
            layout = QVBoxLayout(self.productsContainer)
            layout.setAlignment(Qt.AlignTop)
            layout.setSpacing(15)
            layout.setContentsMargins(20, 20, 20, 20)

        self.load_products()

    def logout(self):
        """Возврат к экрану авторизации"""
        from views.login_window import LoginWindow
        self.close()
        login_win = LoginWindow(self.db)
        if login_win.exec_() == LoginWindow.Accepted:
            self.new_window = CatalogWindow(self.db, user_info=login_win.user_info)
            self.new_window.show()
        else:
            sys.exit(0)

    def open_login(self):
        self.logout()

    def open_cart(self):
        from views.cart_window import CartWindow
        cart_win = CartWindow(self.db, self.user_info)
        cart_win.exec_()
        self.load_products()

    def open_orders(self):
        from views.orders_window import OrdersWindow
        orders_win = OrdersWindow(self.db, self.user_info)
        orders_win.exec_()

    def create_order_for_client(self):
        """Открывает окно выбора клиента и создания для него заказа"""
        # 1. Выбираем клиента
        try:
            self.db.cursor.execute(
                "SELECT user_id, last_name, first_name FROM users WHERE role_id = 3")  # role_id=3 это Клиент
            clients = self.db.cursor.fetchall()
            if not clients:
                QMessageBox.warning(self, "Внимание", "В системе нет клиентов.")
                return

            client_names = [f"{c[0]} - {c[1]} {c[2]}" for c in clients]
            from PyQt5.QtWidgets import QInputDialog
            item, ok = QInputDialog.getItem(self, "Выбор клиента", "Оформить заказ для:", client_names, 0, False)
            if not ok or not item:
                return

            client_id = int(item.split(" - ")[0])

            # 2. Открываем окно добавления товара для этого клиента
            from views.quick_add_dialog import QuickAddDialog
            dialog = QuickAddDialog(self.db, client_id, is_admin_creating=True)
            if dialog.exec_() == QDialog.Accepted:
                QMessageBox.information(self, "Успех",
                                        f"Заказ для клиента {item} создан! Он появится в списке заказов.")
                self.load_products()

        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось создать заказ:\n{e}")

    def setup_categories(self):
        if not hasattr(self, 'categoryComboBox'):
            return
        self.categoryComboBox.clear()
        self.categoryComboBox.addItem("Все категории")
        try:
            self.db.cursor.execute("SELECT DISTINCT category_name FROM categories ORDER BY category_name")
            for cat in self.db.cursor.fetchall():
                self.categoryComboBox.addItem(cat[0])
        except Exception:
            pass

    def check_has_orders_prev_month(self, product_id):
        first_day = CALC_DATE.replace(day=1)
        last_prev_month = first_day - timedelta(days=1)
        first_prev_month = last_prev_month.replace(day=1)
        query = """
            SELECT 1 FROM order_items oi
            JOIN orders o ON o.order_id = oi.order_id
            JOIN stock_items si ON si.stock_item_id = oi.stock_item_id
            WHERE si.product_id = %s AND o.order_date BETWEEN %s AND %s LIMIT 1
        """
        self.db.cursor.execute(query, (product_id, first_prev_month, last_prev_month))
        return self.db.cursor.fetchone() is not None

    def load_products(self):
        try:
            self.all_products = self.db.get_all_products()
            self.display_products(self.all_products)
        except Exception as e:
            print(f"Ошибка загрузки: {e}")

    def display_products(self, products):
        layout = self.productsContainer.layout()
        while layout.count():
            child = layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()
        for p in products:
            card = self.create_product_card(p)
            layout.addWidget(card)

    def apply_filters(self):
        if not self.user_info: return
        filtered = list(self.all_products)

        search_text = self.searchLineEdit.text().strip().lower()
        if search_text:
            filtered = [p for p in filtered if search_text in str(p[1]).lower() or search_text in str(p[3]).lower()]

        if hasattr(self, 'categoryComboBox'):
            selected_cat = self.categoryComboBox.currentText()
            if selected_cat and selected_cat != "Все категории":
                filtered = [p for p in filtered if str(p[7]) == selected_cat]

        sort_index = self.sortComboBox.currentIndex()
        if sort_index == 1:
            filtered.sort(key=lambda p: float(p[5]))
        elif sort_index == 2:
            filtered.sort(key=lambda p: float(p[5]), reverse=True)

        self.display_products(filtered)

    def create_product_card(self, product):
        prod_id, name, manufacturer, composition = product[0], product[1], product[2], product[4]
        price_base, img_name, category, total_qty = float(product[5]), product[6], product[7], int(product[9])

        qty_label = "много" if total_qty > 5 else "мало"
        bg_color = "#FF8080" if total_qty <= 3 else "#FFFFFF"

        has_orders = self.check_has_orders_prev_month(prod_id)
        final_price = price_base if has_orders else price_base * 0.75

        card = QFrame()
        card.setCursor(Qt.PointingHandCursor)
        if self.user_info:
            card.mousePressEvent = lambda event, pid=prod_id, fpr=final_price: self.open_product_detail(pid, fpr)

        card.setMinimumHeight(110)
        card.setStyleSheet(f"""
            QFrame {{ background-color: {bg_color}; border: 2px solid #000000; }}
            QLabel {{ background-color: transparent; border: none; color: #000000; }}
        """)

        card_layout = QHBoxLayout(card)
        card_layout.setContentsMargins(10, 10, 10, 10)

        img_label = QLabel()
        img_path = os.path.join(RES_PATH, img_name) if "images/" in img_name else os.path.join(RES_PATH, "images",
                                                                                               img_name)
        if not os.path.exists(img_path): img_path = os.path.join(RES_PATH, "picture.png")
        if os.path.exists(img_path):
            img_label.setPixmap(QPixmap(img_path).scaled(100, 80, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        card_layout.addWidget(img_label)

        text_layout = QVBoxLayout()
        text_layout.addWidget(QLabel(f"<b>{manufacturer} | {name}</b>"))
        text_layout.addWidget(QLabel(f"Категория: {category}\nКоличество: {qty_label}\nСостав: {composition or '—'}"))
        card_layout.addLayout(text_layout)
        card_layout.addStretch()

        lbl_price = QLabel(f"{final_price:.2f} ₽")
        lbl_price.setStyleSheet("font-size: 18px; font-weight: bold;")
        card_layout.addWidget(lbl_price)

        return card

    def open_product_detail(self, product_id, final_price):
        from views.product_detail import ProductDetail
        detail_win = ProductDetail(self.db, product_id, self.user_info[0], final_price)
        detail_win.exec_()
        self.load_products()