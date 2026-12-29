from django.shortcuts import get_object_or_404
from rest_framework import generics
from rest_framework.decorators import api_view
from rest_framework.response import Response
from .models import Dish, Member, Rating, Restaurant
from .serializers import RatingInput, RestaurantSerializer, VisitSerializer

restaurants = Restaurant.objects.prefetch_related("dishes__ratings__member", "visits").order_by("name")

class RestaurantList(generics.ListCreateAPIView):
    queryset = restaurants
    serializer_class = RestaurantSerializer

class RestaurantDetail(generics.RetrieveUpdateAPIView):
    queryset = restaurants
    serializer_class = RestaurantSerializer

@api_view(["POST"])
def add_rating(request, pk):
    restaurant = get_object_or_404(Restaurant, pk=pk)
    data = RatingInput(data=request.data)
    data.is_valid(raise_exception=True)
    v = data.validated_data
    member = get_object_or_404(Member, name=v["member"])
    dish, _ = Dish.objects.get_or_create(restaurant=restaurant, name=v["dish"])
    Rating.objects.update_or_create(dish=dish, member=member, defaults={"score": v["score"]})
    return Response({"saved": True}, status=201)

@api_view(["POST"])
def add_visit(request, pk):
    restaurant = get_object_or_404(Restaurant, pk=pk)
    data = VisitSerializer(data=request.data)
    data.is_valid(raise_exception=True)
    data.save(restaurant=restaurant)
    return Response(data.data, status=201)

@api_view(["POST"])
def add_dish(request, pk):
    restaurant = get_object_or_404(Restaurant, pk=pk)
    name = str(request.data.get("name", "")).strip()
    ordered_by = request.data.get("ordered_by")
    if not name or len(name) > 100:
        return Response({"error": "Enter a food name (up to 100 characters)."}, status=400)
    if ordered_by not in ("ralph", "simone", "shared"):
        return Response({"error": "Choose Ralph, Simone or Shared."}, status=400)
    if restaurant.dishes.filter(name__iexact=name).exists():
        return Response({"error": "That food is already in the list."}, status=400)
    Dish.objects.create(restaurant=restaurant, name=name, ordered_by=ordered_by)
    return Response({"name": name, "ordered_by": ordered_by}, status=201)