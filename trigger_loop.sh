#!/bin/bash

# Trading hours trigger loop
# Runs every 15 minutes during trading hours (8 AM - 3 PM on weekdays)

while true; do
    CURRENT_HOUR=$(date +%H)
    CURRENT_DAY=$(date +%u)  # 1=Monday, 7=Sunday
    
    # Check if it's a weekday (1-5) and trading hours (8-14, which is 8 AM to 2:59 PM)
    if [ $CURRENT_DAY -ge 1 ] && [ $CURRENT_DAY -le 5 ] && [ $CURRENT_HOUR -ge 8 ] && [ $CURRENT_HOUR -le 14 ]; then
        echo "$(date): Triggering market analysis..."
        curl -X POST http://localhost:5001/option_alpha_trigger
        echo "$(date): Analysis complete, waiting 15 minutes..."
    else
        echo "$(date): Outside trading hours, checking again in 15 minutes..."
    fi
    
    # Wait 15 minutes
    sleep 900
done