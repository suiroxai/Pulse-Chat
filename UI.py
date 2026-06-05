# Новый графический интерфейс для приложения (тестовый модуль)
# Этот скрипт используется для тестирования элементов интерфейса.

import ttkbootstrap as ttk
from ttkbootstrap.constants import *

# Инициализация главного окна с темной супергеройской темой
root = ttk.Window(themename="superhero")

# Тестовая кнопка "Отправить" в стиле успеха (зеленая)
btn_submit_success = ttk.Button(root, text="Отправить", bootstyle="success")
btn_submit_success.pack(side=LEFT, padx=5, pady=10)

# Тестовая кнопка "Отправить" с контурным информационным стилем (синяя)
btn_submit_info = ttk.Button(root, text="Отправить", bootstyle="info-outline")
btn_submit_info.pack(side=LEFT, padx=5, pady=10)

# Запуск основного цикла приложения
root.mainloop()
