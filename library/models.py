from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone


class Category(models.Model):
    name = models.CharField("Tên thể loại", max_length=100, unique=True)
    description = models.TextField("Mô tả", blank=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "Thể loại"
        verbose_name_plural = "Thể loại"

    def __str__(self):
        return self.name


class Book(models.Model):
    price = models.DecimalField(
        "Giá bán (VNĐ)",
        max_digits=12,
        decimal_places=0,
        default=0,
        validators=[MinValueValidator(0)]
    )
    title = models.CharField("Tên sách", max_length=200)
    author = models.CharField("Tác giả", max_length=150)
    category = models.ForeignKey(
        Category, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="books", verbose_name="Thể loại"
    )
    isbn = models.CharField("ISBN / Mã sách", max_length=30, unique=True)
    publisher = models.CharField("Nhà xuất bản", max_length=150, blank=True)
    published_year = models.PositiveIntegerField("Năm xuất bản", null=True, blank=True)
    description = models.TextField("Mô tả", blank=True)
    cover_url = models.URLField("Đường dẫn ảnh bìa", blank=True)
    total_copies = models.PositiveIntegerField("Tổng số bản", default=1, validators=[MinValueValidator(0)])
    available_copies = models.PositiveIntegerField("Số bản còn", default=1, validators=[MinValueValidator(0)])
    created_at = models.DateTimeField("Ngày tạo", auto_now_add=True)

    class Meta:
        ordering = ["title"]
        verbose_name = "Sách"
        verbose_name_plural = "Sách"

    def __str__(self):
        return f"{self.title} - {self.author}"

    @property
    def is_available(self):
        return self.available_copies > 0


class BorrowRecord(models.Model):
    STATUS_CHOICES = [
        ("BORROWED", "Đang mượn"),
        ("RETURNED", "Đã trả"),
        ("OVERDUE", "Quá hạn"),
    ]
    book = models.ForeignKey(Book, on_delete=models.PROTECT, related_name="borrow_records", verbose_name="Sách")
    borrower = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="borrow_records", verbose_name="Độc giả")
    borrowed_at = models.DateField("Ngày mượn", default=timezone.localdate)
    due_date = models.DateField("Hạn trả")
    returned_at = models.DateField("Ngày trả", null=True, blank=True)
    status = models.CharField("Trạng thái", max_length=10, choices=STATUS_CHOICES, default="BORROWED")
    note = models.CharField("Ghi chú", max_length=250, blank=True)

    class Meta:
        ordering = ["-borrowed_at", "-id"]
        verbose_name = "Phiếu mượn"
        verbose_name_plural = "Phiếu mượn"

    def __str__(self):
        return f"{self.book.title} — {self.borrower.username}"

    @property
    def is_overdue(self):
        return self.status == "BORROWED" and self.due_date < timezone.localdate()

class MemberProfile(models.Model):
    ROLE_CHOICES = [
        ("READER", "Độc giả"),
        ("LIBRARIAN", "Thủ thư"),
    ]

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="member_profile",
        verbose_name="Tài khoản",
    )
    role = models.CharField(
        "Vai trò",
        max_length=10,
        choices=ROLE_CHOICES,
        default="READER",
    )
    is_banned = models.BooleanField(
        "Đã bị khóa",
        default=False,
    )
    ban_reason = models.CharField(
        "Lý do khóa",
        max_length=250,
        blank=True,
    )

    class Meta:
        verbose_name = "Hồ sơ thành viên"
        verbose_name_plural = "Hồ sơ thành viên"

    def __str__(self):
        return f"{self.user} - {self.get_role_display()}"
