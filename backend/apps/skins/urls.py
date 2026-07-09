from django.urls import path

from . import views

urlpatterns = [
    path("skins/catalog/", views.SkinCatalogView.as_view(), name="skin-catalog"),
    path("skins/my-selections/", views.MySkinSelectionsView.as_view(), name="skin-my-selections"),
    path(
        "skins/my-selections/<str:weapon_classname>/",
        views.SetSkinSelectionView.as_view(),
        name="skin-set-selection",
    ),
    path("skins/loadout/<str:steam_id>/", views.LoadoutView.as_view(), name="skin-loadout"),
]
