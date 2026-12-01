import sys
from PyQt5.QtWidgets import QApplication
from database.db_manager import DatabaseManager
from views.catalog_window import CatalogWindow

if __name__ == '__main__':
    app = QApplication(sys.argv)

    # Подключение к БД
    db = DatabaseManager()
    if not db.connect():
        print("Ошибка подключения к БД")
        sys.exit(1)

 # Запуск каталога сразу
    window = CatalogWindow(db, user_info=None)
    window.show()

    sys.exit(app.exec_())