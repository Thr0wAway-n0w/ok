"""
Utility functions for Battosai Improved
"""

import time
import random
import hashlib
from typing import Optional, List, Dict, Any
from loguru import logger
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

class RateLimiter:
    """Simple rate limiter to respect API limits"""
    
    def __init__(self, delay: float = 1.0):
        self.delay = delay
        self.last_request_time = 0
    
    def wait_if_needed(self):
        """Wait if necessary to respect rate limits"""
        current_time = time.time()
        time_since_last_request = current_time - self.last_request_time
        
        if time_since_last_request < self.delay:
            sleep_time = self.delay - time_since_last_request
            logger.debug(f"Rate limiting: sleeping for {sleep_time:.2f} seconds")
            time.sleep(sleep_time)
        
        self.last_request_time = time.time()

class RetryableSession:
    """HTTP session with retry logic"""
    
    def __init__(self, max_retries: int = 3, timeout: int = 30):
        self.session = requests.Session()
        self.timeout = timeout
        
        # Configure retry strategy
        retry_strategy = Retry(
            total=max_retries,
            status_forcelist=[429, 500, 502, 503, 504],
            method_whitelist=["HEAD", "GET", "OPTIONS"],
            backoff_factor=1
        )
        
        adapter = HTTPAdapter(max_retries=retry_strategy)
        self.session.mount("http://", adapter)
        self.session.mount("https://", adapter)
    
    def get(self, url: str, **kwargs) -> Optional[requests.Response]:
        """Make a GET request with retry logic"""
        try:
            kwargs.setdefault('timeout', self.timeout)
            response = self.session.get(url, **kwargs)
            response.raise_for_status()
            return response
        except requests.exceptions.RequestException as e:
            logger.error(f"Request failed for {url}: {e}")
            return None
    
    def close(self):
        """Close the session"""
        self.session.close()

def format_balance(satoshis: int) -> str:
    """Convert satoshis to BTC with proper formatting"""
    btc = satoshis / 100_000_000
    return f"{btc:.8f} BTC"

def format_address(address: str) -> str:
    """Format Bitcoin address for display"""
    if len(address) > 20:
        return f"{address[:8]}...{address[-8:]}"
    return address

def generate_random_delay(min_delay: float = 0.5, max_delay: float = 2.0) -> float:
    """Generate a random delay between min and max"""
    return random.uniform(min_delay, min_delay)

def validate_bitcoin_address(address: str) -> bool:
    """Basic validation of Bitcoin address format"""
    if not address or len(address) < 26 or len(address) > 35:
        return False
    
    # Check if it starts with valid characters
    valid_start_chars = ['1', '3', 'bc1']
    return any(address.startswith(char) for char in valid_start_chars)

def save_to_file(filepath: str, data: str, mode: str = 'a'):
    """Safely save data to file"""
    try:
        with open(filepath, mode, encoding='utf-8') as f:
            f.write(data + '\n')
        return True
    except Exception as e:
        logger.error(f"Failed to save to {filepath}: {e}")
        return False

def read_from_file(filepath: str) -> List[str]:
    """Safely read data from file"""
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            return [line.strip() for line in f if line.strip()]
    except Exception as e:
        logger.error(f"Failed to read from {filepath}: {e}")
        return []

def create_progress_bar(current: int, total: int, length: int = 50) -> str:
    """Create a simple progress bar"""
    if total == 0:
        return "[>                    ] 0%"
    
    progress = current / total
    filled_length = int(length * progress)
    bar = '=' * filled_length + '>' + ' ' * (length - filled_length - 1)
    percentage = int(progress * 100)
    
    return f"[{bar}] {percentage}%"

def get_timestamp() -> str:
    """Get current timestamp as string"""
    from datetime import datetime
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

def calculate_hash(data: str) -> str:
    """Calculate SHA256 hash of data"""
    return hashlib.sha256(data.encode()).hexdigest()

def truncate_string(s: str, max_length: int = 50) -> str:
    """Truncate string to maximum length"""
    if len(s) <= max_length:
        return s
    return s[:max_length-3] + "..."

def format_number(num: int) -> str:
    """Format large numbers with commas"""
    return f"{num:,}"

def seconds_to_hms(seconds: int) -> str:
    """Convert seconds to hours:minutes:seconds format"""
    hours = seconds // 3600
    minutes = (seconds % 3600) // 60
    secs = seconds % 60
    return f"{hours:02d}:{minutes:02d}:{secs:02d}"

class Timer:
    """Simple timer for measuring execution time"""
    
    def __init__(self):
        self.start_time = None
        self.end_time = None
    
    def start(self):
        """Start the timer"""
        self.start_time = time.time()
        self.end_time = None
    
    def stop(self):
        """Stop the timer"""
        self.end_time = time.time()
    
    def elapsed(self) -> float:
        """Get elapsed time in seconds"""
        if self.start_time is None:
            return 0.0
        
        end_time = self.end_time if self.end_time else time.time()
        return end_time - self.start_time
    
    def elapsed_str(self) -> str:
        """Get elapsed time as formatted string"""
        return seconds_to_hms(int(self.elapsed()))

class Statistics:
    """Track scanning statistics"""
    
    def __init__(self):
        self.total_checked = 0
        self.total_found = 0
        self.total_balance = 0
        self.start_time = time.time()
        self.errors = 0
        self.api_calls = 0
    
    def increment_checked(self):
        """Increment total checked counter"""
        self.total_checked += 1
    
    def increment_found(self, balance: int):
        """Increment found counter and add to total balance"""
        self.total_found += 1
        self.total_balance += balance
    
    def increment_errors(self):
        """Increment error counter"""
        self.errors += 1
    
    def increment_api_calls(self):
        """Increment API calls counter"""
        self.api_calls += 1
    
    def get_stats(self) -> Dict[str, Any]:
        """Get current statistics"""
        elapsed = time.time() - self.start_time
        rate = self.total_checked / elapsed if elapsed > 0 else 0
        
        return {
            'total_checked': self.total_checked,
            'total_found': self.total_found,
            'total_balance': self.total_balance,
            'errors': self.errors,
            'api_calls': self.api_calls,
            'elapsed_seconds': elapsed,
            'rate_per_second': rate,
            'elapsed_str': seconds_to_hms(int(elapsed))
        }
    
    def print_stats(self):
        """Print current statistics"""
        stats = self.get_stats()
        
        logger.info(f"📊 Statistics:")
        logger.info(f"   Checked: {format_number(stats['total_checked'])}")
        logger.info(f"   Found: {format_number(stats['total_found'])}")
        logger.info(f"   Total Balance: {format_balance(stats['total_balance'])}")
        logger.info(f"   Errors: {format_number(stats['errors'])}")
        logger.info(f"   API Calls: {format_number(stats['api_calls'])}")
        logger.info(f"   Rate: {stats['rate_per_second']:.2f} addresses/second")
        logger.info(f"   Time: {stats['elapsed_str']}")