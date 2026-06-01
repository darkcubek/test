from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from apps.access.models import Action, Resource, Role, RolePermission, UserRole

User = get_user_model()

RESOURCES = ['products', 'orders', 'reports']
ACTIONS = ['list', 'create', 'update', 'delete']

ROLE_PERMISSIONS = {
    'admin': {resource: ACTIONS for resource in RESOURCES},
    'manager': {
        'products': ['list', 'create', 'update'],
        'orders': ['list', 'create', 'update'],
        'reports': ['list'],
    },
    'viewer': {resource: ['list'] for resource in RESOURCES},
}

TEST_USERS = [
    {'email': 'admin@example.com', 'password': 'Admin1234!', 'first_name': 'Admin', 'last_name': 'User', 'role': 'admin'},
    {'email': 'manager@example.com', 'password': 'Manager1234!', 'first_name': 'Manager', 'last_name': 'User', 'role': 'manager'},
    {'email': 'viewer@example.com', 'password': 'Viewer1234!', 'first_name': 'Viewer', 'last_name': 'User', 'role': 'viewer'},
]


class Command(BaseCommand):
    help = 'Seed the database with initial roles, permissions, and test users.'

    def handle(self, *args, **options):
        self.stdout.write('Seeding resources and actions...')
        resources = {name: Resource.objects.get_or_create(name=name)[0] for name in RESOURCES}
        actions = {name: Action.objects.get_or_create(name=name)[0] for name in ACTIONS}

        self.stdout.write('Seeding roles and permissions...')
        roles = {}
        for role_name, perms in ROLE_PERMISSIONS.items():
            role, _ = Role.objects.get_or_create(name=role_name, defaults={'description': f'{role_name.capitalize()} role'})
            roles[role_name] = role
            for resource_name, action_names in perms.items():
                for action_name in action_names:
                    RolePermission.objects.get_or_create(
                        role=role,
                        resource=resources[resource_name],
                        action=actions[action_name],
                    )

        self.stdout.write('Seeding test users...')
        for data in TEST_USERS:
            role_name = data.pop('role')
            user, created = User.objects.get_or_create(
                email=data['email'],
                defaults={k: v for k, v in data.items() if k != 'password'},
            )
            if created:
                user.set_password(data['password'])
                user.save()
            UserRole.objects.get_or_create(user=user, role=roles[role_name])
            status = 'created' if created else 'already exists'
            self.stdout.write(f'  {data["email"]} ({role_name}) — {status}')

        self.stdout.write(self.style.SUCCESS('Database seeded successfully.'))
