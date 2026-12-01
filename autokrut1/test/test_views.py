from datetime import date

import pytest
from django.conf import settings
from django.contrib.auth.hashers import make_password
from django.contrib.messages import get_messages
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse

from autokrut1 import views
from autokrut1.models import (
    Brand,
    Car,
    CarListing,
    CarModel,
    Color,
    Favorite,
    FuelType,
    Gearbox,
    ListingStatus,
    Seller,
    UserProfile,
)


pytestmark = pytest.mark.django_db


def make_user(
    email="user@example.com",
    password="correct-pass",
    name="Тестовый Пользователь",
):
    return UserProfile.objects.create(
        full_name=name,
        email=email,
        phone="89001234567",
        password=make_password(password),
        registration_date=date.today(),
    )


def login_test_user(client, user):
    """Авторизует тестового пользователя через используемый проектом ключ сессии."""
    session = client.session
    session["user_id"] = user.pk
    session.save()

    # Передаём cookie этой сессии тестовому клиенту.
    client.cookies[settings.SESSION_COOKIE_NAME] = session.session_key


def make_listing(
    *,
    seller,
    brand_name="ВАЗ",
    model_name="ВАЗ-2114",
    status_name="Активно",
    description="Автомобиль в хорошем состоянии",
):
    brand = Brand.objects.create(name=brand_name)
    car_model = CarModel.objects.create(brand=brand, name=model_name)
    status, _ = ListingStatus.objects.get_or_create(name=status_name)

    car = Car.objects.create(
        model=car_model,
        year=2015,
        mileage=100_000,
        description=description,
    )

    return CarListing.objects.create(
        seller=seller,
        car=car,
        price="500000.00",
        publication_date=date.today(),
        status=status,
    )


def message_texts(response):
    return [
        str(message)
        for message in get_messages(response.wsgi_request)
    ]


# TC-001: регистрация продавца

def test_register_creates_user_and_seller(client):
    response = client.post(
        reverse("register"),
        {
            "full_name": "Иван Иванов",
            "email": "seller@example.com",
            "phone": "89001234567",
            "password": "strong-pass",
            "password2": "strong-pass",
            "is_seller": "on",
        },
    )

    user = UserProfile.objects.get(email="seller@example.com")

    assert response.status_code == 302
    assert response.url == reverse("login")
    assert Seller.objects.filter(user=user).exists()
    assert any(
        "Продавец" in text or "успешно" in text
        for text in message_texts(response)
    )


# TC-002: авторизация с правильным и неправильным паролем

def test_login_rejects_wrong_password_and_accepts_correct_password(client):
    make_user()

    wrong_response = client.post(
        reverse("login"),
        {
            "email": "user@example.com",
            "password": "wrong-pass",
        },
    )

    assert wrong_response.status_code == 200
    assert "Неверный email или пароль" in message_texts(wrong_response)
    assert "user_id" not in client.session

    correct_response = client.post(
        reverse("login"),
        {
            "email": "user@example.com",
            "password": "correct-pass",
        },
    )

    assert correct_response.status_code == 302
    assert client.session["user_id"] == UserProfile.objects.get(
        email="user@example.com"
    ).id


# TC-003: обычный пользователь не может добавить объявление

def test_non_seller_cannot_open_add_listing(client):
    user = make_user()
    login_test_user(client, user)

    response = client.get(reverse("add_listing"))

    assert response.status_code == 302
    assert response.url == reverse("index")
    assert any(
        "Только продавцы" in text
        for text in message_texts(response)
    )


# TC-004: список моделей фильтруется по марке

def test_load_models_returns_only_models_for_selected_brand(client):
    lada = Brand.objects.create(name="Лада")
    bmw = Brand.objects.create(name="BMW")

    lada_model = CarModel.objects.create(
        brand=lada,
        name="ВАЗ-2114",
    )
    CarModel.objects.create(
        brand=bmw,
        name="X5",
    )

    response = client.get(
        reverse("load_models"),
        {"brand_id": lada.id},
    )

    assert response.status_code == 200
    assert response.json() == {
        "models": [
            {
                "id": lada_model.id,
                "name": "ВАЗ-2114",
            }
        ]
    }


# TC-005: добавление автомобиля и нескольких фотографий

