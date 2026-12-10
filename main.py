

import sys

from PyQt6.QtWidgets import QApplication

from database import TaskRepository
from gui import TaskWindow
from service import TaskService


def main():
    app = QApplication(sys.argv)
    service = TaskService(TaskRepository())
    window = TaskWindow(service)
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
