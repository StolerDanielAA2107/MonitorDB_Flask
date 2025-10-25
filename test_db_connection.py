import psycopg2

def connect_to_db():
    try:
        # Настройки подключения
        conn = psycopg2.connect(
            dbname="postgres",
            user="postgres",
            password="postgres",
            host="localhost",
            port="5432"
        )
        print("Подключение к базе данных успешно!")
        return conn
    except Exception as e:
        print(f"Ошибка подключения: {e}")
        return None

# Тестируем подключение
if __name__ == "__main__":
    connection = connect_to_db()
    if connection:
        print("Тест подключения успешен!")
        connection.close()  # Закрываем соединение
        print("Соединение закрыто.")
    else:
        print("Не удалось подключиться к базе данных.")
