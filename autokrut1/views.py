from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.db.models import Q, Sum, Avg, Count
from django.http import JsonResponse
from django.db import transaction
from django.contrib.auth.hashers import make_password, check_password
from django.views.decorators.http import require_POST

import datetime

from .models import (
    Brand, CarModel, Car, CarListing, CarPhoto,
    Favorite, UserProfile, ListingStatus, Seller, Deal,
    DealStatus, SellerReview, Dialogue, Message,
    Color, FuelType, Gearbox, Employee,
)
from .forms import CarListingForm


# ---------- helpers ----------
def get_current_user(request):
    """Пользователь из сессии."""
    user_id = request.session.get("user_id")
    if user_id:
        return UserProfile.objects.filter(id=user_id).first()
    return None


# ---------- auth ----------
def login_view(request):
    if request.method == "POST":
        email = request.POST.get("email", "").strip()
        password = request.POST.get("password", "")

        # Обычный пользователь
        user = UserProfile.objects.filter(email__iexact=email).first()
        if user and user.password and check_password(password, user.password):
            request.session.pop("employee_id", None)
            request.session["user_id"] = user.id
            messages.success(request, "Вы вошли в аккаунт")
            return redirect("index")

        # Администратор или модератор — запись из таблицы сотрудников
        employee = Employee.objects.select_related("role").filter(
            email__iexact=email
        ).first()

        if employee and employee.password and check_password(password, employee.password):
            role_name = (employee.role.name or "").lower() if employee.role else ""

            if "модератор" in role_name or "администратор" in role_name:
                request.session.pop("user_id", None)
                request.session["employee_id"] = employee.id
                messages.success(request, "Вы вошли в аккаунт сотрудника")
                return redirect("index")

        messages.error(request, "Неверный email или пароль")

    return render(request, "login.html")


def register_view(request):
    if request.method == "POST":
        full_name = request.POST.get("full_name", "").strip()
        email = request.POST.get("email", "").strip()
        phone = request.POST.get("phone", "").strip()
        password = request.POST.get("password", "")
        password2 = request.POST.get("password2", "")
        is_seller = request.POST.get("is_seller") == "on"  # Галочка "Я продавец"

        if password != password2:
            messages.error(request, "Пароли не совпадают")
        elif UserProfile.objects.filter(email=email).exists():
            messages.error(request, "Пользователь с таким email уже существует")
        elif not email or not password:
            messages.error(request, "Заполните email и пароль")
        else:
            last = UserProfile.objects.order_by("-id").first()
            new_id = (last.id + 1) if last else 1

            user = UserProfile.objects.create(
                id=new_id,
                full_name=full_name,
                email=email,
                phone=phone,
                password=make_password(password),
                registration_date=datetime.date.today(),
            )

            # Если выбрана роль "Продавец" — создаем профиль продавца
            if is_seller:
                Seller.objects.create(
                    user=user,
                    registration_date=datetime.date.today()
                )
                messages.success(request, "Вы успешно зарегистрированы как Продавец! Теперь войдите в аккаунт.")
            else:
                messages.success(request, "Регистрация успешна! Войдите в аккаунт.")

            return redirect("login")
    return render(request, "register.html")


def logout_view(request):
    request.session.flush()
    messages.info(request, "Вы вышли из аккаунта")
    return redirect("index")


# ---------- главная ----------
def index(request):
    employee = get_current_employee(request)

    qs = CarListing.objects.select_related(
        "car__model__brand",
        "car__color",
        "car__fuel_type",
        "car__gearbox",
        "seller__user",
        "status",
    )

    listings = qs.filter(
        status__name__icontains="активн"
    ).order_by("-publication_date")

    brand_id = request.GET.get("brand")
    model_id = request.GET.get("model")
    query = request.GET.get("q")

    if brand_id:
        listings = listings.filter(car__model__brand_id=brand_id)
    if model_id:
        listings = listings.filter(car__model_id=model_id)
    if query:
        listings = listings.filter(
            Q(car__model__brand__name__icontains=query)
            | Q(car__model__name__icontains=query)
            | Q(car__description__icontains=query)
        )

    user = get_current_user(request)
    favorite_ids = []

    if user:
        favorite_ids = list(
            Favorite.objects.filter(user=user).values_list("listing_id", flat=True)
        )

    return render(request, "index.html", {
        "listings": listings,
        "brands": Brand.objects.all().order_by("name"),
        "models": CarModel.objects.all().order_by("name"),
        "selected_brand": brand_id,
        "selected_model": model_id,
        "query": query or "",
        "favorite_ids": favorite_ids,
        "user": user,
        "employee_account": employee,
    })


