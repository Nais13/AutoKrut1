from django.db import models


class Brand(models.Model):
    id = models.AutoField(primary_key=True, db_column="id")
    name = models.CharField(max_length=100, null=True, blank=True, db_column="название")

    class Meta:
        db_table = "марка"

    def __str__(self):
        return self.name or ""


class BodyType(models.Model):
    id = models.AutoField(primary_key=True, db_column="id")
    name = models.CharField(max_length=50, null=True, blank=True, db_column="название")

    class Meta:
        db_table = "тип_кузова"

    def __str__(self):
        return self.name or ""


class CarModel(models.Model):
    id = models.AutoField(primary_key=True, db_column="id")
    brand = models.ForeignKey(
        Brand,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        db_column="марка_id",
        related_name="models",
    )
    name = models.CharField(max_length=100, null=True, blank=True, db_column="название")
    body_type = models.ForeignKey(
        BodyType,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        db_column="тип_кузова_id",
        related_name="models",
    )

    class Meta:
        db_table = "модель"

    def __str__(self):
        return self.name or ""


class Color(models.Model):
    id = models.AutoField(primary_key=True, db_column="id")
    name = models.CharField(max_length=100, null=True, blank=True, db_column="название")

    class Meta:
        db_table = "цвет"

    def __str__(self):
        return self.name or ""


class FuelType(models.Model):
    id = models.AutoField(primary_key=True, db_column="id")
    name = models.CharField(max_length=50, null=True, blank=True, db_column="название")

    class Meta:
        db_table = "тип_топлива"

    def __str__(self):
        return self.name or ""


class Gearbox(models.Model):
    id = models.AutoField(primary_key=True, db_column="id")
    name = models.CharField(max_length=50, null=True, blank=True, db_column="название")

    class Meta:
        db_table = "коробка_передач"

    def __str__(self):
        return self.name or ""


class ListingStatus(models.Model):
    id = models.AutoField(primary_key=True, db_column="id")
    name = models.CharField(max_length=50, null=True, blank=True, db_column="название")

    class Meta:
        db_table = "статус_объявления"

    def __str__(self):
        return self.name or ""


class DealStatus(models.Model):
    id = models.AutoField(primary_key=True, db_column="id")
    name = models.CharField(max_length=50, null=True, blank=True, db_column="название")

    class Meta:
        db_table = "статус_сделки"

    def __str__(self):
        return self.name or ""


class Role(models.Model):
    id = models.AutoField(primary_key=True, db_column="id")
    name = models.CharField(max_length=50, null=True, blank=True, db_column="название")
    description = models.TextField(null=True, blank=True, db_column="описание")

    class Meta:
        db_table = "роль"

    def __str__(self):
        return self.name or ""


class UserProfile(models.Model):
    id = models.AutoField(primary_key=True, db_column="id")
    full_name = models.CharField(max_length=150, null=True, blank=True, db_column="фио")
    phone = models.CharField(max_length=11, null=True, blank=True, db_column="телефон")
    email = models.EmailField(
        max_length=150,
        unique=True,
        null=True,
        blank=True,
        db_column="email",
    )
    password = models.CharField(max_length=150, null=True, blank=True, db_column="пароль")
    registration_date = models.DateField(
        null=True,
        blank=True,
        db_column="дата_регистрации",
    )

    class Meta:
        db_table = "пользователь"

    def __str__(self):
        return self.full_name or ""


class Seller(models.Model):
    id = models.AutoField(primary_key=True, db_column="id")
    user = models.ForeignKey(
        UserProfile,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        db_column="пользователь_id",
        related_name="seller_profiles",
    )
    registration_date = models.DateField(
        null=True,
        blank=True,
        db_column="дата_регистрации",
    )

    class Meta:
        db_table = "продавец"

    def __str__(self):
        return f"Продавец {self.id}"


class Employee(models.Model):
    id = models.AutoField(primary_key=True, db_column="id")
    full_name = models.CharField(max_length=150, null=True, blank=True, db_column="фио")
    phone = models.CharField(max_length=11, null=True, blank=True, db_column="телефон")
    email = models.EmailField(
        max_length=150,
        unique=True,
        null=True,
        blank=True,
        db_column="email",
    )
    password = models.CharField(max_length=150, null=True, blank=True, db_column="пароль")
    registration_date = models.DateField(
        null=True,
        blank=True,
        db_column="дата_регистрации",
    )
    role = models.ForeignKey(
        Role,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        db_column="роль_id",
        related_name="employees",
    )

    class Meta:
        db_table = "сотрудники"

    def __str__(self):
        return self.full_name or ""


