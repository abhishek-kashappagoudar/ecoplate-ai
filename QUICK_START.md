# Quick Start: Food Demand Prediction System

## 🚀 Setup (2 minutes)

### 1. Create Database Tables
```bash
cd "c:\Users\abhis\OneDrive\Documents\ECOPLATE AI"
python manage.py makemigrations
python manage.py migrate
```

### 2. Restart Django Server
```bash
python manage.py runserver
```

---

## 📋 Five-Minute Tutorial

### Step 1: Create an Event (1 min)
1. Navigate to: `http://localhost:8000/events/`
2. Fill in the form:
   - Event Name: "Company Summer Party"
   - Event Type: "Party"
   - Date: Pick a future date
   - Location: "Office grounds"
   - Estimated Attendees: "100"
3. Click "Create Event"

### Step 2: View Demand Prediction (1 min)
1. Click "View & Predict" button
2. See predicted demand, per-person quantity, and confidence score
3. Review recommended food items
4. Check preparation timeline

### Step 3: Generate Prep Plan (1 min)
1. Click "Generate Full Preparation Plan"
2. Review available inventory items
3. Check shopping list
4. Verify preparation steps and timeline

### Step 4: Create the Plan (1 min)
1. Click "Create Preparation Plan" button
2. Go to `/food-preparation-plan/`
3. See your newly created plan

### Step 5: Track Progress (1 min)
1. Click on the plan
2. Update status from "Planned" → "In Progress" → "Completed"
3. Add notes as needed

---

## 🎯 Key Features at a Glance

| Feature | Location | What It Does |
|---------|----------|--------------|
| Events | `/events/` | Create and manage events |
| Demand Prediction | `/demand-prediction/` | Predict food needs for next 7 days |
| Prep Plans | `/food-preparation-plan/` | Generate and track preparation |
| Event Detail | `/events/<id>/` | View predictions for specific event |

---

## 💡 How It Works (Simple Version)

```
You create an event
        ↓
System analyzes event type & attendees
        ↓
AI predicts how much food is needed
        ↓
System checks your current inventory
        ↓
Creates shopping list & prep timeline
        ↓
You execute the plan and track waste
        ↓
Data improves future predictions
```

---

## 📊 Example Scenario

**Restaurant**: Planning a wedding catering
**Event**: 200 guests on June 20
**Prediction**: "Need ~8,000 units of food"
**Plan**: Shopping list + 7-day timeline
**Execution**: Track what you use vs. waste
**Result**: Better planning for next event

---

## 🔧 Configuration

### Set Your Profile
1. Go to `/profile/`
2. Add your location (city/area)
3. Set business type (Home/Restaurant/Cafe/Catering/Other)
4. Save

This helps the system provide better recommendations.

---

## 📈 AI Features

### Smart Multipliers
Different event types have different food needs:
- Conference: 1.5x (light snacks)
- Festival: 3.0x (heavy eating)
- Wedding: 2.5x (full meals)
- Sports Event: 2.2x (energy food)

### Confidence Scoring
- Same day: 95% confident
- Within 3 days: 90% confident
- Within 7 days: 75% confident
- Further away: 50-70% confident

### Learning System
The more waste data you log, the smarter predictions become.

---

## ⚠️ Important Notes

1. **Accuracy improves over time** - Start using waste tracking to improve predictions
2. **Check confidence scores** - Lower confidence = use as guidelines only
3. **Test small events first** - Verify predictions work for your business
4. **Keep inventory updated** - Accurate inventory = accurate prep plans

---

## 🆘 Troubleshooting

**Q: Getting migration errors?**
```bash
# Try this:
python manage.py migrate --run-syncdb
```

**Q: Templates not showing?**
- Check that all template files are created in `core/templates/core/`
- Verify Django DEBUG = True in settings.py

**Q: Forms showing validation errors?**
- Ensure all required fields have valid data types
- Check date fields use YYYY-MM-DD format

**Q: Predictions seem off?**
- Add more waste records first (system learns from history)
- Check event type is selected correctly
- Verify attendee count is realistic

---

## 📚 For More Details

See: `FOOD_DEMAND_PREDICTION.md` for complete documentation

---

**Ready to Get Started?** → Go to `/events/` and create your first event! 🚀
