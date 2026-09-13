from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils import timezone


class User(AbstractUser):
    ROLE_CHOICES = [('User', 'User'), ('NGO', 'NGO'), ('Admin', 'Admin')]

    name = models.CharField(max_length=120)
    email = models.EmailField(unique=True)
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='User')
    location = models.CharField(max_length=200, blank=True, null=True, help_text="City or area location for event recommendations")
    business_type = models.CharField(max_length=100, blank=True, null=True, choices=[
        ('Home', 'Home'),
        ('Hotel', 'Hotel'),
        ('Restaurant', 'Restaurant'),
        ('Cafe', 'Cafe'),
        ('Catering', 'Catering'),
        ('NGO', 'NGO'),
        ('Other', 'Other'),
    ], help_text="Type of establishment for food preparation context")

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['username', 'name']

    def __str__(self):
        return self.name or self.email


class InventoryItems(models.Model):
    EXPIRING_SOON_DAYS = 3
    CATEGORY_CHOICES = [
        ('Grains', 'Grains'),
        ('Protein', 'Protein'),
        ('Vegetables', 'Vegetables'),
        ('Fruits', 'Fruits'),
        ('Dairy', 'Dairy'),
        ('Bakery', 'Bakery'),
        ('Beverages', 'Beverages'),
        ('Prepared Meals', 'Prepared Meals'),
        ('Desserts', 'Desserts'),
        ('Spices & Oil', 'Spices & Oil'),
        ('Other', 'Other'),
    ]

    STATUS_CHOICES = [
        ('Active', 'Active'),
        ('Expiring Soon', 'Expiring Soon'),
        ('Expired', 'Expired'),
        ('Used', 'Used'),
        ('Donated', 'Donated'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE)
    item_name = models.CharField(max_length=120)
    category = models.CharField(max_length=30, choices=CATEGORY_CHOICES, default='Other')
    quantity = models.FloatField()
    expiry_date = models.DateField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Active')

    class Meta:
        ordering = ['expiry_date', 'category', 'item_name']

    def refresh_status(self, save=True):
        today = timezone.localdate()
        if self.status in ['Used', 'Donated']:
            return self.status
        if self.expiry_date < today:
            self.status = 'Expired'
        elif (self.expiry_date - today).days <= self.EXPIRING_SOON_DAYS:
            self.status = 'Expiring Soon'
        else:
            self.status = 'Active'
        if save:
            self.save(update_fields=['status'])
        return self.status

    def __str__(self):
        return f'{self.item_name} ({self.category})'


class WasteRecords(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    item = models.ForeignKey(InventoryItems, on_delete=models.CASCADE)
    quantity_wasted = models.FloatField()
    date = models.DateField(default=timezone.localdate)

    class Meta:
        ordering = ['-date']
        constraints = [
            models.UniqueConstraint(fields=['user', 'item', 'date'], name='unique_daily_waste_record')
        ]

    def __str__(self):
        return f'{self.item.item_name} - {self.quantity_wasted}'


class Donations(models.Model):
    STATUS_PENDING_ADMIN = 'Pending Admin Approval'
    STATUS_APPROVED = 'Approved'
    STATUS_REJECTED_ADMIN = 'Rejected by Admin'
    STATUS_ACCEPTED_NGO = 'Accepted by NGO'
    STATUS_REJECTED_NGO = 'Rejected by NGO'
    STATUS_COMPLETED = 'Completed'
    STATUS_LEGACY_PENDING = 'Pending'
    STATUS_LEGACY_ACCEPTED = 'Accepted'
    STATUS_LEGACY_REJECTED = 'Rejected'
    STATUS_CHOICES = [
        (STATUS_PENDING_ADMIN, STATUS_PENDING_ADMIN),
        (STATUS_APPROVED, STATUS_APPROVED),
        (STATUS_REJECTED_ADMIN, STATUS_REJECTED_ADMIN),
        (STATUS_ACCEPTED_NGO, STATUS_ACCEPTED_NGO),
        (STATUS_REJECTED_NGO, STATUS_REJECTED_NGO),
        (STATUS_COMPLETED, STATUS_COMPLETED),
        (STATUS_LEGACY_PENDING, STATUS_LEGACY_PENDING),
        (STATUS_LEGACY_ACCEPTED, STATUS_LEGACY_ACCEPTED),
        (STATUS_LEGACY_REJECTED, STATUS_LEGACY_REJECTED),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE)
    ngo = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='received_donations')
    item = models.ForeignKey(InventoryItems, on_delete=models.CASCADE, null=True, blank=True)
    food_name = models.CharField(max_length=120, blank=True)
    food_type = models.CharField(max_length=30, choices=InventoryItems.CATEGORY_CHOICES, default='Other')
    quantity = models.FloatField()
    status = models.CharField(max_length=30, choices=STATUS_CHOICES, default=STATUS_PENDING_ADMIN)
    expiry_time = models.DateTimeField(null=True, blank=True)
    pickup_location = models.CharField(max_length=200, blank=True)
    contact_details = models.TextField(blank=True)
    pickup_date = models.DateField()
    donated_at = models.DateTimeField(default=timezone.now)
    approved_at = models.DateTimeField(null=True, blank=True)
    rejected_at = models.DateTimeField(null=True, blank=True)
    accepted_at = models.DateTimeField(null=True, blank=True)
    received_at = models.DateTimeField(null=True, blank=True)
    admin_reviewer = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='reviewed_donations',
    )

    class Meta:
        ordering = ['pickup_date']

    @property
    def display_food_name(self):
        if self.food_name:
            return self.food_name
        if self.item:
            return self.item.item_name
        return 'Food donation'

    @property
    def display_food_type(self):
        if self.food_type:
            return self.food_type
        if self.item:
            return self.item.category
        return 'Other'

    @property
    def display_expiry_time(self):
        if self.expiry_time:
            return self.expiry_time
        if self.item:
            return self.item.expiry_date
        return None

    @property
    def display_pickup_location(self):
        return self.pickup_location or self.user.location or 'Pickup location not provided'

    def __str__(self):
        return f'{self.display_food_name} - {self.status}'


