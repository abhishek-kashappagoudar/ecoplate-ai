from django import forms
from django.contrib.auth.forms import PasswordChangeForm, UserCreationForm
from django.contrib.auth.password_validation import validate_password

from .models import Donations, InventoryItems, User, LocalEvent, DemandPrediction, FoodPreparationPlan


class SignupForm(UserCreationForm):
    ACCOUNT_TYPE_CHOICES = [
        ('', 'Select account type'),
        ('NGO', 'New NGO registering'),
        ('Hotel', 'New Hotel registering'),
        ('Restaurant', 'New Restaurant registering'),
    ]

    name = forms.CharField(max_length=120, label='Account Name')
    email = forms.EmailField(label='Email')
    location = forms.CharField(max_length=200, required=False, help_text="Your city or area")
    business_type = forms.ChoiceField(
        choices=ACCOUNT_TYPE_CHOICES,
        label='Business Type',
        required=True
    )

    class Meta:
        model = User
        fields = ['name', 'email', 'location', 'business_type', 'password1', 'password2']

    def save(self, commit=True):
        user = super().save(commit=False)
        user.username = self.cleaned_data['email']
        user.email = self.cleaned_data['email']
        user.name = self.cleaned_data['name']
        user.location = self.cleaned_data.get('location', '')
        user.business_type = self.cleaned_data['business_type']
        user.role = 'NGO' if user.business_type == 'NGO' else 'User'
        if commit:
            user.save()
        return user


class NGOSignupForm(UserCreationForm):
    name = forms.CharField(max_length=120, label='NGO Name')
    email = forms.EmailField()
    location = forms.CharField(max_length=200, required=False, help_text="Pickup city or service area")

    class Meta:
        model = User
        fields = ['name', 'email', 'location', 'password1', 'password2']

    def save(self, commit=True):
        user = super().save(commit=False)
        user.username = self.cleaned_data['email']
        user.email = self.cleaned_data['email']
        user.name = self.cleaned_data['name']
        user.location = self.cleaned_data.get('location', '')
        user.business_type = 'NGO'
        user.role = 'NGO'
        if commit:
            user.save()
        return user


class InventoryItemForm(forms.ModelForm):
    class Meta:
        model = InventoryItems
        fields = ['item_name', 'category', 'quantity', 'expiry_date']
        widgets = {'expiry_date': forms.DateInput(attrs={'type': 'date'})}
        labels = {'item_name': 'Item Name', 'expiry_date': 'Expiry Date'}

    def clean_quantity(self):
        quantity = self.cleaned_data['quantity']
        if quantity <= 0:
            raise forms.ValidationError('Quantity must be greater than zero.')
        return quantity


