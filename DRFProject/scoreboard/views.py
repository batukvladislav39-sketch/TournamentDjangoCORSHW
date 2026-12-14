from django.db.models import Count, F, Prefetch, Q
from django.utils import timezone
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action, api_view, renderer_classes
from rest_framework.filters import SearchFilter
from rest_framework.renderers import JSONRenderer
from rest_framework.response import Response
from rest_framework.reverse import reverse

from .filters import MatchFilter, StableOrderingFilter
from .models import Event, Match, Tournament
from .pagination import MatchPagination
from .renderers import ScoreboardCSVRenderer
from .serializers import (
    EventSerializer, MatchDetailSerializer, MatchSerializer, TournamentSerializer,
)

POLL_MIN_SECONDS, POLL_MAX_SECONDS = 5, 300

# scheduled → live → finished, інших переходів немає
ALLOWED_TRANSITIONS = {
    (Match.Status.SCHEDULED, Match.Status.LIVE),
    (Match.Status.LIVE, Match.Status.FINISHED),
}


def match_queryset():
    """Єдиний queryset матчів: його використовують і ViewSet, і табло.

    Рахунок рахує база. annotate() скасовує Meta.ordering, тому порядок
    задається явно: без order_by() рядки йшли б так, як їх віддасть база.
    """
    return (
        Match.objects.select_related("tournament", "home", "away")
        .annotate(
            home_goals=Count("events", filter=Q(events__kind="goal", events__team=F("home"))),
            away_goals=Count("events", filter=Q(events__kind="goal", events__team=F("away"))),
        )
        .order_by("starts_at", "id")
    )


class TournamentViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Tournament.objects.annotate(matches_count=Count("matches")).order_by("starts_on", "id")
    serializer_class = TournamentSerializer
    lookup_field = "slug"


class MatchViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.DestroyModelMixin,
    viewsets.GenericViewSet,
):
    # Немає UpdateModelMixin → PUT дає 405. PATCH — власний partial_update нижче.
    pagination_class = MatchPagination
    filter_backends = [DjangoFilterBackend, SearchFilter, StableOrderingFilter]
    filterset_class = MatchFilter
    search_fields = ["home__name", "away__name"]
    ordering_fields = ["starts_at", "status"]
    ordering = ["starts_at", "id"]

    def get_queryset(self):
        queryset = match_queryset()
        if self.action == "retrieve":
            # вкладені події: один додатковий запит замість запиту на кожну подію
            queryset = queryset.prefetch_related(
                Prefetch("events", queryset=Event.objects.select_related("team").order_by("minute", "id"))
            )
        return queryset

    def get_serializer_class(self):
        # у деталях більше полів, ніж у списку, — тому два серіалізатори
        if self.action == "retrieve":
            return MatchDetailSerializer
        return MatchSerializer

    def filter_queryset(self, queryset):
        # фільтри, пошук і сортування потрібні лише списку; get_object() для
        # деталей їх не застосовує
        if self.action == "list":
            return super().filter_queryset(queryset)
        return queryset

    def _fresh(self, pk):
        """Матч з анотаціями: щойно збережений об'єкт рахунку ще не має."""
        return self.get_queryset().get(pk=pk)

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        match = serializer.save()
        data = self.get_serializer(self._fresh(match.pk)).data
        # Location DRF сам не ставить: у серіалізаторі списку немає поля url,
        # бо набір полів списку зафіксований контрактом
        location = reverse("match-detail", args=[match.pk], request=request)
        return Response(data, status=status.HTTP_201_CREATED, headers={"Location": location})

    def partial_update(self, request, *args, **kwargs):
        match = self.get_object()  # 404
        serializer = self.get_serializer(match, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)  # 400

        new_status = serializer.validated_data.get("status")
        if (
            new_status is not None
            and new_status != match.status
            and (match.status, new_status) not in ALLOWED_TRANSITIONS
        ):
            return Response(
                {
                    "detail": f"Перехід {match.status} → {new_status} неможливий.",
                    "code": "invalid_status_transition",
                },
                status=status.HTTP_409_CONFLICT,
            )

        serializer.save()
        return Response(self.get_serializer(self._fresh(match.pk)).data)

    def destroy(self, request, *args, **kwargs):
        match = self.get_object()
        if match.status != Match.Status.SCHEDULED:
            return Response(
                {"detail": "Матч уже почався, видалити його не можна.", "code": "match_started"},
                status=status.HTTP_409_CONFLICT,
            )
        match.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=True, methods=["get", "post"], url_path="events", pagination_class=None)
    def events(self, request, pk=None):
        match = self.get_object()  # 404 — перша перевірка

        if request.method == "GET":
            events = match.events.select_related("team").order_by("minute", "id")
            return Response(EventSerializer(events, many=True).data)  # голий масив

        if match.status != Match.Status.LIVE:  # 409 — друга, до валідації тіла
            return Response(
                {"detail": "Події можна додавати лише до матчу, що триває.", "code": "match_not_live"},
                status=status.HTTP_409_CONFLICT,
            )
        serializer = EventSerializer(data=request.data, context={"match": match})
        serializer.is_valid(raise_exception=True)  # 400 — остання
        serializer.save(match=match)
        return Response(serializer.data, status=status.HTTP_201_CREATED)


def poll_after_seconds(live_count):
    if live_count:
        return POLL_MIN_SECONDS
    next_start = (
        Match.objects.filter(status=Match.Status.SCHEDULED, starts_at__gt=timezone.now())
        .order_by("starts_at")
        .values_list("starts_at", flat=True)
        .first()
    )
    if next_start is None:
        return POLL_MAX_SECONDS
    seconds = int((next_start - timezone.now()).total_seconds())
    return max(POLL_MIN_SECONDS, min(POLL_MAX_SECONDS, seconds))


@api_view(["GET"])
@renderer_classes([JSONRenderer, ScoreboardCSVRenderer])
def scoreboard(request):
    """Табло: матчі, що тривають. Зведений звіт, тому @api_view, а не ViewSet."""
    matches = match_queryset().filter(status=Match.Status.LIVE)
    data = MatchSerializer(matches, many=True).data

    response = Response(data)
    # Заголовок, а не поле: це вказівка клієнтові, як користуватись API.
    # Власний (X-), бо стандартного з таким змістом немає; JS із іншого
    # origin побачить його лише завдяки CORS_EXPOSE_HEADERS.
    response["X-Poll-After"] = str(poll_after_seconds(len(data)))
    return response
