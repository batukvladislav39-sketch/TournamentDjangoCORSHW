import datetime

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from scoreboard.models import Event, Match, Team, Tournament

SLUG = "kubok-it21"
UTC = datetime.timezone.utc


class Command(BaseCommand):
    help = "Створює сидований турнір «Кубок ІТ-21»: по одному матчу в кожному стані."

    def add_arguments(self, parser):
        parser.add_argument(
            "--flush", action="store_true",
            help="Спершу видалити всі матчі, події, команди й турніри.",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        if options["flush"]:
            Event.objects.all().delete()
            Match.objects.all().delete()
            Team.objects.all().delete()
            Tournament.objects.all().delete()
            self.stdout.write("Базу очищено.")

        if Tournament.objects.filter(slug=SLUG).exists():
            self.stdout.write("Турнір уже створено, нічого не додано (--flush, щоб почати заново).")
            return

        tournament = Tournament.objects.create(
            name="Кубок ІТ-21", slug=SLUG, starts_on=datetime.date(2026, 11, 10)
        )
        sokoly, lvy, vovky, orly = (
            Team.objects.create(name=name, short_name=short)
            for name, short in [("Соколи", "СОК"), ("Леви", "ЛЕВ"), ("Вовки", "ВОВ"), ("Орли", "ОРЛ")]
        )

        def match(home, away, hour, status):
            return Match.objects.create(
                tournament=tournament, home=home, away=away, status=status,
                starts_at=datetime.datetime(2026, 11, 10, hour, 0, tzinfo=UTC),
            )

        finished = match(sokoly, lvy, 8, Match.Status.FINISHED)
        live = match(vovky, orly, 10, Match.Status.LIVE)
        match(lvy, vovky, 12, Match.Status.SCHEDULED)

        G, C, S = Event.Kind.GOAL, Event.Kind.CARD, Event.Kind.SUB
        for m, team, kind, minute, player in [
            (finished, sokoly, G, 12, "Петренко"),
            (finished, lvy, G, 34, "Коваль"),
            (finished, lvy, C, 51, "Мельник"),
            (finished, sokoly, G, 67, "Петренко"),
            (finished, sokoly, S, 80, "Бойко"),
            (live, vovky, G, 9, "Шевчук"),
            (live, orly, G, 22, "Ткачук"),
        ]:
            Event.objects.create(match=m, team=team, kind=kind, minute=minute, player=player)

        self.stdout.write(self.style.SUCCESS(f"Турнір {SLUG}: 4 команди, 3 матчі, 7 подій."))
