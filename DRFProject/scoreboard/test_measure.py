"""Заміри кількості SQL-запитів для README (ПР №2.17.3, завдання 3).

Запустіть ДО оптимізації і ПІСЛЯ неї на тому самому наборі даних:

    python manage.py test scoreboard.test_measure -v 2

Кожен тест друкує рядок «МІРА ...». Нічого не перевіряє — лише рахує.
"""

import datetime

from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext
from django.utils import timezone

from scoreboard.models import Event, Match, Team, Tournament


class Measure(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.tournament = Tournament.objects.create(
            name="Заміри", slug="zamiry", starts_on=datetime.date(2030, 1, 1)
        )
        cls.teams = [Team.objects.create(name=f"Команда {i}", short_name=f"K{i:02d}") for i in range(8)]

    def make_matches(self, count, goals_each=3, status=Match.Status.FINISHED):
        made = []
        for i in range(count):
            home, away = self.teams[i % 4], self.teams[4 + i % 4]
            match = Match.objects.create(
                tournament=self.tournament, home=home, away=away,
                starts_at=timezone.now() + datetime.timedelta(days=i), status=status,
            )
            for goal in range(goals_each):
                Event.objects.create(
                    match=match, team=home if goal % 2 == 0 else away,
                    kind=Event.Kind.GOAL, minute=10 + goal, player=f"Гравець {goal}",
                )
            made.append(match)
        return made

    def queries(self, url):
        with CaptureQueriesContext(connection) as captured:
            assert self.client.get(url).status_code == 200
        return len(captured)

    def test_a_list(self):
        self.make_matches(3)
        few = self.queries("/api/v1/matches/?page_size=50")
        self.make_matches(12)
        many = self.queries("/api/v1/matches/?page_size=50")
        print(f"\nМІРА список матчів: 3 матчі = {few} запитів; 15 матчів = {many} запитів")

    def test_b_detail(self):
        a = self.make_matches(1, goals_each=2)[0]
        few = self.queries(f"/api/v1/matches/{a.pk}/")
        b = self.make_matches(1, goals_each=20)[0]
        many = self.queries(f"/api/v1/matches/{b.pk}/")
        print(f"\nМІРА деталі матчу: 2 події = {few} запитів; 20 подій = {many} запитів")

    def test_c_scoreboard(self):
        self.make_matches(2, status=Match.Status.LIVE)
        few = self.queries("/api/v1/scoreboard/")
        self.make_matches(10, status=Match.Status.LIVE)
        many = self.queries("/api/v1/scoreboard/")
        print(f"\nМІРА табло: 2 матчі = {few} запитів; 12 матчів = {many} запитів")

    def test_d_tournaments(self):
        self.make_matches(3)
        few = self.queries("/api/v1/tournaments/")
        for i in range(5):
            other = Tournament.objects.create(
                name=f"Турнір {i}", slug=f"t-{i}", starts_on=datetime.date(2031, 1, 1)
            )
            Match.objects.create(tournament=other, home=self.teams[0], away=self.teams[1], starts_at=timezone.now())
        many = self.queries("/api/v1/tournaments/")
        print(f"\nМІРА список турнірів: 1 турнір = {few} запитів; 6 турнірів = {many} запитів")
