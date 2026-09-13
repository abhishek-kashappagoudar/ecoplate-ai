# EcoPlate AI - Enhanced Food Demand Prediction System
## Complete Feature Documentation

---

## 🎯 Core Features Overview

The enhanced AI Prediction page combines historical data analysis with forward-looking demand forecasting to provide comprehensive food management intelligence. It displays:

1. ✅ **Predicted Food Demand** - 7-day forecast
2. ✅ **Past vs Future Graphs** - Visual comparison charts
3. ✅ **Next Days Food Production Schedule** - Day-by-day preparation guide
4. ✅ **Food Expiry Dates** - Items expiring soon with alerts
5. ✅ **Raw Food Items with Quantities** - Ingredient breakdown with servings
6. ✅ **Event-Based Recommendations** - Suggestions based on upcoming events
7. ✅ **Ingredient Servings Format** - "Rice → 90 plates • Chapati → 120"

---

## 📊 Page Sections

### 1. **Key Demand Metrics** (Dashboard Overview)
Shows at-a-glance metrics:
- **Total 7-Day Demand** - Number of days in forecast
- **Avg Daily Waste** - Average waste per day (units/day)
- **Expiring Soon** - Count of items expiring within 7 days
- **Upcoming Events** - Count of events within 30 days

### 2. **Past vs Future Predictions Chart**
#### What It Shows:
- **Blue Line**: Historical waste data from the past 14 days
- **Red Dashed Line**: AI predictions for the next 7 days
- **X-Axis**: Date (14-day lookback + 7-day forecast)
- **Y-Axis**: Quantity in units

#### Use Case:
See if your predicted waste aligns with historical patterns. Sudden spikes predict high-demand periods.

#### Example:
```
Past 14 days: Average 150 units/day
Next 7 days prediction: 
  - Day 1-2: 160 units (weekend high)
  - Day 3-5: 120 units (weekday normal)
  - Day 6-7: 180 units (event happening)
```

### 3. **Next 7 Days Food Production Schedule**
#### What It Shows:
For each of the next 7 days:
- **Date** (formatted: "Mon, Apr 28")
- **Total Predicted Demand** (units to prepare)
- **Confidence Score** (how reliable the prediction is)
- **Item Breakdown** (what to prepare and how much)

#### Format Example:
```
Monday, April 28 - Predicted Demand: 450 units (92% confidence)
├─ Rice: 120 units
├─ Chicken: 100 units
├─ Bread: 80 units
└─ Vegetables: 150 units
```

#### Features:
- Items listed with individual quantities
- Confidence displayed for reliability
- Grid layout for easy scanning
- Color-coded urgency levels

### 4. **Raw Food Items & Inventory Status**
#### What It Shows:
Raw ingredients categorized with:
- **Ingredient Category** (Rice, Meat, Paneer, Milk, Vegetables, etc.)
- **Current Stock** - How much you have (units)
- **Servings Available** - How many servings/plates
- **Items Included** - Which specific items are in this category
- **Expiry Date** - When the earliest item expires
- **Days Remaining** - Colored urgency (Critical/High/Medium/Low)

#### Example Layout:
```
┌─ RICE ──────────────────┐
│ Current Stock: 45 units │
│ Servings: 300 plates    │
│ Items: Basmati, Jasmine │
│ Expires: May 2, 2026    │
│ ⚠ 7 days remaining      │
└─────────────────────────┘

┌─ PANEER ────────────────┐
│ Current Stock: 15 units │
│ Servings: 150 pieces    │
│ Items: Fresh Paneer     │
│ Expires: May 1, 2026    │
│ ⚠ 6 days remaining      │
└─────────────────────────┘

┌─ MEAT ──────────────────┐
│ Current Stock: 25 units │
│ Servings: 167 portions  │
│ Items: Chicken, Mutton  │
│ Expires: April 29, 2026 │
│ 🔴 CRITICAL - 4 days    │
└─────────────────────────┘
```

#### Serving Calculations:
The system automatically converts quantities to servings:
- **Rice**: 150g per plate → 45 units = 300 plates
- **Chapati**: 1 per serving → 120 pieces = 120 plates
- **Paneer**: 100g per serving → 15 units = 150 grams
- **Meat**: 150g per serving → 25 units = ~167 portions
- **Milk**: 200ml per serving → 10 units = 50 servings
- **Vegetables**: 150g per serving

### 5. **Items Expiring Soon - Action Required**
#### What It Shows:
Table with expiring items:

| Item Name | Current Qty | Expiry Date | Days Left | Status | Predicted Waste | Can Save |
|-----------|-------------|------------|-----------|--------|-----------------|----------|
| Rice | 45 | May 2, 2026 | 7 | ⚠ Medium | 8.5 | 36.5 |
| Paneer | 15 | May 1, 2026 | 6 | ⚠ High | 7.2 | 7.8 |
| Meat | 25 | April 29, 2026 | 4 | 🔴 Critical | 15.0 | 10.0 |

