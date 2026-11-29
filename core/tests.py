from datetime import timedelta

from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from .ai import FoodDemandAI
from .models import Donations, InventoryItems, LocalEvent, User, WasteRecords


class AdminInventoryTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser(
            username='admin@example.com',
            email='admin@example.com',
            password='adminpass123',
            name='Admin',
            role='Admin',
        )
        self.restaurant = User.objects.create_user(
            username='restaurant@example.com',
            email='restaurant@example.com',
            password='password123',
            name='Test Restaurant',
            role='User',
            business_type='Restaurant',
        )
        self.hotel = User.objects.create_user(
            username='hotel@example.com',
            email='hotel@example.com',
            password='password123',
            name='Test Hotel',
            role='User',
            business_type='Hotel',
        )
        self.home_user = User.objects.create_user(
            username='home@example.com',
            email='home@example.com',
            password='password123',
            name='Home User',
            role='User',
            business_type='Home',
        )

    def test_admin_can_add_inventory_to_restaurant(self):
        self.client.force_login(self.admin)
        response = self.client.post(reverse('admin_inventory'), {
            'user': self.restaurant.id,
            'item_name': 'Paneer Curry',
            'category': 'Protein',
            'quantity': '12',
            'expiry_date': timezone.localdate() + timedelta(days=5),
        })

        self.assertRedirects(response, reverse('admin_inventory'))
        item = InventoryItems.objects.get(item_name='Paneer Curry')
        self.assertEqual(item.user, self.restaurant)
        self.assertEqual(item.category, 'Protein')
        self.assertEqual(item.status, 'Active')

    def test_admin_inventory_excludes_non_food_business_accounts(self):
        self.client.force_login(self.admin)
        item = InventoryItems.objects.create(
            user=self.home_user,
            item_name='Home Rice',
            quantity=4,
            expiry_date=timezone.localdate() + timedelta(days=2),
        )

        response = self.client.get(reverse('admin_inventory'))

        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, item.item_name)
        self.assertNotContains(response, self.home_user.email)

    def test_non_admin_cannot_open_admin_inventory(self):
        self.client.force_login(self.restaurant)
        response = self.client.get(reverse('admin_inventory'))

        self.assertEqual(response.status_code, 403)

    def test_admin_can_mark_food_business_inventory_used(self):
        self.client.force_login(self.admin)
        item = InventoryItems.objects.create(
            user=self.hotel,
            item_name='Soup Base',
            quantity=8,
            expiry_date=timezone.localdate() + timedelta(days=1),
        )

        response = self.client.post(reverse('admin_inventory_status', args=[item.id]), {'status': 'Used'})

        self.assertRedirects(response, reverse('admin_inventory'))
        item.refresh_from_db()
        self.assertEqual(item.status, 'Used')
        self.assertEqual(item.quantity, 0)

    def test_admin_can_schedule_inventory_for_donation(self):
        self.client.force_login(self.admin)
        item = InventoryItems.objects.create(
            user=self.restaurant,
            item_name='Rice Bowls',
            category='Grains',
            quantity=6,
            expiry_date=timezone.localdate() + timedelta(days=1),
        )

        response = self.client.post(reverse('admin_inventory_donate', args=[item.id]))

        self.assertRedirects(response, reverse('admin_inventory'))
        item.refresh_from_db()
        donation = Donations.objects.get(item=item)
        self.assertEqual(donation.user, self.restaurant)
        self.assertEqual(donation.quantity, 6)
        self.assertEqual(donation.status, Donations.STATUS_APPROVED)
        self.assertEqual(item.status, 'Donated')
        self.assertEqual(item.quantity, 0)

    def test_admin_inventory_updates_existing_item_for_same_account(self):
        self.client.force_login(self.admin)
        existing_item = InventoryItems.objects.create(
            user=self.hotel,
            item_name='Paneer',
            category='Protein',
            quantity=4,
            expiry_date=timezone.localdate() + timedelta(days=1),
            status='Used',
        )
        new_expiry = timezone.localdate() + timedelta(days=6)

        response = self.client.post(reverse('admin_inventory'), {
            'user': self.hotel.id,
            'item_name': 'Paneer',
            'category': 'Protein',
            'quantity': '18',
            'expiry_date': new_expiry,
        })

        self.assertRedirects(response, reverse('admin_inventory'))
        self.assertEqual(InventoryItems.objects.filter(user=self.hotel, item_name__iexact='Paneer').count(), 1)
        existing_item.refresh_from_db()
        self.assertEqual(existing_item.quantity, 18)
        self.assertEqual(existing_item.expiry_date, new_expiry)
        self.assertEqual(existing_item.status, 'Active')


