# Серверная часть для курсового проекта "Pulse Chat"
# Данный модуль отвечает за обработку входящих подключений, маршрутизацию сообщений
# и работу с базой данных SQLite для хранения истории и данных пользователей.

import socket
import threading
import sqlite3
import datetime
import os
import time

# ======================== НАСТРОЙКИ СЕТИ =============================
HOST_IP = ''
PORT_NUMBER = 1234

# Словари для маршрутизации
active_nodes = dict()    # Ключ: сокет, Значение: имя пользователя
online_users = dict()    # Ключ: имя пользователя, Значение: сокет

# ======================== БАЗА ДАННЫХ ================================
def initialize_database():
    """Инициализация базы данных SQLite и создание необходимых таблиц."""
    conn = sqlite3.connect('pulse_data.db')
    cursor = conn.cursor()
    
    # Таблица пользователей
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE,
            email TEXT,
            password TEXT
        )
    ''')
    
    # Таблица истории сообщений с указанием получателя (ALL или конкретное имя)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT,
            username TEXT,
            receiver_name TEXT,
            message TEXT
        )
    ''')
    conn.commit()
    conn.close()

initialize_database()

# Инициализация основного сетевого узла (сервера)
gateway_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
gateway_socket.bind((HOST_IP, PORT_NUMBER))
gateway_socket.listen()

def format_message(message_str):
    """Форматирует сообщение добавляя время."""
    current_time = datetime.datetime.now().strftime('%H:%M')
    return f'\n{current_time} | {message_str}'

def broadcast_payload(formatted_msg, exclude_node=None):
    """Рассылка сообщения всем подключенным узлам (общий чат)."""
    encoded_msg = formatted_msg.encode('utf-8')
    for node in active_nodes.keys():
        if node != exclude_node:
            try:
                node.send(encoded_msg)
            except:
                pass

def broadcast_online_users():
    """Рассылка списка пользователей онлайн."""
    online_list = ",".join(online_users.keys())
    payload = f"ONLINE_USERS:{online_list}"
    broadcast_payload(payload)

def send_private_payload(formatted_msg, target_username, sender_node):
    """Отправка сообщения конкретному пользователю и отправителю."""
    encoded_msg = formatted_msg.encode('utf-8')
    # Отправляем получателю, если он онлайн
    if target_username in online_users:
        try:
            online_users[target_username].send(encoded_msg)
        except:
            pass
    
    # Также отправляем себе, чтобы сообщение появилось в окне чата
    try:
        sender_node.send(encoded_msg)
    except:
        pass

def log_message_to_db(username, receiver_name, message):
    """Сохранение сообщения в базу данных."""
    conn = sqlite3.connect('pulse_data.db')
    cursor = conn.cursor()
    current_timestamp = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    cursor.execute('INSERT INTO history (timestamp, username, receiver_name, message) VALUES (?, ?, ?, ?)', 
                   (current_timestamp, username, receiver_name, message))
    conn.commit()
    conn.close()

