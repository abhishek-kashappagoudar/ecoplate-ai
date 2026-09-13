# EcoPlate AI - Step-by-Step Project Prompts

Use these prompts one by one to build the EcoPlate AI project according to `synopsis.md` and `workflow.md`. Each prompt is designed to be given to an AI coding assistant or used as your own development checklist.

---

## Prompt 1 - Analyze Requirements and Create Implementation Plan

Analyze `synopsis.md` and `workflow.md` for the EcoPlate AI project.

Create a clear implementation plan for a Django MVT web application with exactly these 9 modules:

1. Home / Landing Page
2. Signup & Login Page
3. Dashboard
4. Inventory Page
5. Expiry Alert Page
6. AI Prediction Page
7. Waste Tracking Page
8. Food Donation Page
9. Profile Page

The application must use exactly these 5 core database models:

1. Users
2. InventoryItems
3. WasteRecords
4. Donations
5. Predictions

Include:

- Feature-to-module mapping
- Model-to-feature mapping
- URL route plan
- Django app structure
- Page-by-page implementation order
- Assumptions needed to make the project buildable

Do not write code yet. Only create the technical implementation plan.

---

## Prompt 2 - Initialize Django Project

Create the initial Django project for EcoPlate AI.

Requirements:

- Use Python 3.10+ and Django 5.x.
- Follow Django MVT architecture.
- Create a project structure suitable for authentication, inventory, dashboard, alerts, prediction, waste tracking, donations, and profile management.
- Use SQLite for development.
- Prepare the project so PostgreSQL can be used later in production.
- Add a base template structure.
- Add static file structure for CSS, JavaScript, and images.

After setup, verify that:

- The Django server starts successfully.
- The default project routes work.
- The folder structure is clean and maintainable.

---

## Prompt 3 - Create Database Models

Implement the database models for EcoPlate AI according to the documentation.

Create these models:

1. User model with:
   - id
   - name
   - email
   - password
   - role

2. InventoryItems model with:
   - id
   - user_id
   - item_name
   - quantity
   - expiry_date
   - status

3. WasteRecords model with:
   - id
   - user_id
   - item_id
   - quantity_wasted
   - date

4. Donations model with:
   - id
   - user_id
   - item_id
   - quantity
   - status
   - pickup_date

5. Predictions model with:
   - id
   - user_id
   - item_id
   - predicted_waste
   - suggestion
   - date

Important:

- Use Django's secure password hashing and authentication system.
- If using a custom user model, implement it correctly using Django best practices.
- Add proper foreign keys between users, inventory items, waste records, donations, and predictions.
- Add sensible status choices where required.
- Run migrations and confirm all tables are created.

---

## Prompt 4 - Build Base Layout and Navigation

Create the shared layout for EcoPlate AI.

Requirements:

- Build a reusable base template.
- Add a navigation bar with:
  - Logo
  - Home
  - Login
  - Contact
  - Dashboard link for authenticated users
  - Profile link for authenticated users
  - Logout option for authenticated users
- Add responsive styling using Tailwind CSS or clean custom CSS.
- Add reusable blocks for page title, page content, scripts, and chart code.
- Add message display support for success/error messages.

The layout should be clean, responsive, and suitable for all 9 modules.

---

## Prompt 5 - Build Home / Landing Page

Build Module 1: Home / Landing Page.

Features required by the documentation:

- Navigation bar with Logo, Home, Login, Contact
- Hero section with exact tagline:
  - "Reduce Food Waste, Save the Planet"
- Buttons:
  - Get Started
  - Login
- Key highlights section with:
  - AI Predictions
  - Track Waste
  - Food Donation
- Contact section or Contact link

Flow:

- User opens the website.
- User views platform introduction.
- User clicks Get Started or Login.
- User is redirected to authentication.

Verify that all links work correctly.

---

## Prompt 6 - Build Signup, Login, Forgot Password, and Logout

Build Module 2: Signup & Login Page.

Features required:

- Email field
- Password field
- Login button
- Register / Signup option
- Forgot Password option
- Invalid credential error message
- Successful login redirect to Dashboard
- Logout redirect to Landing Page

Implementation requirements:

- Use Django authentication securely.
- Store passwords using hashing.
- Use CSRF protection on all forms.
- Show clear validation errors.
- Prevent logged-in users from seeing login/signup pages unnecessarily.

Verify:

- New user can register.
- Registered user can log in.
- Invalid login shows an error.
- Logout ends the session.

---

## Prompt 7 - Build Dashboard

Build Module 3: Dashboard.

Dashboard must show:

- Total Inventory
- Expiring Items
- Waste Reduced (%)
- Weekly Waste Graph

