#!/bin/bash
cd /home/parshu/projects/bangalore_ai_scraper
kill $(lsof -ti:8080) 2>/dev/null
nohup uvicorn app.main:app --host 0.0.0.0 --port 8080 > /tmp/dashboard.log 2>&1 &
echo "Dashboard started on http://localhost:8080 (PID: $!)"
