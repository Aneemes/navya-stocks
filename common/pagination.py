from collections import OrderedDict
from rest_framework.response import Response
from rest_framework.pagination import CursorPagination as DRFCursorPagination

class CursorPagination(DRFCursorPagination):
    """
    Custom cursor-based pagination for better performance
    """
    page_size = 50
    page_size_query_param = 'page_size'
    max_page_size = 100
    ordering = '-created_at'

    def get_paginated_response(self, data):
        return Response(OrderedDict([
            ('data', data),
            ('meta', {
                'pagination': {
                    'next_cursor': self.get_next_link(),
                    'previous_cursor': self.get_previous_link(),
                    'has_more': self.get_next_link() is not None
                }
            }),
            ('errors', [])
        ]))