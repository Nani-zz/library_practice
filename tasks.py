
import os
import json
import sqlite3
from pathlib import Path

import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from django.db import connection
from django.db.models import Value
from django.db.models.functions import Coalesce

from library.models import (
    AvailableTable,
    Book,
    BookCopy,
    BookSelection,
)


def main():

    print("\nКниг в общем каталоге:", Book.objects.count())

    print("\nДоступные таблицы:")

    tables = AvailableTable.objects.order_by(
        "table_schema", "table_name"
    ).values(
        "table_schema", "table_name", "table_type"
    )

    for table in tables:
        print(table)


    print("\nСтруктура таблиц books и copies:")

    with connection.cursor() as cursor:
        cursor.execute("""
            SELECT
                table_schema,
                table_name,
                column_name,
                data_type
            FROM information_schema.columns
            WHERE table_schema = 'library'
              AND table_name IN ('books', 'copies')
            ORDER BY table_name, ordinal_position
        """)

        for row in cursor.fetchall():
            print(row)

    print("\nПервые пять книг:")

    books = Book.objects.order_by("id").values(
        "id", "title", "author", "genre", "publication_year"
    )[:5]

    for book in books:
        print(book)

    print("\nПервые пять записей экземпляров:")

    copies = BookCopy.objects.order_by("book_id").values(
        "book_id", "total_copies", "available_copies"
    )[:5]

    for copy in copies:
        print(copy)


    print("\nСвязь книг с экземплярами:")

    linked_books = Book.objects.order_by("id").values(
        "id",
        "title",
        "bookcopy__book_id",
        "bookcopy__available_copies"
    )[:10]

    for book in linked_books:
        print(book)


    print("\nПолный каталог для выбора трёх книг:")

    for book in Book.objects.order_by("id").values("id", "title"):
        print(book)

    task1 = list(
        Book.objects
        .filter(author="Толстой")
        .order_by("id")
        .values("id", "title")
    )

    print("\n1. Книги Толстого:")
    print(task1)


    task2 = list(
        Book.objects
        .order_by("-publication_year", "id")
        .values("id", "title", "publication_year")[:5]
    )

    print("\n2. Пять самых поздних книг:")
    print(task2)


    task3 = list(
        Book.objects
        .filter(genre__iexact="повесть")
        .annotate(
            available_copies=Coalesce(
                "bookcopy__available_copies",
                Value(0)
            )
        )
        .order_by("id")
        .values("id", "title", "available_copies")
    )

    print("\n3. Наличие повестей:")
    print(task3)


    task4 = Book.objects.filter(
        publication_year__gte=1850
    ).count()

    print("\n4. Количество книг с 1850 года:")
    print(task4)

    print("\nДобавление книг в личную подборку...")

    task5_path = Path(__file__).with_name("task5.txt")
    task5_sql = task5_path.read_text(encoding="utf-8").strip()

    if "INSERT INTO BOOK_SELECTION" not in task5_sql.upper():
        raise ValueError(
            "Проверь task5.txt: в нём должен быть INSERT INTO book_selection"
        )

    with connection.cursor() as cursor:
        cursor.execute(task5_sql)

    task5 = list(
        BookSelection.objects
        .order_by("book_id")
        .values_list("book_id", flat=True)
    )

    print("Книги в личной подборке:", task5)


    results = {
        1: task1,
        2: task2,
        3: task3,
        4: task4,
        5: task5,
    }

    db_path = Path(__file__).with_name("results.sqlite3")

    with sqlite3.connect(db_path) as conn:

        conn.execute("""
            CREATE TABLE IF NOT EXISTS results (
                task_no INTEGER PRIMARY KEY,
                result_json TEXT NOT NULL
            )
        """)

        for task_no, result in results.items():

            conn.execute("""
                INSERT INTO results (task_no, result_json)
                VALUES (?, ?)
                ON CONFLICT(task_no)
                DO UPDATE SET result_json = excluded.result_json
            """, (
                task_no,
                json.dumps(result, ensure_ascii=False)
            ))

    print("\nПроверка локальной SQLite-базы:")

    with sqlite3.connect(db_path) as conn:

        saved = conn.execute("""
            SELECT task_no, result_json
            FROM results
            ORDER BY task_no
        """).fetchall()

        for row in saved:
            print(row)

    print("\nВсе пять результатов сохранены!")
    print("Файл базы данных:", db_path)


if __name__ == "__main__":
    main()
