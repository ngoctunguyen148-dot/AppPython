import time
import requests

from django.core.management.base import BaseCommand
from django.db import IntegrityError, transaction

from library.models import Book, Category


class Command(BaseCommand):
    help = "Nhập sách từ Open Library"

    def add_arguments(self, parser):
        parser.add_argument(
            "--limit",
            type=int,
            default=20,
            help="Số sách tối đa cần nhập",
        )
        parser.add_argument(
            "--copies",
            type=int,
            default=5,
            help="Số bản mặc định cho mỗi đầu sách",
        )

    def handle(self, *args, **options):
        limit = options["limit"]
        copies = options["copies"]

        if limit < 1 or copies < 0:
            self.stderr.write(
                self.style.ERROR("--limit phải lớn hơn 0 và --copies không được âm.")
            )
            return

        queries = [
            "lập trình Python",
            "văn học Việt Nam",
            "lịch sử Việt Nam",
            "khoa học",
            "self help",
            "computer science",
            "classic literature",
            "fantasy novels",
            "psychology",
            "business management",
        ]

        imported = 0
        skipped = 0

        for query in queries:
            if imported >= limit:
                break

            remaining = limit - imported
            url = "https://openlibrary.org/search.json"

            try:
                response = requests.get(
                    url,
                    params={
                        "q": query,
                        "limit": min(100, remaining * 2),
                        "fields": (
                            "title,author_name,isbn,publisher,"
                            "first_publish_year,subject,key"
                        ),
                    },
                    timeout=30,
                    headers={"User-Agent": "MocThuLibrary/1.0"},
                )
                response.raise_for_status()
                data = response.json()
            except (requests.RequestException, ValueError) as exc:
                self.stderr.write(
                    self.style.WARNING(
                        f"Không truy vấn được '{query}': {exc}"
                    )
                )
                continue

            for item in data.get("docs", []):
                if imported >= limit:
                    break

                title = (item.get("title") or "").strip()
                authors = item.get("author_name") or []
                isbns = item.get("isbn") or []

                if not title or not authors or not isbns:
                    skipped += 1
                    continue

                isbn = next(
                    (
                        value.strip()
                        for value in isbns
                        if value.strip()
                        and len(value.strip()) <= 30
                        and value.strip().replace("-", "").isalnum()
                    ),
                    None,
                )

                if not isbn or Book.objects.filter(isbn=isbn).exists():
                    skipped += 1
                    continue

                author = ", ".join(authors[:3])[:150]
                publisher = (item.get("publisher") or [""])[0][:150]
                year = item.get("first_publish_year")
                if not isinstance(year, int) or year < 0:
                    year = None

                subjects = item.get("subject") or []
                category_name = (
                    subjects[0][:100] if subjects else "Chưa phân loại"
                )

                cover_url = ""
                work_key = item.get("key", "")
                if work_key.startswith("/works/"):
                    cover_url = (
                        "https://covers.openlibrary.org/b/olid/"
                        f"{work_key.split('/')[-1]}-M.jpg"
                    )

                try:
                    with transaction.atomic():
                        category, _ = Category.objects.get_or_create(
                            name=category_name
                        )

                        Book.objects.create(
                            title=title[:200],
                            author=author,
                            category=category,
                            isbn=isbn,
                            publisher=publisher,
                            published_year=year,
                            description="",
                            cover_url=cover_url,
                            total_copies=copies,
                            available_copies=copies,
                        )

                    imported += 1

                except IntegrityError:
                    skipped += 1

            time.sleep(1)

        self.stdout.write(
            self.style.SUCCESS(
                f"Hoàn tất. Đã nhập: {imported}; bỏ qua: {skipped}."
            )
        )