class Comment(models.Model):
    book = models.ForeignKey(
        Book,
        on_delete=models.CASCADE,
        related_name="comments",
        verbose_name="Sách"
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        verbose_name="Người bình luận"
    )
    content = models.TextField("Nội dung bình luận")
    created_at = models.DateTimeField("Thời gian", auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Bình luận"
        verbose_name_plural = "Bình luận"

    def __str__(self):
        return f"{self.user} - {self.book}"

class OnlineBook(models.Model):
    TYPE_CHOICES = [
        ("IMAGE", "Sách hình"),
        ("TEXT", "Sách chữ"),
    ]

    CATEGORY_CHOICES = [
        ("MANGA", "Manga"),
        ("MANHWA", "Manhwa"),
        ("MANHUA", "Manhua"),
        ("COMIC", "Comic"),
        ("NOVEL", "Tiểu thuyết"),
        ("STUDY", "Sách học tập"),
        ("RESEARCH", "Sách nghiên cứu"),
        ("OTHER", "Khác"),
    ]

    book = models.OneToOneField(
        Book,
        on_delete=models.CASCADE,
        related_name="online_content",
        verbose_name="Sách thư viện"
    )

    reading_type = models.CharField(
        "Loại đọc",
        max_length=10,
        choices=TYPE_CHOICES
    )

    online_category = models.CharField(
        "Phân loại đọc online",
        max_length=15,
        choices=CATEGORY_CHOICES
    )

    is_published = models.BooleanField(
        "Đang hiển thị",
        default=False
    )

    created_at = models.DateTimeField(
        "Ngày tạo",
        auto_now_add=True
    )

    class Meta:
        verbose_name = "Sách đọc online"
        verbose_name_plural = "Sách đọc online"

    def __str__(self):
        return self.book.title


class Chapter(models.Model):
    price = models.DecimalField(
        "Giá mở khóa (VNĐ)",
        max_digits=12,
        decimal_places=0,
        default=0,
        validators=[MinValueValidator(0)]
    )
    online_book = models.ForeignKey(
        OnlineBook,
        on_delete=models.CASCADE,
        related_name="chapters",
        verbose_name="Sách online"
    )

    title = models.CharField("Tên chương", max_length=200)
    chapter_number = models.PositiveIntegerField("Số chương", default=1)

    text_content = models.TextField(
        "Nội dung chữ",
        blank=True
    )

    is_published = models.BooleanField(
        "Đang hiển thị",
        default=False
    )

    created_at = models.DateTimeField(
        "Ngày tạo",
        auto_now_add=True
    )

    class Meta:
        ordering = ["chapter_number"]
        verbose_name = "Chương sách"
        verbose_name_plural = "Chương sách"

    def __str__(self):
        return f"{self.online_book.book.title} - {self.title}"


class ChapterPage(models.Model):
    chapter = models.ForeignKey(
        Chapter,
        on_delete=models.CASCADE,
        related_name="pages",
        verbose_name="Chương"
    )

    page_number = models.PositiveIntegerField("Số trang")

    image_url = models.URLField(
        "Đường dẫn ảnh trang",
        blank=True
    )
    
    image = models.ImageField(
        "Ảnh trang truyện",
        upload_to="chapter_pages/%Y/%m/",
        blank=True,
        null=True
    )

    class Meta:
        ordering = ["page_number"]
        verbose_name = "Trang truyện"
        verbose_name_plural = "Trang truyện"

    def __str__(self):
        return f"{self.chapter.title} - Trang {self.page_number}"

class Payment(models.Model):
    PAYMENT_TYPE_CHOICES = [
        ("BOOK", "Mua sách"),
        ("CHAPTER", "Mở khóa chương"),
    ]

    STATUS_CHOICES = [
        ("PENDING", "Chờ thanh toán"),
        ("PAID", "Đã thanh toán"),
        ("FAILED", "Thất bại"),
        ("EXPIRED", "Hết hạn"),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="payments",
        verbose_name="Người thanh toán"
    )

    payment_type = models.CharField(
        "Loại thanh toán",
        max_length=10,
        choices=PAYMENT_TYPE_CHOICES
    )

    book = models.ForeignKey(
        Book,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        verbose_name="Sách"
    )

    chapter = models.ForeignKey(
        Chapter,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        verbose_name="Chương truyện"
    )

    amount = models.DecimalField(
        "Số tiền",
        max_digits=12,
        decimal_places=0
    )

    order_code = models.CharField(
        "Mã đơn hàng",
        max_length=50,
        unique=True
    )

    transfer_content = models.CharField(
        "Nội dung chuyển khoản",
        max_length=100,
        unique=True
    )

    sepay_transaction_id = models.CharField(
        "Mã giao dịch SePay",
        max_length=100,
        unique=True,
        null=True,
        blank=True
    )

    status = models.CharField(
        "Trạng thái",
        max_length=10,
        choices=STATUS_CHOICES,
        default="PENDING"
    )

    created_at = models.DateTimeField(
        "Ngày tạo",
        auto_now_add=True
    )

    paid_at = models.DateTimeField(
        "Ngày thanh toán",
        null=True,
        blank=True
    )

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Thanh toán"
        verbose_name_plural = "Thanh toán"

    def __str__(self):
        return f"{self.order_code} - {self.get_status_display()}"