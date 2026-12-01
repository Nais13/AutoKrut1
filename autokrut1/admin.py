from django.contrib import admin
from .models import (
    Brand, BodyType, CarModel, Color, FuelType, Gearbox,
    ListingStatus, DealStatus, Role, UserProfile, Seller, Employee,
    Car, CarPhoto, CarListing, Favorite, Dialogue, Message, Deal, SellerReview
)

for model in [Brand, BodyType, CarModel, Color, FuelType, Gearbox,
              ListingStatus, DealStatus, Role, UserProfile, Seller, Employee,
              Car, CarPhoto, CarListing, Favorite, Dialogue, Message, Deal, SellerReview]:
    admin.site.register(model)