#### Color Coding:
- **🔴 Critical**: Expires today or tomorrow
- **🟠 High**: Expires within 3 days
- **🟡 Medium**: Expires within 7 days
- **🟢 Low**: Expires in more than 7 days

#### Key Data:
- **Predicted Waste** - How much AI thinks will be wasted
- **Can Save** - Quantity that can be used/donated (Qty - Predicted Waste)

#### Action Items:
- Use critical/high items first
- Donate if quantity exceeds demand
- Mark as used when consumed
- Plan events around expiry dates

### 6. **Upcoming Events - Preparation Recommendations**
#### What It Shows:
For each upcoming event in next 30 days:

```
┌─ COMPANY ANNUAL DINNER ─────────┐
│ Event Type: Wedding             │
│ Date: June 15, 2026 (20 days)   │
│ Expected Guests: 200 people     │
│                                 │
│ Expiring Items to Use:          │
│ → Rice (45 units)               │
│ → Paneer (15 units)             │
│ → Chicken (25 units)            │
│                                 │
│ Suggestion:                     │
│ Use expiring items for Company  │
│ Annual Dinner. Prepare 200      │
│ servings.                       │
└─────────────────────────────────┘
```

#### Features:
- Displays upcoming events from your /events/ page
- Suggests using expiring items
- Provides serving recommendations
- Links expiry management with event planning

---

## 🔬 How the AI Works

### Prediction Algorithm

The system uses two prediction approaches:

#### 1. **Linear Regression Model** (When you have 4+ historical records)
```
Steps:
1. Analyze past waste patterns for the item
2. Extract features:
   - Item quantity
   - Days to expiry
   - Average donations
   - Day of week (weekday vs weekend)
3. Calculate trends using linear regression
4. Predict future waste based on trends
5. Confidence: 55% + (4% × number of records), max 92%
```

#### 2. **Heuristic Fallback Model** (When you have <4 records)
```
Steps:
1. Check average waste for that item type
2. If no history, apply risk factors:
   - Already expired: 70% of quantity wasted
   - Expiring Soon (≤3 days): 35% waste risk
   - Normal (>3 days): 15% waste risk
3. Confidence: 48-62% depending on data
```

### Ingredient Categorization
The system automatically categorizes items:

```python
CATEGORIES = {
    'Rice': ['rice', 'basmati', 'jasmine'],
    'Wheat/Flour': ['wheat', 'flour', 'atta'],
    'Chapati/Bread': ['bread', 'chapati', 'roti', 'naan'],
    'Paneer': ['paneer', 'cottage cheese'],
    'Meat': ['meat', 'chicken', 'mutton', 'beef'],
    'Milk Products': ['milk', 'yogurt', 'curd'],
    'Vegetables': ['vegetable', 'carrot', 'onion'],
    'Oil/Spices': ['oil', 'spice', 'salt'],
}
```

### Serving Size Calculations
```python
Serving Multipliers:
- Rice: 150g per plate → 0.15 units/plate
- Chapati: 1 per serving
- Paneer: 100g per serving → 0.1 units
- Meat: 150g per serving → 0.15 units
- Milk: 200ml per serving → 0.2 units
- Vegetables: 150g per serving → 0.15 units
- Oil/Spices: 20ml per serving → 0.02 units
```

---

## 📈 Example Scenarios

### Scenario 1: Restaurant Planning for the Week

**Current Inventory:**
- Rice: 60 units (expires May 5)
- Chicken: 30 units (expires April 28) ⚠️
- Vegetables: 40 units (expires May 8)

**Predictions:**
- Monday: 150 units waste predicted
- Tuesday: 145 units
- Wednesday: 160 units (event)
- Thursday-Sunday: 120-140 units

**Recommendations:**
1. Use chicken TODAY or TOMORROW (expires April 28)
2. Plan Wednesday event to use vegetables
3. Stock up on rice (still plenty for 6 days)
4. Prepare 150 units for Monday

**Ingredient Breakdown:**
- Rice: 400 plates available
- Chicken: 200 portions available (USE FIRST)
- Vegetables: 267 units available

---

### Scenario 2: Catering Business with Event

**Event:** Wedding on May 5
**Attendees:** 250 people
**Current Inventory Analysis:**

Items expiring before May 5:
- Paneer (15 units) - expires May 1
- Meat (30 units) - expires May 3
- Milk products (20 units) - expires May 2

**Action Plan:**
1. ✅ Use paneer, meat, milk for wedding prep
2. ✅ Reduces waste by incorporating into meal
3. ✅ Serves multiple purposes (use + serve)
4. ✅ Predicts exact quantities needed

**Production Schedule:**
- April 28 (Day 1): Prep sauces with milk products
- April 29 (Day 2): Marinate meat
- May 1 (Day 4): Final prep with paneer
- May 5 (Day 8): Service day

---

### Scenario 3: Daily Operations

**Monday:**
- Predicted demand: 180 units
- Current stock breakdown:
  - Rice: 45 units (300 plates)
  - Chicken: 25 units (167 portions)
  - Vegetables: 35 units (233 servings)

