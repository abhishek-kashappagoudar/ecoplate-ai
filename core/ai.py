from django.db.models import Avg, Sum
from django.utils import timezone
from datetime import timedelta

from .models import Donations, InventoryItems, WasteRecords, LocalEvent


class EcoWasteAI:
    """Small local prediction engine trained from the user's waste history."""

    RUSH_MONTH_DAYS = {1, 5, 10, 15, 20, 25, 31}

    def __init__(self, user):
        self.user = user
        self.today = timezone.localdate()

    def predict(self, item, target_date):
        records = list(
            WasteRecords.objects.filter(user=self.user)
            .select_related('item')
            .order_by('date')
        )
        if len(records) >= 4:
            predicted, confidence = self._linear_prediction(records, item, target_date)
            engine = 'Local AI regression'
        else:
            predicted, confidence = self._heuristic_prediction(item, target_date)
            engine = 'AI fallback model'

        predicted = round(max(0, min(predicted, item.quantity)), 2)
        suggestion = self._suggestion(item, predicted, target_date, confidence)
        return {
            'predicted_waste': predicted,
            'suggestion': suggestion,
            'confidence': confidence,
            'engine': engine,
        }

    def predict_inventory_need(self, item, target_date):
        factor, demand_level = self._date_demand_factor(target_date)
        inventory_needed = round(max(item.quantity * factor, 0), 2)
        extra_required = round(max(inventory_needed - item.quantity, 0), 2)
        confidence = 88 if demand_level == 'Rush' else 78
        suggestion = self._inventory_need_suggestion(
            item,
            target_date,
            inventory_needed,
            extra_required,
            demand_level,
            confidence,
        )
        return {
            'predicted_waste': inventory_needed,
            'inventory_needed': inventory_needed,
            'extra_required': extra_required,
            'demand_level': demand_level,
            'demand_factor': factor,
            'suggestion': suggestion,
            'confidence': confidence,
            'engine': 'Date-based inventory forecast',
        }

    def _date_demand_factor(self, target_date):
        if target_date.day in self.RUSH_MONTH_DAYS:
            return 1.35, 'Rush'
        return 1.0, 'Normal'

    def _linear_prediction(self, records, item, target_date):
        xs = [self._features(record.item, record.date) for record in records]
        ys = [float(record.quantity_wasted) for record in records]
        target = self._features(item, target_date)
        means = [sum(column) / len(column) for column in zip(*xs)]
        y_mean = sum(ys) / len(ys)

        prediction = y_mean
        for index, mean in enumerate(means):
            column = [row[index] for row in xs]
            numerator = sum((value - mean) * (ys[pos] - y_mean) for pos, value in enumerate(column))
            denominator = sum((value - mean) ** 2 for value in column) or 1
            slope = numerator / denominator
            prediction += slope * (target[index] - mean)

        confidence = min(92, 55 + len(records) * 4)
        return prediction, confidence

    def _heuristic_prediction(self, item, target_date):
        item_average = WasteRecords.objects.filter(user=self.user, item=item).aggregate(
            average=Avg('quantity_wasted')
        )['average']
        if item_average is not None:
            return float(item_average), 62

        days_to_expiry = (item.expiry_date - target_date).days
        if days_to_expiry < 0:
            risk_factor = 0.7
        elif days_to_expiry <= 3:
            risk_factor = 0.35
        else:
            risk_factor = 0.15
        return item.quantity * risk_factor, 48

    def _features(self, item, target_date):
        days_to_expiry = (item.expiry_date - target_date).days
        donation_total = Donations.objects.filter(user=self.user, item=item).aggregate(
            total=Avg('quantity')
        )['total'] or 0
        return [
            float(item.quantity),
            float(max(-7, min(30, days_to_expiry))),
            float(donation_total),
            float(target_date.weekday()),
        ]

    def _suggestion(self, item, predicted, target_date, confidence):
        days_to_expiry = (item.expiry_date - target_date).days
        if predicted >= item.quantity * 0.45 or days_to_expiry < 0:
            return f'High waste risk detected with {confidence}% confidence. Donate at least 40% of {item.item_name} or mark it for immediate use.'
        if predicted >= item.quantity * 0.25 or days_to_expiry <= 3:
            return f'Moderate waste risk detected with {confidence}% confidence. Increase donations by 30% and use {item.item_name} in the next meal plan.'
        return f'Low waste risk detected with {confidence}% confidence. Keep tracking {item.item_name} and maintain the current usage pace.'

    def _inventory_need_suggestion(self, item, target_date, inventory_needed, extra_required, demand_level, confidence):
        if demand_level == 'Rush':
            return (
                f'{target_date.day} is treated as a rush day with {confidence}% confidence. '
                f'Keep about {inventory_needed} units of {item.item_name} ready'
                f'{f", including {extra_required} extra units" if extra_required else ""}.'
            )
        return (
            f'{target_date.day} is treated as a normal day with {confidence}% confidence. '
            f'Keep about {inventory_needed} units of {item.item_name}; avoid overstocking for this date.'
        )
    
    # ===== ADVANCED PREDICTION METHODS =====
    
    def predict_next_days(self, days=7):
        """
        Predict food demand for the next N days.
        Returns daily predictions with confidence scores.
        """
        predictions = []
        
        for day_offset in range(days):
            target_date = self.today + timedelta(days=day_offset)
            
            # Get all active inventory items
            items = InventoryItems.objects.filter(user=self.user, status='Active')
            
            day_total_waste = 0
            day_predictions = []
            
            for item in items:
                if item.expiry_date >= target_date:
                    try:
                        item_prediction = self.predict(item, target_date)
                        day_total_waste += item_prediction['predicted_waste']
                        day_predictions.append({
                            'item': item.item_name,
                            'category': item.category,
                            'waste': item_prediction['predicted_waste'],
                            'confidence': item_prediction['confidence'],
                        })
                    except:
                        pass
            
            predictions.append({
                'date': target_date,
                'date_str': target_date.strftime('%a, %b %d'),
                'total_waste': round(day_total_waste, 2),
                'items': day_predictions,
                'avg_confidence': round(sum(p['confidence'] for p in day_predictions) / max(len(day_predictions), 1), 0),
            })
        
        return predictions
    
    def predict_ingredients(self):
        """
        Predict raw ingredient breakdown for next 7 days.
        Returns ingredients with suggested quantities.
        """
        # Get ingredients from current inventory
        items = InventoryItems.objects.filter(user=self.user, status='Active')
        
        ingredient_map = {
            'Rice': ['rice', 'basmati', 'jasmine'],
            'Wheat/Flour': ['wheat', 'flour', 'atta', 'maida'],
            'Chapati/Bread': ['bread', 'chapati', 'roti', 'naan', 'paratha'],
            'Paneer': ['paneer', 'cottage cheese'],
            'Meat': ['meat', 'chicken', 'mutton', 'beef', 'pork', 'fish'],
            'Milk Products': ['milk', 'yogurt', 'curd', 'butter', 'ghee', 'cream'],
            'Vegetables': ['vegetable', 'carrot', 'onion', 'potato', 'tomato', 'broccoli', 'spinach'],
            'Oil/Spices': ['oil', 'spice', 'salt', 'pepper', 'turmeric', 'cumin'],
            'Other': [],
        }
        
        ingredient_data = {}
        
        for item in items:
            category = self._ingredient_category(item, ingredient_map)
            
            if category not in ingredient_data:
                ingredient_data[category] = {
                    'total_qty': 0,
                    'items': [],
                    'expiry_dates': [],
                }
            
            ingredient_data[category]['total_qty'] += item.quantity
            ingredient_data[category]['items'].append(item.item_name)
            ingredient_data[category]['expiry_dates'].append(item.expiry_date)
        
        # Convert quantities to servings
        serving_map = {
            'Rice': 0.15,  # 150g per plate
            'Wheat/Flour': 0.08,  # 80g per chapati
            'Chapati/Bread': 1,  # 1 per serving
            'Paneer': 0.1,  # 100g per serving
            'Meat': 0.15,  # 150g per serving
            'Milk Products': 0.2,  # 200ml per serving
            'Vegetables': 0.15,  # 150g per serving
            'Oil/Spices': 0.02,  # 20ml per serving
            'Other': 1,
        }
        
        result = {}
        for category, data in ingredient_data.items():
            serving_multiplier = serving_map.get(category, 1)
            servings = int(data['total_qty'] / serving_multiplier) if serving_multiplier > 0 else 0
            
            # Determine urgency
            min_expiry = min(data['expiry_dates']) if data['expiry_dates'] else self.today + timedelta(days=30)
            days_to_expiry = (min_expiry - self.today).days
            
            urgency = 'Critical' if days_to_expiry < 0 else 'High' if days_to_expiry <= 3 else 'Medium' if days_to_expiry <= 7 else 'Low'
            
            result[category] = {
                'quantity': round(data['total_qty'], 2),
                'unit': 'units',
                'servings': servings,
                'items': data['items'],
                'min_expiry': min_expiry,
                'days_to_expiry': days_to_expiry,
                'urgency': urgency,
            }
        
        return result
    
    def get_past_vs_future_data(self, days_lookback=30, days_forward=7):
        """
        Get past waste data vs future predictions for chart comparison.
        """
        # Past data
        past_data = []
        for day_offset in range(days_lookback, 0, -1):
            date = self.today - timedelta(days=day_offset)
            waste = WasteRecords.objects.filter(
                user=self.user,
                date=date
            ).aggregate(total=Sum('quantity_wasted'))['total'] or 0
            past_data.append({
                'date': date,
                'date_str': date.strftime('%b %d'),
                'waste': float(waste),
                'type': 'past',
            })
        
        # Future predictions
        future_predictions = self.predict_next_days(days_forward)
        future_data = [
            {
                'date': p['date'],
                'date_str': p['date_str'],
                'waste': p['total_waste'],
                'type': 'future',
            }
            for p in future_predictions
        ]
        
        all_data = past_data + future_data
        
        return {
            'all_data': all_data,
            'past_data': past_data,
            'future_data': future_data,
            'past_labels': [d['date_str'] for d in past_data],
            'past_values': [d['waste'] for d in past_data],
            'future_labels': [d['date_str'] for d in future_data],
            'future_values': [d['waste'] for d in future_data],
            'all_labels': [d['date_str'] for d in all_data],
            'all_values': [d['waste'] for d in all_data],
        }
    
    def get_expiring_inventory(self, days_lookback=1):
        """
        Get inventory items expiring soon with predictions.
        """
        cutoff_date = self.today + timedelta(days=days_lookback)
        
        expiring = InventoryItems.objects.filter(
            user=self.user,
            expiry_date__lte=cutoff_date,
            status__in=['Active', 'Expiring Soon']
        ).order_by('expiry_date')
        
        result = []
        for item in expiring:
            days_remaining = (item.expiry_date - self.today).days
            
            try:
                prediction = self.predict(item, self.today)
                predicted_waste = prediction['predicted_waste']
            except:
                predicted_waste = item.quantity * 0.5
            
            result.append({
                'item': item,
                'item_name': item.item_name,
                'quantity': item.quantity,
                'expiry_date': item.expiry_date,
                'days_remaining': days_remaining,
                'status': 'Expired' if days_remaining < 0 else 'Expiring Today' if days_remaining == 0 else f'Expires in {days_remaining} days',
                'predicted_waste': round(predicted_waste, 2),
                'can_save': round(item.quantity - predicted_waste, 2),
                'urgency': 'Critical' if days_remaining <= 0 else 'High' if days_remaining <= 1 else 'Medium' if days_remaining <= 3 else 'Low',
            })
        
        return result
    
    def get_event_based_recommendations(self):
        """
        Get recommendations based on upcoming events.
        """
        upcoming_events = LocalEvent.objects.filter(
            user=self.user,
            is_active=True,
            event_date__gte=self.today,
            event_date__lte=self.today + timedelta(days=30)
        ).order_by('event_date')[:5]
        
        recommendations = []
        for event in upcoming_events:
            days_away = (event.event_date - self.today).days
            
            # Get items expiring around event date
            expiring_around_event = InventoryItems.objects.filter(
                user=self.user,
                expiry_date__lte=event.event_date,
                expiry_date__gte=self.today,
                status='Active'
            )
            
            recommendations.append({
                'event': event,
                'event_name': event.event_name,
                'event_type': event.event_type,
                'event_date': event.event_date,
                'days_away': days_away,
                'attendees': event.estimated_attendees,
                'expiring_items': list(expiring_around_event.values_list('item_name', flat=True)),
                'suggestion': f"Use expiring items for {event.event_name}. Prepare {event.estimated_attendees} servings.",
            })
        
        return recommendations
    
    def _categorize_ingredient(self, item_name, ingredient_map):
        """Categorize an item into ingredient groups."""
        item_lower = item_name.lower()
        
        for category, keywords in ingredient_map.items():
            if category != 'Other':
                for keyword in keywords:
                    if keyword in item_lower:
                        return category
        
        return 'Other'

    def _ingredient_category(self, item, ingredient_map):
        if getattr(item, 'category', None) and item.category != 'Other':
            return item.category
        return self._categorize_ingredient(item.item_name, ingredient_map)


