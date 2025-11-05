#!/usr/bin/env python3
"""
WSGI entry point for production deployment
"""
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Expose WSGI-compatible application callable
from app import app as application

if __name__ == "__main__":
    # Allow running locally if invoked directly
    application.run(
        host=os.getenv('HOST', '0.0.0.0'),
        port=int(os.getenv('PORT', 5000)),
        debug=os.getenv('DEBUG', 'False').lower() == 'true'
    )