from django.core.management.base import BaseCommand
from django.db.models import Q
from core.models import User, InventoryItems, Donations, WasteRecords


class Command(BaseCommand):
    help = 'Remove inventory and donation data for a specific restaurant while keeping user account intact'

    def add_arguments(self, parser):
        parser.add_argument(
            'restaurant_name',
            type=str,
            help='Name or partial name of the restaurant (e.g., "barbeque" or "hubli")'
        )
        parser.add_argument(
            '--confirm',
            action='store_true',
            help='Confirm deletion (required to actually delete data)'
        )

    def handle(self, *args, **options):
        restaurant_name = options['restaurant_name'].lower()
        confirm = options['confirm']

        # Find user by name or email containing the restaurant name
        users = User.objects.filter(
            Q(name__icontains=restaurant_name) | 
            Q(email__icontains=restaurant_name)
        )

        if not users.exists():
            self.stdout.write(
                self.style.ERROR(f'No user found matching "{restaurant_name}"')
            )
            return

        if users.count() > 1:
            self.stdout.write(
                self.style.WARNING(f'Found {users.count()} users matching "{restaurant_name}":')
            )
            for user in users:
                self.stdout.write(f'  - {user.name} ({user.email})')
            self.stdout.write(
                self.style.ERROR('Please be more specific in the restaurant name')
            )
            return

        user = users.first()
        self.stdout.write(
            self.style.SUCCESS(f'\nTarget User Found:')
        )
        self.stdout.write(f'  Name: {user.name}')
        self.stdout.write(f'  Email: {user.email}')
        self.stdout.write(f'  Role: {user.role}')

        # Count records to be deleted
        inventory_count = InventoryItems.objects.filter(user=user).count()
        donation_count = Donations.objects.filter(user=user).count()
        waste_count = WasteRecords.objects.filter(user=user).count()

        self.stdout.write(
            self.style.WARNING(f'\nRecords to be deleted:')
        )
        self.stdout.write(f'  - Inventory Items: {inventory_count}')
        self.stdout.write(f'  - Donations: {donation_count}')
        self.stdout.write(f'  - Waste Records: {waste_count}')

        if not confirm:
            self.stdout.write(
                self.style.ERROR(
                    '\n⚠️  DRY RUN: No changes made. Add --confirm flag to delete data.'
                )
            )
            return

        # Delete records
        inventory_deleted, _ = InventoryItems.objects.filter(user=user).delete()
        donations_deleted, _ = Donations.objects.filter(user=user).delete()
        waste_deleted, _ = WasteRecords.objects.filter(user=user).delete()

        self.stdout.write(
            self.style.SUCCESS(
                f'\n✅ Data successfully deleted:\n'
                f'  - Inventory Items: {inventory_deleted} records\n'
                f'  - Donations: {donations_deleted} records\n'
                f'  - Waste Records: {waste_deleted} records\n'
                f'\n✅ User account "{user.name}" remains intact'
            )
        )
