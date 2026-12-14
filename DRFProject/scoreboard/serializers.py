from rest_framework import serializers

from .models import Event, Match, Tournament


class TournamentSerializer(serializers.ModelSerializer):
    # matches_count — анотація Count("matches") у queryset, а не .count() на рядок
    matches_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Tournament
        fields = ["id", "slug", "name", "starts_on", "matches_count"]


class EventSerializer(serializers.ModelSerializer):
    team_name = serializers.CharField(source="team.name", read_only=True)

    class Meta:
        model = Event
        fields = ["id", "kind", "minute", "player", "team", "team_name"]

    def validate_team(self, team):
        match = self.context.get("match")
        if match is not None and team.pk not in (match.home_id, match.away_id):
            raise serializers.ValidationError("Команда не грає в цьому матчі.")
        return team


class MatchSerializer(serializers.ModelSerializer):
    """Список матчів. Набір полів зафіксований контрактом 1.0.0."""

    # поле, яке лише дістає значення по дорозі, методу не потребує: source
    home_name = serializers.CharField(source="home.name", read_only=True)
    away_name = serializers.CharField(source="away.name", read_only=True)
    score = serializers.SerializerMethodField()

    class Meta:
        model = Match
        fields = [
            "id", "tournament", "home", "away", "home_name", "away_name",
            "starts_at", "status", "score",
        ]

    def get_score(self, obj):
        # лише читає анотації home_goals / away_goals — жодного запиту
        return {"home": obj.home_goals, "away": obj.away_goals}

    def validate(self, attrs):
        home_id = attrs["home"].pk if "home" in attrs else getattr(self.instance, "home_id", None)
        away_id = attrs["away"].pk if "away" in attrs else getattr(self.instance, "away_id", None)
        if home_id is not None and home_id == away_id:
            raise serializers.ValidationError({"away": "Команда не може грати сама із собою."})
        return attrs

    def create(self, validated_data):
        # status у тілі POST ігнорується: новий матч завжди scheduled
        validated_data.pop("status", None)
        return super().create(validated_data)


class MatchDetailSerializer(MatchSerializer):
    """Деталі матчу: усі поля списку плюс url, tournament_name і events."""

    url = serializers.HyperlinkedIdentityField(view_name="match-detail")
    tournament_name = serializers.CharField(source="tournament.name", read_only=True)
    events = EventSerializer(many=True, read_only=True)

    class Meta(MatchSerializer.Meta):
        fields = [*MatchSerializer.Meta.fields, "url", "tournament_name", "events"]
