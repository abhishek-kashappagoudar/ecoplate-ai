# EcoPlate AI - Food Demand Prediction System
## Enhancement Documentation

### Overview
The Food Demand Prediction System is a new AI-powered feature added to EcoPlate AI that predicts food demand based on upcoming events and historical consumption data. This system helps restaurants, catering businesses, and food service providers optimize their food preparation, reduce waste, and improve operational efficiency.

---

## New Features

### 1. **Event Management System**
**Location**: `/events/`

#### What It Does:
- Create and manage local events (conferences, festivals, weddings, parties, community events, sports events)
- Track event details: date, time, location, estimated attendees, event type
- View upcoming and past events
- Archive or delete events

#### Key Fields:
- **Event Name**: Name of the event
- **Event Type**: Select from predefined types (Conference, Festival, Wedding, Party, Community Event, Sports Event, Market, Other)
- **Date & Time**: When the event occurs
- **Location**: Where the event is held
- **Estimated Attendees**: Expected number of people
- **Description**: Additional details about the event

#### Use Case:
A restaurant owner can create an event for a wedding reception on June 15, 2026, expecting 150 guests at their venue. The system will use this information to predict food demand and suggest preparation plans.

---

### 2. **Food Demand Prediction Engine**
**Location**: `/demand-prediction/`

#### What It Does:
- Analyzes upcoming events to predict food demand
- Calculates total demand and per-person consumption
- Provides confidence scores based on data availability and event proximity
- Suggests high-demand food items based on event type
- Generates 7-day demand forecasts

#### How It Works:
1. **Event Type Analysis**: Different event types have different food consumption patterns
   - Festival: 3.0x multiplier (heavy consumption)
   - Wedding: 2.5x multiplier (full meals)
   - Sports Event: 2.2x multiplier (energy food)
   - Conference: 1.5x multiplier (light snacks)
   - etc.

2. **Historical Data**: Uses past consumption data from your waste records and donations to establish baselines

3. **Time-Based Adjustments**: 
   - Same-day events: 95% confidence
   - Within 3 days: 90% confidence
   - Within 7 days: 75% confidence
   - More than 7 days: 50% confidence

4. **Confidence Scores**: Provided to help you understand reliability of predictions

#### Example Output:
```
Event: Company Annual Dinner
Date: June 20, 2026
Attendees: 200
Predicted Demand: 8,000 units
Per Person: 40 units
Confidence: 90%
Recommended Items: Rice, Chicken, Vegetables, Bread
Preparation Timeline: 3 days before = prep ingredients, 1 day before = prep sauces
```

---

### 3. **Food Preparation Planning**
**Location**: `/food-preparation-plan/`

#### What It Does:
- Creates detailed food preparation plans based on event demands
- Suggests which inventory items to use (prioritizing items expiring soon)
- Generates shopping lists for missing items
- Provides step-by-step preparation timeline
- Tracks plan status (Planned → In Progress → Completed)

#### Components:

##### A. Preparation Steps:
1. Confirm final headcount
2. Review available inventory
3. Plan menu covering demand
4. Prepare ingredients (day before if possible)
5. Begin main preparation
6. Set up serving stations

##### B. Timeline Generation:
- **7 days before**: Check inventory, plan menu
- **3 days before**: Shop for items, prep vegetables
- **1 day before**: Marinate meats, prepare sauces, set up area
- **On event day**: Final cooking, garnishing, plating
- **After event**: Clean up, store leftovers, track waste

##### C. Shopping List:
- Primary items (main ingredients like Rice, Meat, Vegetables)
- Secondary items (condiments, oils, spices)
- Quantity recommendations based on demand

#### Plan Status Tracking:
- **Planned**: Initial status when plan is created
- **In Progress**: When you start preparing
- **Completed**: When event is finished
- **Cancelled**: If event is cancelled

---

### 4. **Item Categorization**
The AI automatically categorizes food items for better recommendations:

| Category | Examples | Best For |
|----------|----------|----------|
| Grain | Rice, Wheat, Bread, Pasta | Conferences, All events |
| Protein | Meat, Chicken, Fish, Beef | Weddings, Sports Events |
| Vegetable | Broccoli, Carrot, Spinach | All events |
| Fruit | Apple, Banana, Orange | Conferences, Community |
| Dairy | Milk, Cheese, Yogurt | Conferences, Parties |

---

### 5. **7-Day Demand Forecast**
Provides a week-long view of predicted food demand:
- Shows daily demand values
- Indicates which days have events
- Helps with inventory planning and shopping

---

## Database Models

### LocalEvent Model
```python
event_name: CharField          # Name of the event
event_type: CharField          # Type (Conference, Festival, etc.)
description: TextField         # Event details
event_date: DateField          # When it occurs
event_time: TimeField          # Optional time
location: CharField            # Where it occurs
estimated_attendees: Integer   # Number of people
is_active: Boolean             # Archive flag
user: ForeignKey               # Event owner
created_at/updated_at: DateTime
```

