# Everest Cab

A desktop taxi and bike booking system built with **Python**, **Tkinter** and **MySQL**. Customers request rides, drivers accept and complete them, and admins manage drivers, users and bookings.

## Features

**Everyone**
- Sign in with username and password (with an OTP step, see [Limitations](#limitations))
- Register as a **User** or a **Driver**, with Nepali phone number validation and an automatic date-of-birth format
- Edit your profile from the Profile tab

**Customers**
- Request a **Car** or **Bike** ride with pickup and drop-off locations
- Apply a promo code (`EVEREST10` = 10%, `CAB20` = 20%, `RIDE5` = 5%)
- Choose a payment method: Cash, eSewa, Khalti or Card, and change it later
- Pay for a ride, cancel a booking, view a receipt, and rate a completed ride from 1 to 5 stars with a comment

**Drivers**
- Register with documents and wait for admin approval (status starts as *Pending Review*)
- See live ride requests, accept a ride, and move it through *Assigned*, *In Progress* and *Completed*
- Only one active ride at a time

**Admins**
- See every booking and assign drivers
- Approve or reject driver documents
- Browse the users directory and delete accounts

## Ride status flow

`Pending` → `Assigned` → `In Progress` → `Completed` (or `Cancelled`)

## Fare

```
fare = base + (length of pickup + length of drop-off) × rate
```

| Vehicle | Base | Rate |
| :--- | :--- | :--- |
| Car | 300 | 14 |
| Bike | 140 | 8 |

The promo discount is taken off the result. See [Limitations](#limitations).

## Requirements

- Python 3.8 or newer (Tkinter comes with the standard Windows and macOS installers)
- MySQL Server 8 running on your computer
- The MySQL connector for Python:

```
pip install mysql-connector-python
```

## Setup

1. Start your MySQL server.
2. Open `db.py` and set your own MySQL details in `DB_CONFIG`:

   ```python
   DB_CONFIG = {
       "host": "localhost",
       "port": 3306,
       "user": "your_mysql_user",
       "password": "your_mysql_password",
   }
   ```

   **Never upload your real password to GitHub.** Keep a private copy of `db.py`, or change the code to read the password from an environment variable.

3. Run the app:

   ```
   python main.py
   ```

On first start the app creates a database called `taxi_booking` with the `users` and `bookings` tables automatically. Nothing needs to be imported by hand.

## Demo accounts

These work for trying the app and do not need the database:

| Role | Username | Password |
| :--- | :--- | :--- |
| Admin | `admin` | `admin123` |
| Customer | `user` | `user123` |
| Driver | `driver` | `driver123` |

Remove these before using the app for anything real.

## Project structure

| File | What it does |
| :--- | :--- |
| `main.py` | Starts the app |
| `db.py` | Connects to MySQL and creates the tables |
| `auth.py` | Login, registration and OTP windows |
| `bookings.py` | Booking screens for customers, drivers and admins |
| `profile_tab.py` | Profile editing and the admin users directory |
| `user_dash.py`, `driver_dash.py`, `admin_dash.py` | The dashboard for each role |
| `ui_components.py` | Shared buttons, inputs, stat cards and the dashboard window |

## Limitations

This is a learning and demo project, so a few parts are simulated:

- The **OTP** window accepts any input. No code is sent.
- **eSewa, Khalti and Card** are labels only. No real payment happens.
- The **fare** is based on the length of the typed addresses, not the real distance.
- **Passwords** are stored as plain text in the database. Hash them (for example with `bcrypt`) before real use.
- The demo accounts above skip the database.

## Author

Anamol Pyakurel
