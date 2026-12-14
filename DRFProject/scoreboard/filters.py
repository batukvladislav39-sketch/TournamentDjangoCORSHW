import django_filters
from django.db.models import Q
from rest_framework.filters import OrderingFilter

from .models import Match


class MatchFilter(django_filters.FilterSet):
    # ChoiceFilter, а не filterset_fields = ["status"]: невідоме значення
    # (?status=bogus) стає помилкою запиту (400), а не тихим порожнім списком.
    status = django_filters.ChoiceFilter(choices=Match.Status.choices)
    tournament = django_filters.NumberFilter(field_name="tournament_id")
    team = django_filters.NumberFilter(method="filter_team")

    class Meta:
        model = Match
        fields = []

    def filter_team(self, queryset, name, value):
        # матчі команди: і домашні, і виїзні
        return queryset.filter(Q(home_id=value) | Q(away_id=value))


class StableOrderingFilter(OrderingFilter):
    """OrderingFilter, що додає id другим ключем.

    Без цього матчі з однаковим starts_at можуть помінятись місцями між
    сторінками, бо порядок рівних рядків база не гарантує.
    """

    def get_ordering(self, request, queryset, view):
        ordering = super().get_ordering(request, queryset, view)
        if ordering and not {"id", "-id"} & set(ordering):
            ordering = [*ordering, "id"]
        return ordering
