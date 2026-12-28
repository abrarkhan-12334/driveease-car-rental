# DriveEase — Car Rental Management System (Django + MySQL)

A complete, responsive, database-driven **Car Rental Management System** built with **Python, Django, Bootstrap 5, JavaScript, Chart.js, and MySQL** for Windows localhost deployment.

## Features

- **User Management (`accounts`)**: Registration, login, logout, profile management with driver's license details, password change, and role-based access control (**Admin** & **Customer**).
- **Fleet & Brand Management (`cars`)**: Admin CRUD for cars and brands, validated image uploads (JPG/PNG/WEBP, max 5 MB), availability statuses, featured vehicles, and customer ratings/reviews.
- **Car Booking System (`bookings`)**: Search by brand/model/plate, filter by fuel, transmission, price, and status; live server-side price estimate API; atomic transactions with `select_for_update()` to prevent double bookings; booking history and policy-based cancellation.
- **Payment Management (`payments`)**: Simulated local checkout (Card, Bank Transfer, Mobile Wallet, Cash on Pickup) with server-side totals, Paid/Pending/Failed status tracking, and printable/PDF payment receipts.
- **Rental Management (`rentals`)**: Approve/reject pending bookings, check out vehicles into active rentals, automatic overdue detection, return processing with odometer tracking and automatic late-fee calculation.
- **Dashboards & Analytics (`dashboard`)**:
  - **Admin Dashboard**: 8 KPI cards (Customers, Total Cars, Available, Rented, Total Bookings, Pending, Completed, Total Revenue) + Chart.js revenue and status charts.
  - **Customer Dashboard**: Personal booking summary, active trips, payment history, and receipts.
- **Public Pages**: Modern hero homepage, About page, and Contact page (saves messages directly to MySQL).

## Project Structure

```text
car_rental/
├── manage.py
├── requirements.txt
├── run_server.bat
├── .env / .env.example
├── config/          # settings.py, urls.py, wsgi.py, asgi.py, PyMySQL init
├── accounts/        # Custom User, CustomerProfile, Auth views & forms
├── cars/            # CarBrand, Car, Review, catalog & admin CRUD
├── bookings/        # Booking, overlap protection, server-side pricing API
├── payments/        # Simulated Payment checkout, history, printable receipt
├── rentals/         # Rental checkout, return flow, late-fee calculation
├── dashboard/       # Home, About, Contact, Admin & Customer dashboards, seed_data
├── templates/       # Bootstrap 5 responsive templates
├── static/          # css/style.css, js/main.js
└── media/cars/      # Uploaded vehicle images
```

## Windows Localhost Setup

1. **Create and activate virtual environment**
   ```bat
   cd "d:\zarak project\car_rental"
   python -m venv venv
   venv\Scripts\activate
   ```
2. **Install dependencies**
   ```bat
   pip install -r requirements.txt
   ```
3. **Start MySQL** (e.g., open **XAMPP Control Panel** and click **Start** on **MySQL**) and create the database:
   ```sql
   CREATE DATABASE IF NOT EXISTS car_rental_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
   ```
4. **Configure `.env`** (already created for XAMPP defaults: `root`, empty password, `localhost:3306`, `car_rental_db`).
5. **Run migrations & seed sample data**
   ```bat
   python manage.py makemigrations
   python manage.py migrate
   python manage.py seed_data
   ```
6. **Start the server**
   ```bat
   python manage.py runserver
   ```
   Or double-click **`run_server.bat`**.

## URLs & Default Accounts

- **App Homepage**: http://127.0.0.1:8000/
- **Django Admin**: http://127.0.0.1:8000/admin/
- **Admin Login**: `admin` / `Admin@123`
- **Customer Logins**: `ali` / `Customer@123` or `sara` / `Customer@123`

## Vercel Deployment

The repository includes a Vercel entry point and production static-file settings.

1. Create a hosted PostgreSQL database.
2. Import this repository into Vercel.
3. Set these Vercel environment variables:
   - `DJANGO_SECRET_KEY`: a strong random value
   - `DJANGO_DEBUG=False`
   - `DJANGO_ALLOWED_HOSTS=.vercel.app`
   - `DJANGO_CSRF_TRUSTED_ORIGINS=https://your-project.vercel.app`
   - `DATABASE_URL`: the hosted PostgreSQL connection URL
4. Add any custom domain to `DJANGO_ALLOWED_HOSTS` and
   `DJANGO_CSRF_TRUSTED_ORIGINS`.

Run migrations after the first deploy:

```bat
python manage.py migrate
python manage.py seed_data
```

Uploaded car images need a persistent object-storage service; Vercel's filesystem
is ephemeral and is not suitable for permanent media uploads.