def client_handler_node(node, current_user):
    """Поток для обработки входящих данных от конкретного узла."""
    while True:
        try:
            payload = node.recv(1024)
            payload = node.recv(65536)
            if not payload:
                break
                
            decoded_payload = payload.decode('utf-8')
            
            if decoded_payload == 'File Transfer':
                node.send('Send File Name'.encode('utf-8'))
                file_name = node.recv(1024).decode('utf-8')
                node.send('Send File'.encode('utf-8'))
                
                user_dir = os.path.join("server_storage", current_user)
                os.makedirs(user_dir, exist_ok=True)
                file_path = os.path.join(user_dir, os.path.basename(file_name))
                
                # Приём файла
                with open(file_path, 'wb') as file:
                    while True:
                        chunk = node.recv(1024)
                        if chunk == b'Completed' or chunk.endswith(b'Completed'):
                            # Удаляем маркер завершения из конца, если он приклеился
                            if chunk.endswith(b'Completed'):
                                file.write(chunk[:-9])
                            break
                        file.write(chunk)
                
            elif decoded_payload.startswith("DOWNLOAD_FILE:"):
                # Формат: DOWNLOAD_FILE:отправитель:имя_файла
                parts = decoded_payload.split(":", 2)
                if len(parts) == 3:
                    sender = parts[1].strip()
                    file_name = parts[2].strip()
                    file_path = os.path.join("server_storage", sender, os.path.basename(file_name))
                    
                    if os.path.exists(file_path):
                        # Уведомляем клиента о начале передачи файла
                        node.send(f"FILE_INCOMING:{file_name}".encode('utf-8'))
                        # Ждем подтверждения готовности (чтобы пакеты не слиплись)
                        ack = node.recv(1024).decode('utf-8')
                        if ack == 'READY':
                            with open(file_path, 'rb') as f:
                                chunk = f.read(1024)
                                while chunk:
                                    node.send(chunk)
                                    chunk = f.read(1024)
                            # Небольшая задержка перед отправкой Completed может быть полезна,
                            # но мы используем отправку маркера в отдельном пакете (или полагаемся на логику)
                            time.sleep(0.2)
                            node.send(b'Completed')
                    else:
                        node.send(f"NEW_MSG:SYSTEM:{current_user}:\nФайл не найден на сервере.".encode('utf-8'))
                        
            elif decoded_payload.startswith("MSG:"):
                # Формат: MSG:target:text
                parts = decoded_payload.split(":", 2)
                if len(parts) == 3:
                    target = parts[1].strip()
                    msg = parts[2].strip()
                    
                    log_message_to_db(current_user, target, msg)
                    formatted = format_message(f'{current_user}: {msg}')
                    
                    full_payload = f"NEW_MSG:{current_user}:{target}:{formatted}"
                    
                    if target == 'ALL':
                        broadcast_payload(full_payload)
                    else:
                        send_private_payload(full_payload, target, node)
                        
            elif decoded_payload.startswith("SEARCH:"):
                query = decoded_payload.split(":", 1)[1].strip()
                conn = sqlite3.connect('pulse_data.db')
                cursor = conn.cursor()
                cursor.execute('SELECT username FROM users WHERE username LIKE ? AND username != ?', (f'%{query}%', current_user))
                results = cursor.fetchall()
                conn.close()
                
                # Формируем ответ SEARCH_RES:user1,user2
                usernames = [r[0] for r in results]
                response = f"SEARCH_RES:{','.join(usernames)}"
                node.send(response.encode('utf-8'))
                
            elif decoded_payload.startswith("HISTORY:"):
                target = decoded_payload.split(":", 1)[1].strip()
                conn = sqlite3.connect('pulse_data.db')
                cursor = conn.cursor()
                
                if target == 'ALL':
                    cursor.execute("SELECT timestamp, username, message FROM history WHERE receiver_name = 'ALL' ORDER BY timestamp ASC")
                else:
                    # Личная переписка (я отправил ему ИЛИ он отправил мне)
                    cursor.execute('''
                        SELECT timestamp, username, message FROM history 
                        WHERE (username = ? AND receiver_name = ?) 
                           OR (username = ? AND receiver_name = ?)
                        ORDER BY timestamp ASC
                    ''', (current_user, target, target, current_user))
                    
                history_records = cursor.fetchall()
                conn.close()
                
                node.send('HISTORY_START'.encode('utf-8'))
                time.sleep(0.1)
                
                history_text = ""
                for record in history_records:
                    time_part = record[0].split()[1][:5] if record[0] else ''
                    user_part = record[1]
                    msg_part = record[2]
                    history_text += f'\n{time_part} | {user_part}: {msg_part}'
                
                if history_text:
                    chunk_size = 2000
                    for i in range(0, len(history_text), chunk_size):
                        node.send(history_text[i:i+chunk_size].encode('utf-8'))
                        time.sleep(0.05)
                        
                time.sleep(0.1)
                node.send('HISTORY_END'.encode('utf-8'))
                
        except Exception as e:
            print(f"Ошибка соединения: {e}")
            if node in active_nodes:
                username = active_nodes.pop(node)
                if username in online_users:
                    del online_users[username]
                disconnect_msg = format_message(f'СИСТЕМА: {username} покинул чат!')
                broadcast_payload(f"NEW_MSG:SYSTEM:ALL:{disconnect_msg}")
                time.sleep(0.1)
                broadcast_online_users()
            break

