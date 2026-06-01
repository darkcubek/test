from django.urls import path
from .views import OrdersView, ProductsView, ReportsView

urlpatterns = [
    path('products/', ProductsView.as_view(), name='business-products'),
    path('orders/', OrdersView.as_view(), name='business-orders'),
    path('reports/', ReportsView.as_view(), name='business-reports'),
]
