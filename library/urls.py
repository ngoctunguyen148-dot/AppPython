from django.urls import path
from . import views

urlpatterns = [
    path(
    "quan-tri/doc-gia/",
    views.manage_readers,
    name="manage_readers"
    ),
    path(
    "quan-tri/doc-gia/<int:pk>/khoa/",
    views.toggle_reader_ban,
    name="toggle_reader_ban"
    ),
    path(
        "binh-luan/<int:pk>/xoa/",
        views.delete_comment,
        name="delete_comment"
    ),
    path("", views.home, name="home"),
        # Đọc sách online
    path("doc-online/", views.online_books, name="online_books"),
    path(
        "doc-online/sach-hinh/",
        views.online_books,
        {"reading_type": "IMAGE"},
        name="online_image_books"
    ),
    path(
        "doc-online/sach-chu/",
        views.online_books,
        {"reading_type": "TEXT"},
        name="online_text_books"
    ),
    path(
        "sach/<int:pk>/mua/",
        views.buy_book,
        name="buy_book"
    ),
    path("doc-online/<int:pk>/", views.online_book_detail, name="online_book_detail"),
    path("doc-online/chuong/<int:pk>/", views.read_chapter, name="read_chapter"),
    path(
        "doc-online/sach-hinh/",
        views.online_books,
        {"reading_type": "IMAGE"},
        name="online_image_books"
    ),
    path(
        "doc-online/sach-chu/",
        views.online_books,
        {"reading_type": "TEXT"},
        name="online_text_books"
    ),
    path(
        "doc-online/<int:pk>/",
        views.online_book_detail,
        name="online_book_detail"
    ),
    path(
        "doc-online/chuong/<int:pk>/",
        views.read_chapter,
        name="read_chapter"
    ),

    path(
    "thanh-toan/<int:pk>/",
    views.payment_detail,
    name="payment_detail"
    ),
    path(
        "sach/<int:pk>/mua/",
        views.buy_book,
        name="buy_book"
    ),
    path(
        "chuong/<int:pk>/thanh-toan/",
        views.pay_chapter,
        name="pay_chapter"
    ),
    path(
        "webhook/sepay/",
        views.sepay_webhook,
        name="sepay_webhook"
    ),
    path("sach/", views.book_list, name="book_list"),
    path("sach/<int:pk>/", views.book_detail, name="book_detail"),
    path("dang-ky/", views.register, name="register"),
    path("dang-nhap/", views.login_view, name="login"),
    path("dang-xuat/", views.logout_view, name="logout"),
    path("sach/<int:pk>/muon/", views.borrow_book, name="borrow_book"),
    path("muon-sach-cua-toi/", views.my_loans, name="my_loans"),
    path("tra-sach/<int:pk>/", views.return_book, name="return_book"),
    path("quan-tri/", views.dashboard, name="dashboard"),
    path("quan-tri/sach/", views.manage_books, name="manage_books"),
    path("quan-tri/sach/them/", views.book_create, name="book_create"),
    path("quan-tri/sach/<int:pk>/sua/", views.book_edit, name="book_edit"),
    path("quan-tri/sach/<int:pk>/xoa/", views.book_delete, name="book_delete"),
    path("quan-tri/the-loai/", views.manage_categories, name="manage_categories"),
    path("quan-tri/the-loai/them/", views.category_create, name="category_create"),
    path("quan-tri/muon-tra/", views.manage_loans, name="manage_loans"),
]
