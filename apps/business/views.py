from rest_framework.response import Response
from rest_framework.views import APIView

from core.permissions import HasResourcePermission


MOCK_PRODUCTS = [
    {'id': 1, 'name': 'Widget A', 'price': 9.99, 'stock': 150},
    {'id': 2, 'name': 'Widget B', 'price': 19.99, 'stock': 80},
    {'id': 3, 'name': 'Gadget Pro', 'price': 49.99, 'stock': 35},
]

MOCK_ORDERS = [
    {'id': 101, 'product': 'Widget A', 'qty': 3, 'status': 'shipped', 'customer': 'Alice'},
    {'id': 102, 'product': 'Gadget Pro', 'qty': 1, 'status': 'processing', 'customer': 'Bob'},
]

MOCK_REPORTS = [
    {'id': 1, 'title': 'Q1 Sales', 'total': 142000, 'period': '2026-Q1'},
    {'id': 2, 'title': 'Q2 Forecast', 'total': 165000, 'period': '2026-Q2'},
]


class ProductsView(APIView):
    permission_classes = [HasResourcePermission]
    resource = 'products'
    action_map = {'GET': 'list', 'POST': 'create', 'PUT': 'update', 'PATCH': 'update', 'DELETE': 'delete'}

    def get(self, request):
        return Response(MOCK_PRODUCTS)

    def post(self, request):
        return Response({'detail': 'Product created (mock).', 'data': request.data}, status=201)


class OrdersView(APIView):
    permission_classes = [HasResourcePermission]
    resource = 'orders'
    action_map = {'GET': 'list', 'POST': 'create', 'PUT': 'update', 'PATCH': 'update', 'DELETE': 'delete'}

    def get(self, request):
        return Response(MOCK_ORDERS)

    def post(self, request):
        return Response({'detail': 'Order created (mock).', 'data': request.data}, status=201)


class ReportsView(APIView):
    permission_classes = [HasResourcePermission]
    resource = 'reports'
    action_map = {'GET': 'list'}

    def get(self, request):
        return Response(MOCK_REPORTS)
