from minio import Minio
from minio.error import S3Error

client = Minio(
    "localhost:9000",
    access_key="admin",
    secret_key="admin12345",
    secure=False,
)

try:
    for bucket in client.list_buckets():
        print(f"\n=== Бакет: {bucket.name} (создан {bucket.creation_date:%Y-%m-%d %H:%M}) ===")

        objects = list(client.list_objects(bucket.name, recursive=True))
        if not objects:
            print("  (пусто)")
            continue

        for obj in objects:
            # stat_object возвращает полные метаданные объекта
            info = client.stat_object(bucket.name, obj.object_name)
            print(f"  Имя:           {obj.object_name}")
            print(f"  Размер:        {info.size} байт")
            print(f"  Изменён:       {info.last_modified:%Y-%m-%d %H:%M:%S}")
            print(f"  Content-Type:  {info.content_type}")
            print(f"  ETag:          {info.etag}")
            print(f"  Version ID:    {info.version_id}")
            print("  " + "-" * 40)

    # Все версии объектов в бакете с версионированием
    print("\n=== Версии объектов в 'documents' ===")
    for v in client.list_objects("documents", recursive=True, include_version=True):
        kind = "delete marker" if v.is_delete_marker else "версия"
        latest = "текущая" if v.is_latest == "true" else "старая"
        print(f"  {v.object_name}: {kind}, {latest}, id={v.version_id}")

except S3Error as err:
    print("Ошибка Minio:", err)