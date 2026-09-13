from django.core.management.base import BaseCommand
from django.db.models import Q
from core.models import User


class Command(BaseCommand):
    help = 'Permanently delete a user account and all associated data'

    def add_arguments(self, parser):
        parser.add_argument(
            'restaurant_name',
            type=str,
            help='Name or partial name of the user to delete'
        )
        parser.add_argument(
            '--confirm',
            action='store_true',
            help='Confirm deletion (required to actually delete)'
        )

    def handle(self, *args, **options):
        restaurant_name = options['restaurant_name'].lower()
        confirm = options['confirm']

        # Find user by name or email containing the search term
        users = User.objects.filter(
            Q(name__icontains=restaurant_name) | 
            Q(email__icontains=restaurant_name)
        ).exclude(role='Admin')

        if not users.exists():
            self.stdout.write(
                self.style.ERROR(f'❌ No user found matching "{restaurant_name}"')
            )
            return

        if users.count() > 1:
            self.stdout.write(
                self.style.WARNING(f'⚠️  Found {users.count()} users matching "{restaurant_name}":')
            )
            for user in users:
                self.stdout.write(f'   • {user.name} ({user.email}) - {user.role}')
            self.stdout.write(
                self.style.ERROR('Please be more specific in the search term.')
            )
            return

        user = users.first()
        
        self.stdout.write(
            self.style.WARNING(f'\n⚠️  ACCOUNT TO BE DELETED:')
        )
        self.stdout.write(f'   Name: {user.name}')
        self.stdout.write(f'   Email: {user.email}')
        self.stdout.write(f'   Role: {user.role}')
        self.stdout.write(f'   Business Type: {user.business_type}')

        # Show related data that will be deleted
        from core.models import InventoryItems, Donations, WasteRecords, Predictions, DemandPrediction, FoodPreparationPlan, LocalEvent
        
        inventory_count = InventoryItems.objects.filter(user=user).count()
        donation_count = Donations.objects.filter(user=user).count()
        received_donation_count = Donations.objects.filter(ngo=user).count()
        waste_count = WasteRecords.objects.filter(user=user).count()
        prediction_count = Predictions.objects.filter(user=user).count()
        demand_count = DemandPrediction.objects.filter(user=user).count()
        plan_count = FoodPreparationPlan.objects.filter(user=user).count()
        event_count = LocalEvent.objects.filter(user=user).count()

        self.stdout.write(
            self.style.ERROR(f'\n📊 RELATED DATA TO BE DELETED:')
        )
        self.stdout.write(f'   • Inventory Items: {inventory_count}')
        self.stdout.write(f'   • Donations (sent): {donation_count}')
        self.stdout.write(f'   • Donations (received by NGO): {received_donation_count}')
        self.stdout.write(f'   • Waste Records: {waste_count}')
        self.stdout.write(f'   • Predictions: {prediction_count}')
        self.stdout.write(f'   • Demand Predictions: {demand_count}')
        self.stdout.write(f'   • Food Preparation Plans: {plan_count}')
        self.stdout.write(f'   • Events: {event_count}')

        if not confirm:
            self.stdout.write(
                self.style.ERROR(
                    '\n❌ DRY RUN: No changes made.\nAdd --confirm flag to permanently delete this account and all related data.'
                )
            )
            return

        # Delete the user (cascade will delete related data)
        user_id = user.id
        user_name = user.name or user.email
        user.delete()

        self.stdout.write(
            self.style.SUCCESS(
                f'\n✅ ACCOUNT PERMANENTLY DELETED:\n'
                f'   ID: {user_id}\n'
                f'   Name: {user_name}\n'
                f'   All associated data has been removed from the system.'
            )
        )