Quick actions:

- Add Item
- Expiry Alerts
- Donate Food

Implementation requirements:

- Dashboard must load immediately after login.
- All dashboard data must be filtered by the logged-in user.
- Calculate total inventory from the InventoryItems model.
- Calculate expiring items based on expiry dates.
- Calculate waste reduced percentage using available WasteRecords and inventory/donation data.
- Use Chart.js for the Weekly Waste Graph.
- Wire quick action buttons to the correct pages.

Verify:

- Dashboard loads user-specific data.
- Chart displays real or sample-safe data.
- Quick action buttons navigate correctly.

---

## Prompt 8 - Build Inventory Page

Build Module 4: Inventory Page / Add Item Page.

Features required:

Add item form with exactly:

- Item Name
- Quantity
- Expiry Date

Inventory table with exactly:

- Name
- Quantity
- Expiry Date
- Status

Flow:

- User adds a food item.
- Data is stored in the database.
- Item appears in the inventory list immediately.

Implementation requirements:

- Only show inventory items belonging to the logged-in user.
- Default new item status should be Active unless expiry logic says otherwise.
- Add form validation for quantity and expiry date.
- Link this page from Dashboard's Add Item quick action.

Verify:

- Item creation works.
- Inventory list updates after submission.
- User cannot see another user's items.

---

## Prompt 9 - Build Expiry Alert Page

Build Module 5: Expiry Alert Page.

Features required:

- List of items nearing expiry
- Status indicators:
  - Expiring Soon
  - Expired
- Actions:
  - Mark as Used
  - Donate

Flow:

- System checks expiry dates.
- Expiring and expired items are displayed.
- User can mark an item as used or donate it.

Implementation requirements:

- Define "Expiring Soon" as items expiring within the next 3 days.
- Expired means expiry date is before today.
- Mark as Used updates the InventoryItems status.
- Donate redirects to the Food Donation page with the selected item prefilled if possible.
- All data must be user-specific.

Verify:

- Expiring Soon and Expired badges display correctly.
- Mark as Used works.
- Donate flow works.

---

## Prompt 10 - Build AI Prediction Page

Build Module 6: AI Prediction Page.

Features required:

- Select Date
- Select Item
- Predict button
- AI suggestion, for example:
  - "Increase donations by 30%"

Flow:

- User selects date and item.
- AI model analyzes past data.
- Prediction and suggestion are displayed.
- Prediction result is stored in the Predictions model.

Implementation requirements:

- Use the logged-in user's InventoryItems and WasteRecords.
- Create a simple prediction engine using historical waste data.
- If there is not enough historical data, use a safe rule-based fallback.
- Store:
  - predicted_waste
  - suggestion
  - date
  - user_id
  - item_id
- Display the saved result on the page.

Verify:

- Prediction form works.
- Result appears after clicking Predict.
- Prediction is saved in the database.

---

## Prompt 11 - Build Waste Tracking Page

Build Module 7: Waste Tracking Page.

Features required:

- Waste breakdown chart using Pie chart or Graph
- Waste history table with exactly:
  - Date
  - Item
  - Quantity Wasted

Flow:

- System tracks unused or expired items.
- Waste analytics are displayed.
- User can understand waste patterns visually.

Implementation requirements:

- Pull data from WasteRecords for the logged-in user.
- Use Chart.js for the waste breakdown chart.
- Generate or update WasteRecords for expired unused items without creating duplicates.
- Display waste history in date order.

Verify:

- Chart renders correctly.
- Waste history table displays correct user-specific records.
- Duplicate waste records are avoided.

---

## Prompt 12 - Build Food Donation Page

Build Module 8: Food Donation Page.

Features required:

Donation form with:

- Select item
- Enter quantity
- Schedule pickup

Donation tracking with:

- Item
- Quantity
- Pickup date
- Status

Allowed statuses:

- Pending
- Completed

Flow:

- User selects surplus food.
- User schedules donation.
- Request is stored and tracked.

Implementation requirements:

- Create donation records with status Pending by default.
- Allow user to mark Pending donations as Completed.
- Update inventory quantity when a donation is made.
- If donated quantity equals or exceeds available quantity, update item status appropriately.
- Link this page from Dashboard and Expiry Alert page.

Verify:

- Donation form works.
- Donation list shows correct status.
- Mark as Completed works.
- Inventory quantity updates correctly.

---

## Prompt 13 - Build Profile Page

Build Module 9: Profile Page.

Features required:

- User details:
  - Name
  - Email
- Edit profile
- Change password option
- Logout button

Flow:

- User updates profile info.
- Changes are saved in the database.
- User can change password securely.
- User can log out.

Implementation requirements:

- Use Django's password change flow or secure equivalent.
- Validate current password before changing password.
- Save name/email updates.
- Show success/error messages.
- Redirect logout to Landing Page.

Verify:

- Profile displays correct user data.
- Edit profile works.
- Change password works.
- Logout works.

---

## Prompt 14 - Integrate Full System Flow

Integrate and test the complete EcoPlate AI system flow exactly as documented:

Signup -> Login -> Dashboard -> Add Inventory -> Track Expiry -> Get Alerts -> AI Prediction -> Waste Tracking -> Donation -> Profile

Test these steps:

1. Register a new user.
2. Log in with valid credentials.
3. Confirm Dashboard summary loads.
4. Add inventory items.
5. Confirm items appear in inventory table.
6. Confirm expiry tracking categorizes items correctly.
7. Confirm alerts show Expiring Soon and Expired items.
8. Mark an item as used.
9. Start donation from an expiry alert.
10. Create a donation request.
11. Mark donation as completed.
12. Run AI prediction for an item.
13. Confirm prediction is stored.
14. View waste tracking chart and history.
15. Edit profile.
16. Change password.
17. Logout.

Fix all issues found during this end-to-end test.

---

## Prompt 15 - Add Security and Access Control

Secure the EcoPlate AI application.

Requirements:

- Apply CSRF protection on all forms.
- Ensure passwords are hashed.
- Add login-required protection on all pages except:
  - Landing Page
  - Login
  - Signup
  - Forgot Password
- Filter every user-owned query by the logged-in user.
- Prevent users from editing, viewing, donating, or deleting another user's data.
- Validate all form inputs.
- Add helpful error messages.
- Check that status-changing actions use POST requests.

Verify security with manual tests for unauthenticated and cross-user access.

---

## Prompt 16 - Improve UI and Responsiveness

Improve the frontend design for EcoPlate AI.

Requirements:

- Use Tailwind CSS or clean custom CSS consistently.
- Make all pages responsive on desktop, tablet, and mobile.
- Keep the app interface clean, practical, and dashboard-focused.
- Use cards only for repeated items, metrics, and compact panels.
- Make tables readable on smaller screens.
- Ensure forms have clear labels, validation messages, and accessible buttons.
- Ensure charts fit properly on all screen sizes.

Verify:

- Landing page looks polished.
- Dashboard is readable and functional.
- Forms are easy to use.
- Tables do not overflow badly on mobile.

---

## Prompt 17 - Add Sample Data and Manual Test Cases

Create sample data and manual test cases for EcoPlate AI.

Sample data should include:

- At least 2 users
- Active inventory items
- Expiring Soon inventory items
- Expired inventory items
- Used items
- Waste records
- Pending donations
- Completed donations
- Prediction records

Manual test cases should cover:

- Signup
- Login
- Dashboard metrics
- Inventory creation
- Expiry alerts
- Mark as Used
- Donation creation
- Donation completion
- AI prediction
- Waste tracking chart
- Profile update
- Password change
- Logout
- Cross-user data isolation

---

## Prompt 18 - Final Documentation

Create final project documentation for EcoPlate AI.

Include:

- Project overview
- Problem statement
- Objectives
- Scope
- Tech stack
- System architecture
- Django MVT explanation
- Database schema
- Module descriptions
- System flow
- Setup instructions
- How to run migrations
- How to create a superuser
- How to run the development server
- Testing checklist
- Known limitations
- Future enhancements

Keep the documentation aligned with `synopsis.md` and `workflow.md`.

---

## Prompt 19 - Deployment Preparation

Prepare EcoPlate AI for deployment.

Requirements:

- Move secrets to environment variables.
- Set production-safe Django settings.
- Configure allowed hosts.
- Configure static files.
- Prepare PostgreSQL database settings.
- Add dependency file such as `requirements.txt`.
- Add deployment instructions.
- Confirm debug mode can be disabled.
- Run final migrations.
- Run final end-to-end test.

Deliverable:

- A deployment-ready Django project with clear deployment notes.

---

## Prompt 20 - Final Quality Review

Review the entire EcoPlate AI codebase and documentation.

Check:

- All 9 modules are implemented.
- All 5 core models exist.
- All documented fields are represented.
- Main flow works end to end.
- Authentication is secure.
- User data is isolated.
- Forms use CSRF protection.
- Dashboard metrics are accurate.
- Charts render correctly.
- Expiry logic works.
- Donation flow updates inventory.
- Prediction records are saved.
- Waste records are generated correctly.
- UI is responsive.
- Documentation matches the implementation.

Return:

- Bugs found
- Missing features
- Security risks
- Suggested fixes
- Final readiness status