# ---------- детальная ----------
def listing_detail(request, pk):
    listing = get_object_or_404(
        CarListing.objects.select_related(
            "car__model__brand",
            "car__color",
            "car__fuel_type",
            "car__gearbox",
            "seller__user",
            "status",
        ),
        pk=pk,
    )

    photos = listing.car.photos.all() if listing.car else []
    user = get_current_user(request)
    employee = get_current_employee(request)

    is_favorite = False
    if user and not employee:
        is_favorite = Favorite.objects.filter(
            user=user,
            listing=listing,
        ).exists()

    can_start_dialogue = (
        user is not None
        and employee is None
        and listing.seller is not None
        and listing.seller.user_id != user.id
        and listing.status is not None
        and listing.status.name == "Активно"
    )

    return render(request, "listing_detail.html", {
        "listing": listing,
        "photos": photos,
        "user": user,
        "employee_account": employee,
        "is_favorite": is_favorite,
        "can_start_dialogue": can_start_dialogue,
    })


# ---------- AJAX ----------
def load_models(request):
    brand_id = request.GET.get("brand_id")
    models = CarModel.objects.filter(brand_id=brand_id).order_by("name") if brand_id else CarModel.objects.none()
    return JsonResponse({"models": [{"id": m.id, "name": m.name} for m in models]})


# ---------- добавление ----------
def add_listing(request):
    # Сотрудникам нельзя создавать объявления
    if get_current_employee(request):
        messages.error(request, "Сотрудники не могут создавать объявления.")
        return redirect("index")

    user = get_current_user(request)
    if not user:
        messages.warning(request, "Войдите, чтобы добавлять объявления")
        return redirect("login")

    seller = Seller.objects.filter(user=user).first()
    if not seller:
        messages.error(request, "Только продавцы могут добавлять объявления.")
        return redirect("index")

    if request.method == "POST":
        form = CarListingForm(request.POST, request.FILES)
        if form.is_valid():
            car = Car.objects.create(
                model=form.cleaned_data["model"],
                year=form.cleaned_data["year"],
                mileage=form.cleaned_data["mileage"],
                color=form.cleaned_data["color"],
                fuel_type=form.cleaned_data["fuel_type"],
                gearbox=form.cleaned_data["gearbox"],
                description=form.cleaned_data["description"],
            )

            listing = CarListing.objects.create(
                seller=seller,
                car=car,
                price=form.cleaned_data["price"],
                publication_date=None,
                status=get_listing_status("На модерации"),
            )

            for i, img in enumerate(request.FILES.getlist("photos")):
                CarPhoto.objects.create(
                    car=car,
                    url=img,
                    is_main=(i == 0),
                )

            messages.success(request, "Объявление отправлено на модерацию.")
            return redirect("listing_detail", pk=listing.pk)
    else:
        form = CarListingForm()

    return render(request, "add_listing.html", {
        "form": form,
        "user": user,
    })


# ---------- избранное ----------
def toggle_favorite(request, pk):
    if get_current_employee(request):
        messages.error(request, "Сотрудники не могут пользоваться избранным.")
        return redirect("index")

    user = get_current_user(request)
    if not user:
        messages.warning(request, "Войдите, чтобы добавлять в избранное")
        return redirect("login")

    listing = get_object_or_404(CarListing, pk=pk)
    fav, created = Favorite.objects.get_or_create(
        user=user,
        listing=listing,
        defaults={"added_date": datetime.date.today()},
    )
    if created:
        messages.success(request, "Добавлено в избранное")
    else:
        fav.delete()
        messages.info(request, "Удалено из избранного")

    return redirect(request.META.get("HTTP_REFERER") or "index")


