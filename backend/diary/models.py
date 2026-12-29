from django.db import models
from django.db.models import Q

class Member(models.Model):
    email = models.EmailField(unique=True)
    name = models.CharField(max_length=50)

class Restaurant(models.Model):
    class ComeBack(models.TextChoices):
        YES = "yes", "Yes!"
        MAYBE = "maybe", "Maybe"
        NO = "no", "No!"

    name = models.CharField(max_length=100, unique=True)
    come_back = models.CharField(max_length=5, choices=ComeBack.choices, blank=True)
    notes = models.TextField(blank=True)
    past_visits = models.PositiveIntegerField(default=0)

class Visit(models.Model):
    restaurant = models.ForeignKey(Restaurant, on_delete=models.CASCADE, related_name="visits")
    visited_on = models.DateField(null=True, blank=True)

class Dish(models.Model):
    restaurant = models.ForeignKey(Restaurant, on_delete=models.CASCADE, related_name="dishes")
    name = models.CharField(max_length=100)
    ordered_by = models.CharField(
        max_length=6,
        choices=[("ralph", "Ralph"), ("simone", "Simone"), ("shared", "Shared")],
        default="shared",
        db_default="shared",
    )

    class Meta:
        constraints = [models.UniqueConstraint(fields=["restaurant", "name"], name="unique_dish")]

class Rating(models.Model):
    dish = models.ForeignKey(Dish, on_delete=models.CASCADE, related_name="ratings")
    member = models.ForeignKey(Member, on_delete=models.CASCADE)
    score = models.DecimalField(max_digits=3, decimal_places=1)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["dish", "member"], name="one_rating_each"),
            models.CheckConstraint(condition=Q(score__gte=1, score__lte=10), name="score_1_to_10"),
        ]