from datetime import timedelta

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from core.models import InventoryItems, User


class Command(BaseCommand):
    help = 'Refresh clearly identified seeded demo inventory without touching unrelated user data.'

    FOOD_INVENTORY = [
        ('Bread', 'Bakery', 30, 7),
        ('Roti', 'Bakery', 45, 6),
        ('Naan', 'Bakery', 35, 3),
        ('Pav Buns', 'Bakery', 28, 3),
        ('Paneer', 'Protein', 22, 5),
        ('Chicken Breast', 'Protein', 18, 2),
        ('Eggs', 'Protein', 24, 5),
        ('Dal', 'Protein', 26, 4),
        ('Chicken Curry', 'Prepared Meals', 16, -1),
        ('Paneer Butter Masala', 'Prepared Meals', 14, 2),
        ('Vegetable Biryani', 'Prepared Meals', 20, 2),
        ('Dal Tadka', 'Prepared Meals', 18, 1),
        ('Cucumber', 'Vegetables', 25, 7),
        ('Tomato', 'Vegetables', 30, 7),
        ('Onion', 'Vegetables', 35, 7),
        ('Carrot', 'Vegetables', 24, 7),
        ('Capsicum', 'Vegetables', 20, 7),
        ('Spinach', 'Vegetables', 18, 2),
        ('Milk', 'Dairy', 25, 3),
        ('Curd', 'Dairy', 20, 4),
        ('Butter', 'Dairy', 12, 7),
        ('Cheese Slices', 'Dairy', 14, 5),
        ('Banana', 'Fruits', 26, 5),
        ('Apple', 'Fruits', 22, 7),
        ('Watermelon', 'Fruits', 16, 4),
        ('Rice', 'Grains', 40, 14),
        ('Wheat Flour', 'Grains', 35, 14),
        ('Poha', 'Grains', 24, 10),
        ('Fresh Lime Juice', 'Beverages', 18, 4),
        ('Lassi', 'Beverages', 16, 3),
        ('Gulab Jamun', 'Desserts', 18, 3),
        ('Kheer', 'Desserts', 14, 4),
        ('Cooking Oil', 'Spices & Oil', 10, 30),
        ('Garam Masala', 'Spices & Oil', 8, 30),
    ]

    def add_arguments(self, parser):
        parser.add_argument('--email', help='Limit the refresh to one exact demo account email.')
        parser.add_argument(
            '--confirm',
            action='store_true',
            help='Apply the refresh. Without this flag the command only reports matching accounts.',
        )

    def handle(self, *args, **options):
        today = timezone.localdate()
        accounts = User.objects.filter(
            role='User',
            business_type__in=['Hotel', 'Restaurant'],
        ).order_by('business_type', 'name', 'email')

        email = options.get('email')
        if email:
            accounts = accounts.filter(email__iexact=email)

        expected_names = {item[0] for item in self.FOOD_INVENTORY}
        demo_accounts = []
        for account in accounts:
            existing_names = set(
                InventoryItems.objects.filter(user=account).values_list('item_name', flat=True)
            )
            if expected_names.issubset(existing_names):
                demo_accounts.append(account)

        if not demo_accounts:
            self.stdout.write(self.style.WARNING(
                'No matching seeded demo accounts found. No changes made.'
            ))
            return

        self.stdout.write('Accounts matching the seeded demo inventory signature:')
        for account in demo_accounts:
            self.stdout.write(f'  - {account.email} ({account.name})')

        if not options['confirm']:
            self.stdout.write(self.style.WARNING(
                'DRY RUN: no records changed. Re-run with --confirm to refresh only these accounts.'
            ))
            return

        with transaction.atomic():
            created_count = 0

            for account in demo_accounts:
                for item_name, category, quantity, expiry_offset in self.FOOD_INVENTORY:
                    item = InventoryItems.objects.get(user=account, item_name=item_name)
                    item.expiry_date = today + timedelta(days=expiry_offset)
                    item.save(update_fields=['expiry_date'])
                    item.refresh_status()
                    created_count += 1

        self.stdout.write(self.style.SUCCESS(
            f'Refreshed {created_count} demo inventory item(s) across {len(demo_accounts)} account(s). No records were deleted.'
        ))
