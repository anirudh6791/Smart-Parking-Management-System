# Smart Parking Management System (Django)

## Setup
    pip install -r requirements.txt
    python manage.py makemigrations parking
    python manage.py migrate
    python manage.py seed_slots          # loads P101-P106
    python manage.py createsuperuser     # optional, for /admin/
    python manage.py runserver

Open http://127.0.0.1:8000/

## CRUD
- Create: /booking/          Read: /bookings/ (search with ?q=)
- Update: /booking/<id>/edit/   Delete: /booking/<id>/delete/
- ORM demo: python manage.py orm_demo
