from rest_framework.pagination import PageNumberPagination


class ListPages(PageNumberPagination):
    page_size = 20
    page_query_param = "page"
    page_size_query_param = "page_size"
    max_page_size = 100


class ResidentPages(ListPages):
    page_query_param = "residents_page"
