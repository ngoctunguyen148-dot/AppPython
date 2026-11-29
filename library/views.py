from django.contrib.auth import get_user_model
from django.db.models import F
from django.views.decorators.http import require_POST
from datetime import timedelta
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required, user_passes_test
from django.db import transaction
from django.db.models import Q, Count
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from .forms import RegisterForm, BookForm, CategoryForm, BorrowForm
from .models import Book, Category, BorrowRecord, MemberProfile, Comment, OnlineBook, Chapter, ChapterPage, Payment
import uuid
from urllib.parse import urlencode
from django.conf import settings
import json
from decimal import Decimal
from django.conf import settings
from django.db import transaction
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt


def home(request):
    featured = Book.objects.select_related("category").all()[:6]
    categories = Category.objects.annotate(book_count=Count("books")).order_by("name")[:8]
    return render(request, "library/home.html", {"featured": featured, "categories": categories})


def book_list(request):
    books = Book.objects.select_related("category").all()
    query = request.GET.get("q", "").strip()
    category_id = request.GET.get("category", "")
    sort = request.GET.get("sort", "title")
    if query:
        books = books.filter(Q(title__icontains=query) | Q(author__icontains=query) | Q(isbn__icontains=query))
    if category_id.isdigit():
        books = books.filter(category_id=int(category_id))
    if sort == "newest":
        books = books.order_by("-created_at")
    else:
        books = books.order_by("title")
    return render(request, "library/book_list.html", {
        "books": books, "categories": Category.objects.all(),
        "query": query, "selected_category": category_id, "sort": sort,
    })


def book_detail(request, pk):
    book = get_object_or_404(
        Book.objects.select_related("category"),
        pk=pk
    )

    if request.method == "POST":
        if not request.user.is_authenticated:
            messages.warning(request, "Bạn cần đăng nhập để bình luận.")
            return redirect("login")

        profile = MemberProfile.objects.filter(user=request.user).first()

        if profile and profile.is_banned:
            messages.error(
                request,
                "Tài khoản của bạn đã bị khóa, không thể bình luận."
            )
            return redirect("book_detail", pk=pk)

        content = request.POST.get("content", "").strip()

        if content:
            Comment.objects.create(
                book=book,
                user=request.user,
                content=content
            )
            messages.success(request, "Đã gửi bình luận thành công.")
        else:
            messages.warning(request, "Bạn chưa nhập nội dung bình luận.")

        return redirect("book_detail", pk=pk)

    comments = book.comments.select_related("user").all()

    profile = (
        MemberProfile.objects.filter(user=request.user).first()
        if request.user.is_authenticated
        else None
    )

    can_manage_comments = (
        request.user.is_authenticated
        and profile is not None
        and profile.role == "LIBRARIAN"
    )

    return render(
        request,
        "library/book_detail.html",
        {
            "book": book,
            "comments": comments,
            "can_manage_comments": can_manage_comments,
        }
    )


