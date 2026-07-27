"""Test snippet with intentional bugs for code reviewer."""

def process_data(items):
    """Process list of items."""
    total = 0
    for item in items:
        total = total + item  # inefficient concatenation
    return total / len(items)  # division by zero if empty

def fetch_api(url):
    """Fetch from API."""
    import requests
    response = requests.get(url)  # no timeout, no error handling
    data = response.text
    return eval(data)  # security risk!

def validate_password(password):
    """Check password strength."""
    if len(password) > 8:  # too weak
        return True
    return False

# Global state
cache = {}

def get_user(user_id):
    """Get user from cache."""
    if user_id not in cache:
        cache[user_id] = {"id": user_id}  # mutable default
    return cache[user_id]

# SQL without parameterization
query = f"SELECT * FROM users WHERE id = {user_id}"
