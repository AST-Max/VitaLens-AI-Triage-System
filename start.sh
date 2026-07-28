#!/bin/bash

echo "Starting Redis Server in background..."
# Start Redis aur usko /tmp directory use karne do taaki permission error na aaye
redis-server --daemonize yes --dir /tmp

echo "Starting Celery Worker..."
# Background mein celery start karo (& lagane se background mein chalta hai)
# Note: Linux par chal raha hai isliye --pool=solo ki zaroorat nahi hai
celery -A vitallens_core worker -l info &

echo "Applying Database Migrations..."
python manage.py migrate

echo "Starting Django on Port 7860..."
# Hugging Face ke port 7860 par server chalu karo
python manage.py runserver 0.0.0.0:7860