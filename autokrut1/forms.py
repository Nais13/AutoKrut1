from django import forms
from .models import CarModel, Color, FuelType, Gearbox, Brand


class MultipleFileInput(forms.FileInput):
    allow_multiple_selected = True


class MultipleFileField(forms.FileField):
    def __init__(self, *args, **kwargs):
        kwargs.setdefault("widget", MultipleFileInput(attrs={
            "class": "form-control",
            "multiple": True,
        }))
        super().__init__(*args, **kwargs)

    def clean(self, data, initial=None):
        single_clean = super().clean
        if isinstance(data, (list, tuple)):
            return [single_clean(d, initial) for d in data]
        return [single_clean(data, initial)] if data else []


class CarListingForm(forms.Form):
    brand = forms.ModelChoiceField(
        queryset=Brand.objects.all().order_by("name"),
        label="Марка",
        empty_label="Выберите марку",
        widget=forms.Select(attrs={"class": "form-control", "id": "id_brand"}),
    )
    model = forms.ModelChoiceField(
        queryset=CarModel.objects.all().order_by("name"),
        label="Модель",
        empty_label="Выберите модель",
        widget=forms.Select(attrs={"class": "form-control", "id": "id_model"}),
    )
    year = forms.IntegerField(
        label="Год выпуска",
        min_value=1900, max_value=2030,
        widget=forms.NumberInput(attrs={"class": "form-control", "placeholder": "2020"}),
    )
    mileage = forms.IntegerField(
        label="Пробег (км)",
        min_value=0,
        widget=forms.NumberInput(attrs={"class": "form-control", "placeholder": "50000"}),
    )
    color = forms.ModelChoiceField(
        queryset=Color.objects.all().order_by("name"),
        label="Цвет",
        empty_label="Выберите цвет",
        widget=forms.Select(attrs={"class": "form-control"}),
    )
    fuel_type = forms.ModelChoiceField(
        queryset=FuelType.objects.all().order_by("name"),
        label="Тип топлива",
        empty_label="Выберите тип топлива",
        widget=forms.Select(attrs={"class": "form-control"}),
    )
    gearbox = forms.ModelChoiceField(
        queryset=Gearbox.objects.all().order_by("name"),
        label="Коробка передач",
        empty_label="Выберите коробку передач",
        widget=forms.Select(attrs={"class": "form-control"}),
    )
    description = forms.CharField(
        label="Описание",
        required=False,
        widget=forms.Textarea(attrs={"class": "form-control", "rows": 4,
                                     "placeholder": "Расскажите об автомобиле..."}),
    )
    price = forms.DecimalField(
        label="Цена (₽)",
        max_digits=12, decimal_places=2,
        widget=forms.NumberInput(attrs={"class": "form-control", "placeholder": "1500000"}),
    )
    photos = MultipleFileField(
        label="Фотографии",
        required=False,
    )

    def clean(self):
        cleaned = super().clean()
        model = cleaned.get("model")
        brand = cleaned.get("brand")
        if model and brand and model.brand_id != brand.id:
            self.add_error("model", "Модель не принадлежит выбранной марке")
        return cleaned