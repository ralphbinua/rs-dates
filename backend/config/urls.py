from django.urls import path
from diary import views

urlpatterns = [
    path("api/restaurants/", views.RestaurantList.as_view()),
    path("api/restaurants/<int:pk>/", views.RestaurantDetail.as_view()),
    path("api/restaurants/<int:pk>/dishes/", views.add_dish),
    path("api/restaurants/<int:pk>/ratings/", views.add_rating),
    path("api/restaurants/<int:pk>/visits/", views.add_visit),
]