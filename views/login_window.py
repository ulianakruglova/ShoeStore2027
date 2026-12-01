import os
from PyQt5 import uic
from PyQt5.QtWidgets import QDialog, QMessageBox
from PyQt5.QtGui import QIcon

RES_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "resources")


class LoginWindow(QDialog):
    def __init__(self, db_manager):
        super().__init__()
        uic.loadUi("views/login_window.ui", self)

        self.db = db_manager
        self.user_info = None

        # Установка иконки
        icon_path = os.path.join(RES_PATH, "icon.ico")
        if os.path.exists(icon_path):
            self.setWindowIcon(QIcon(icon_path))

        # Подключаем кнопки
        self.loginButton.clicked.connect(self.check_login)
        if hasattr(self, 'guestButton'):
            self.guestButton.clicked.connect(self.login_as_guest)

    def check_login(self):
        """Проверка логина (без пароля, по ТЗ)"""
        login = self.loginLineEdit.text().strip()

        if not login:

            QMessageBox.warning(self, "Ошибка ввода",
                                "Поле логина не может быть пустым.\nПожалуйста, введите ваш логин.")
            return

        user = self.db.authenticate_user(login)

        if user:
            self.user_info = user  # Сохраняем кортеж (id, ФИО, роль)
            self.accept()  # Закрываем окно с успехом
        else:

            QMessageBox.critical(self, "Ошибка авторизации",
                                 f"Пользователь с логином '{login}' не найден.\n"
                                 "Проверьте правильность написания логина и попробуйте снова.")

    def login_as_guest(self):
        """Вход без авторизации"""
        self.user_info = None
        self.accept()