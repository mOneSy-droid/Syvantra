from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response


class TotalPagesPagination(PageNumberPagination):
    """Shapes paginated responses as {items, totalPages} — the exact
    contract src/api/client.ts expects for match history / leaderboard,
    instead of DRF's default {count, next, previous, results}."""

    page_size = 20
    page_size_query_param = "page_size"

    def get_paginated_response(self, data):
        return Response(
            {
                "items": data,
                "totalPages": self.page.paginator.num_pages,
            }
        )
