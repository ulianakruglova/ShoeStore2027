import sys
from PyQt5.QtWidgets import QApplication
from database.db_manager import DatabaseManager
from views.login_window import LoginWindow
from views.catalog_window import CatalogWindow

if __name__ == '__main__':
    app = QApplication(sys.argv)

    # Подключаемся к БД
    db = DatabaseManager()
    if not db.connect():
        print("Ошибка подключения к БД")
        sys.exit(1)

    # Открываем окно авторизации
    login_win = LoginWindow(db)
    if login_win.exec_() == LoginWindow.Accepted:
        # Если вошли, открываем каталог
        window = CatalogWindow(db, user_info=login_win.user_info)
        window.show()
        sys.exit(app.exec_())
    else:
        # Если закрыли окно, выходим
        sys.exit(0)