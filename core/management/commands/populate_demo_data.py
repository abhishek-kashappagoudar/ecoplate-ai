from datetime import date, datetime, timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from core.models import Donations, InventoryItems, Predictions, User, WasteRecords


class Command(BaseCommand):
    help = 'Populate EcoPlate AI with Barbeque Nation and Admin seed data.'

    def handle(self, *args, **options):
        seed_today = timezone.localdate()
        reference_today = date(2025, 7, 15)

        def shifted(year_2025_date):
            return seed_today + (year_2025_date - reference_today)

        def d(month, day):
            return shifted(date(2025, month, day))

        Predictions.objects.all().delete()
        Donations.objects.all().delete()
        WasteRecords.objects.all().delete()
        InventoryItems.objects.all().delete()
        User.objects.all().delete()

        barbeque_nation = User.objects.create_user(
            username='barbequenation@gmail.com',
            email='barbequenation@gmail.com',
            password='password123',
            name='Barbeque Nation Hubli',
            role='User',
            business_type='Restaurant',
            location='Hubli',
        )
        taj_hotel = User.objects.create_user(
            username='tajhotel@gmail.com',
            email='tajhotel@gmail.com',
            password='password123',
            name='Taj Residency Hubli',
            role='User',
            business_type='Hotel',
            location='Hubli',
        )
        green_leaf = User.objects.create_user(
            username='greenleaf@gmail.com',
            email='greenleaf@gmail.com',
            password='password123',
            name='Green Leaf Restaurant',
            role='User',
            business_type='Restaurant',
            location='Dharwad',
        )
        royal_plate = User.objects.create_user(
            username='royalplate@gmail.com',
            email='royalplate@gmail.com',
            password='password123',
            name='Royal Plate Hotel',
            role='User',
            business_type='Hotel',
            location='Hubli',
        )
        admin = User.objects.create_superuser(
            username='admin@ecoplate.com',
            email='admin@ecoplate.com',
            password='admin123',
            name='Admin User',
            role='Admin',
        )

        item_rows = [
            (barbeque_nation, 'Tandoori Chicken', 'Protein', 16, d(7, 16), 'Active'),
            (barbeque_nation, 'Veg Manchurian Gravy', 'Prepared Meals', 12, d(7, 13), 'Expired'),
            (barbeque_nation, 'Mutton Rogan Josh', 'Protein', 8, d(9, 1), 'Active'),
            (barbeque_nation, 'Chicken Quesadilla', 'Prepared Meals', 10, d(7, 25), 'Active'),
            (barbeque_nation, 'Pasta Alfredo', 'Grains', 9, d(12, 1), 'Active'),
            (barbeque_nation, 'Pav Bhaji', 'Prepared Meals', 14, d(7, 14), 'Expired'),
            (barbeque_nation, 'Spring Rolls', 'Prepared Meals', 18, d(7, 18), 'Active'),
            (barbeque_nation, 'Risotto Primavera', 'Grains', 6, d(7, 17), 'Active'),
            (barbeque_nation, 'Nachos Supreme', 'Bakery', 11, d(7, 16), 'Active'),
            (taj_hotel, 'Steamed Rice', 'Grains', 28, d(7, 18), 'Active'),
            (taj_hotel, 'Dal Tadka', 'Protein', 20, d(7, 17), 'Active'),
            (taj_hotel, 'Mixed Vegetable Curry', 'Vegetables', 18, d(7, 16), 'Active'),
            (taj_hotel, 'Curd Bowls', 'Dairy', 15, d(7, 15), 'Expiring Soon'),
            (taj_hotel, 'Gulab Jamun', 'Desserts', 12, d(7, 20), 'Active'),
            (green_leaf, 'Paneer Butter Masala', 'Protein', 14, d(7, 16), 'Active'),
            (green_leaf, 'Jeera Rice', 'Grains', 22, d(7, 17), 'Active'),
            (green_leaf, 'Fresh Salad Mix', 'Vegetables', 10, d(7, 15), 'Expiring Soon'),
            (green_leaf, 'Lassi', 'Beverages', 16, d(7, 16), 'Active'),
            (green_leaf, 'Naan Dough', 'Bakery', 18, d(7, 18), 'Active'),
            (royal_plate, 'Chicken Biryani', 'Prepared Meals', 24, d(7, 16), 'Active'),
            (royal_plate, 'Boiled Eggs', 'Protein', 30, d(7, 15), 'Expiring Soon'),
            (royal_plate, 'Tomato Soup', 'Vegetables', 12, d(7, 17), 'Active'),
            (royal_plate, 'Bread Rolls', 'Bakery', 26, d(7, 16), 'Active'),
            (royal_plate, 'Fresh Fruit Bowls', 'Fruits', 20, d(7, 15), 'Expiring Soon'),
        ]

        items = {}
        for user, name, category, quantity, expiry_date, status in item_rows:
            item = InventoryItems.objects.create(
                user=user,
                item_name=name,
                category=category,
                quantity=quantity,
                expiry_date=expiry_date,
                status=status,
            )
            items[(user.email, name)] = item

        waste_rows = [
            (barbeque_nation, 'Veg Manchurian Gravy', 2, d(7, 2)),
            (barbeque_nation, 'Pav Bhaji', 1, d(7, 6)),
            (barbeque_nation, 'Spring Rolls', 3, d(7, 10)),
            (barbeque_nation, 'Risotto Primavera', 1, d(7, 11)),
            (barbeque_nation, 'Nachos Supreme', 2, d(7, 12)),
            (taj_hotel, 'Curd Bowls', 2, d(7, 13)),
            (green_leaf, 'Fresh Salad Mix', 1, d(7, 14)),
            (royal_plate, 'Fresh Fruit Bowls', 3, d(7, 14)),
        ]
        for user, item_name, quantity, waste_date in waste_rows:
            WasteRecords.objects.create(
                user=user,
                item=items[(user.email, item_name)],
                quantity_wasted=quantity,
                date=waste_date,
            )

        donation_rows = [
            (barbeque_nation, 'Tandoori Chicken', 5, Donations.STATUS_COMPLETED, d(7, 8)),
            (barbeque_nation, 'Mutton Rogan Josh', 2, Donations.STATUS_PENDING_ADMIN, d(7, 17)),
            (barbeque_nation, 'Chicken Quesadilla', 3, Donations.STATUS_COMPLETED, d(7, 12)),
            (taj_hotel, 'Mixed Vegetable Curry', 4, Donations.STATUS_APPROVED, d(7, 16)),
            (green_leaf, 'Fresh Salad Mix', 3, Donations.STATUS_PENDING_ADMIN, d(7, 15)),
            (royal_plate, 'Bread Rolls', 6, Donations.STATUS_APPROVED, d(7, 12)),
        ]
        for user, item_name, quantity, status, pickup_date in donation_rows:
            item = items[(user.email, item_name)]
            Donations.objects.create(
                user=user,
                item=item,
                food_name=item.item_name,
                food_type=item.category,
                quantity=quantity,
                status=status,
                expiry_time=timezone.make_aware(datetime.combine(item.expiry_date, datetime.min.time())),
                pickup_location=user.location or '',
                contact_details=user.email,
                pickup_date=pickup_date,
                accepted_at=timezone.now() if status == Donations.STATUS_COMPLETED else None,
                received_at=timezone.now() if status == Donations.STATUS_COMPLETED else None,
            )

        prediction_rows = [
            (barbeque_nation, 'Veg Manchurian Gravy', 2, 'Prepare smaller Chinese gravy batches for lunch and increase dinner-only production.', d(7, 2)),
            (barbeque_nation, 'Risotto Primavera', 1, 'Reduce Italian counter prep by 15% on low-footfall days.', d(7, 8)),
            (barbeque_nation, 'Nachos Supreme', 2, 'Bundle unsold Mexican portions into donation packs before closing.', d(7, 10)),
        ]
        for user, item_name, predicted_waste, suggestion, prediction_date in prediction_rows:
            Predictions.objects.create(
                user=user,
                item=items[(user.email, item_name)],
                predicted_waste=predicted_waste,
                suggestion=suggestion,
                date=prediction_date,
            )

        self.stdout.write(self.style.SUCCESS('Complete 2026 seed data inserted.'))
        self.stdout.write('Login Barbeque Nation Hubli: barbequenation@gmail.com / password123')
        self.stdout.write('Login Taj Residency Hubli: tajhotel@gmail.com / password123')
        self.stdout.write('Login Green Leaf Restaurant: greenleaf@gmail.com / password123')
        self.stdout.write('Login Royal Plate Hotel: royalplate@gmail.com / password123')
        self.stdout.write('Login Admin: admin@ecoplate.com / admin123')
        self.stdout.write(f'Seed reference today: {seed_today}')
        self.stdout.write(f'Users: {User.objects.count()}')
        self.stdout.write(f'Inventory: {InventoryItems.objects.count()}')
        self.stdout.write(f'Waste: {WasteRecords.objects.count()}')
        self.stdout.write(f'Donations: {Donations.objects.count()}')
        self.stdout.write(f'Predictions: {Predictions.objects.count()}')
