# 🏠 Rental Ease – Rental Property Management System

## 📌 Project Overview

Rental Ease is a web-based Rental Property Management System developed using Python, SQLite, SQL, HTML, CSS, and JavaScript.

The application helps landlords manage properties, apartment units, tenants, and monthly rent payments through a centralized dashboard.

It reduces manual record-keeping, prevents duplicate unit allocations, tracks rent payments, and provides useful reports through SQL queries.

## 🎯 Objectives

- Manage multiple rental properties and apartment units.
- Maintain tenant information.
- Track monthly rent payments.
- Monitor vacant and occupied units.
- Prevent duplicate tenant and unit allocations.
- Generate property income and rent reports.
- Provide an interactive dashboard.

## 🛠️ Technologies Used

- **Frontend:** HTML, CSS, JavaScript
- **Backend:** Python
- **Database:** SQLite
- **Database Queries:** SQL
- **Tools:** VS Code, Git, GitHub

## 🗄️ Database Design

The project uses four relational tables:

1. **Property** – Stores property details.
2. **Unit** – Stores apartment details, rent, and availability.
3. **Tenant** – Stores tenant information.
4. **RentPayment** – Tracks monthly rent payments.

### Database Features

- Primary Key and Foreign Key constraints.
- UNIQUE constraints.
- CHECK constraints.
- SQL JOIN operations.
- GROUP BY and HAVING.
- Subqueries and NOT EXISTS.
- RANK() window function.
- Views for vacant units.

## ✨ Key Features

- Interactive dashboard with property statistics.
- Property and apartment management.
- Tenant registration and move-in management.
- Rent payment tracking.
- Vacant and occupied unit monitoring.
- SQL Lab for executing predefined and custom queries.
- Property income leaderboard.
- Transaction-safe tenant move-in operations.

## 📂 Project Structure

```text
Rental_Ease/
│
├── server.py
├── schema.sql
├── queries.sql
├── rental_property.db
├── test_app.py
├── README.md
├── architecture_er_diagram.png
├── generate_report.py
├── Rental_Property_Management_Report.docx
│
└── static/
    ├── index.html
    ├── styles.css
    └── app.js
```

## ⚙️ Installation and Execution

### Step 1: Clone the Repository

```bash
git clone https://github.com/Bhavana8310/Rental_Ease.git
```

### Step 2: Navigate to the Project Folder

```bash
cd Rental_Ease
```

### Step 3: Run the Application

```bash
python server.py
```

### Step 4: Open in Browser

```text
http://127.0.0.1:8000
```

## 🧪 Run Tests

Execute the following command to verify database constraints and application functionality:

```bash
python -m unittest test_app.py
```

## 📊 SQL Concepts Implemented

- SELECT and WHERE
- GROUP BY and HAVING
- INNER JOIN and LEFT JOIN
- Aggregate functions
- Subqueries
- NOT EXISTS
- UPDATE statements
- SQL Views
- Window Functions (RANK)

## 🚀 Future Enhancements

- User authentication and role-based access.
- Online rent payment integration.
- Email and SMS rent reminders.
- PDF invoice generation.
- Advanced analytics and reporting.

## 👨‍💻 Author

**Bhavana8310**

GitHub: https://github.com/Bhavana8310

## 📄 License

This project is developed for educational and academic purposes.
