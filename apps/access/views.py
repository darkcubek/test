from django.contrib.auth import get_user_model
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from core.permissions import IsAdminRoleUser

from .models import Action, Resource, Role, RolePermission, UserRole
from .serializers import (
    ActionSerializer,
    AssignRoleSerializer,
    ResourceSerializer,
    RolePermissionSerializer,
    RoleSerializer,
    UserAdminSerializer,
)

User = get_user_model()


class RoleViewSet(viewsets.ModelViewSet):
    queryset = Role.objects.all()
    serializer_class = RoleSerializer
    permission_classes = [IsAdminRoleUser]


class ResourceViewSet(viewsets.ModelViewSet):
    queryset = Resource.objects.all()
    serializer_class = ResourceSerializer
    permission_classes = [IsAdminRoleUser]


class ActionViewSet(viewsets.ModelViewSet):
    queryset = Action.objects.all()
    serializer_class = ActionSerializer
    permission_classes = [IsAdminRoleUser]


class RolePermissionViewSet(viewsets.ModelViewSet):
    queryset = RolePermission.objects.select_related('role', 'resource', 'action').all()
    serializer_class = RolePermissionSerializer
    permission_classes = [IsAdminRoleUser]
    http_method_names = ['get', 'post', 'delete', 'head', 'options']

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        role_id = serializer.validated_data['role'].id
        resource_id = serializer.validated_data['resource'].id
        action_id = serializer.validated_data['action'].id
        obj, created = RolePermission.objects.get_or_create(
            role_id=role_id,
            resource_id=resource_id,
            action_id=action_id,
        )
        return Response(
            RolePermissionSerializer(obj).data,
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )


class UserAdminViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = User.objects.all()
    serializer_class = UserAdminSerializer
    permission_classes = [IsAdminRoleUser]

    @action(detail=True, methods=['post'], url_path='roles')
    def assign_role(self, request, pk=None):
        user = self.get_object()
        serializer = AssignRoleSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        role = Role.objects.get(id=serializer.validated_data['role_id'])
        user_role, created = UserRole.objects.get_or_create(user=user, role=role)
        return Response(
            {'detail': f"Role '{role.name}' {'assigned' if created else 'already assigned'}."},
            status=status.HTTP_200_OK,
        )

    @action(detail=True, methods=['delete'], url_path='roles/(?P<role_id>[^/.]+)')
    def remove_role(self, request, pk=None, role_id=None):
        user = self.get_object()
        deleted, _ = UserRole.objects.filter(user=user, role_id=role_id).delete()
        if not deleted:
            return Response({'detail': 'Role assignment not found.'}, status=status.HTTP_404_NOT_FOUND)
        return Response(status=status.HTTP_204_NO_CONTENT)
