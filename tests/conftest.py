"""
Pytest configuration and fixtures.
"""
import os
import sys

# Ensure we use JSON storage for tests (no database)
os.environ['DATABASE_URL'] = ''

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

