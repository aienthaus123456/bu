#!/bin/bash

# AI Product Scanner - Run Script

echo "========================================"
echo "   AI Product Scanner"
echo "========================================"
echo ""

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
echo "Activating virtual environment..."
source venv/bin/activate

# Install/update dependencies
echo "Installing dependencies..."
pip install -r requirements.txt -q

# Run the application
echo ""
echo "Starting AI Product Scanner..."
echo "Open http://localhost:8000 in your browser"
echo ""
echo "Press Ctrl+C to stop the server"
echo "========================================"
echo ""

python main.py