### DemandPrediction Model
```python
user: ForeignKey               # User who owns prediction
event: ForeignKey              # Related event (optional)
item: ForeignKey               # Related inventory item (optional)
prediction_date: DateField     # When prediction was made for
predicted_demand: Float        # Predicted quantity needed
confidence_level: CharField    # Low, Medium, High
confidence_score: Float        # 0-100 score
reason: TextField              # Why this prediction
preparation_suggestion: TextField  # What to prepare
created_at/updated_at: DateTime
```

### FoodPreparationPlan Model
```python
user: ForeignKey               # Plan owner
event: ForeignKey              # Related event (optional)
plan_name: CharField           # Name of plan
plan_date: DateField           # When to execute
description: TextField         # Plan details
items_to_prepare: TextField    # JSON list of items
status: CharField              # Planned, In Progress, Completed, Cancelled
estimated_servings: Integer    # Number of people to serve
notes: TextField               # Additional notes
created_at/updated_at: DateTime
```

### User Model Enhancements
```python
location: CharField            # User's city or area (for event context)
business_type: CharField       # Home, Restaurant, Cafe, Catering, Other
```

---

## AI Prediction Algorithm Details

### FoodDemandAI Class Methods

#### `predict_demand_for_event(event)`
Main prediction method that:
1. Gets event type multiplier (1.5x - 3.0x)
2. Calculates base daily consumption from historical data
3. Applies multiplier to base consumption
4. Adjusts by time until event
5. Returns: total_demand, per_person, confidence, suggestions

#### `predict_daily_demand(target_date)`
Predicts demand for a specific date by:
1. Finding all events on that date
2. Summing their demands
3. Adding base daily consumption
4. Returns: daily demand with event context

#### `predict_demand_next_days(days=7)`
Generates predictions for next N days
Returns array of daily predictions

#### `generate_preparation_plan(event)`
Creates detailed prep plan including:
1. Available inventory analysis
2. Item prioritization (expiring first)
3. Preparation steps
4. Shopping list generation
5. Timeline generation

### Confidence Calculation
```
Same day: 95%
Within 3 days: 90%
Within 7 days: 75%
More than 7 days: 50%
Plus: +4% for each historical waste record (max +20%)
```

---

## Workflow: From Event to Preparation

### Step 1: Create Event
```
Go to /events/ → Fill event form → Click "Create Event"
```

### Step 2: View Demand Prediction
```
Go to /demand-prediction/ or click "View & Predict" on event
```

### Step 3: Review Prediction
- Check predicted demand, per-person quantity, confidence score
- Review recommended food items
- Read the reasoning

### Step 4: Save Prediction (Optional)
```
Click "Save This Prediction" to store for future reference
```

### Step 5: Generate Preparation Plan
```
Click "Generate Full Preparation Plan" on event detail page
```

### Step 6: Review Preparation Plan
- Check available inventory items
- Review preparation steps
- Check shopping list
- Review timeline

### Step 7: Create Plan
```
Click "Create Preparation Plan" button
```

### Step 8: Execute & Track
```
Go to /food-preparation-plan/
Click on plan → Update status as you progress (Planned → In Progress → Completed)
```

### Step 9: Track Outcomes
- After event, update plan to "Completed"
- Food waste will be automatically tracked
- Use data for future predictions

---

## Integration with Existing EcoPlate AI Features

### Links to Inventory
- Preparation plans analyze your current inventory
- Items expiring soon are flagged as "Use First"
- Donation items can come from event surplus

### Links to Waste Tracking
- Unused food from events is tracked as waste
- Historical waste data improves future predictions
- Patterns help identify ideal preparation quantities

### Links to Predictions (Waste)
- Complement the waste prediction with demand prediction
- Combine to optimize food ordering and preparation
- Use both to minimize overall food waste

---

## Usage Examples

### Example 1: Wedding Catering
```
Event: Smith Family Wedding
Date: July 10, 2026
Attendees: 250
Location: City Hall

Prediction:
- Total demand: 10,000 units
- Per person: 40 units
- Confidence: 92%
- Recommended items: Rice, Meat, Vegetables, Desserts, Beverages

Preparation Plan:
- 7 days before: Plan menu, check inventory (have 3,000 units)
- 3 days before: Shop for 7,000 additional units
- 1 day before: Prep sauces, marinate meat, set up area
- Day of: Final cooking, plating, service
- After: Track waste (goal: <200 units), store leftovers
```

### Example 2: Coffee Shop - Weekly Event
```
Event: Monday Morning Breakfast Meeting
Date: June 23, 2026
Attendees: 50
Location: Our Cafe

Prediction:
- Total demand: 250 units
- Per person: 5 units
- Confidence: 88%
- Recommended items: Coffee, Pastries, Bread, Butter

Preparation Plan:
- 1 day before: Bake pastries, prep sandwiches
- Morning of: Brew fresh coffee, arrange items
- After: Update inventory, track unsold items
```

