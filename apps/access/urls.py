from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import ActionViewSet, ResourceViewSet, RolePermissionViewSet, RoleViewSet, UserAdminViewSet

router = DefaultRouter()
router.register('roles', RoleViewSet, basename='admin-roles')
router.register('resources', ResourceViewSet, basename='admin-resources')
router.register('actions', ActionViewSet, basename='admin-actions')
router.register('permissions', RolePermissionViewSet, basename='admin-permissions')
router.register('users', UserAdminViewSet, basename='admin-users')

urlpatterns = [
    path('', include(router.urls)),
]
