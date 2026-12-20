from minio import Minio
from minio.error import S3Error

# Подключение к локальному Minio
client = Minio(
    "localhost:9000",
    access_key="admin",
    secret_key="admin12345",
    secure=False,  # без HTTPS
)

BUCKET = "demo"

try:
    # 1. Создание бакета
    if not client.bucket_exists(BUCKET):
        client.make_bucket(BUCKET)
        print(f"Бакет '{BUCKET}' создан")
    else:
        print(f"Бакет '{BUCKET}' уже существует")

    # 2. Загрузка объекта
    client.fput_object(BUCKET, "hello.txt", "notes.txt", content_type="text/plain")
    print("Объект 'hello.txt' загружен")

    # 3. Скачивание объекта
    client.fget_object(BUCKET, "hello.txt", "downloaded_notes.txt")
    print("Объект скачан в 'downloaded_notes.txt'")

    # 4. Удаление объекта
    client.remove_object(BUCKET, "hello.txt")
    print("Объект 'hello.txt' удалён")

except S3Error as err:
    print("Ошибка Minio:", err)