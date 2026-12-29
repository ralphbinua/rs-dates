from decimal import Decimal
from rest_framework import serializers
from .models import Restaurant, Visit

class RestaurantSerializer(serializers.ModelSerializer):
    dishes = serializers.SerializerMethodField()
    score = serializers.SerializerMethodField()
    visit_count = serializers.SerializerMethodField()

    class Meta:
        model = Restaurant
        fields = ["id", "name", "come_back", "notes", "score", "visit_count", "dishes"]

    def get_dishes(self, obj):
                return [
            {
                "name": d.name,
                "ordered_by": d.ordered_by,
                "ratings": {r.member.name: float(r.score) for r in d.ratings.all()},
            }
            for d in obj.dishes.all()
        ]

    def get_score(self, obj):
        by_member = {}
        for d in obj.dishes.all():
            for r in d.ratings.all():
                by_member.setdefault(r.member_id, []).append(float(r.score))
        averages = [sum(v) / len(v) for v in by_member.values()]
        return round(sum(averages) / len(averages), 2) if averages else None

    def get_visit_count(self, obj):
        return obj.past_visits + len(obj.visits.all())

class RatingInput(serializers.Serializer):
    dish = serializers.CharField(max_length=100)
    member = serializers.ChoiceField(choices=["Ralph", "Simone"])
    score = serializers.DecimalField(
        max_digits=3, decimal_places=1, min_value=Decimal("1"), max_value=Decimal("10")
    )

class VisitSerializer(serializers.ModelSerializer):
    class Meta:
        model = Visit
        fields = ["id", "visited_on"]