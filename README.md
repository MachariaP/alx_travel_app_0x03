# ALX Travel App with Celery Background Jobs

This project implements background job processing using Celery and RabbitMQ for sending email notifications asynchronously.

## Features
- Asynchronous email notifications for booking confirmations
- Task retry with exponential backoff
- Celery Beat for scheduled tasks
- Monitoring with Flower
- RESTful API with Django REST Framework

## Setup Instructions

### 1. Prerequisites
- Python 3.8+
- MySQL 5.7+
- RabbitMQ 3.8+

### 2. Installation

```bash
# Clone the repository
git clone <repository-url>
cd alx_travel_app_0x03

# Create and activate virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Create database
mysql -u root -p
CREATE DATABASE alx_travel CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

# Apply migrations
python manage.py migrate

# Create superuser
python manage.py createsuperuser
