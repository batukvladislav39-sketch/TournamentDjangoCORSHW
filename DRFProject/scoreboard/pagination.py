from rest_framework.pagination import PageNumberPagination


class MatchPagination(PageNumberPagination):
    """Той самий конверт {count, next, previous, results}, але розмір керований.

    max_page_size — стеля: без неї один запит ?page_size=100000 витягує всю
    таблицю, і пагінація перестає бути захистом сервера.
    """

    page_size = 20
    page_size_query_param = "page_size"
    max_page_size = 50
