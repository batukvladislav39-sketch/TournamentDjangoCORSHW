import csv
import io

from rest_framework.renderers import BaseRenderer


class ScoreboardCSVRenderer(BaseRenderer):
    """CSV-табло без зовнішніх пакетів.

    Вибирається двома шляхами з однаковим результатом: ?format=csv
    (за атрибутом format) і заголовком Accept: text/csv (за media_type).
    """

    media_type = "text/csv"
    format = "csv"
    charset = "utf-8"

    columns = ["home_name", "away_name", "home_goals", "away_goals", "starts_at"]

    def render(self, data, accepted_media_type=None, renderer_context=None):
        # Помилки (не список матчів) у CSV не мають сенсу: віддаємо порожнє тіло.
        if not isinstance(data, list):
            return b""

        buffer = io.StringIO()
        writer = csv.writer(buffer)
        writer.writerow(self.columns)
        for match in data:
            writer.writerow([
                match["home_name"],
                match["away_name"],
                match["score"]["home"],
                match["score"]["away"],
                match["starts_at"],
            ])
        return buffer.getvalue().encode(self.charset)
