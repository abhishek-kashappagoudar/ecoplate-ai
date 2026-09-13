EcoPlate AI — Phase-Wise Workflow (Document-Aligned)
Phase 1: Requirement Analysis & Planning
Tasks
Study the EcoPlate AI System Structure Documentation thoroughly
Identify all 9 modules exactly as defined in the document
List all features, fields, and flow steps for each module
Define the 5 database models with their exact fields as per document
Document the main system flow: Signup → Login → Dashboard → Add Inventory → Track Expiry → Get Alerts → AI Prediction → Waste Tracking → Donation → Profile
Finalize tech stack: Django (MVT pattern)
Deliverables
Requirement checklist covering all 9 modules
Feature-to-module mapping table
Phase 2: System Design & Architecture
Tasks
Design Django MVT architecture (Model, View, Template layers)
Design ER diagram for exactly 5 models: Users, InventoryItems, WasteRecords, Donations, Predictions
Define URL routing for all 9 pages
Plan Django apps structure
Design wireframes for each of the 9 pages matching the documented features
Deliverables
ER diagram with all 5 models and their exact fields
MVT architecture diagram
Wireframes for all 9 pages
Phase 3: Database Setup & Model Development
Tasks
Initialize Django project
Create Users model with fields: id, name, email, password, role
Create InventoryItems model with fields: id, user_id (FK), item_name, quantity, expiry_date, status
Create WasteRecords model with fields: id, user_id (FK), item_id (FK), quantity_wasted, date
Create Donations model with fields: id, user_id (FK), item_id (FK), quantity, status (Pending/Completed), pickup_date
Create Predictions model with fields: id, user_id (FK), item_id (FK), predicted_waste, suggestion, date
Run migrations and verify all tables in database
Deliverables
All 5 models created and migrated
Database verified with exact fields as per document
Phase 4: Module 1 — Home / Landing Page
As per document features:
Navigation bar: Logo, Home, Login, Contact
Hero section with tagline: "Reduce Food Waste, Save the Planet"
Buttons: Get Started / Login
Key highlights section: AI Predictions, Track Waste, Food Donation
As per document flow:
User opens website
Views platform introduction
Clicks Get Started / Login
Redirected to authentication page
Tasks
Build base template with navigation bar (Logo, Home, Login, Contact)
Build hero section with exact tagline "Reduce Food Waste, Save the Planet"
Add Get Started and Login buttons with redirect to auth page
Build key highlights section with three cards: AI Predictions, Track Waste, Food Donation
Add Contact section/link in navbar
Deliverables
Complete Landing Page with all documented features and flow working
Phase 5: Module 2 — Signup & Login Page
As per document features:
Email field
Password field
Login button
Register (Signup) option
Forgot Password
As per document flow:
User enters credentials
If correct → Redirect to Dashboard
If incorrect → Error message displayed
Tasks
Build Login page with Email field, Password field, Login button
Build Signup page with registration form
Add "Register (Signup) option" link on login page
Add Forgot Password functionality
Implement credential validation: correct → redirect to Dashboard, incorrect → error message
Configure Django authentication backend
Deliverables
Login page with email, password, login button, signup link, forgot password
Signup page with registration form
Error message display for invalid credentials
Successful redirect to Dashboard
Phase 6: Module 3 — Dashboard (Most Important)
As per document — Must Show:
Total Inventory
Expiring Items
Waste Reduced (%)
Weekly Waste Graph
As per document — Quick Actions:
Add Item
Expiry Alerts
Donate Food
As per document flow:
User logs in
Dashboard loads summary data
User navigates to different modules
Tasks
Build Dashboard layout with 4 metric cards: Total Inventory, Expiring Items, Waste Reduced (%), Weekly Waste Graph
Write view logic to calculate Total Inventory from InventoryItems model
Write view logic to calculate Expiring Items count from InventoryItems where expiry_date is near
Write view logic to calculate Waste Reduced (%) from WasteRecords data
Integrate chart library for Weekly Waste Graph (bar/line chart)
Add 3 Quick Action buttons: Add Item, Expiry Alerts, Donate Food
Wire all quick action buttons to their respective module pages
Ensure dashboard loads immediately after login with user-specific summary data
Deliverables
Dashboard with all 4 must-show metrics
Weekly Waste Graph with real data
3 Quick Action buttons navigating to correct modules
User-specific data loading after login
Phase 7: Module 4 — Inventory Page (Add Item Page)
As per document features — Add new item form:
Item Name
Quantity
Expiry Date
As per document features — Item table:
Name
Quantity
Expiry Date
Status
As per document flow:
User adds food item
Data stored in database
Item appears in inventory list
Tasks
Build Add Item form with exactly 3 fields: Item Name, Quantity, Expiry Date
Handle form submission — store data in InventoryItems model
Build Item table with exactly 4 columns: Name, Quantity, Expiry Date, Status
Display all items for the logged-in user from database
New item must appear in the inventory list immediately after submission
Link "Add Item" quick action from Dashboard to this page
Deliverables
Add Item form (Item Name, Quantity, Expiry Date)
Inventory table (Name, Quantity, Expiry Date, Status)
Data persistence in database
Real-time list update after adding item
Phase 8: Module 5 — Expiry Alert Page
As per document features:
List of items nearing expiry
Status indicators: Expiring Soon, Expired
Actions: Mark as Used, Donate
As per document flow:
System checks expiry dates
Displays alerts
User takes action (use/donate)
Tasks
Write logic to check all InventoryItems expiry dates against current date
Build alert list displaying items nearing expiry
Add status indicators: "Expiring Soon" badge and "Expired" badge
Add "Mark as Used" action button per item — updates status in InventoryItems
Add "Donate" action button per item — redirects to Food Donation page
Link "Expiry Alerts" quick action from Dashboard to this page
Deliverables
Expiry alert list with items nearing expiry
Two status indicators: Expiring Soon, Expired
Mark as Used action working
Donate action redirecting to donation page
Phase 9: Module 6 — AI Prediction Page
As per document features:
Select Date
Select Item
Predict button
AI suggestion (e.g., Increase donations by 30%)
As per document flow:
User selects inputs
AI model analyses past data
Displays prediction and suggestion
Tasks
Build prediction form with exactly: Select Date (date picker), Select Item (dropdown from user's inventory), Predict button
Develop/train AI model using WasteRecords and InventoryItems historical data
Write view to accept inputs, pass to AI model, receive prediction and suggestion
Display AI suggestion on page (e.g., "Increase donations by 30%")
Save prediction result to Predictions model (predicted_waste, suggestion, date)
Link from Dashboard or navigation to this page
Deliverables
Prediction form with Select Date, Select Item, Predict button
AI model analyzing past data
Prediction result and suggestion displayed
Results stored in Predictions model
Phase 10: Module 7 — Waste Tracking Page
As per document features:
Waste breakdown chart (Pie/Graph)
Waste history table: Date, Item, Quantity wasted
As per document flow:
System tracks unused/expired items
Displays analytics
Helps user understand waste patterns
Tasks
Write logic to track unused/expired items and generate WasteRecords
Build waste breakdown chart using Pie chart and/or Graph as per document
Build Waste History table with exactly 3 columns: Date, Item, Quantity wasted
Pull data from WasteRecords model for the logged-in user
Ensure analytics help user understand waste patterns visually
Link from Dashboard or navigation to this page
Deliverables
Waste breakdown chart (Pie/Graph)
Waste history table (Date, Item, Quantity wasted)
Automated tracking of unused/expired items
Visual analytics for waste pattern understanding
Phase 11: Module 8 — Food Donation Page
As per document features:
Select item
Enter quantity
Schedule pickup
Donation status: Pending, Completed
As per document flow:
User selects surplus food
Schedules donation
Request stored and tracked
Tasks
Build donation form with exactly: Select item (from inventory), Enter quantity, Schedule pickup (date picker)
Handle form submission — create Donations record with status "Pending"
Build donation tracking list showing: item, quantity, pickup date, status
Display exactly two statuses: Pending, Completed
Add "Mark as Completed" action for pending donations
Link "Donate Food" quick action from Dashboard and "Donate" button from Expiry Alert page to this page
Update inventory when donation is made
Deliverables
Donation form (Select item, Enter quantity, Schedule pickup)
Donation status tracking: Pending, Completed
Request stored in Donations model
Donation tracking visible to user
Phase 12: Module 9 — Profile Page
As per document features:
User details: Name, Email
Change password option
Edit profile
Logout button
As per document flow:
User updates profile info
Changes saved in database
Tasks
Build Profile page displaying user details: Name, Email
Add "Edit Profile" functionality — edit name and/or email
Add "Change Password" option with current password + new password fields
Add "Logout" button that ends session and redirects to Landing Page
Save all profile changes to Users model in database
Deliverables
Profile page showing Name and Email
Edit Profile working with database save
Change Password functionality
Logout button working
Phase 13: System Flow Integration & Testing
As per document — Main Flow:
Signup → Login → Dashboard → Add Inventory → Track Expiry → Get Alerts → AI Prediction → Waste Tracking → Donation → Profile

Tasks
Test the exact main flow end-to-end in document order:
Signup — user registers
Login — user authenticates → Dashboard
Dashboard — summary loads (Total Inventory, Expiring Items, Waste Reduced %, Weekly Waste Graph)
Add Inventory — add item via form, appears in table
Track Expiry — system checks dates, shows status
Get Alerts — Expiry Alert page shows Expiring Soon / Expired items with Mark as Used / Donate actions
AI Prediction — select date & item, get prediction and suggestion
Waste Tracking — view pie/graph chart and waste history table
Donation — select item, enter quantity, schedule pickup, track Pending/Completed
Profile — view/edit name & email, change password, logout
Verify all data flows between modules (inventory → alerts → waste → predictions)
Test with sample data across all 5 database models
Fix all integration issues
Deliverables
Complete main flow tested and verified
All 9 modules working together
All 5 models receiving correct data
Phase 14: Security, Optimization & Deployment
Tasks
Apply CSRF protection on all forms
Ensure password hashing
Add login-required decorators on all pages except Landing and Login/Signup
Filter all queries by user_id (users see only their own data)
Optimize database queries
Deploy application to production server
Prepare final documentation and project report
Deliverables
Secured application
Deployed live URL
Final project report and user manual
Phase-to-Module Mapping (Verification)
Phase
Document Module
All Features Covered?
Phase 4	1. Home / Landing Page	✅ Navbar, Hero, Buttons, Highlights, Flow
Phase 5	2. Signup & Login Page	✅ Email, Password, Login, Register, Forgot Password, Flow
Phase 6	3. Dashboard	✅ Total Inventory, Expiring Items, Waste Reduced %, Weekly Waste Graph, Quick Actions, Flow
Phase 7	4. Inventory Page	✅ Add Item Form (Name, Qty, Date), Item Table (Name, Qty, Date, Status), Flow
Phase 8	5. Expiry Alert Page	✅ List, Expiring Soon, Expired, Mark as Used, Donate, Flow
Phase 9	6. AI Prediction Page	✅ Select Date, Select Item, Predict button, AI suggestion, Flow
Phase 10	7. Waste Tracking Page	✅ Pie/Graph chart, History table (Date, Item, Qty wasted), Flow
Phase 11	8. Food Donation Page	✅ Select item, Enter qty, Schedule pickup, Pending/Completed, Flow
Phase 12	9. Profile Page	✅ Name, Email, Change password, Edit profile, Logout, Flow

Database Model Verification
Model
Document Fields
Covered?
Users	id, name, email, password, role	✅ All 5 fields
InventoryItems	id, user_id, item_name, quantity, expiry_date, status	✅ All 6 fields
WasteRecords	id, user_id, item_id, quantity_wasted, date	✅ All 5 fields
Donations	id, user_id, item_id, quantity, status, pickup_date	✅ All 6 fields
Predictions	id, user_id, item_id, predicted_waste, suggestion, date	✅ All 6 fields