class NGOResponse(models.Model):
    RESPONSE_ACCEPTED = 'Accepted by NGO'
    RESPONSE_REJECTED = 'Rejected by NGO'
    RESPONSE_CHOICES = [
        (RESPONSE_ACCEPTED, RESPONSE_ACCEPTED),
        (RESPONSE_REJECTED, RESPONSE_REJECTED),
    ]

    donation = models.ForeignKey(Donations, on_delete=models.CASCADE, related_name='ngo_responses')
    ngo = models.ForeignKey(User, on_delete=models.CASCADE, related_name='ngo_responses')
    response = models.CharField(max_length=30, choices=RESPONSE_CHOICES)
    responded_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ['-responded_at']
        constraints = [
            models.UniqueConstraint(fields=['donation', 'ngo'], name='unique_ngo_response_per_donation')
        ]

    def __str__(self):
        return f'{self.ngo} - {self.donation.display_food_name} - {self.response}'


class Notification(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True, related_name='notifications')
    donation = models.ForeignKey(Donations, on_delete=models.CASCADE, null=True, blank=True, related_name='notifications')
    target_role = models.CharField(max_length=20, blank=True)
    message = models.TextField()
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.message[:80]


class Predictions(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    item = models.ForeignKey(InventoryItems, on_delete=models.CASCADE)
    predicted_waste = models.FloatField()
    suggestion = models.TextField()
    date = models.DateField(default=timezone.localdate)

    class Meta:
        ordering = ['-date']

    def __str__(self):
        return f'{self.item.item_name} prediction'


class LocalEvent(models.Model):
    """Stores local events that impact food demand (e.g., conferences, festivals, parties)"""
    EVENT_TYPE_CHOICES = [
        ('Conference', 'Conference'),
        ('Festival', 'Festival'),
        ('Wedding', 'Wedding'),
        ('Party', 'Party'),
        ('Community Event', 'Community Event'),
        ('Sports Event', 'Sports Event'),
        ('Market', 'Market'),
        ('Other', 'Other'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, help_text="User/business tracking this event")
    event_name = models.CharField(max_length=200)
    event_type = models.CharField(max_length=50, choices=EVENT_TYPE_CHOICES)
    description = models.TextField(blank=True, null=True)
    event_date = models.DateField()
    event_time = models.TimeField(blank=True, null=True)
    location = models.CharField(max_length=200)
    estimated_attendees = models.IntegerField(default=0, help_text="Expected number of people")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['event_date']
        verbose_name = 'Local Event'
        verbose_name_plural = 'Local Events'
    
    def __str__(self):
        return f'{self.event_name} - {self.event_date}'
    
    def days_until_event(self):
        from datetime import date
        delta = self.event_date - timezone.localdate()
        return delta.days


class DemandPrediction(models.Model):
    """Stores AI-generated food demand predictions based on events and historical data"""
    CONFIDENCE_LEVEL = [
        ('Low', 'Low'),
        ('Medium', 'Medium'),
        ('High', 'High'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    event = models.ForeignKey(LocalEvent, on_delete=models.CASCADE, null=True, blank=True)
    item = models.ForeignKey(InventoryItems, on_delete=models.CASCADE, null=True, blank=True)
    prediction_date = models.DateField()
    predicted_demand = models.FloatField(help_text="Predicted quantity needed")
    confidence_level = models.CharField(max_length=20, choices=CONFIDENCE_LEVEL, default='Medium')
    confidence_score = models.FloatField(default=0, help_text="Confidence score 0-100")
    reason = models.TextField(help_text="Why this demand was predicted")
    preparation_suggestion = models.TextField(help_text="What to prepare and how much")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-prediction_date']
        verbose_name = 'Demand Prediction'
        verbose_name_plural = 'Demand Predictions'
    
    def __str__(self):
        return f'{self.item or "General"} demand on {self.prediction_date}'


class FoodPreparationPlan(models.Model):
    """Stores food preparation plans generated from demand predictions"""
    STATUS_CHOICES = [
        ('Planned', 'Planned'),
        ('In Progress', 'In Progress'),
        ('Completed', 'Completed'),
        ('Cancelled', 'Cancelled'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    event = models.ForeignKey(LocalEvent, on_delete=models.CASCADE, null=True, blank=True)
    plan_name = models.CharField(max_length=200)
    plan_date = models.DateField()
    description = models.TextField(blank=True)
    items_to_prepare = models.TextField(help_text="JSON list of items with quantities")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Planned')
    estimated_servings = models.IntegerField(default=0)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-plan_date']
        verbose_name = 'Food Preparation Plan'
        verbose_name_plural = 'Food Preparation Plans'
    
    def __str__(self):
        return f'{self.plan_name} - {self.plan_date}'