def authenticate_node(node, username, password):
    """Проверка учетных данных пользователя в базе данных."""
    conn = sqlite3.connect('pulse_data.db')
    cursor = conn.cursor()
    cursor.execute('SELECT password FROM users WHERE username = ?', (username,))
    result = cursor.fetchone()
    conn.close()
    
    if result:
        if result[0] == password:
            return True
        else:
            node.send('Incorrect Password'.encode('utf-8'))
            return False
    else:
        node.send('User does not exist'.encode('utf-8'))
        return False

def register_new_node(node, username, email, password):
    """Регистрация нового пользователя в базе данных."""
    conn = sqlite3.connect('pulse_data.db')
    cursor = conn.cursor()
    try:
        cursor.execute('INSERT INTO users (username, email, password) VALUES (?, ?, ?)', (username, email, password))
        conn.commit()
        success = True
    except sqlite3.IntegrityError:
        node.send('User already exist'.encode('utf-8'))
        success = False
    conn.close()
    return success

# ======================== ОСНОВНОЙ ЦИКЛ ОЖИДАНИЯ =====================
while True:
    try:
        node, address = gateway_socket.accept()
    except KeyboardInterrupt:
        print("\nСервер остановлен вручную.")
        gateway_socket.close()
        break

    node.send('Login or Reg'.encode('utf-8'))
    try:
        auth_mode = node.recv(1024).decode('utf-8')

        if auth_mode == 'Login':
            node.send('USER'.encode('utf-8'))
            username = node.recv(1024).decode('utf-8')
            node.send('PW'.encode('utf-8'))
            password = node.recv(1024).decode('utf-8')
            is_authenticated = authenticate_node(node, username, password)

        elif auth_mode == 'Register':
            node.send('USER'.encode('utf-8'))
            username = node.recv(1024).decode('utf-8')
            node.send('PW'.encode('utf-8'))
            password = node.recv(1024).decode('utf-8')
            node.send('EMAIL'.encode('utf-8'))
            email = node.recv(1024).decode('utf-8')
            is_authenticated = register_new_node(node, username, email, password)
        else:
            is_authenticated = False

        if is_authenticated:
            node.send('Authenticated'.encode('utf-8'))
            active_nodes[node] = username
            online_users[username] = node
            
            # Небольшая задержка, чтобы Authenticated не склеилось с NEW_MSG
            time.sleep(0.1)
            
            # Загружаем контакты, с которыми была переписка, из базы данных
            conn = sqlite3.connect('pulse_data.db')
            cursor = conn.cursor()
            cursor.execute('''
                SELECT DISTINCT username FROM history WHERE receiver_name = ?
                UNION
                SELECT DISTINCT receiver_name FROM history WHERE username = ?
            ''', (username, username))
            contact_results = cursor.fetchall()
            conn.close()
            
            contacts = set(r[0] for r in contact_results if r[0] not in ('ALL', username))
            if contacts:
                node.send(f"CONTACTS:{','.join(contacts)}".encode('utf-8'))
                time.sleep(0.1)

            # История общего чата запрашивается клиентом самостоятельно после авторизации
            
            join_msg = format_message(f'СИСТЕМА: {username} присоединился к чату!')
            broadcast_payload(f"NEW_MSG:SYSTEM:ALL:{join_msg}")
            
            time.sleep(0.1)
            broadcast_online_users()
            
            threading.Thread(target=client_handler_node, args=(node, username)).start()
        else:
            node.close() # Ошибки (User does not exist и т.д.) уже отправлены внутри функций
    except Exception as e:
        node.close()
