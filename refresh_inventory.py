import random
from datetime import timedelta
from django.utils import timezone
from core.models import User, InventoryItems

def run():
    today = timezone.localdate()
    users = User.objects.filter(business_type__in=['Hotel', 'Restaurant'])
    items = InventoryItems.objects.filter(user__in=users)
    
    count = 0
    for item in items:
        # Jump expiry date 3 to 5 days into the future
        days_to_add = random.randint(3, 5)
        item.expiry_date = today + timedelta(days=days_to_add)
        item.save()
        item.refresh_status()
        count += 1
        
    print(f"Successfully updated {count} inventory items across hotels and restaurants.")

if __name__ == '__main__':
    run()
