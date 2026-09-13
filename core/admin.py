from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import Donations, InventoryItems, NGOResponse, Notification, Predictions, User, WasteRecords


@admin.register(User)
class EcoPlateUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (('EcoPlate', {'fields': ('name', 'role', 'location', 'business_type')}),)
    list_display = ('email', 'name', 'role', 'business_type', 'is_staff')


@admin.register(InventoryItems)
class InventoryItemsAdmin(admin.ModelAdmin):
    list_display = ('item_name', 'category', 'user', 'quantity', 'expiry_date', 'status')
    list_filter = ('category', 'status', 'user__business_type')
    search_fields = ('item_name', 'user__name', 'user__email')


@admin.register(Donations)
class DonationsAdmin(admin.ModelAdmin):
    list_display = ('display_food_name', 'user', 'ngo', 'quantity', 'status', 'donated_at')
    list_filter = ('status', 'food_type', 'user__business_type')
    search_fields = ('food_name', 'item__item_name', 'user__name', 'user__email', 'ngo__name', 'ngo__email')


admin.site.register(WasteRecords)
admin.site.register(NGOResponse)
admin.site.register(Notification)
admin.site.register(Predictions)

# Register your models here.
