EcoPlate AI — Project Synopsis
1. Project Title
EcoPlate AI — An Intelligent Food Management Platform

2. Problem Statement
Globally, approximately one-third of all food produced is wasted, amounting to 1.3 billion tonnes per year. A significant portion of this waste occurs at the household and organizational level due to lack of expiry awareness, absence of centralized inventory tracking, no predictive insights into consumption patterns, and limited avenues for surplus food donation. Users frequently lose track of what they have stored, when it expires, and how much goes unused — resulting in both economic loss and environmental harm.

3. Objectives
To develop a web-based platform for digital food inventory management with item name, quantity, and expiry date tracking.
To implement an automated expiry alert system that notifies users about items nearing expiration or already expired.
To integrate an AI prediction module that analyzes historical consumption and waste data to forecast potential waste and suggest optimization strategies.
To provide a waste analytics dashboard with visual charts (pie/bar graphs) for users to understand their waste patterns.
To facilitate food donation by allowing users to select surplus items, specify quantity, and schedule pickup with status tracking.
To ensure secure user authentication with signup, login, password recovery, and profile management.
4. Scope
In Scope:

User registration, authentication, and session management
CRUD operations for food inventory items
Automated expiry date checking and alert generation
AI-based waste prediction using historical data
Waste tracking with graphical analytics
Food donation scheduling with status tracking (Pending/Completed)
Interactive dashboard with summary metrics
Responsive web UI
Out of Scope:

Mobile native applications (iOS/Android)
Barcode/QR code scanning
Payment integration
Real-time GPS-based pickup routing
Multi-tenant organizational hierarchy
External grocery delivery API integration
5. Tech Stack & Architecture
Frontend: HTML, CSS, JavaScript, Tailwind CSS, Chart.js (for graphs/visualizations)

Backend: Python 3.10+, Django 5.x (following MVT — Model-View-Template architecture)

Database: PostgreSQL (production) / SQLite (development)

AI/ML: Scikit-Learn / Python-based prediction model for waste forecasting

Architecture — Django MVT Pattern:

Model Layer: Django ORM-based data models defining the database schema (Users, InventoryItems, WasteRecords, Donations, Predictions). Handles data validation, storage, and retrieval.
View Layer: Python functions/classes that receive HTTP requests, process business logic (expiry checking, AI prediction invocation, donation handling), interact with models, and pass context data to templates.
Template Layer: HTML templates with Django Template Language (DTL) for dynamic rendering of dashboards, forms, tables, and charts.
6. Module Description
6.1 Home / Landing Page
The entry point of the application featuring a navigation bar (Logo, Home, Login, Contact), a hero section with the tagline "Reduce Food Waste, Save the Planet," call-to-action buttons (Get Started / Login), and key platform highlights (AI Predictions, Track Waste, Food Donation). Unauthenticated users are redirected to authentication pages.

6.2 Signup & Login Page
Handles user authentication with email and password fields. Includes login, registration (signup), and forgot password functionality. Valid credentials route the user to the Dashboard; invalid attempts display appropriate error messages.

6.3 Dashboard (Central Hub)
The most critical module displaying a summary overview: Total Inventory count, Expiring Items count, Waste Reduced percentage, and a Weekly Waste Graph. Provides quick-action buttons for Add Item, Expiry Alerts, and Donate Food. Serves as the navigation hub to all other modules.

6.4 Inventory Page (Add Item)
Allows users to add new food items via a form (Item Name, Quantity, Expiry Date). Displays a complete inventory table with columns for Name, Quantity, Expiry Date, and Status. All data is persisted to the database and reflected in real-time.

6.5 Expiry Alert Page
System automatically checks expiry dates against the current date and displays items categorized as "Expiring Soon" or "Expired." Users can take immediate action — Mark as Used or Donate — directly from the alert list.

6.6 AI Prediction Page
Users select a date and an item, then trigger the prediction engine. The AI model analyzes past inventory and waste data to generate a prediction (e.g., "Likely to waste 2kg of Rice") and a suggestion (e.g., "Increase donations by 30%"). Results are stored in the Predictions model for historical reference.

6.7 Waste Tracking Page
Displays a waste breakdown using pie/bar charts and a waste history table (Date, Item, Quantity Wasted). The system tracks items that remain unused past expiry and converts them into waste records, enabling users to identify patterns and reduce future waste.

6.8 Food Donation Page
Enables users to donate surplus food by selecting an item, entering quantity, and scheduling a pickup date. Each donation is tracked with a status (Pending / Completed). This module bridges waste reduction with social contribution.

6.9 Profile Page
Displays user details (Name, Email) with options to edit profile information, change password, and logout. All changes are persisted to the database.

7. Database Design
Users
Field
Type
Description
id	Integer (PK)	Auto-generated primary key
name	VARCHAR	User's full name
email	VARCHAR (Unique)	User's email address
password	VARCHAR	Hashed password
role	VARCHAR	User role (e.g., Admin, User)

InventoryItems
Field
Type
Description
id	Integer (PK)	Auto-generated primary key
user_id	ForeignKey (Users)	Reference to the owner
item_name	VARCHAR	Name of the food item
quantity	Integer/Float	Quantity available
expiry_date	DATE	Expiration date
status	VARCHAR	Current status (Active, Expired, Used)

WasteRecords
Field
Type
Description
id	Integer (PK)	Auto-generated primary key
user_id	ForeignKey (Users)	Reference to the user
item_id	ForeignKey (InventoryItems)	Reference to the wasted item
quantity_wasted	Integer/Float	Amount wasted
date	DATE	Date of waste record

Donations
Field
Type
Description
id	Integer (PK)	Auto-generated primary key
user_id	ForeignKey (Users)	Reference to the donor
item_id	ForeignKey (InventoryItems)	Reference to the donated item
quantity	Integer/Float	Quantity donated
status	VARCHAR	Pending / Completed
pickup_date	DATE	Scheduled pickup date

Predictions
Field
Type
Description
id	Integer (PK)	Auto-generated primary key
user_id	ForeignKey (Users)	Reference to the user
item_id	ForeignKey (InventoryItems)	Reference to the item
predicted_waste	Integer/Float	AI-predicted waste quantity
suggestion	TEXT	AI-generated suggestion text
date	DATE	Date of prediction

8. System Flow
text

Signup → Login → Dashboard → Add Inventory → Track Expiry → Get Alerts → AI Prediction → Waste Tracking → Donation → Profile
A new user signs up and logs in with valid credentials.
Upon login, the Dashboard loads with summary metrics (total items, expiring items, waste percentage, weekly graph).
The user adds food items to their inventory with name, quantity, and expiry date.
The system continuously monitors expiry dates and flags items as "Expiring Soon" or "Expired."
Expiry alerts are displayed; the user can mark items as used or initiate a donation.
The AI Prediction module allows users to select items and dates to receive waste forecasts and optimization suggestions.
Items that expire unused are automatically logged as waste records and reflected in the Waste Tracking analytics dashboard.
Surplus items before expiry can be donated through the Food Donation module with scheduled pickup and status tracking.
The user can manage their account via the Profile page.
9. Expected Outcome
A fully functional, deployable web application that reduces food waste at the individual/household level.
Data-driven insights through AI predictions enabling proactive waste prevention.
A structured food donation channel contributing to social welfare.
A comprehensive analytics dashboard helping users visualize and improve their food consumption habits.
A clean, maintainable Django codebase following MVT best practices, suitable for future scaling and feature enhancement.
Tech Stack Summary: Python · Django (MVT) · PostgreSQL · Scikit-Learn · HTML/CSS/JS · Chart.js · Tailwind CSS