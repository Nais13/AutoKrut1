from django.contrib import admin
from django.conf import settings
from django.conf.urls.static import static
from django.urls import path

from autokrut1 import views

urlpatterns = [
    path("admin/", admin.site.urls),
    path("login/", views.login_view, name="login"),
    path("register/", views.register_view, name="register"),
    path("logout/", views.logout_view, name="logout"),
    path("", views.index, name="index"),
    path("listing/<int:pk>/", views.listing_detail, name="listing_detail"),
    path("add/", views.add_listing, name="add_listing"),
    path("favorites/", views.favorites, name="favorites"),
    path("favorite/<int:pk>/toggle/", views.toggle_favorite, name="toggle_favorite"),
    path("profile/", views.profile, name="profile"),
    path("ajax/load-models/", views.load_models, name="load_models"),
    path("moderation/", views.moderation_queue, name="moderation_queue"),
    path("moderation/<int:pk>/<str:action>/", views.moderate_listing, name="moderate_listing",),
    path("listing/<int:pk>/dialogue/start/", views.start_dialogue, name="start_dialogue",),
    path("dialogues/", views.dialogue_list, name="dialogue_list",),
    path( "dialogues/<int:pk>/", views.dialogue_detail, name="dialogue_detail",),
    path("listing/<int:pk>/status/<str:action>/", views.change_listing_status, name="change_listing_status",),
    path("deals/<int:deal_id>/review/", views.submit_seller_review, name="submit_seller_review",),

]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)