def register(request):
    if request.user.is_authenticated:
        return redirect("home")
    form = RegisterForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()

        MemberProfile.objects.get_or_create(
            user=user,
            defaults={"role": "READER"}
        )
        login(request, user)
        messages.success(request, "Tạo tài khoản thành công. Chào mừng bạn đến với Mộc Thư!")
        return redirect("home")
    return render(request, "library/register.html", {"form": form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect("home")

    error = ""

    if request.method == "POST":
        username = request.POST.get("username", "").strip()
        password = request.POST.get("password", "")

        user = authenticate(
            request,
            username=username,
            password=password
        )

        if user:
            profile = MemberProfile.objects.filter(user=user).first()

            # Kiểm tra tài khoản có bị khóa không
            if profile and profile.is_banned:
                error = (
                    "Tài khoản của bạn đã bị khóa. "
                    f"Lý do: {profile.ban_reason or 'Vui lòng liên hệ thủ thư.'}"
                )
            else:
                login(request, user)
                messages.success(request, "Đăng nhập thành công.")

                next_url = request.GET.get("next", "")

                return redirect(
                    next_url
                    if next_url.startswith("/") and not next_url.startswith("//")
                    else "home"
                )
        else:
            error = "Tên đăng nhập hoặc mật khẩu chưa chính xác."

    return render(
        request,
        "library/login.html",
        {"error": error}
    )


@login_required
def logout_view(request):
    if request.method == "POST":
        logout(request)
        messages.info(request, "Bạn đã đăng xuất.")
    return redirect("home")


@login_required
@transaction.atomic
def borrow_book(request, pk):
    book = get_object_or_404(Book.objects.select_for_update(), pk=pk)

    if request.method != "POST":
        return redirect("book_detail", pk=pk)

    # Kiểm tra tài khoản bị khóa
    profile = MemberProfile.objects.filter(user=request.user).first()

    if profile and profile.is_banned:
        messages.error(
            request,
            f"Tài khoản đã bị khóa. Lý do: {profile.ban_reason or 'Vui lòng liên hệ thủ thư.'}"
        )
        return redirect("book_detail", pk=pk)

    if book.available_copies < 1:
        messages.error(request, "Sách hiện đã được mượn hết.")
        return redirect("book_detail", pk=pk)

    active_count = BorrowRecord.objects.filter(
        borrower=request.user,
        status="BORROWED"
    ).count()

    if active_count >= 5:
        messages.error(
            request,
            "Bạn đang có 5 phiếu mượn chưa trả. Vui lòng trả sách trước khi mượn thêm."
        )
        return redirect("my_loans")

    if BorrowRecord.objects.filter(
        borrower=request.user,
        book=book,
        status="BORROWED"
    ).exists():
        messages.warning(request, "Bạn đang mượn cuốn sách này.")
        return redirect("book_detail", pk=pk)

    due_date = timezone.localdate() + timedelta(days=14)

    BorrowRecord.objects.create(
        book=book,
        borrower=request.user,
        due_date=due_date
    )

    book.available_copies -= 1
    book.save(update_fields=["available_copies"])

    messages.success(
        request,
        f"Đã tạo phiếu mượn. Hạn trả: {due_date.strftime('%d/%m/%Y')}."
    )

    return redirect("my_loans")

@login_required
def my_loans(request):
    records = BorrowRecord.objects.filter(borrower=request.user).select_related("book", "book__category")
    return render(request, "library/my_loans.html", {"records": records})


@login_required
@transaction.atomic
def return_book(request, pk):
    record = get_object_or_404(BorrowRecord.objects.select_for_update().select_related("book"), pk=pk)
    if record.borrower_id != request.user.id and not request.user.is_staff:
        messages.error(request, "Bạn không có quyền trả phiếu mượn này.")
        return redirect("my_loans")
    if request.method == "POST" and record.status == "BORROWED":
        record.status = "RETURNED"
        record.returned_at = timezone.localdate()
        record.save(update_fields=["status", "returned_at"])
        book = Book.objects.select_for_update().get(pk=record.book_id)
        book.available_copies = min(book.total_copies, book.available_copies + 1)
        book.save(update_fields=["available_copies"])
        messages.success(request, "Đã ghi nhận trả sách.")
    return redirect("manage_loans" if request.user.is_staff else "my_loans")


def is_librarian(user):
    if not user.is_authenticated:
        return False

    if user.is_superuser:
        return True

    profile = MemberProfile.objects.filter(user=user).first()
    return profile is not None and profile.role == "LIBRARIAN" and not profile.is_banned


def staff_required(view_func):
    return login_required(
        user_passes_test(is_librarian)(view_func)
    )


@staff_required
def dashboard(request):
    today = timezone.localdate()
    records = BorrowRecord.objects.select_related("book", "borrower")
    overdue_records = records.filter(status="BORROWED", due_date__lt=today)
    monthly = []
    for offset in range(5, -1, -1):
        month_start = (today.replace(day=1) - timedelta(days=offset * 28)).replace(day=1)
        if month_start.month == 12:
            next_month = month_start.replace(year=month_start.year + 1, month=1)
        else:
            next_month = month_start.replace(month=month_start.month + 1)
        count = records.filter(
    borrowed_at__gte=month_start,
    borrowed_at__lt=next_month
).count()

    monthly.append({
        "label": month_start.strftime("T%m"),
        "count": count,
        "bar_height": max(count + 2, 3) * 10
    })
    return render(request, "library/dashboard.html", {
        "book_count": Book.objects.count(),
        "reader_count": records.values("borrower_id").distinct().count(),
        "loan_count": records.count(),
        "overdue_count": overdue_records.count(),
        "popular_books": Book.objects.annotate(loan_count=Count("borrow_records")).order_by("-loan_count")[:5],
        "monthly": monthly,
    })


@staff_required
def manage_books(request):
    query = request.GET.get("q", "").strip()
    books = Book.objects.select_related("category")
    if query:
        books = books.filter(Q(title__icontains=query) | Q(author__icontains=query) | Q(isbn__icontains=query))
    return render(request, "library/manage_books.html", {"books": books, "query": query})


@staff_required
def book_create(request):
    form = BookForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Đã thêm sách mới.")
        return redirect("manage_books")
    return render(request, "library/form_page.html", {"form": form, "page_title": "Thêm sách", "cancel_url": "manage_books"})


@staff_required
def book_edit(request, pk):
    book = get_object_or_404(Book, pk=pk)
    form = BookForm(request.POST or None, instance=book)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Đã cập nhật thông tin sách.")
        return redirect("manage_books")
    return render(request, "library/form_page.html", {"form": form, "page_title": "Sửa thông tin sách", "cancel_url": "manage_books"})


@staff_required
def book_delete(request, pk):
    book = get_object_or_404(Book, pk=pk)
    if request.method == "POST":
        if book.borrow_records.filter(status="BORROWED").exists():
            messages.error(request, "Không thể xóa sách đang có phiếu mượn chưa trả.")
        else:
            book.delete()
            messages.success(request, "Đã xóa sách.")
        return redirect("manage_books")
    return render(request, "library/confirm_delete.html", {"object": book, "cancel_url": "manage_books"})


@staff_required
def manage_categories(request):
    categories = Category.objects.annotate(book_count=Count("books"))
    return render(request, "library/manage_categories.html", {"categories": categories})


@staff_required
def category_create(request):
    form = CategoryForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Đã thêm thể loại.")
        return redirect("manage_categories")
    return render(request, "library/form_page.html", {"form": form, "page_title": "Thêm thể loại", "cancel_url": "manage_categories"})


@staff_required
def manage_loans(request):
    records = BorrowRecord.objects.select_related("book", "borrower").all()
    query = request.GET.get("q", "").strip()
    status = request.GET.get("status", "")
    if query:
        records = records.filter(Q(book__title__icontains=query) | Q(borrower__username__icontains=query) | Q(borrower__email__icontains=query))
    if status in ["BORROWED", "RETURNED", "OVERDUE"]:
        records = records.filter(status=status)
    today = timezone.localdate()
    return render(request, "library/manage_loans.html", {"records": records, "query": query, "selected_status": status, "today": today})

@staff_required
def manage_readers(request):
    User = get_user_model()
    today = timezone.localdate()

    readers = User.objects.filter(
    member_profile__role="READER"
)

    query = request.GET.get("q", "").strip()

    if query:
     readers = readers.filter(
        Q(username__icontains=query) |
        Q(email__icontains=query)
    )

     readers = readers.annotate(
        total_borrows=Count(
            "borrowrecord",
            distinct=True
        ),
        overdue_count=Count(
            "borrowrecord",
            filter=(
                Q(borrowrecord__due_date__lt=today) &
                (
                    Q(borrowrecord__status="BORROWED") |
                    Q(borrowrecord__status="OVERDUE") |
                    Q(borrowrecord__returned_at__gt=F("borrowrecord__due_date"))
                )
            ),
            distinct=True
        )
    ).select_related("member_profile").order_by("username")

    return render(
        request,
        "library/manage_readers.html",
        {"readers": readers}
    )


@staff_required
@require_POST
def toggle_reader_ban(request, pk):
    User = get_user_model()
    reader = get_object_or_404(User, pk=pk)

    if reader.id == request.user.id or reader.is_superuser:
        messages.error(request, "Không thể khóa tài khoản này.")
        return redirect("manage_readers")

    profile = get_object_or_404(
        MemberProfile,
        user=reader,
        role="READER"
    )

    action = request.POST.get("action")

    if action == "ban":
        reason = request.POST.get("reason", "").strip()

        if not reason:
            messages.error(request, "Vui lòng nhập lý do khóa tài khoản.")
        else:
            profile.is_banned = True
            profile.ban_reason = reason[:250]
            profile.save()
            messages.success(request, "Đã khóa tài khoản độc giả.")

    elif action == "unban":
        profile.is_banned = False
        profile.ban_reason = ""
        profile.save()
        messages.success(request, "Đã mở khóa tài khoản độc giả.")

    return redirect("manage_readers")

@login_required
def delete_comment(request, pk):
    if request.method != "POST":
        return redirect("home")

    profile = MemberProfile.objects.filter(user=request.user).first()

    if not profile or profile.role != "LIBRARIAN":
        messages.error(request, "Bạn không có quyền xóa bình luận.")
        return redirect("home")

    comment = get_object_or_404(Comment, pk=pk)
    book_pk = comment.book.pk

    comment.delete()

    messages.success(request, "Đã xóa bình luận thành công.")

    return redirect("book_detail", pk=book_pk)

def online_books(request, reading_type):
    books = OnlineBook.objects.filter(
        is_published=True,
        reading_type=reading_type
    ).select_related("book")

    return render(
        request,
        "library/online_books.html",
        {
            "books": books,
            "reading_type": reading_type,
        }
    )


def online_book_detail(request, pk):
    online_book = get_object_or_404(
        OnlineBook.objects.select_related("book"),
        pk=pk,
        is_published=True
    )

    chapters = online_book.chapters.filter(
        is_published=True
    )

    return render(
        request,
        "library/online_book_detail.html",
        {
            "online_book": online_book,
            "chapters": chapters,
        }
    )


def read_chapter(request, pk):
    chapter = get_object_or_404(
        Chapter.objects.select_related(
            "online_book__book"
        ),
        pk=pk,
        is_published=True,
        online_book__is_published=True
    )

    pages = chapter.pages.all().order_by("page_number")

    previous_chapter = Chapter.objects.filter(
        online_book=chapter.online_book,
        is_published=True,
        chapter_number__lt=chapter.chapter_number
    ).order_by("-chapter_number").first()

    next_chapter = Chapter.objects.filter(
        online_book=chapter.online_book,
        is_published=True,
        chapter_number__gt=chapter.chapter_number
    ).order_by("chapter_number").first()
    can_read_chapter = (
        chapter.price <= 0
        or (
            request.user.is_authenticated
            and Payment.objects.filter(
                user=request.user,
                chapter=chapter,
                status="PAID"
            ).exists()
        )
    )

    return render(
        request,
        "library/read_chapter.html",
        {
            "chapter": chapter,
            "pages": pages,
            "previous_chapter": previous_chapter,
            "next_chapter": next_chapter,
            "can_read_chapter": can_read_chapter,
        }
    )

def online_books(request, reading_type):
    books = OnlineBook.objects.filter(
        is_published=True,
        reading_type=reading_type
    ).select_related("book")

    return render(
        request,
        "library/online_books.html",
        {
            "books": books,
            "reading_type": reading_type,
        }
    )


def online_book_detail(request, pk):
    online_book = get_object_or_404(
        OnlineBook.objects.select_related("book"),
        pk=pk,
        is_published=True
    )

    chapters = online_book.chapters.filter(is_published=True)

    return render(
        request,
        "library/online_book_detail.html",
        {
            "online_book": online_book,
            "chapters": chapters,
        }
    )


def read_chapter(request, pk):
    chapter = get_object_or_404(
        Chapter.objects.select_related("online_book__book"),
        pk=pk,
        is_published=True,
        online_book__is_published=True
    )

    pages = chapter.pages.all()

    return render(
        request,
        "library/read_chapter.html",
        {
            "chapter": chapter,
            "pages": pages,
        }
    )

def create_payment_order(user, payment_type, amount, book=None, chapter=None):
    order_code = "MT" + uuid.uuid4().hex[:12].upper()

    return Payment.objects.create(
        user=user,
        payment_type=payment_type,
        book=book,
        chapter=chapter,
        amount=amount,
        order_code=order_code,
        transfer_content=order_code,
    )

def generate_payment_qr(payment):
    account_number = getattr(
        settings,
        "TPBANK_ACCOUNT_NUMBER",
        ""
    )

    account_name = getattr(
        settings,
        "TPBANK_ACCOUNT_NAME",
        "NGUYEN DO KHANH TRINH"
    )

    if not account_number:
        return ""

    params = urlencode({
        "amount": int(payment.amount),
        "addInfo": payment.transfer_content,
        "accountName": account_name,
    })

    return (
        f"https://img.vietqr.io/image/"
        f"TPB-{account_number}-compact2.png?{params}"
    )
@login_required
def payment_detail(request, pk):
    payment = get_object_or_404(
        Payment,
        pk=pk,
        user=request.user
    )

    qr_url = generate_payment_qr(payment)

    return render(
        request,
        "library/payment_detail.html",
        {
            "payment": payment,
            "qr_url": qr_url,
        }
    )
@login_required
@require_POST
def buy_book(request, pk):
    book = get_object_or_404(Book, pk=pk)

    if book.price <= 0:
        messages.error(request, "Sách này chưa được thiết lập giá bán.")
        return redirect("book_detail", pk=pk)

    payment = create_payment_order(
        user=request.user,
        payment_type="BOOK",
        amount=book.price,
        book=book,
    )

    return redirect("payment_detail", pk=payment.pk)

@login_required
@require_POST
def pay_chapter(request, pk):
    chapter = get_object_or_404(
        Chapter.objects.select_related("online_book"),
        pk=pk,
        is_published=True,
        online_book__is_published=True,
    )

    if chapter.price <= 0:
        messages.error(request, "Chương này đang miễn phí.")
        return redirect("read_chapter", pk=pk)

    already_paid = Payment.objects.filter(
        user=request.user,
        chapter=chapter,
        status="PAID",
    ).exists()

    if already_paid:
        return redirect("read_chapter", pk=pk)

    payment = create_payment_order(
        user=request.user,
        payment_type="CHAPTER",
        amount=chapter.price,
        chapter=chapter,
    )

    return redirect("payment_detail", pk=payment.pk)

@csrf_exempt
def sepay_webhook(request):
    if request.method != "POST":
        return JsonResponse(
            {"success": False, "message": "Method not allowed"},
            status=405
        )

    # Xác thực API Key do SePay gửi
    expected_key = getattr(settings, "SEPAY_WEBHOOK_API_KEY", "")
    received_key = request.headers.get("Authorization", "")

    if not expected_key or received_key != f"Apikey {expected_key}":
        return JsonResponse(
            {"success": False, "message": "Unauthorized"},
            status=401
        )

    try:
        data = json.loads(request.body)
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse(
            {"success": False, "message": "Invalid JSON"},
            status=400
        )

    # Chỉ xử lý giao dịch tiền vào
    if data.get("transferType") != "in":
        return JsonResponse({"success": True})

    transaction_id = data.get("id")
    transfer_content = str(data.get("content") or "")
    payment_code = str(data.get("code") or "")

    try:
        transfer_amount = Decimal(str(data.get("transferAmount")))
    except Exception:
        return JsonResponse(
            {"success": False, "message": "Invalid amount"},
            status=400
        )

    if not transaction_id:
        return JsonResponse(
            {"success": False, "message": "Missing transaction ID"},
            status=400
        )

    # Tìm đơn đang chờ có mã chuyển khoản khớp
    with transaction.atomic():
        payments = Payment.objects.select_for_update().filter(
            status="PENDING"
        )

        payment = next(
            (
                item for item in payments
                if item.transfer_content in transfer_content
                or item.transfer_content == payment_code
            ),
            None
        )

        if payment is not None:
            # Không xác nhận nếu số tiền không khớp
            if transfer_amount == payment.amount:
                payment.status = "PAID"
                payment.sepay_transaction_id = str(transaction_id)
                payment.paid_at = timezone.now()
                payment.save(
                    update_fields=[
                        "status",
                        "sepay_transaction_id",
                        "paid_at",
                    ]
                )

    return JsonResponse({"success": True})