def favorites(request):
    if get_current_employee(request):
        messages.error(request, "Избранное доступно только пользователям.")
        return redirect("index")

    user = get_current_user(request)
    if not user:
        messages.warning(request, "Войдите, чтобы посмотреть избранное")
        return redirect("login")

    favs = Favorite.objects.filter(user=user).select_related(
        "listing__car__model__brand",
        "listing__car__color",
    )

    return render(request, "favorites.html", {
        "favorites": favs,
        "user": user,
        "employee_account": None,
    })


# ---------- профиль ----------
def profile(request):
    employee = get_current_employee(request)

    # Профиль администратора или модератора
    if employee and employee_can_moderate(employee):
        role_name = employee.role.name or ""
        is_admin = "администратор" in role_name.lower()

        sellers = list(
            Seller.objects
            .filter(user__isnull=False)
            .annotate(
                average_rating=Avg(
                    "listings__deals__seller_reviews__rating"
                ),
                reviews_count=Count(
                    "listings__deals__seller_reviews",
                    distinct=True,
                ),
            )
            .filter(reviews_count__gt=0)
            .select_related("user")
            .order_by("-average_rating", "-reviews_count")[:10]
        )

        seller_ids = [seller.id for seller in sellers]
        reviews_by_seller = {seller_id: [] for seller_id in seller_ids}

        reviews = (
            SellerReview.objects
            .filter(deal__listing__seller_id__in=seller_ids)
            .select_related("deal__listing", "deal__user")
            .order_by("-id")
        )

        for review in reviews:
            seller_id = review.deal.listing.seller_id
            reviews_by_seller[seller_id].append(review)

        top_sellers = [
            {
                "seller": seller,
                "average_rating": seller.average_rating,
                "reviews_count": seller.reviews_count,
                "reviews": reviews_by_seller[seller.id],
            }
            for seller in sellers
        ]

        context = {
            "user": employee,
            "my_listings": CarListing.objects.none(),
            "is_seller": False,
            "role_label": role_name,
            "is_employee": True,
            "is_admin": is_admin,
            "employee_account": employee,
            "top_sellers": top_sellers,
        }

        if is_admin:
            deal_stats = Deal.objects.aggregate(total_amount=Sum("amount"))
            context["deals_count"] = Deal.objects.count()
            context["deals_amount"] = deal_stats["total_amount"] or 0

        return render(request, "profile.html", context)

    # Профиль обычного пользователя или продавца
    user = get_current_user(request)
    if not user:
        messages.warning(request, "Войдите в личный кабинет")
        return redirect("login")

    is_seller = Seller.objects.filter(user=user).exists()

    my_listings = CarListing.objects.filter(
        seller__user=user
    ).select_related(
        "car__model__brand",
        "status",
    ).prefetch_related(
        "dialogues__user",
    ).order_by("-id")

    purchases = Deal.objects.filter(
        user=user
    ).select_related(
        "listing__car__model__brand",
        "listing__seller__user",
        "status",
    ).prefetch_related(
        "seller_reviews",
    ).order_by("-deal_date", "-id")

    return render(request, "profile.html", {
        "user": user,
        "my_listings": my_listings,
        "is_seller": is_seller,
        "role_label": "Продавец" if is_seller else "Пользователь",
        "is_employee": False,
        "is_admin": False,
        "employee_account": None,
        "purchases": purchases,
    })



def get_listing_status(name):
    status, _ = ListingStatus.objects.get_or_create(name=name)
    return status

def moderation_queue(request):
    employee = get_current_employee(request)

    if not employee_can_moderate(employee):
        messages.error(
            request,
            "Доступ разрешён только модератору или администратору."
        )
        return redirect("index")

    listings = CarListing.objects.filter(
        status__name="На модерации"
    ).select_related(
        "car__model__brand",
        "seller__user",
        "status",
    ).order_by("id")

    return render(request, "moderation_queue.html", {
        "user": employee,
        "employee_account": employee,
        "listings": listings,
    })