class AdminInventoryItemForm(InventoryItemForm):
    class Meta(InventoryItemForm.Meta):
        fields = ['user', 'item_name', 'category', 'quantity', 'expiry_date']
        labels = {
            **InventoryItemForm.Meta.labels,
            'user': 'Hotel or Restaurant',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['user'].queryset = User.objects.filter(
            role='User',
            business_type__in=['Hotel', 'Restaurant'],
        ).order_by('business_type', 'name', 'email')
        self.fields['user'].empty_label = 'Select hotel or restaurant'


class DonationForm(forms.ModelForm):
    class Meta:
        model = Donations
        fields = ['item', 'quantity', 'ngo']
        labels = {
            'item': 'Select Food from Inventory',
            'ngo': 'Select NGO Platform (optional)',
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['item'].required = True
        self.fields['item'].empty_label = 'Select an item to donate'
        self.fields['ngo'].queryset = User.objects.filter(role='NGO')
        self.fields['ngo'].empty_label = 'Select an NGO'
        self.fields['ngo'].required = False
        if user:
            self.fields['item'].queryset = InventoryItems.objects.filter(
                user=user
            ).exclude(status__in=['Used', 'Donated'])

    def clean(self):
        cleaned = super().clean()
        item = cleaned.get('item')
        quantity = cleaned.get('quantity')
        ngo = cleaned.get('ngo')
        
        if not item:
            self.add_error('item', 'Please select an item to donate.')
        if quantity is not None and quantity <= 0:
            self.add_error('quantity', 'Quantity must be greater than zero.')
        elif item and quantity:
            if quantity > item.quantity:
                self.add_error('quantity', 'Donation quantity cannot exceed available quantity.')
        return cleaned


class PredictionForm(forms.Form):
    date = forms.DateField(widget=forms.DateInput(attrs={'type': 'date'}), label='Select Date')
    item = forms.ModelChoiceField(queryset=InventoryItems.objects.none(), label='Select Item')

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        if user:
            self.fields['item'].queryset = InventoryItems.objects.filter(user=user)


class LocalEventForm(forms.ModelForm):
    """Form for creating and editing local events"""
    class Meta:
        model = LocalEvent
        fields = ['event_name', 'event_type', 'description', 'event_date', 'event_time', 'location', 'estimated_attendees']
        widgets = {
            'event_date': forms.DateInput(attrs={'type': 'date'}),
            'event_time': forms.TimeInput(attrs={'type': 'time'}),
            'description': forms.Textarea(attrs={'rows': 3}),
        }
        labels = {
            'event_name': 'Event Name',
            'event_type': 'Event Type',
            'description': 'Description (optional)',
            'event_date': 'Event Date',
            'event_time': 'Event Time (optional)',
            'location': 'Location',
            'estimated_attendees': 'Estimated Attendees',
        }

    def clean_estimated_attendees(self):
        attendees = self.cleaned_data.get('estimated_attendees')
        if attendees and attendees < 0:
            raise forms.ValidationError('Attendees must be a positive number.')
        return attendees

    def clean_event_date(self):
        from django.utils import timezone
        event_date = self.cleaned_data.get('event_date')
        if event_date and event_date < timezone.localdate():
            raise forms.ValidationError('Event date cannot be in the past.')
        return event_date


class DemandPredictionForm(forms.ModelForm):
    """Form for viewing and saving demand predictions"""
    class Meta:
        model = DemandPrediction
        fields = ['event', 'item', 'prediction_date']
        widgets = {
            'prediction_date': forms.DateInput(attrs={'type': 'date'}),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        if user:
            self.fields['event'].queryset = LocalEvent.objects.filter(user=user, is_active=True)
            self.fields['item'].queryset = InventoryItems.objects.filter(user=user)


class FoodPreparationPlanForm(forms.ModelForm):
    """Form for creating food preparation plans"""
    class Meta:
        model = FoodPreparationPlan
        fields = ['plan_name', 'event', 'plan_date', 'description', 'estimated_servings', 'notes']
        widgets = {
            'plan_date': forms.DateInput(attrs={'type': 'date'}),
            'description': forms.Textarea(attrs={'rows': 2}),
            'notes': forms.Textarea(attrs={'rows': 3}),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        if user:
            self.fields['event'].queryset = LocalEvent.objects.filter(user=user, is_active=True)


class ProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ['name', 'email', 'location', 'business_type']
        widgets = {
            'business_type': forms.Select(choices=[('', 'Select Type')] + list(User._meta.get_field('business_type').choices))
        }


class UserPasswordChangeForm(PasswordChangeForm):
    pass


class ForgotPasswordEmailForm(forms.Form):
    email = forms.EmailField(label='Registered Email')

    def __init__(self, *args, **kwargs):
        self.user = None
        super().__init__(*args, **kwargs)

    def clean_email(self):
        email = self.cleaned_data['email'].strip()
        self.user = User.objects.filter(email__iexact=email, is_active=True).first()
        if not self.user:
            raise forms.ValidationError('No active account is registered with this email.')
        return email


class OTPVerifyForm(forms.Form):
    otp = forms.CharField(label='OTP', max_length=6, min_length=6)


class OTPPasswordResetForm(forms.Form):
    new_password1 = forms.CharField(label='New Password', widget=forms.PasswordInput)
    new_password2 = forms.CharField(label='Confirm New Password', widget=forms.PasswordInput)

    def __init__(self, user, *args, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)

    def clean(self):
        cleaned = super().clean()
        password1 = cleaned.get('new_password1')
        password2 = cleaned.get('new_password2')

        if password1 and password2 and password1 != password2:
            self.add_error('new_password2', 'Passwords do not match.')

        if password1 and self.user:
            validate_password(password1, self.user)

        return cleaned

    def save(self):
        self.user.set_password(self.cleaned_data['new_password1'])
        self.user.save(update_fields=['password'])
        return self.user
