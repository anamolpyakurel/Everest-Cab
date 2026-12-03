import mysql.connector
from mysql.connector import Error

DB_CONFIG = {
    "host": "localhost",
    "port": 3306,
    "user": "your_mysql_user",
    "password": "your_mysql_password",
}


def get_db_connection():
    conn = mysql.connector.connect(**DB_CONFIG)
    cursor = conn.cursor()
    cursor.execute("CREATE DATABASE IF NOT EXISTS taxi_booking")
    cursor.execute("USE taxi_booking")

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INT AUTO_INCREMENT PRIMARY KEY,
            username VARCHAR(100) UNIQUE NOT NULL,
            password VARCHAR(255) NOT NULL,
            full_name VARCHAR(150) NOT NULL DEFAULT '',
            email VARCHAR(150) NOT NULL DEFAULT '',
            phone VARCHAR(30) NOT NULL DEFAULT '',
            address VARCHAR(255) NOT NULL DEFAULT '',
            dob DATE NULL,
            role VARCHAR(20) NOT NULL DEFAULT 'User',
            otp_verified TINYINT(1) NOT NULL DEFAULT 1,
            document_info VARCHAR(255) NOT NULL DEFAULT '',
            doc_status VARCHAR(25) NOT NULL DEFAULT 'Not Required'
        )
    """)

    for col_sql in (
        "ALTER TABLE users ADD COLUMN full_name VARCHAR(150) NOT NULL DEFAULT ''",
        "ALTER TABLE users ADD COLUMN email VARCHAR(150) NOT NULL DEFAULT ''",
        "ALTER TABLE users ADD COLUMN phone VARCHAR(30) NOT NULL DEFAULT ''",
        "ALTER TABLE users ADD COLUMN address VARCHAR(255) NOT NULL DEFAULT ''",
        "ALTER TABLE users ADD COLUMN dob DATE NULL",
        "ALTER TABLE users ADD COLUMN otp_verified TINYINT(1) NOT NULL DEFAULT 1",
        "ALTER TABLE users ADD COLUMN document_info VARCHAR(255) NOT NULL DEFAULT ''",
        "ALTER TABLE users ADD COLUMN doc_status VARCHAR(25) NOT NULL DEFAULT 'Not Required'",
    ):
        try:
            cursor.execute(col_sql)
        except Error:
            pass

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS bookings (
            id INT AUTO_INCREMENT PRIMARY KEY,
            customer_username VARCHAR(100) NOT NULL,
            driver_username VARCHAR(100) NULL DEFAULT 'Unassigned',
            vehicle_type VARCHAR(20) NOT NULL DEFAULT 'Car',
            pickup_location VARCHAR(255) NOT NULL,
            dropoff_location VARCHAR(255) NOT NULL,
            fare DECIMAL(10, 2) NOT NULL DEFAULT 0.00,
            promo_code VARCHAR(40) NOT NULL DEFAULT '',
            discount_amt DECIMAL(10, 2) NOT NULL DEFAULT 0.00,
            payment_method VARCHAR(40) NOT NULL DEFAULT 'Cash',
            payment_status VARCHAR(25) NOT NULL DEFAULT 'Unpaid',
            receipt_code VARCHAR(60) NOT NULL DEFAULT '',
            rating TINYINT NULL,
            rating_comment VARCHAR(255) NOT NULL DEFAULT '',
            status VARCHAR(30) NOT NULL DEFAULT 'Pending',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    for col_sql in (
        "ALTER TABLE bookings ADD COLUMN vehicle_type VARCHAR(20) NOT NULL DEFAULT 'Car'",
        "ALTER TABLE bookings ADD COLUMN promo_code VARCHAR(40) NOT NULL DEFAULT ''",
        "ALTER TABLE bookings ADD COLUMN discount_amt DECIMAL(10, 2) NOT NULL DEFAULT 0.00",
        "ALTER TABLE bookings ADD COLUMN payment_method VARCHAR(40) NOT NULL DEFAULT 'Cash'",
        "ALTER TABLE bookings ADD COLUMN payment_status VARCHAR(25) NOT NULL DEFAULT 'Unpaid'",
        "ALTER TABLE bookings ADD COLUMN receipt_code VARCHAR(60) NOT NULL DEFAULT ''",
        "ALTER TABLE bookings ADD COLUMN rating TINYINT NULL",
        "ALTER TABLE bookings ADD COLUMN rating_comment VARCHAR(255) NOT NULL DEFAULT ''",
    ):
        try:
            cursor.execute(col_sql)
        except Error:
            pass

    conn.commit()
    return conn, cursor