class FoodDemandAI:
    """AI engine for predicting food demand based on events and historical consumption patterns."""
    
    RUSH_MONTH_DAYS = {1, 5, 10, 15, 20, 25, 31}
    
    def __init__(self, user):
        self.user = user
        self.today = timezone.localdate()
        self._base_daily_consumption = None
        self._next_week_events_by_date = None
    
    def predict_demand_for_event(self, event):
        """
        Predict food demand for a specific event.
        
        Returns:
            {
                'total_demand': float,
                'per_person': float,
                'confidence': float,
                'reason': str,
                'suggestions': {
                    'high_demand_items': list,
                    'quantity_recommendations': dict,
                }
            }
        """
        days_to_event = (event.event_date - self.today).days
        event_type_multiplier = self._get_event_multiplier(event.event_type)
        base_daily_consumption = self._calculate_base_daily_consumption()
        
        if event.event_date.day in self.RUSH_MONTH_DAYS:
            base_daily_consumption *= 1.35
        else:
            base_daily_consumption *= 1.0
        
        # Calculate demand based on event details
        estimated_demand = base_daily_consumption * event_type_multiplier
        per_person_demand = estimated_demand / max(event.estimated_attendees, 1)
        total_demand = estimated_demand * max(event.estimated_attendees, 1)
        
        # Adjust based on time until event
        if days_to_event < 0:
            confidence = 0
            reason = "Event has already occurred."
        elif days_to_event == 0:
            confidence = 95
            reason = "Event is today. High demand expected."
        elif days_to_event <= 3:
            confidence = 90
            reason = "Event is in next 3 days. Demand prediction is reliable."
            total_demand *= 1.2  # Increase for urgent events
        elif days_to_event <= 7:
            confidence = 75
            reason = "Event is within a week. Reasonable prediction confidence."
        else:
            confidence = 50
            reason = "Event is more than a week away. Prediction may vary."
            total_demand *= 0.8  # Reduce confidence for distant events
        
        suggestions = self._generate_suggestions(event, total_demand, per_person_demand)
        
        return {
            'event': event,
            'total_demand': round(total_demand, 2),
            'per_person': round(per_person_demand, 2),
            'confidence': confidence,
            'reason': reason,
            'suggestions': suggestions,
            'event_type_multiplier': event_type_multiplier,
        }
    
    def predict_demand_next_days(self, days=7):
        """
        Predict food demand for the next N days based on upcoming events and consumption patterns.
        """
        predictions = []
        upcoming_events = LocalEvent.objects.filter(
            user=self.user,
            is_active=True,
            event_date__gte=self.today,
            event_date__lte=self.today + timedelta(days=days)
        ).order_by('event_date')
        
        for event in upcoming_events:
            demand_prediction = self.predict_demand_for_event(event)
            predictions.append(demand_prediction)
        
        return predictions
    
    def predict_daily_demand(self, target_date):
        """
        Predict daily food demand for a specific date.
        """
        if self.today <= target_date <= self.today + timedelta(days=6):
            if self._next_week_events_by_date is None:
                upcoming_events = LocalEvent.objects.filter(
                    user=self.user,
                    is_active=True,
                    event_date__range=(self.today, self.today + timedelta(days=6)),
                ).order_by('event_date')
                self._next_week_events_by_date = {}
                for event in upcoming_events:
                    self._next_week_events_by_date.setdefault(event.event_date, []).append(event)
            events_on_date = self._next_week_events_by_date.get(target_date, [])
        else:
            events_on_date = list(LocalEvent.objects.filter(
                user=self.user,
                is_active=True,
                event_date=target_date,
            ))
        
        base_demand = self._calculate_base_daily_consumption()
        
        if target_date.day in self.RUSH_MONTH_DAYS:
            base_demand *= 1.35
            day_type = "Rush day"
        else:
            base_demand *= 1.0
            day_type = "Normal day"
        
        if events_on_date:
            # Sum demand from all events on that date
            total_event_demand = sum(
                self.predict_demand_for_event(event)['total_demand']
                for event in events_on_date
            )
            total_demand = base_demand + total_event_demand
            reason = f"{day_type}. Demand predicted with {len(events_on_date)} event(s) on this date."
            confidence = 85
        else:
            total_demand = base_demand
            reason = f"{day_type}. Based on historical consumption."
            confidence = 70
        
        return {
            'date': target_date,
            'predicted_demand': round(total_demand, 2),
            'confidence': confidence,
            'reason': reason,
            'has_events': bool(events_on_date),
            'events': [
                {
                    'event_name': event.event_name,
                    'event_type': event.event_type,
                    'estimated_attendees': event.estimated_attendees,
                }
                for event in events_on_date
            ],
        }
    
    def generate_preparation_plan(self, event, inventory_items=None):
        """
        Generate a detailed food preparation plan for an event.
        """
        demand_data = self.predict_demand_for_event(event)
        
        # Get current inventory
        if inventory_items is None:
            inventory_items = InventoryItems.objects.filter(
                user=self.user,
                status__in=['Active', 'Expiring Soon']
            )
        
        # Analyze what to use and what to procure
        available_items = []
        shortage_items = []
        
        for item in inventory_items:
            item_type = self._categorize_item(item)
            if self._is_suitable_for_event(item_type, event.event_type):
                available_items.append({
                    'item': item.item_name,
                    'category': item.category,
                    'available_qty': item.quantity,
                    'expiry_date': item.expiry_date,
                    'urgency': 'Use First' if item.status == 'Expiring Soon' else 'Normal',
                })
        
        # Generate preparation suggestions
        preparation_steps = self._generate_preparation_steps(
            event, 
            demand_data['total_demand'],
            available_items
        )
        
        return {
            'event': event.event_name,
            'event_date': event.event_date,
            'estimated_servings': event.estimated_attendees,
            'total_demand': demand_data['total_demand'],
            'available_items': available_items,
            'preparation_steps': preparation_steps,
            'shopping_list': self._generate_shopping_list(event, available_items, demand_data['total_demand']),
            'timeline': self._generate_prep_timeline(event),
        }
    
    # ===== Helper Methods =====
    
    def _get_event_multiplier(self, event_type):
        """
        Get consumption multiplier based on event type.
        """
        multipliers = {
            'Conference': 1.5,      # Light food, snacks
            'Festival': 3.0,        # Heavy food consumption
            'Wedding': 2.5,         # Full meals
            'Party': 2.0,           # Mixed appetizers, snacks
            'Community Event': 1.8, # Moderate consumption
            'Sports Event': 2.2,    # Energy food
            'Market': 2.5,          # Sampling, sales
            'Other': 1.5,
        }
        return multipliers.get(event_type, 1.5)
    
    def _calculate_base_daily_consumption(self):
        """
        Calculate average daily food consumption from historical data.
        """
        if self._base_daily_consumption is not None:
            return self._base_daily_consumption

        # Sum all items in current inventory
        total_quantity = InventoryItems.objects.filter(
            user=self.user,
            status='Active'
        ).aggregate(total=Sum('quantity'))['total'] or 0
        
        # Get average waste per day from last 30 days
        thirty_days_ago = self.today - timedelta(days=30)
        avg_waste = WasteRecords.objects.filter(
            user=self.user,
            date__gte=thirty_days_ago
        ).aggregate(avg=Avg('quantity_wasted'))['avg'] or 0
        
        # Get average donations per day from last 30 days
        avg_donation = Donations.objects.filter(
            user=self.user,
            pickup_date__gte=thirty_days_ago
        ).aggregate(avg=Avg('quantity'))['avg'] or 0
        
        # Base consumption = average waste + average donation
        base_consumption = avg_waste + avg_donation
        self._base_daily_consumption = max(base_consumption, total_quantity * 0.1)
        return self._base_daily_consumption
    
    def _categorize_item(self, item):
        """Categorize food item by type."""
        category_map = {
            'Grains': 'grain',
            'Bakery': 'grain',
            'Protein': 'protein',
            'Vegetables': 'vegetable',
            'Fruits': 'fruit',
            'Dairy': 'dairy',
            'Beverages': 'other',
            'Prepared Meals': 'other',
            'Desserts': 'other',
            'Spices & Oil': 'other',
        }
        item_category = getattr(item, 'category', None)
        if item_category in category_map:
            return category_map[item_category]

        item_name = item.item_name if hasattr(item, 'item_name') else str(item)
        item_lower = item_name.lower()
        
        if any(word in item_lower for word in ['rice', 'wheat', 'bread', 'pasta', 'grain']):
            return 'grain'
        elif any(word in item_lower for word in ['meat', 'chicken', 'fish', 'beef', 'pork']):
            return 'protein'
        elif any(word in item_lower for word in ['vegetable', 'broccoli', 'carrot', 'spinach']):
            return 'vegetable'
        elif any(word in item_lower for word in ['fruit', 'apple', 'banana', 'orange']):
            return 'fruit'
        elif any(word in item_lower for word in ['dairy', 'milk', 'cheese', 'yogurt']):
            return 'dairy'
        else:
            return 'other'
    
    def _is_suitable_for_event(self, item_type, event_type):
        """Check if an item type is suitable for an event type."""
        suitable = {
            'Conference': ['grain', 'vegetable', 'dairy', 'other'],
            'Festival': ['all'],
            'Wedding': ['all'],
            'Party': ['all'],
            'Community Event': ['grain', 'vegetable', 'protein'],
            'Sports Event': ['protein', 'grain', 'fruit'],
            'Market': ['all'],
            'Other': ['all'],
        }
        suitable_types = suitable.get(event_type, ['other'])
        return 'all' in suitable_types or item_type in suitable_types
    
    def _generate_suggestions(self, event, total_demand, per_person):
        """Generate high-level suggestions for the event."""
        return {
            'total_needed': round(total_demand, 2),
            'per_person': round(per_person, 2),
            'high_demand_items': self._suggest_high_demand_items(event.event_type),
            'quantity_recommendations': self._quantity_recommendations(event.event_type, per_person),
            'dietary_note': f"Prepare for {event.estimated_attendees} attendees with variety.",
        }
    
    def _suggest_high_demand_items(self, event_type):
        """Suggest high-demand food items based on event type."""
        suggestions = {
            'Conference': ['Tea', 'Coffee', 'Biscuits', 'Pastries', 'Sandwiches'],
            'Festival': ['Rice', 'Curry', 'Bread', 'Meat', 'Vegetables'],
            'Wedding': ['Rice', 'Meat', 'Vegetables', 'Desserts', 'Drinks'],
            'Party': ['Appetizers', 'Snacks', 'Drinks', 'Sweets'],
            'Community Event': ['Rice', 'Bread', 'Vegetables', 'Water'],
            'Sports Event': ['Energy Bars', 'Fruits', 'Protein Shakes', 'Water'],
            'Market': ['Sample Items', 'Promotional Food'],
            'Other': ['Standard Items'],
        }
        return suggestions.get(event_type, ['Food Items'])
    
    def _quantity_recommendations(self, event_type, per_person):
        """Generate quantity recommendations per person."""
        recommendations = {
            'Conference': {'per_person_grams': 200, 'portions': 'Snacks'},
            'Festival': {'per_person_grams': 400, 'portions': 'Full meals'},
            'Wedding': {'per_person_grams': 350, 'portions': 'Multi-course'},
            'Party': {'per_person_grams': 300, 'portions': 'Appetizers'},
            'Community Event': {'per_person_grams': 250, 'portions': 'Light meals'},
            'Sports Event': {'per_person_grams': 150, 'portions': 'Energy snacks'},
            'Market': {'per_person_grams': 100, 'portions': 'Samples'},
            'Other': {'per_person_grams': 250, 'portions': 'Standard'},
        }
        return recommendations.get(event_type, {'per_person_grams': 250})
    
    def _generate_preparation_steps(self, event, total_demand, available_items):
        """Generate step-by-step preparation guidance."""
        steps = [
            f"1. Confirm final headcount closer to event date (currently {event.estimated_attendees})",
            f"2. Review available inventory: {len(available_items)} suitable items found",
            f"3. Plan menu covering {total_demand:.0f} units of food",
            "4. Prepare ingredients the day before if possible",
            f"5. Begin main preparation {self._days_before(event.event_date)} day(s) before event",
            "6. Set up serving stations 1 hour before event starts",
        ]
        return steps
    
    def _generate_shopping_list(self, event, available_items, total_demand):
        """Generate a shopping list based on demand and availability."""
        return {
            'event': event.event_name,
            'date': event.event_date,
            'note': f"Prepare for {event.estimated_attendees} people. Total demand: {total_demand:.0f} units",
            'items_to_procure': self._suggest_procure_items(event.event_type, total_demand),
        }
    
    def _suggest_procure_items(self, event_type, total_demand):
        """Suggest items to procure based on event type."""
        return {
            'primary': [f"Bulk {item} ({total_demand * 0.3:.0f} units)" for item in ['Rice', 'Vegetables', 'Protein']],
            'secondary': [f"Condiments and {item}" for item in ['Spices', 'Oil']],
        }
    
    def _generate_prep_timeline(self, event):
        """Generate a preparation timeline for the event."""
        days_away = (event.event_date - self.today).days
        
        timeline = {}
        
        if days_away >= 7:
            timeline['7 days before'] = 'Check inventory, plan menu'
        if days_away >= 3:
            timeline['3 days before'] = 'Shop for additional items, prep vegetables'
        if days_away >= 1:
            timeline['1 day before'] = 'Marinate meats, prepare sauces, set up serving area'
        timeline['On event day'] = 'Final cooking, garnishing, plating'
        timeline['After event'] = 'Clean up, store leftovers, waste tracking'
        
        return timeline
    
    def _days_before(self, event_date):
        """Calculate days before event."""
        days = (event_date - self.today).days
        if days <= 0:
            return 0
        elif days == 1:
            return 1
        else:
            return min(days, 3)  # Max 3 days
