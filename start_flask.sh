#!/bin/bash
cd /root/flask_Practice

if [ ! -d venv ]; then
    python3 -m venv venv
fi

source venv/bin/activate
pip install -r requirements.txt

if [ ! -f .env ]; then
    echo "ERROR: .env file missing. Configure MONGO_URI and SECRET_KEY."
    exit 1
fi

nohup python app.py > flask.log 2>&1 &