class InventoryItemTests(TestCase):
    def setUp(self):
        self.restaurant = User.objects.create_user(
            username='inventory@example.com',
            email='inventory@example.com',
            password='password123',
            name='Inventory Restaurant',
            role='User',
            business_type='Restaurant',
        )

    def test_inventory_page_adds_new_item_when_name_is_new(self):
        self.client.force_login(self.restaurant)
        response = self.client.post(reverse('inventory'), {
            'item_name': 'Cucumber',
            'category': 'Vegetables',
            'quantity': '25',
            'expiry_date': timezone.localdate() + timedelta(days=7),
        })

        self.assertRedirects(response, reverse('inventory'))
        item = InventoryItems.objects.get(user=self.restaurant, item_name='Cucumber')
        self.assertEqual(item.category, 'Vegetables')
        self.assertEqual(item.quantity, 25)

    def test_inventory_page_updates_existing_item_with_same_name(self):
        existing_item = InventoryItems.objects.create(
            user=self.restaurant,
            item_name='Bread',
            category='Bakery',
            quantity=8,
            expiry_date=timezone.localdate() + timedelta(days=2),
            status='Used',
        )
        new_expiry = timezone.localdate() + timedelta(days=5)

        self.client.force_login(self.restaurant)
        response = self.client.post(reverse('inventory'), {
            'item_name': 'bread',
            'category': 'Bakery',
            'quantity': '30',
            'expiry_date': new_expiry,
        })

        self.assertRedirects(response, reverse('inventory'))
        self.assertEqual(InventoryItems.objects.filter(user=self.restaurant, item_name__iexact='Bread').count(), 1)
        existing_item.refresh_from_db()
        self.assertEqual(existing_item.item_name, 'bread')
        self.assertEqual(existing_item.quantity, 30)
        self.assertEqual(existing_item.expiry_date, new_expiry)
        self.assertEqual(existing_item.status, 'Active')


class InventoryExpiryStatusTests(TestCase):
    def setUp(self):
        self.restaurant = User.objects.create_user(
            username='expiry@example.com',
            email='expiry@example.com',
            password='password123',
            name='Expiry Restaurant',
            role='User',
            business_type='Restaurant',
        )

    def make_item(self, name, days, status='Active'):
        return InventoryItems.objects.create(
            user=self.restaurant,
            item_name=name,
            category='Prepared Meals',
            quantity=5,
            expiry_date=timezone.localdate() + timedelta(days=days),
            status=status,
        )

    def test_refresh_status_handles_date_boundaries(self):
        yesterday = self.make_item('Yesterday', -1)
        today = self.make_item('Today', 0)
        tomorrow = self.make_item('Tomorrow', 1)
        safely_future = self.make_item('Safely Future', 4)
        used = self.make_item('Used Item', -10, 'Used')
        donated = self.make_item('Donated Item', -10, 'Donated')

        for item in [yesterday, today, tomorrow, safely_future, used, donated]:
            item.refresh_status()

        self.assertEqual(yesterday.status, 'Expired')
        self.assertEqual(today.status, 'Expiring Soon')
        self.assertEqual(tomorrow.status, 'Expiring Soon')
        self.assertEqual(safely_future.status, 'Active')
        self.assertEqual(used.status, 'Used')
        self.assertEqual(donated.status, 'Donated')

    def test_page_load_refreshes_status_and_dashboard_counts(self):
        self.make_item('Expired on Load', -1)
        self.make_item('Expires Today', 0)
        self.make_item('Expires Tomorrow', 1)
        self.make_item('Already Used', -3, 'Used')
        self.make_item('Already Donated', -3, 'Donated')
        self.client.force_login(self.restaurant)

        dashboard_response = self.client.get(reverse('dashboard'))
        self.assertEqual(dashboard_response.context['total_inventory'], 5)
        self.assertEqual(dashboard_response.context['active_items'], 0)
        self.assertEqual(dashboard_response.context['expiring_items'], 2)
        self.assertEqual(dashboard_response.context['expired_items'], 1)
        self.assertEqual(dashboard_response.context['used_items'], 1)
        self.assertEqual(dashboard_response.context['donated_items'], 1)

        alerts_response = self.client.get(reverse('alerts'))
        self.assertContains(alerts_response, 'Expired on Load')
        self.assertContains(alerts_response, 'Expires Today')
        self.assertContains(alerts_response, 'Expires Tomorrow')
        self.assertNotContains(alerts_response, 'Already Used')
        self.assertNotContains(alerts_response, 'Already Donated')

        expired = InventoryItems.objects.get(item_name='Expired on Load')
        self.assertEqual(expired.status, 'Expired')

    def test_dashboard_waste_creation_query_count_does_not_scale_per_item(self):
        for index in range(25):
            self.make_item(f'Expired {index}', -1)
        self.client.force_login(self.restaurant)

        with CaptureQueriesContext(connection) as queries:
            response = self.client.get(reverse('dashboard'))

        self.assertEqual(response.status_code, 200)
        self.assertLessEqual(len(queries), 12)
        self.assertEqual(WasteRecords.objects.filter(user=self.restaurant).count(), 25)


