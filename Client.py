# Клиентская часть с графическим интерфейсом для курсового проекта "Pulse Chat"
# Используется библиотека CustomTkinter для современного дизайна.

import customtkinter
import tkinter
import tkinter.scrolledtext
from tkinter import *
from tkinter import filedialog
from tkinter import messagebox
from PIL import Image, ImageTk

import os
import socket
import threading
import winsound

# ======================================================================================

# Настройка внешнего вида и цветовой темы
customtkinter.set_appearance_mode("dark")
customtkinter.set_default_color_theme("dark-blue")

# Путь для загрузки изображений интерфейса
BASE_PATH = os.path.dirname(os.path.realpath(__file__))

# Настройки сети
TARGET_HOST = '127.0.0.1'
TARGET_PORT = 1234

# Инициализация сокета клиента
network_client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
try:
    network_client.connect((TARGET_HOST, TARGET_PORT))
except Exception as e:
    print(f"Не удалось подключиться к серверу: {e}")
PROJECT_NAME = "Pulse Chat"

# Базовый шрифт для приложения
MAIN_FONT = ("Segoe UI", 14)
TITLE_FONT = ("Segoe UI", 24)
SMALL_FONT = ("Segoe UI", 12)

# Глобальные переменные сессии
active_auth_mode = None
session_user = None
session_pass = None
session_email = None

chat_display_area = None
message_input_var = None
message_entry_field = None
search_input_var = None
search_results_frame = None
chat_title_label = None
user_info_label = None

selected_file_name = ""
selected_file_path = ""
receiving_history = False

# Динамические списки и уведомления
active_contacts = ["ALL"]
unread_messages = {}
current_chat_target = "ALL"
online_contacts = set()

# ======================================================================================