class Car(models.Model):
    id = models.AutoField(primary_key=True, db_column="id")
    model = models.ForeignKey(
        CarModel,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        db_column="модель_id",
        related_name="cars",
    )
    year = models.IntegerField(null=True, blank=True, db_column="год_выпуска")
    mileage = models.IntegerField(null=True, blank=True, db_column="пробег")
    color = models.ForeignKey(
        Color,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        db_column="цвет_id",
        related_name="cars",
    )
    fuel_type = models.ForeignKey(
        FuelType,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        db_column="тип_топлива_id",
        related_name="cars",
    )
    gearbox = models.ForeignKey(
        Gearbox,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        db_column="коробка_передач_id",
        related_name="cars",
    )
    description = models.CharField(
        max_length=255,
        null=True,
        blank=True,
        db_column="описание",
    )

    class Meta:
        db_table = "автомобиль"

    def __str__(self):
        return f"Автомобиль {self.id}"


class CarPhoto(models.Model):
    id = models.AutoField(primary_key=True, db_column="id")
    url = models.ImageField(
        upload_to="car_photos/",
        max_length=500,
        null=True,
        blank=True,
        db_column="ссылка",
    )
    is_main = models.BooleanField(null=True, blank=True, db_column="основное")
    car = models.ForeignKey(
        Car,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        db_column="автомобиль_id",
        related_name="photos",
    )

    class Meta:
        db_table = "фото_автомобиля"

    def __str__(self):
        return self.url.name if self.url else f"Фото {self.id}"


class CarListing(models.Model):
    id = models.AutoField(primary_key=True, db_column="id")
    seller = models.ForeignKey(
        Seller,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        db_column="продавец_id",
        related_name="listings",
    )
    car = models.ForeignKey(
        Car,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        db_column="автомобиль_id",
        related_name="listings",
    )
    price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
        db_column="цена",
    )
    publication_date = models.DateField(
        null=True,
        blank=True,
        db_column="дата_публикации",
    )
    status = models.ForeignKey(
        ListingStatus,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        db_column="статус_объявления_id",
        related_name="listings",
    )
    employee = models.ForeignKey(
        Employee,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        db_column="сотрудник_id",
        related_name="listings",
    )

    class Meta:
        db_table = "объявление_автомобиля"

    def __str__(self):
        return f"Объявление {self.id}"


class Favorite(models.Model):
    id = models.AutoField(primary_key=True, db_column="id")
    user = models.ForeignKey(
        UserProfile,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        db_column="пользователь_id",
        related_name="favorites",
    )
    listing = models.ForeignKey(
        CarListing,
        on_delete=models.DO_NOTHING,
        null=True,
        blank=True,
        db_column="объявление_автомобиля_id",
        related_name="favorites",
    )
    added_date = models.DateField(
        null=True,
        blank=True,
        db_column="дата_добавления",
    )

    class Meta:
        db_table = "избранное"

    def __str__(self):
        return f"Избранное {self.id}"


class Dialogue(models.Model):
    id = models.AutoField(primary_key=True, db_column="id")
    user = models.ForeignKey(
        UserProfile,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        db_column="пользователь_id",
        related_name="dialogues",
    )
    seller = models.ForeignKey(
        Seller,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        db_column="продавец_id",
        related_name="dialogues",
    )
    listing = models.ForeignKey(
        CarListing,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        db_column="объявление_автомобиля_id",
        related_name="dialogues",
    )
    start_date = models.DateField(
        null=True,
        blank=True,
        db_column="дата_начала_диалога",
    )

    class Meta:
        db_table = "диалог"

    def __str__(self):
        return f"Диалог {self.id}"


class Message(models.Model):
    id = models.AutoField(primary_key=True, db_column="id")
    dialogue = models.ForeignKey(
        Dialogue,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        db_column="диалог_id",
        related_name="messages",
    )
    text = models.CharField(max_length=255, null=True, blank=True, db_column="текст")
    sent_date = models.DateField(null=True, blank=True, db_column="дата_отправки")
    user = models.ForeignKey(
        UserProfile,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        db_column="пользователь_id",
        related_name="messages",
    )

    class Meta:
        db_table = "сообщение"

    def __str__(self):
        return f"Сообщение {self.id}"


class Deal(models.Model):
    id = models.AutoField(primary_key=True, db_column="id")
    user = models.ForeignKey(
        UserProfile,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        db_column="пользователь_id",
        related_name="deals",
    )
    listing = models.ForeignKey(
        CarListing,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        db_column="объявление_автомобиля_id",
        related_name="deals",
    )
    amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
        db_column="сумма",
    )
    deal_date = models.DateField(null=True, blank=True, db_column="дата_сделки")
    status = models.ForeignKey(
        DealStatus,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        db_column="статус_сделки_id",
        related_name="deals",
    )

    class Meta:
        db_table = "сделка"

    def __str__(self):
        return f"Сделка {self.id}"


class SellerReview(models.Model):
    id = models.AutoField(primary_key=True, db_column="id")
    rating = models.IntegerField(null=True, blank=True, db_column="оценка")
    comment = models.CharField(max_length=255, null=True, blank=True, db_column="комментарий")
    deal = models.ForeignKey(
        Deal,
        on_delete=models.DO_NOTHING,
        null=True,
        blank=True,
        db_column="сделка_id",
        related_name="seller_reviews",
    )

    class Meta:
        db_table = "отзыв_о_продавце"

    def __str__(self):
        return f"Отзыв {self.id}: {self.rating}"