@require_POST
def moderate_listing(request, pk, action):
    employee = get_current_employee(request)

    if not employee_can_moderate(employee):
        messages.error(request, "Недостаточно прав.")
        return redirect("index")

    listing = get_object_or_404(CarListing, pk=pk)

    if action == "approve":
        listing.status = get_listing_status("Активно")
        listing.publication_date = datetime.date.today()
        messages.success(request, "Объявление опубликовано.")
    elif action == "reject":
        listing.status = get_listing_status("Отклонено")
        messages.info(request, "Объявление отклонено.")
    else:
        messages.error(request, "Неизвестное действие.")
        return redirect("moderation_queue")

    listing.save(update_fields=["status", "publication_date"])
    return redirect("moderation_queue")

def get_current_employee(request):
    employee_id = request.session.get("employee_id")
    if employee_id:
        return Employee.objects.select_related("role").filter(id=employee_id).first()
    return None


def employee_can_moderate(employee):
    if not employee or not employee.role or not employee.role.name:
        return False

    role_name = employee.role.name.lower()
    return "модератор" in role_name or "администратор" in role_name

@require_POST
def change_listing_status(request, pk, action):
    if get_current_employee(request):
        messages.error(request, "Сотрудники не могут менять статус объявления продавца.")
        return redirect("index")

    user = get_current_user(request)
    if not user:
        messages.warning(request, "Войдите в аккаунт.")
        return redirect("login")

    seller = Seller.objects.filter(user=user).first()
    if not seller:
        messages.error(request, "Изменять свои объявления может только продавец.")
        return redirect("index")

    listing = get_object_or_404(
        CarListing.objects.select_related("status"),
        pk=pk,
        seller=seller,
    )

    current_status = listing.status.name if listing.status else ""

    if action == "sold":
        if current_status != "Активно":
            messages.error(request, "Отметить проданным можно только активное объявление.")
            return redirect("profile")

        buyer_id = request.POST.get("buyer_id")
        if not buyer_id:
            messages.error(request, "Выберите покупателя из списка диалогов.")
            return redirect("profile")

        # Покупателем может стать только пользователь,
        # который начинал диалог по этому объявлению.
        dialogue = Dialogue.objects.filter(
            listing=listing,
            seller=seller,
            user_id=buyer_id,
        ).select_related("user").first()

        if not dialogue:
            messages.error(request, "Выбранный покупатель не найден среди диалогов.")
            return redirect("profile")

        if Deal.objects.filter(listing=listing).exists():
            messages.error(request, "Для этого объявления сделка уже создана.")
            return redirect("profile")

        with transaction.atomic():
            Deal.objects.create(
                user=dialogue.user,
                listing=listing,
                amount=listing.price,
                deal_date=datetime.date.today(),
                status=get_deal_status("Завершена"),
            )

            listing.status = get_listing_status("Продано")
            listing.save(update_fields=["status"])

        messages.success(
            request,
            "Объявление отмечено как проданное. Сделка создана, покупатель сможет оставить отзыв."
        )
        return redirect("profile")

def start_dialogue(request, pk):
    if request.method != "POST":
        return redirect("listing_detail", pk=pk)

    if get_current_employee(request):
        messages.error(request, "Сотрудники не могут начинать диалоги.")
        return redirect("index")

    user = get_current_user(request)
    if not user:
        messages.warning(request, "Войдите, чтобы написать продавцу.")
        return redirect("login")

    listing = get_object_or_404(
        CarListing.objects.select_related("seller", "status"),
        pk=pk,
    )

    if not listing.seller:
        messages.error(request, "У этого объявления не указан продавец.")
        return redirect("listing_detail", pk=pk)

    if listing.seller.user_id == user.id:
        messages.error(request, "Нельзя начать диалог с самим собой.")
        return redirect("listing_detail", pk=pk)

    if not listing.status or listing.status.name != "Активно":
        messages.error(request, "Написать можно только по активному объявлению.")
        return redirect("listing_detail", pk=pk)

    dialogue, _ = Dialogue.objects.get_or_create(
        user=user,
        seller=listing.seller,
        listing=listing,
        defaults={"start_date": datetime.date.today()},
    )

    return redirect("dialogue_detail", pk=dialogue.pk)