class PulseChatClient(customtkinter.CTk):

    def __init__(self):
        super().__init__()

        self.title(f"{PROJECT_NAME}")
        self.protocol("WM_DELETE_WINDOW", self.on_window_close)
        self.bind("<FocusIn>", self.on_focus_in)

        self.current_active_chat = "ALL"
        self.is_loading = False

        # Словарь для хранения всех фреймов приложения
        self.frames = {}

        # Инициализация всех фреймов без их отображения (pack/grid)
        self.create_auth_frame()
        self.create_reg_frame()
        self.create_chat_frame()

        # Показываем только начальный фрейм (логин)
        self.show_frame("auth")

    # ***********************************************************
    def on_focus_in(self, event):
        """Сброс счетчика уведомлений при возврате фокуса в окно, если нужный чат открыт."""
        global current_chat_target, unread_messages
        if unread_messages.get(current_chat_target, 0) > 0:
            unread_messages[current_chat_target] = 0
            self.render_contacts()

    def show_frame(self, frame_name):
        """Контроллер для переключения между фреймами. Скрывает все и показывает нужный."""
        for frame in self.frames.values():
            frame.pack_forget()
            frame.grid_forget()

        frame = self.frames[frame_name]
        
        if frame_name == "auth":
            self.geometry("500x400")
            self.minsize(500, 400)
            self.maxsize(500, 400)
            frame.pack(pady=20, padx=60, fill="both", expand=True)
        elif frame_name == "reg":
            self.geometry("500x450")
            self.minsize(500, 450)
            self.maxsize(500, 450)
            frame.pack(pady=20, padx=60, fill="both", expand=True)
        elif frame_name == "chat":
            self.minsize(800, 500)
            self.maxsize(1200, 800)
            self.geometry("900x600")
            frame.pack(fill="both", expand=True)
            self.render_contacts()
            # При первом открытии чата запрашиваем историю общего чата
            try:
                network_client.send(f"HISTORY:ALL".encode('utf-8'))
            except:
                pass

    # ***********************************************************
    def create_auth_frame(self):
        """Создание фрейма авторизации."""
        self.auth_frame = customtkinter.CTkFrame(master=self)
        self.frames["auth"] = self.auth_frame

        self.auth_label = customtkinter.CTkLabel(master=self.auth_frame, text="Система входа", font=TITLE_FONT)
        self.auth_label.pack(pady=12, padx=10)

        self.input_username = StringVar()
        self.input_password = StringVar()

        self.user_label = customtkinter.CTkLabel(master=self.auth_frame, text="Имя пользователя:", font=SMALL_FONT)
        self.user_label.pack(pady=(8, 0), padx=10)

        self.user_entry = customtkinter.CTkEntry(master=self.auth_frame, textvariable=self.input_username, width=200, font=MAIN_FONT)
        self.user_entry.pack(pady=3, padx=10)

        self.pass_label = customtkinter.CTkLabel(master=self.auth_frame, text="Пароль:", font=SMALL_FONT)
        self.pass_label.pack(pady=(3, 0), padx=10)

        self.pass_entry = customtkinter.CTkEntry(master=self.auth_frame, textvariable=self.input_password, width=200, show="*", font=MAIN_FONT)
        self.pass_entry.pack(pady=(3, 8), padx=10)

        self.login_btn = customtkinter.CTkButton(master=self.auth_frame, text="Войти", hover_color="green", command=self.initiate_login, font=MAIN_FONT, corner_radius=15)
        self.login_btn.pack(pady=8, padx=5)

        self.signup_prompt = customtkinter.CTkLabel(master=self.auth_frame, text="Новый пользователь? Зарегистрируйтесь!", font=("Segoe UI", 10))
        self.signup_prompt.pack(pady=(3, 3), padx=10)

        self.signup_btn = customtkinter.CTkButton(master=self.auth_frame, text="Регистрация", hover_color="dark blue", command=lambda: self.show_frame("reg"), font=MAIN_FONT, corner_radius=15)
        self.signup_btn.pack(pady=(3, 12), padx=5)

    # ***********************************************************
    def create_reg_frame(self):
        """Создание фрейма регистрации."""
        self.reg_frame = customtkinter.CTkFrame(master=self)
        self.frames["reg"] = self.reg_frame

        self.reg_user_var = StringVar()
        self.reg_pass_var = StringVar()
        self.reg_email_var = StringVar()

        reg_title = customtkinter.CTkLabel(master=self.reg_frame, text="Регистрация", font=TITLE_FONT)
        reg_title.pack(pady=(12, 10), padx=10)

        customtkinter.CTkLabel(master=self.reg_frame, text="Имя пользователя:", font=SMALL_FONT).pack(pady=(15, 2), padx=10)
        customtkinter.CTkEntry(master=self.reg_frame, textvariable=self.reg_user_var, width=250, font=MAIN_FONT).pack(pady=(2, 8), padx=10)

        customtkinter.CTkLabel(master=self.reg_frame, text="Email:", font=SMALL_FONT).pack(pady=(4, 2), padx=10)
        customtkinter.CTkEntry(master=self.reg_frame, textvariable=self.reg_email_var, width=250, font=MAIN_FONT).pack(pady=(2, 8), padx=10)

        customtkinter.CTkLabel(master=self.reg_frame, text="Пароль:", font=SMALL_FONT).pack(pady=(4, 2), padx=10)
        customtkinter.CTkEntry(master=self.reg_frame, textvariable=self.reg_pass_var, width=250, show="*", font=MAIN_FONT).pack(pady=(2, 20), padx=10)

        customtkinter.CTkButton(master=self.reg_frame, height=35, text="Зарегистрироваться", hover_color="dark green", command=self.execute_registration, font=MAIN_FONT, corner_radius=15).pack(pady=6, padx=5)
        customtkinter.CTkButton(master=self.reg_frame, height=35, text="Отмена", hover_color="red", command=lambda: self.show_frame("auth"), font=MAIN_FONT, corner_radius=15).pack(pady=6, padx=5)

    # ***********************************************************
    def create_chat_frame(self):
        """Создание основного фрейма чата с боковой панелью поиска."""
        global search_input_var, search_results_frame, chat_title_label
        self.chat_frame = customtkinter.CTkFrame(master=self)
        self.frames["chat"] = self.chat_frame

        self.chat_frame.grid_columnconfigure(1, weight=1)
        self.chat_frame.grid_rowconfigure(0, weight=1)

        side_panel = customtkinter.CTkFrame(master=self.chat_frame, width=250, corner_radius=0)
        side_panel.grid(row=0, column=0, sticky="nswe")
        side_panel.grid_rowconfigure(2, weight=1) # Фрейм результатов поиска растягивается

        main_panel = customtkinter.CTkFrame(master=self.chat_frame, corner_radius=10)
        main_panel.grid(row=0, column=1, sticky="nswe", padx=20, pady=20)

        # -------------- Боковая панель ----------------
        logo_frame = customtkinter.CTkFrame(master=side_panel, fg_color="transparent")
        logo_frame.grid(row=0, column=0, padx=10, pady=10, sticky="we")
        
        logo_label = customtkinter.CTkLabel(master=logo_frame, text=PROJECT_NAME, font=("Segoe UI", 24, "bold"))
        logo_label.pack(anchor="w")
        
        global user_info_label
        user_info_label = customtkinter.CTkLabel(master=logo_frame, text="Пользователь: ", font=SMALL_FONT, text_color="gray")
        user_info_label.pack(anchor="w")

        # Панель поиска
        search_frame = customtkinter.CTkFrame(master=side_panel, fg_color="transparent")
        search_frame.grid(row=1, column=0, padx=10, pady=5, sticky="we")
        
        search_input_var = StringVar()
        search_entry = customtkinter.CTkEntry(master=search_frame, textvariable=search_input_var, placeholder_text="Поиск пользователей...", width=150, font=SMALL_FONT)
        search_entry.pack(side=LEFT, padx=(0, 5), fill="x", expand=True)
        search_entry.bind("<Return>", lambda e: self.perform_search())
        
        search_btn = customtkinter.CTkButton(master=search_frame, text="🔍", width=30, command=self.perform_search)
        search_btn.pack(side=RIGHT)

        # Список контактов/поиска
        search_results_frame = customtkinter.CTkScrollableFrame(master=side_panel, label_text="Чаты", label_font=SMALL_FONT)
        search_results_frame.grid(row=2, column=0, padx=10, pady=5, sticky="nswe")
        
        # Нижние кнопки
        bottom_side_frame = customtkinter.CTkFrame(master=side_panel, fg_color="transparent")
        bottom_side_frame.grid(row=3, column=0, padx=10, pady=10, sticky="s")
        
        about_btn = customtkinter.CTkButton(master=bottom_side_frame, text="О ПРИЛОЖЕНИИ", text_color="white", width=200, height=30, corner_radius=15, hover_color="green", fg_color="dark blue", command=self.display_about_info, font=SMALL_FONT)
        about_btn.pack(pady=5)

        exit_btn = customtkinter.CTkButton(master=bottom_side_frame, text="Выйти", text_color="white", width=200, height=30, corner_radius=15, hover_color="dark red", fg_color="red", command=self.confirm_logout, font=SMALL_FONT)
        exit_btn.pack(pady=5)

        theme_menu = customtkinter.CTkOptionMenu(master=bottom_side_frame, width=200, height=30, text_color="white", dropdown_hover_color="gray", button_hover_color="dark blue", values=["Dark", "Light", "System Default"], command=self.switch_theme, font=SMALL_FONT)
        theme_menu.pack(pady=5)

        # -------------- Главная панель чата ----------------
        main_panel.rowconfigure(1, weight=1)
        main_panel.columnconfigure(0, weight=1)

        chat_title_label = customtkinter.CTkLabel(master=main_panel, text="Общий чат", font=("Segoe UI", 16, "bold"))
        chat_title_label.grid(row=0, column=0, columnspan=6, pady=(10, 0), sticky="we")

        global chat_display_area
        chat_display_area = tkinter.scrolledtext.ScrolledText(main_panel, font=MAIN_FONT, bg="#2b2b2b", fg="white")
        chat_display_area.grid(row=1, column=0, columnspan=6, padx=20, pady=10, sticky="nsew")
        chat_display_area.config(state='disabled')

        global message_input_var, message_entry_field
        message_input_var = StringVar()
        message_entry_field = customtkinter.CTkEntry(master=main_panel, textvariable=message_input_var, placeholder_text="Напишите сообщение...", font=MAIN_FONT)
        message_entry_field.grid(row=2, column=0, columnspan=3, padx=20, pady=(0, 20), sticky="we")
        
        message_entry_field.bind("<Return>", lambda event: self.dispatch_message())

        icon_send = self.fetch_icon("/GUI_Images/chat.png", 20)
        icon_attach = self.fetch_icon("/GUI_Images/add-folder.png", 20)

        send_btn = customtkinter.CTkButton(master=main_panel, width=40, height=30, text="ОТПРАВИТЬ", hover_color="red", text_color="white", image=icon_send, command=self.dispatch_message, font=MAIN_FONT, corner_radius=15)
        send_btn.grid(row=2, column=3, padx=10, pady=(0, 20), sticky="we")

        attach_btn = customtkinter.CTkButton(master=main_panel, width=40, height=30, text="ФАЙЛ", hover_color="red", text_color="white", image=icon_attach, command=self.select_file_for_upload, font=MAIN_FONT, corner_radius=15)
        attach_btn.grid(row=2, column=4, padx=10, pady=(0, 20), sticky="we")

        download_btn = customtkinter.CTkButton(master=main_panel, width=40, height=30, text="СКАЧАТЬ", hover_color="blue", text_color="white", command=self.request_file_download, font=MAIN_FONT, corner_radius=15)
        download_btn.grid(row=2, column=5, padx=(0, 20), pady=(0, 20), sticky="we")

    # ***********************************************************
    def render_contacts(self):
        """Отрисовывает список контактов с учетом значков непрочитанных сообщений."""
        global search_results_frame, active_contacts, unread_messages, current_chat_target, online_contacts
        
        for widget in search_results_frame.winfo_children():
            widget.destroy()

        for contact in active_contacts:
            if contact == "ALL":
                text = "Общий чат"
            else:
                status = " 🟢" if contact in online_contacts else " ⚪"
                text = contact + status
            
            unread_count = unread_messages.get(contact, 0)
            if unread_count > 0:
                text += f" ({unread_count}) 🔴"
                
            fg_color = "#14375e" if contact == current_chat_target else "transparent"
            border_w = 1 if contact == "ALL" else 0
                
            btn = customtkinter.CTkButton(
                master=search_results_frame, 
                text=text, 
                command=lambda c=contact: self.switch_chat(c),
                fg_color=fg_color,
                border_width=border_w,
                hover_color="#1f538d",
                text_color="white"
            )
            btn.pack(pady=2, fill="x")

    def perform_search(self):
        """Отправляет запрос на поиск пользователей."""
        query = search_input_var.get()
        if query:
            try:
                network_client.send(f"SEARCH:{query}".encode('utf-8'))
            except Exception as e:
                print(f"Ошибка поиска: {e}")

    def update_search_results(self, usernames):
        """Добавляет найденных пользователей в список контактов."""
        global active_contacts
        for u in usernames:
            if u not in active_contacts:
                active_contacts.append(u)
        self.render_contacts()

    def switch_chat(self, target_user):
        """Переключает контекст чата на конкретного пользователя или общий чат."""
        global current_chat_target, chat_title_label, chat_display_area, receiving_history, unread_messages
        current_chat_target = target_user
        receiving_history = True
        
        # Сброс бейджа
        if target_user in unread_messages:
            unread_messages[target_user] = 0
            
        self.render_contacts()
        
        if target_user == "ALL":
            chat_title_label.configure(text="Общий чат")
        else:
            chat_title_label.configure(text=f"Личный чат: {target_user}")
            
        chat_display_area.config(state='normal')
        chat_display_area.delete('1.0', 'end')
        chat_display_area.config(state='disabled')
        
        try:
            network_client.send(f"HISTORY:{target_user}".encode('utf-8'))
        except Exception as e:
            print(f"Ошибка загрузки истории: {e}")

    # ***********************************************************
    def on_window_close(self, event=0):
        self.destroy()

    def check_connection(self):
        global network_client
        try:
            network_client.getpeername()
        except OSError:
            try:
                network_client.close()
            except:
                pass
            network_client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            network_client.connect((TARGET_HOST, TARGET_PORT))

    def initiate_login(self):
        global active_auth_mode, session_user, session_pass
        active_auth_mode = 'Login'
        session_user = self.input_username.get()
        session_pass = self.input_password.get()
        try:
            self.check_connection()
            threading.Thread(target=self.listen_for_incoming_data, daemon=True).start()
        except Exception as e:
            messagebox.showerror("Ошибка", f"Нет связи с сервером: {e}")

    def execute_registration(self):
        global active_auth_mode, session_user, session_pass, session_email
        active_auth_mode = 'Register'
        session_user = self.reg_user_var.get()
        session_email = self.reg_email_var.get()
        session_pass = self.reg_pass_var.get()
        try:
            self.check_connection()
            threading.Thread(target=self.listen_for_incoming_data, daemon=True).start()
        except Exception as e:
            messagebox.showerror("Ошибка", f"Нет связи с сервером: {e}")

    # ****************** Методы работы с файлами ********************
    def download_incoming_file(self, original_file_name):
        """Скачивает файл, запрашивая у пользователя путь для сохранения."""
        root_temp = tkinter.Tk()
        root_temp.withdraw()
        # Извлекаем расширение
        ext = os.path.splitext(original_file_name)[1]
        save_path = filedialog.asksaveasfilename(
            initialfile=original_file_name,
            defaultextension=ext,
            filetypes=[("All Files", "*.*")]
        )
        
        if save_path:
            with open(save_path, 'wb') as file:
                while True:
                    chunk = network_client.recv(4096)
                    if chunk == b'Completed' or chunk.endswith(b'Completed'):
                        if chunk.endswith(b'Completed'):
                            file.write(chunk[:-9])
                        break
                    file.write(chunk)
            self.after(0, lambda: messagebox.showinfo("Успех", f"Файл сохранен:\n{save_path}"))
        else:
            # Если пользователь отменил, всё равно нужно вычитать данные из сокета, чтобы не сломать поток
            while True:
                chunk = network_client.recv(4096)
                if chunk == b'Completed' or chunk.endswith(b'Completed'):
                    break

    def upload_outgoing_file(self, file_path):
        with open(file_path, 'rb') as file:
            chunk = file.read(1024)
            while chunk:
                network_client.send(chunk)
                chunk = file.read(1024)
        network_client.send(b'Completed')
        
        # Отправляем сообщение о передаче файла в текущий чат
        msg = f"Отправил файл: {os.path.basename(file_path)}"
        self.dispatch_message_raw(msg)

    # ***********************************************************
    def listen_for_incoming_data(self):
        global chat_display_area, active_auth_mode, session_user, session_pass, session_email
        global selected_file_name, selected_file_path, receiving_history
        global active_contacts, unread_messages, current_chat_target, user_info_label
        global online_contacts

        while True:
            try:
                payload = network_client.recv(4096)
                if not payload:
                    break
                
                incoming_msg = payload.decode('utf-8', errors='replace')

                if incoming_msg == 'Login or Reg':
                    network_client.send(active_auth_mode.encode('utf-8'))
                elif incoming_msg == 'USER':
                    network_client.send(session_user.encode('utf-8'))
                elif incoming_msg == 'PW':
                    network_client.send(session_pass.encode('utf-8'))
                elif incoming_msg == 'EMAIL':
                    network_client.send(session_email.encode('utf-8'))
                elif incoming_msg == 'Authenticated':
                    self.after(0, lambda: user_info_label.configure(text=f"Пользователь: {session_user}"))
                    self.after(0, lambda: self.show_frame("chat"))
                elif incoming_msg == 'Send File Name':
                    network_client.send(selected_file_name.encode('utf-8'))
                elif incoming_msg == 'Send File':
                    self.upload_outgoing_file(selected_file_path)
                elif incoming_msg.startswith('FILE_INCOMING:'):
                    file_name = incoming_msg.split(':', 1)[1]
                    network_client.send(b'READY')
                    self.download_incoming_file(file_name)
                elif incoming_msg == 'Authentication Failed':
                    self.after(0, lambda: messagebox.showerror("Ошибка", "Ошибка аутентификации!"))
                    network_client.close()
                    break
                elif incoming_msg == 'User already exist':
                    self.after(0, lambda: messagebox.showerror("Ошибка", "Пользователь уже существует!"))
                    network_client.close()
                    break
                elif incoming_msg == 'Incorrect Password' or incoming_msg == 'User does not exist':
                    self.after(0, lambda: messagebox.showerror("Ошибка", "Неверные данные!"))
                    network_client.close()
                    break
                elif incoming_msg.startswith('SEARCH_RES:'):
                    users_str = incoming_msg.split(':', 1)[1]
                    users_list = users_str.split(',') if users_str else []
                    self.after(0, lambda u=users_list: self.update_search_results(u))
                elif incoming_msg.startswith('CONTACTS:'):
                    users_str = incoming_msg.split(':', 1)[1]
                    users_list = users_str.split(',') if users_str else []
                    for u in users_list:
                        if u and u not in active_contacts:
                            active_contacts.append(u)
                    self.after(0, self.render_contacts)
                elif incoming_msg.startswith('ONLINE_USERS:'):
                    users_str = incoming_msg.split(':', 1)[1]
                    users_list = users_str.split(',') if users_str else []
                    online_contacts.clear()
                    online_contacts.update(u for u in users_list if u)
                    self.after(0, self.render_contacts)
                elif 'HISTORY_START' in incoming_msg or 'HISTORY_END' in incoming_msg:
                    if 'HISTORY_START' in incoming_msg:
                        receiving_history = True
                    if 'HISTORY_END' in incoming_msg:
                        receiving_history = False
                    
                    cleaned_msg = incoming_msg.replace('HISTORY_START', '').replace('HISTORY_END', '')
                    if cleaned_msg and chat_display_area is not None:
                        self.after(0, lambda msg=cleaned_msg: self.append_to_chat(msg))
                elif incoming_msg.startswith('NEW_MSG:'):
                    # Парсинг нового сообщения NEW_MSG:Sender:Target:FormattedMessage
                    parts = incoming_msg.split(':', 3)
                    if len(parts) == 4:
                        msg_sender = parts[1]
                        msg_target = parts[2]
                        msg_text = parts[3]
                        
                        is_for_me = False
                        display_contact = msg_sender
                        
                        if msg_target == 'ALL':
                            display_contact = 'ALL'
                            is_for_me = True
                        elif msg_target == session_user:
                            is_for_me = True
                        elif msg_sender == session_user:
                            is_for_me = True
                            display_contact = msg_target
                            
                        if is_for_me:
                            # Добавление в список контактов и сортировка
                            if display_contact not in active_contacts and display_contact != 'SYSTEM':
                                active_contacts.append(display_contact)
                            
                            # Вынос активного диалога наверх (сразу после ALL)
                            if display_contact in active_contacts and display_contact != 'ALL':
                                active_contacts.remove(display_contact)
                                active_contacts.insert(1, display_contact)
                                
                            # Логика счетчика (Badge) и звука
                            is_focused = self.focus_displayof()
                            if current_chat_target != display_contact or not is_focused:
                                if msg_sender != 'SYSTEM' and msg_sender != session_user:
                                    unread_messages[display_contact] = unread_messages.get(display_contact, 0) + 1
                                    try:
                                        winsound.MessageBeep(winsound.MB_ICONASTERISK)
                                    except:
                                        pass
                            
                            # Перерисовка списка контактов
                            self.after(0, self.render_contacts)
                            
                            # Отображение сообщения, если мы в этом чате
                            if current_chat_target == display_contact:
                                self.after(0, lambda m=msg_text: self.append_to_chat(m))
                else:
                    if chat_display_area is not None and 'HISTORY_START' not in incoming_msg and 'HISTORY_END' not in incoming_msg:
                        self.after(0, lambda msg=incoming_msg: self.append_to_chat(msg))
            except (ConnectionAbortedError, OSError) as e:
                # Ошибка 10038 возникает при штатном закрытии сокета, глушим её
                break
            except Exception as e:
                print(e)
                network_client.close()
                break

    def append_to_chat(self, msg):
        global chat_display_area
        chat_display_area.config(state='normal')
        chat_display_area.insert('end', msg)
        chat_display_area.yview('end')
        chat_display_area.config(state='disabled')

    # ***********************************************************
    def fetch_icon(self, relative_path, size):
        try:
            img = Image.open(BASE_PATH + relative_path)
            return customtkinter.CTkImage(light_image=img, dark_image=img, size=(size, size))
        except:
            return None

    def request_file_download(self):
        """Запрашивает у пользователя данные для скачивания файла."""
        dialog = customtkinter.CTkInputDialog(text="Введите имя отправителя файла:", title="Скачать файл")
        sender_name = dialog.get_input()
        if sender_name:
            file_dialog = customtkinter.CTkInputDialog(text="Введите точное имя файла:", title="Скачать файл")
            file_name = file_dialog.get_input()
            if file_name:
                try:
                    network_client.send(f"DOWNLOAD_FILE:{sender_name}:{file_name}".encode('utf-8'))
                except Exception as e:
                    print(f"Ошибка при запросе файла: {e}")

    def display_about_info(self):
        info_window = customtkinter.CTkToplevel(self)
        info_window.title("О приложении")
        info_window.geometry("400x200")
        info_label = customtkinter.CTkLabel(master=info_window, text=f"{PROJECT_NAME} - современный локальный мессенджер.\nПоддерживает общие и личные чаты.", font=MAIN_FONT)
        info_label.pack(pady=40, padx=10)
        info_window.grab_set()

    def confirm_logout(self):
        logout_window = customtkinter.CTkToplevel(self)
        logout_window.title("Выход")
        logout_window.geometry("420x130")
        logout_window.grab_set()
        dialog_frame = customtkinter.CTkFrame(master=logout_window, width=370, corner_radius=5)
        dialog_frame.pack(padx=0, pady=10)
        prompt_label = customtkinter.CTkLabel(master=dialog_frame, text="Вы уверены, что хотите выйти?", font=MAIN_FONT)
        prompt_label.grid(row=0, column=0, columnspan=2, padx=10, pady=10)

        def do_logout():
            global active_auth_mode, session_user, session_pass, session_email, current_chat_target
            global active_contacts, unread_messages, online_contacts
            active_auth_mode = None
            session_user = None
            session_pass = None
            session_email = None
            current_chat_target = "ALL"
            active_contacts = ["ALL"]
            unread_messages = {}
            online_contacts.clear()
            
            global network_client
            try:
                network_client.close()
                network_client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                network_client.connect((TARGET_HOST, TARGET_PORT))
            except:
                pass
            global chat_display_area
            chat_display_area.config(state='normal')
            chat_display_area.delete('1.0', 'end')
            chat_display_area.config(state='disabled')
            logout_window.destroy()
            self.show_frame("auth")

        btn_confirm = customtkinter.CTkButton(master=dialog_frame, text="Выйти", text_color="white", width=110, height=40, corner_radius=15, hover_color="red", command=do_logout, font=MAIN_FONT)
        btn_confirm.grid(row=1, column=0, padx=(40, 10), pady=10)
        btn_cancel = customtkinter.CTkButton(master=dialog_frame, text="Отмена", text_color="white", width=110, height=40, corner_radius=15, hover_color="green", command=logout_window.destroy, font=MAIN_FONT)
        btn_cancel.grid(row=1, column=1, padx=(10, 40), pady=10)

    def switch_theme(self, selected_mode):
        if selected_mode == "Light":
            customtkinter.set_appearance_mode("light")
        elif selected_mode == "System Default":
            customtkinter.set_appearance_mode("system")
        else:
            customtkinter.set_appearance_mode("dark")

    # ***********************************************************
    def dispatch_message(self):
        global message_input_var
        msg_text = message_input_var.get()
        if msg_text.strip():
            self.dispatch_message_raw(msg_text)
            message_entry_field.delete(0, 'end')
            
    def dispatch_message_raw(self, msg_text):
        global session_user, current_chat_target
        if session_user:
            formatted_msg = f"MSG:{current_chat_target}:{msg_text}"
            try:
                network_client.send(formatted_msg.encode('utf-8'))
            except Exception as e:
                print(f"Ошибка при отправке: {e}")

    # ***********************************************************
    def select_file_for_upload(self):
        global selected_file_name, selected_file_path
        root_temp = tkinter.Tk()
        root_temp.withdraw()
        selected_file_path = filedialog.askopenfilename()
        if selected_file_path:
            selected_file_name = os.path.basename(selected_file_path)
            network_client.send('File Transfer'.encode('utf-8'))

# ======================================================================================

if __name__ == "__main__":
    app_instance = PulseChatClient()
    app_instance.mainloop()