class FoodDemandQueryTests(TestCase):
    def test_weekly_daily_predictions_reuse_history_and_event_queries(self):
        user = User.objects.create_user(
            username='demand@example.com',
            email='demand@example.com',
            password='password123',
            name='Demand Restaurant',
            role='User',
        )
        start = timezone.localdate()
        LocalEvent.objects.create(
            user=user,
            event_name='Weekly forecast event',
            event_type='Party',
            event_date=start + timedelta(days=2),
            location='Restaurant',
            estimated_attendees=25,
        )
        demand_ai = FoodDemandAI(user)

        with CaptureQueriesContext(connection) as queries:
            predictions = [
                demand_ai.predict_daily_demand(start + timedelta(days=offset))
                for offset in range(7)
            ]

        self.assertLessEqual(len(queries), 4)
        self.assertTrue(predictions[2]['has_events'])


class DonationNGOSelectionTests(TestCase):
    def setUp(self):
        self.restaurant = User.objects.create_user(
            username='restaurant2@example.com',
            email='restaurant2@example.com',
            password='password123',
            name='Donor Restaurant',
            role='User',
            business_type='Restaurant',
        )
        self.ngo = User.objects.create_user(
            username='ngo@example.com',
            email='ngo@example.com',
            password='password123',
            name='Chosen NGO',
            role='NGO',
            business_type='NGO',
        )
        self.other_ngo = User.objects.create_user(
            username='otherngo@example.com',
            email='otherngo@example.com',
            password='password123',
            name='Other NGO',
            role='NGO',
            business_type='NGO',
        )
        self.item = InventoryItems.objects.create(
            user=self.restaurant,
            item_name='Vegetable Curry',
            category='Vegetables',
            quantity=10,
            expiry_date=timezone.localdate() + timedelta(days=2),
        )

    def test_restaurant_submits_donation_for_admin_approval(self):
        self.client.force_login(self.restaurant)
        expiry_time = timezone.now() + timedelta(days=1)
        response = self.client.post(reverse('donations'), {
            'item': self.item.id,
            'food_name': self.item.item_name,
            'quantity': '4',
            'expiry_time': expiry_time.strftime('%Y-%m-%dT%H:%M'),
            'pickup_location': 'Hubli Central Kitchen',
            'food_type': 'Vegetables',
            'contact_details': 'kitchen@example.com',
        })

        self.assertRedirects(response, reverse('donations'))
        donation = Donations.objects.get(item=self.item)
        self.assertIsNone(donation.ngo)
        self.assertEqual(donation.status, Donations.STATUS_PENDING_ADMIN)
        self.assertEqual(donation.pickup_location, 'Hubli Central Kitchen')
        self.item.refresh_from_db()
        self.assertEqual(self.item.quantity, 6)

    def test_pending_admin_donation_is_hidden_from_ngos(self):
        donation = Donations.objects.create(
            user=self.restaurant,
            item=self.item,
            food_name='Vegetable Curry',
            food_type='Vegetables',
            quantity=4,
            status=Donations.STATUS_PENDING_ADMIN,
            pickup_date=timezone.localdate() + timedelta(days=1),
        )

        self.client.force_login(self.ngo)
        response = self.client.get(reverse('ngo_donations'))

        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, donation.display_food_name)

    def test_admin_approval_makes_donation_visible_to_ngos(self):
        donation = Donations.objects.create(
            user=self.restaurant,
            item=self.item,
            food_name='Vegetable Curry',
            food_type='Vegetables',
            quantity=4,
            status=Donations.STATUS_PENDING_ADMIN,
            pickup_date=timezone.localdate() + timedelta(days=1),
        )

        admin = User.objects.create_superuser(
            username='admin2@example.com',
            email='admin2@example.com',
            password='adminpass123',
            name='Admin',
            role='Admin',
        )
        self.client.force_login(admin)
        response = self.client.post(reverse('admin_approve_donation', args=[donation.id]))

        self.assertRedirects(response, reverse('admin_portal'))
        donation.refresh_from_db()
        self.assertEqual(donation.status, Donations.STATUS_APPROVED)

        self.client.force_login(self.ngo)
        response = self.client.get(reverse('ngo_donations'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Vegetable Curry')

    def test_donor_does_not_see_completion_action(self):
        Donations.objects.create(
            user=self.restaurant,
            ngo=self.ngo,
            item=self.item,
            food_name='Vegetable Curry',
            food_type='Vegetables',
            quantity=4,
            status=Donations.STATUS_ACCEPTED_NGO,
            pickup_date=timezone.localdate() + timedelta(days=1),
        )

        self.client.force_login(self.restaurant)
        response = self.client.get(reverse('donations'))

        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, 'Mark as Completed')

    def test_donor_cannot_mark_donation_completed_directly(self):
        donation = Donations.objects.create(
            user=self.restaurant,
            ngo=self.ngo,
            item=self.item,
            food_name='Vegetable Curry',
            food_type='Vegetables',
            quantity=4,
            status=Donations.STATUS_ACCEPTED_NGO,
            pickup_date=timezone.localdate() + timedelta(days=1),
        )

        self.client.force_login(self.restaurant)
        response = self.client.post(reverse('complete_donation', args=[donation.id]))

        self.assertEqual(response.status_code, 403)
        donation.refresh_from_db()
        self.assertEqual(donation.status, Donations.STATUS_ACCEPTED_NGO)
        self.assertIsNone(donation.received_at)

    def test_assigned_ngo_can_mark_donation_completed_as_received(self):
        donation = Donations.objects.create(
            user=self.restaurant,
            ngo=self.ngo,
            item=self.item,
            food_name='Vegetable Curry',
            food_type='Vegetables',
            quantity=4,
            status=Donations.STATUS_ACCEPTED_NGO,
            pickup_date=timezone.localdate() + timedelta(days=1),
        )

        self.client.force_login(self.ngo)
        response = self.client.post(reverse('receive_donation', args=[donation.id]))

        self.assertRedirects(response, reverse('ngo_donations'))
        donation.refresh_from_db()
        self.assertEqual(donation.status, Donations.STATUS_COMPLETED)
        self.assertIsNotNone(donation.received_at)

    def test_ngo_rejection_keeps_donation_available_for_other_ngos(self):
        donation = Donations.objects.create(
            user=self.restaurant,
            item=self.item,
            food_name='Vegetable Curry',
            food_type='Vegetables',
            quantity=4,
            status=Donations.STATUS_APPROVED,
            pickup_date=timezone.localdate() + timedelta(days=1),
        )

        self.client.force_login(self.ngo)
        response = self.client.post(reverse('reject_donation', args=[donation.id]))

        self.assertRedirects(response, reverse('ngo_donations'))
        donation.refresh_from_db()
        self.assertEqual(donation.status, Donations.STATUS_REJECTED_NGO)
        self.assertIsNone(donation.ngo)

        response = self.client.get(reverse('ngo_donations'))
        self.assertNotContains(response, 'Vegetable Curry')

        self.client.force_login(self.other_ngo)
        response = self.client.get(reverse('ngo_donations'))
        self.assertContains(response, 'Vegetable Curry')