def test_seller_can_create_listing_with_multiple_photos(client, monkeypatch):
    user = make_user(email="seller@example.com")
    seller = Seller.objects.create(
        user=user,
        registration_date=date.today(),
    )

    brand = Brand.objects.create(name="Лада")
    car_model = CarModel.objects.create(
        brand=brand,
        name="ВАЗ-2114",
    )
    color = Color.objects.create(name="Красный")
    fuel_type = FuelType.objects.create(name="Бензин")
    gearbox = Gearbox.objects.create(name="Механика")

    # Подменяем форму, чтобы тест не зависел от её обязательных полей.
    class FakeCarListingForm:
        def __init__(self, data=None, files=None):
            self.cleaned_data = {
                "model": car_model,
                "year": 2015,
                "mileage": 100_000,
                "color": color,
                "fuel_type": fuel_type,
                "gearbox": gearbox,
                "description": "Тестовое описание",
                "price": "500000.00",
            }

        def is_valid(self):
            return True

    monkeypatch.setattr(views, "CarListingForm", FakeCarListingForm)
    login_test_user(client, user)

    photo_1 = SimpleUploadedFile(
        "car1.jpg",
        b"fake-image-data-1",
        content_type="image/jpeg",
    )
    photo_2 = SimpleUploadedFile(
        "car2.jpg",
        b"fake-image-data-2",
        content_type="image/jpeg",
    )

    response = client.post(
        reverse("add_listing"),
        data={"photos": [photo_1, photo_2]},
    )

    listing = CarListing.objects.get(seller=seller)
    photos = list(listing.car.photos.order_by("id"))

    assert response.status_code == 302
    assert response.url == reverse(
        "listing_detail",
        kwargs={"pk": listing.pk},
    )
    assert listing.status.name == "На модерации"
    assert len(photos) == 2
    assert photos[0].is_main is True
    assert photos[1].is_main is False


# TC-006: добавление и удаление объявления из избранного

def test_favorite_can_be_added_and_removed(client):
    user = make_user()
    seller_user = make_user(email="another@example.com")
    seller = Seller.objects.create(user=seller_user)
    listing = make_listing(seller=seller)

    login_test_user(client, user)

    toggle_url = reverse(
        "toggle_favorite",
        kwargs={"pk": listing.pk},
    )

    add_response = client.post(toggle_url)

    assert add_response.status_code == 302
    assert Favorite.objects.filter(
        user=user,
        listing=listing,
    ).exists()

    favorites_response = client.get(reverse("favorites"))

    assert favorites_response.status_code == 200
    assert listing in [
        favorite.listing
        for favorite in favorites_response.context["favorites"]
    ]

    remove_response = client.post(toggle_url)

    assert remove_response.status_code == 302
    assert not Favorite.objects.filter(
        user=user,
        listing=listing,
    ).exists()


# TC-007: поиск и фильтрация объявлений

def test_index_searches_by_text_and_filters_by_brand(client):
    seller_user = make_user(email="seller@example.com")
    seller = Seller.objects.create(user=seller_user)

    porsche = make_listing(
        seller=seller,
        brand_name="Porsche",
        model_name="Cayenne",
        description="Кроссовер",
    )
    lada = make_listing(
        seller=seller,
        brand_name="Лада",
        model_name="ВАЗ-2114",
        description="Автомобиль",
    )

    search_response = client.get(
        reverse("index"),
        {"q": "Porsche"},
    )
    search_ids = {
        listing.id
        for listing in search_response.context["listings"]
    }

    assert porsche.id in search_ids
    assert lada.id not in search_ids

    brand_id = lada.car.model.brand_id
    brand_response = client.get(
        reverse("index"),
        {"brand": brand_id},
    )
    brand_ids = {
        listing.id
        for listing in brand_response.context["listings"]
    }

    assert lada.id in brand_ids
    assert porsche.id not in brand_ids


# TC-008: профиль продавца

def test_profile_shows_seller_badge(client):
    seller_user = make_user(
        email="seller@example.com",
        name="Продавец Тестов",
    )
    Seller.objects.create(user=seller_user)

    login_test_user(client, seller_user)

    response = client.get(reverse("profile"))

    assert response.status_code == 200
    assert "Продавец".encode() in response.content
    assert seller_user.full_name.encode() in response.content


# TC-008: профиль обычного пользователя

def test_profile_shows_regular_user_message(client):
    user = make_user(
        email="regular@example.com",
        name="Обычный Пользователь",
    )
    login_test_user(client, user)

    response = client.get(reverse("profile"))
    page_text = response.content.decode("utf-8").lower()

    assert response.status_code == 200
    assert "Пользователь" in response.content.decode("utf-8")
    assert "зарегистрируйтесь как продавец" in page_text