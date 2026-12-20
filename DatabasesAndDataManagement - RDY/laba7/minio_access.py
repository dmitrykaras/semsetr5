import json
import time
import urllib.request
import urllib.error
from datetime import timedelta
from minio import Minio

client = Minio("localhost:9000", access_key="admin",
               secret_key="admin12345", secure=False)

def fetch(url):
    """Запрос без авторизации; возвращает HTTP-статус."""
    try:
        with urllib.request.urlopen(url) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code

# 1. Политика: публичное чтение объектов бакета images
policy = {
    "Version": "2012-10-17",
    "Statement": [{
        "Effect": "Allow",
        "Principal": {"AWS": ["*"]},
        "Action": ["s3:GetObject"],
        "Resource": ["arn:aws:s3:::images/*"],
    }],
}
client.set_bucket_policy("images", json.dumps(policy))
print("Политика для 'images' установлена")

# 2. Проверка анонимного доступа
print("images/photo.png без авторизации   ->", fetch("http://localhost:9000/images/photo.png"))
print("documents/notes.txt без авторизации ->", fetch("http://localhost:9000/documents/notes.txt"))

# 3. Временная ссылка (presigned URL) на приватный объект
url = client.presigned_get_object("documents", "notes.txt", expires=timedelta(seconds=10))
print("\nPresigned URL:", url)
print("Сразу после создания ->", fetch(url))
time.sleep(11)
print("Через 11 секунд      ->", fetch(url))