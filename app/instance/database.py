import sqlite3

# Подключение к базе данных
conn = sqlite3.connect('monitor_server_sql.db')

# Создание курсора
cursor = conn.cursor()

# Выполнение запроса
cursor.execute('SELECT * FROM support_message')

# Получение всех результатов
rows = cursor.fetchall()

# Вывод результатов
for row in rows:
    print(row)

# Закрытие соединения
conn.close()
input("Нажмите Enter для выхода...")