def dialogue_list(request):
    if get_current_employee(request):
        messages.error(request, "Диалоги доступны пользователям и продавцам.")
        return redirect("index")

    user = get_current_user(request)
    if not user:
        messages.warning(request, "Войдите, чтобы открыть диалоги.")
        return redirect("login")

    seller = Seller.objects.filter(user=user).first()

    participant_filter = Q(user=user)
    if seller:
        participant_filter |= Q(seller=seller)

    dialogues = Dialogue.objects.filter(
        participant_filter
    ).select_related(
        "user",
        "seller__user",
        "listing__car__model__brand",
    ).order_by("-id")

    return render(request, "dialogue_list.html", {
        "dialogues": dialogues,
        "user": user,
    })


def dialogue_detail(request, pk):
    if get_current_employee(request):
        messages.error(request, "Диалоги доступны пользователям и продавцам.")
        return redirect("index")

    user = get_current_user(request)
    if not user:
        messages.warning(request, "Войдите, чтобы открыть диалог.")
        return redirect("login")

    seller = Seller.objects.filter(user=user).first()
    dialogue = get_object_or_404(
        Dialogue.objects.select_related(
            "user",
            "seller__user",
            "listing__car__model__brand",
        ),
        pk=pk,
    )

    is_buyer = dialogue.user_id == user.id
    is_seller = seller is not None and dialogue.seller_id == seller.id

    if not is_buyer and not is_seller:
        messages.error(request, "У вас нет доступа к этому диалогу.")
        return redirect("dialogue_list")

    if request.method == "POST":
        text = request.POST.get("text", "").strip()

        if not text:
            messages.error(request, "Введите текст сообщения.")
        elif len(text) > 255:
            messages.error(request, "Сообщение не должно быть длиннее 255 символов.")
        else:
            # В поле Message.user сохраняется пользователь-покупатель.
            # Если сообщение отправляет продавец, это поле оставляем пустым.
            sender_user = user if is_buyer else None

            Message.objects.create(
                dialogue=dialogue,
                text=text,
                sent_date=datetime.date.today(),
                user=sender_user,
            )

            return redirect("dialogue_detail", pk=dialogue.pk)

    chat_messages = []
    for message in dialogue.messages.select_related("user").order_by("id"):
        from_buyer = message.user_id == dialogue.user_id

        if from_buyer:
            sender_name = dialogue.user.full_name or "Пользователь"
        else:
            sender_name = (
                dialogue.seller.user.full_name
                if dialogue.seller and dialogue.seller.user
                else "Продавец"
            )

        chat_messages.append({
            "message": message,
            "from_buyer": from_buyer,
            "sender_name": sender_name,
        })

    return render(request, "dialogue_detail.html", {
        "dialogue": dialogue,
        "chat_messages": chat_messages,
        "is_buyer": is_buyer,
        "is_seller": is_seller,
        "user": user,
    })

def get_deal_status(name):
    status, _ = DealStatus.objects.get_or_create(name=name)
    return status

@require_POST
def submit_seller_review(request, deal_id):
    if get_current_employee(request):
        messages.error(request, "Сотрудники не могут оставлять отзывы.")
        return redirect("index")

    user = get_current_user(request)
    if not user:
        messages.warning(request, "Войдите, чтобы оставить отзыв.")
        return redirect("login")

    deal = get_object_or_404(
        Deal.objects.select_related("user", "status"),
        pk=deal_id,
        user=user,
    )

    if not deal.status or deal.status.name != "Завершена":
        messages.error(request, "Отзыв можно оставить только по завершённой сделке.")
        return redirect("profile")

    if SellerReview.objects.filter(deal=deal).exists():
        messages.info(request, "Вы уже оставили отзыв по этой сделке.")
        return redirect("profile")

    try:
        rating = int(request.POST.get("rating", ""))
    except (TypeError, ValueError):
        messages.error(request, "Выберите оценку от 1 до 5.")
        return redirect("profile")

    if rating < 1 or rating > 5:
        messages.error(request, "Оценка должна быть от 1 до 5.")
        return redirect("profile")

    comment = request.POST.get("comment", "").strip()
    if len(comment) > 255:
        messages.error(request, "Комментарий не должен превышать 255 символов.")
        return redirect("profile")

    SellerReview.objects.create(
        deal=deal,
        rating=rating,
        comment=comment,
    )

    messages.success(request, "Спасибо! Ваш отзыв сохранён.")
    return redirect("profile")