### Example 3: Corporate Conference
```
Event: Tech Industry Conference
Date: July 15-16, 2026
Attendees: 500
Location: Convention Center

Prediction:
- Total demand: 4,500 units (1.5x multiplier - light catering)
- Per person per day: 4.5 units
- Confidence: 85%
- Recommended items: Coffee, Tea, Biscuits, Sandwiches, Pastries

Preparation Plan:
- 3 days before: Finalize menu with client
- 2 days before: Shop, prep sandwiches
- 1 day before: Arrange delivery, set up service stations
- During event: Replenish supplies as needed
- After: Calculate waste, analyze per-person consumption
```

---

## API Integration Points (Future)

The system is designed to support future integrations with:
- **Event APIs**: Import events from Eventbrite, Meetup, Google Calendar
- **Grocery APIs**: Auto-generate shopping orders based on predicted demand
- **Inventory APIs**: Real-time inventory sync
- **Analytics APIs**: Export data for business intelligence tools

---

## Best Practices

### 1. Keep Event Information Accurate
- Provide realistic attendee estimates
- Update event details if they change
- Archive past events for clean history

### 2. Use Historical Data
- Add waste records regularly
- Log donations accurately
- System improves with more data

### 3. Review Confidence Scores
- High confidence (80-100%): Act on predictions
- Medium confidence (60-80%): Plan with buffer
- Low confidence (<60%): Use as guidance, verify with experience

### 4. Start Small
- Test with smaller events first
- Compare predictions with actual consumption
- Refine estimates based on results

### 5. Leverage Timeline
- Follow suggested preparation timeline
- Adjust based on your kitchen capabilities
- Document what works for future events

---

## FAQ

**Q: How accurate are the predictions?**
A: Accuracy depends on available historical data. Systems with 4+ historical records use linear regression (more accurate). Systems with less data use heuristic rules. Start with lower confidence events to test.

**Q: Can I use this for home cooking?**
A: Yes! Set business_type to "Home" and create events for parties or gatherings.

**Q: What if my event doesn't fit the predefined types?**
A: Select "Other" for custom event types. The system will use a 1.5x default multiplier.

**Q: How do I improve prediction accuracy?**
A: Accurately log waste records and donations. The system learns from your patterns.

**Q: Can I have recurring events?**
A: Create each event individually for now. Future versions will support recurring events.

**Q: How does location affect predictions?**
A: Currently, location is stored but not used in calculations. Future versions will use location-based event data from APIs.

---

## Migration & Setup Instructions

### Step 1: Database Migration
```bash
python manage.py makemigrations
python manage.py migrate
```

### Step 2: Update Settings (if needed)
Ensure `core` app is in INSTALLED_APPS:
```python
INSTALLED_APPS = [
    'django.contrib.admin',
    # ...
    'core',
]
```

### Step 3: Update Forms
Forms are already updated with:
- `LocalEventForm`
- `DemandPredictionForm`
- `FoodPreparationPlanForm`

### Step 4: Update URLs
URLs are already added to `core/urls.py` with paths:
- `/events/` - Event management
- `/demand-prediction/` - Demand prediction hub
- `/food-preparation-plan/` - Preparation planning

### Step 5: Verify Templates
All templates are created:
- `events.html`
- `event_detail.html`
- `demand_prediction.html`
- `food_preparation_plan.html`
- `plan_detail.html`
- `generate_prep_plan.html`

### Step 6: Update Navigation (Optional)
Add links to base template for easy access to new features:
```html
<a href="{% url 'events' %}">Events</a>
<a href="{% url 'demand_prediction' %}">Demand Prediction</a>
<a href="{% url 'food_preparation_plan' %}">Prep Plans</a>
```

---

## Future Enhancements

1. **Machine Learning**: Replace heuristic rules with trained ML models
2. **Real-time APIs**: Integrate with event and supply chain APIs
3. **Mobile App**: Native mobile application for on-the-go planning
4. **Recurring Events**: Automatic predictions for weekly/monthly events
5. **Team Collaboration**: Multi-user planning and execution
6. **Menu Templates**: Pre-built menus for common event types
7. **Cost Analysis**: Calculate costs and profitability
8. **Supplier Integration**: Automated ordering from suppliers
9. **Reporting**: Detailed analytics and insights
10. **Multi-location**: Support for franchises and chains

---

## Support & Troubleshooting

### Common Issues:

**Issue**: Predictions seem too high/low
- **Solution**: Check your historical waste and donation data. System learns from this.

**Issue**: Not seeing upcoming events in dashboard
- **Solution**: Verify event date is set to today or future. Past events are archived.

**Issue**: Prep plan shows wrong inventory
- **Solution**: Go to /inventory/ and verify all current items are logged.

**Issue**: Forms showing validation errors
- **Solution**: Ensure all required fields are filled. Check data types match (e.g., number for attendees).

---

## Contact & Feedback

For bugs, feature requests, or questions about the Food Demand Prediction System, please contact the development team.

---

**Last Updated**: April 25, 2026
**Version**: 1.0
**Status**: Production Ready
