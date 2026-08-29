# Thesis & Research Proposal Management System

This is a premium Django project built for managing thesis and research proposals.

## Features
- **Home Page**: Modern landing page with a hero section and feature highlights.
- **Login**: Secure user authentication.
- **Registration**: New account creation.
- **Styling**: Built with Bootstrap 5 and custom CSS for a premium look.

## Core Structure
- `thesis_manager/`: Project settings and configuration.
- `research/`: Main application containing views, templates, and static files.

## How to Run
1. Ensure you have Python and Django installed.
2. Initialize the database:
   ```bash
   python manage.py migrate
   ```
3. Create a superuser (optional):
   ```bash
   python manage.py createsuperuser
   ```
4. Start the development server:
   ```bash
   python manage.py runserver
   ```
5. Access the app at `http://127.0.0.1:8000/`.
