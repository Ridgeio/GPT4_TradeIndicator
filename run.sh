#!/bin/bash

# macOS setup script for Option Alpha Webhook Integration

echo "Starting Option Alpha Webhook Server..."

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
source venv/bin/activate

# Install dependencies
echo "Installing dependencies..."
pip install -q -r requirements.txt

# Check if .env file exists
if [ ! -f ".env" ]; then
    echo "Error: .env file not found. Please create it with your API keys."
    exit 1
fi

# Start the Flask server
echo "Starting Flask server on http://localhost:5001"
echo "Press Ctrl+C to stop the server"
python option_alpha_webhook_macos.py