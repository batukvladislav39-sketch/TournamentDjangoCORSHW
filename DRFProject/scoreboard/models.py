from django.core.validators import MaxValueValidator
from django.db import models
from django.db.models import F, Q


class Tournament(models.Model):
    name = models.CharField("назва", max_length=120)
    slug = models.SlugField("слаг", unique=True)
    starts_on = models.DateField("початок")

    class Meta:
        ordering = ["starts_on", "id"]

    def __str__(self):
        return self.name


class Team(models.Model):
    name = models.CharField("назва", max_length=80, unique=True)
    short_name = models.CharField("скорочення", max_length=10)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Match(models.Model):
    class Status(models.TextChoices):
        SCHEDULED = "scheduled", "Заплановано"
        LIVE = "live", "Триває"
        FINISHED = "finished", "Завершено"

    tournament = models.ForeignKey(Tournament, on_delete=models.CASCADE, related_name="matches")
    home = models.ForeignKey(Team, on_delete=models.PROTECT, related_name="home_matches")
    away = models.ForeignKey(Team, on_delete=models.PROTECT, related_name="away_matches")
    starts_at = models.DateTimeField("початок")
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.SCHEDULED)

    class Meta:
        ordering = ["starts_at", "id"]
        constraints = [
            models.CheckConstraint(condition=~Q(home=F("away")), name="match_home_ne_away"),
        ]

    def __str__(self):
        return f"{self.home} — {self.away}"


class Event(models.Model):
    class Kind(models.TextChoices):
        GOAL = "goal", "Гол"
        CARD = "card", "Картка"
        SUB = "sub", "Заміна"

    match = models.ForeignKey(Match, on_delete=models.CASCADE, related_name="events")
    team = models.ForeignKey(Team, on_delete=models.PROTECT, related_name="events")
    kind = models.CharField(max_length=10, choices=Kind.choices)
    minute = models.PositiveSmallIntegerField(validators=[MaxValueValidator(120)])
    player = models.CharField(max_length=80)

    class Meta:
        ordering = ["minute", "id"]

    def __str__(self):
        return f"{self.minute}' {self.kind} {self.player}"