**Action:**
- Prepare 180 units of mixed ingredients
- Use from each category proportionally
- Update waste records at end of day
- System improves predictions next time

---

## 🎯 Key Metrics Explained

### Confidence Scores
- **95%**: Same-day prediction (most reliable)
- **90%**: Prediction for 3 days out
- **75%**: Prediction for 7 days out
- **50-70%**: Prediction for beyond 7 days

Higher confidence = more reliable prediction

### Urgency Levels

| Level | Days to Expiry | Color | Action |
|-------|----------------|-------|--------|
| Critical | 0-1 days | 🔴 Red | Use immediately or donate |
| High | 2-3 days | 🟠 Orange | Schedule for use soon |
| Medium | 4-7 days | 🟡 Yellow | Plan for this week |
| Low | 8+ days | 🟢 Green | Planned consumption |

---

## 📱 Using the Prediction Page

### Step 1: View Dashboard Metrics
See 4 key numbers on page load

### Step 2: Review Charts
- Compare your historical waste pattern
- See predicted spikes
- Plan for high-demand days

### Step 3: Check 7-Day Schedule
- See what to prepare each day
- Adjust based on your capacity
- Plan ingredient procuring

### Step 4: Analyze Inventory
- See current servings available
- Identify expiring items
- Calculate urgency

### Step 5: Handle Expiring Items
- Click on items expiring soon
- Consider donations
- Plan usage in upcoming dishes

### Step 6: Plan Around Events
- Link inventory to your events
- Use expiring items strategically
- Serve exact quantities needed

### Step 7: Update Records
- Log waste after each day
- Record donations
- System learns from your patterns

---

## 💡 Best Practices

### 1. **Regularly Log Waste**
- More data = Better predictions
- Minimum 4 records for accuracy
- Log after each service period

### 2. **Keep Inventory Updated**
- Add items when purchased
- Update quantities daily
- Remove used/expired items

### 3. **Create Events for Special Days**
- Create /events/ for large orders
- Plan ingredient usage
- Reduce waste strategically

### 4. **Review Predictions Weekly**
- Check 7-day forecast
- Compare with actual outcomes
- Adjust based on patterns

### 5. **Use Expiry Dates as Warnings**
- Don't wait until last day
- Plan 3+ days in advance
- Consider donations early

### 6. **Leverage Categories**
- Group similar items
- See ingredient availability at a glance
- Plan menu based on what you have

---

## 🔧 Customization Options

### Add New Ingredient Categories
Edit the categorization in `/core/ai.py`:
```python
ingredient_map = {
    'Rice': ['rice', 'basmati', ...],
    'Your Category': ['keyword1', 'keyword2'],
}
```

### Adjust Serving Sizes
Modify serving multipliers based on your business:
```python
serving_map = {
    'Rice': 0.15,  # Change to 0.20 for smaller plates
    'Meat': 0.15,  # Change to 0.25 for bigger portions
}
```

### Change Forecast Duration
View 14 days instead of 7:
```python
next_days = ai.predict_next_days(14)  # Was 7
```

---

## 📊 Exporting Data

Currently, you can:
- Take screenshots of charts
- Copy table data
- Print the page

Future: Export to CSV, Excel, PDF formats

---

## ⚠️ Limitations & Notes

1. **Accuracy improves over time** - Need 4+ historical records for regression
2. **External factors not considered** - Weather, holidays, marketing
3. **Assumes consistent operations** - Changes in service size affect predictions
4. **Ingredient mapping is heuristic** - Some items might miscategorize
5. **No multi-location support** - Data per user account

---

## 🚀 Future Enhancements

- [ ] Machine learning model training
- [ ] Seasonal adjustments
- [ ] Weather-based predictions
- [ ] Holiday impact factoring
- [ ] Multi-location aggregation
- [ ] Team-based forecasting
- [ ] Email alerts for expiring items
- [ ] CSV/Excel export
- [ ] Mobile app version
- [ ] Real-time inventory sync

---

## 📞 Support

### Common Issues:

**Q: Charts not showing?**
- Check if you have historical data (at least 2+ days)
- Verify browser has JavaScript enabled
- Clear browser cache

**Q: Predictions seem too high/low?**
- System learns from your waste records
- Add more historical data first
- Check if inventory quantities are accurate

**Q: Ingredients miscategorized?**
- System uses keyword matching
- Custom categorization coming soon
- Contact support for your unique items

**Q: Can't see upcoming events?**
- Go to /events/ and create an event
- Event must be within 30 days
- Must be marked as "active"

---

## 📖 Related Features

- **Waste Tracking** (`/waste/`) - Log and analyze waste patterns
- **Events** (`/events/`) - Create and link to predictions
- **Inventory** (`/inventory/`) - Manage stock
- **Donations** (`/donations/`) - Schedule pickups
- **Dashboard** (`/dashboard/`) - Overview metrics

---

**Last Updated**: April 25, 2026
**Version**: 2.0 - Enhanced with Advanced Predictions
**Status**: Production Ready
