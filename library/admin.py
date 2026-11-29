from django.contrib import admin
from .models import Book, Category, BorrowRecord, MemberProfile, OnlineBook,Chapter,ChapterPage, Payment

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name",)
    search_fields = ("name",)

@admin.register(Book)
class BookAdmin(admin.ModelAdmin):
    list_display = (
        "title", "author", "category", "isbn",
        "price","total_copies", "available_copies",
    )
    list_filter = ("category", "publisher")
    search_fields = ("title", "author", "isbn")
    list_per_page = 20

@admin.register(BorrowRecord)
class BorrowRecordAdmin(admin.ModelAdmin):
    list_display = (
        "book", "borrower", "borrowed_at",
        "due_date", "returned_at", "status",
    )
    list_filter = ("status", "borrowed_at", "due_date")
    search_fields = (
        "book__title", "borrower__username",
        "borrower__email",
    )
    date_hierarchy = "borrowed_at"

@admin.register(MemberProfile)
class MemberProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "role", "is_banned", "ban_reason")
    list_filter = ("role", "is_banned")
    search_fields = ("user__username", "user__email")
    list_per_page = 20
  
    
class ChapterInline(admin.StackedInline):
    model = Chapter
    extra = 0

    fields = (
        "chapter_number",
        "title",
        "price",
        "text_content",
        "is_published",
    )

    ordering = ("chapter_number",)

@admin.register(OnlineBook)
class OnlineBookAdmin(admin.ModelAdmin):
    list_display = (
        "book",
        "reading_type",
        "online_category",
        "is_published",
    )
    list_filter = (
        "reading_type",
        "online_category",
        "is_published",
    )
    search_fields = (
        "book__title",
        "book__author",
    )
    inlines = [ChapterInline]


class ChapterPageInline(admin.StackedInline):
    model = ChapterPage
    extra = 1

    fields = (
        "page_number",
        "image",
        "image_url",
    )

    ordering = ("page_number",)


@admin.register(Chapter)
class ChapterAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "online_book",
        "chapter_number",
        "price",
        "is_published",
    )
    list_filter = ("is_published",)
    search_fields = (
        "title",
        "online_book__book__title",
    )
    inlines = [ChapterPageInline]


@admin.register(ChapterPage)
class ChapterPageAdmin(admin.ModelAdmin):
    list_display = (
        "chapter",
        "page_number",
        "image_url",
    )
    search_fields = (
        "chapter__title",
        "chapter__online_book__book__title",
    )

@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = (
        "order_code",
        "user",
        "payment_type",
        "amount",
        "status",
        "created_at",
        "paid_at",
    )

    list_filter = (
        "status",
        "payment_type",
        "created_at",
    )

    search_fields = (
        "order_code",
        "transfer_content",
        "user__username",
        "sepay_transaction_id",
    )

    readonly_fields = (
        "order_code",
        "transfer_content",
        "sepay_transaction_id",
        "created_at",
        "paid_at",
    )

    ordering = ("-created_at",)