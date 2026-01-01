"""
Configuration management for Battosai Improved
"""

import os
from pathlib import Path
from dotenv import load_dotenv
from loguru import logger

# Load environment variables
load_dotenv()

class Config:
    """Application configuration class"""
    
    # API Configuration
    BLOCKCHAIN_API = os.getenv('BLOCKCHAIN_API', 'blockchain.info')
    API_TIMEOUT = int(os.getenv('API_TIMEOUT', '30'))
    MAX_RETRIES = int(os.getenv('MAX_RETRIES', '3'))
    RATE_LIMIT_DELAY = float(os.getenv('RATE_LIMIT_DELAY', '1.0'))
    
    # Telegram Configuration
    TELEGRAM_BOT_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN', '')
    TELEGRAM_CHAT_ID = os.getenv('TELEGRAM_CHAT_ID', '')
    
    # Application Settings
    BATCH_SIZE = int(os.getenv('BATCH_SIZE', '100'))
    MAX_PHRASES = int(os.getenv('MAX_PHRASES', '1000'))
    BALANCE_THRESHOLD = float(os.getenv('BALANCE_THRESHOLD', '0.0'))
    LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO')
    
    # Output Configuration
    OUTPUT_DIR = Path(os.getenv('OUTPUT_DIR', './results'))
    SAVE_ALL_RESULTS = os.getenv('SAVE_ALL_RESULTS', 'true').lower() == 'true'
    
    # API Endpoints
    API_ENDPOINTS = {
        'blockchain.info': {
            'balance': 'https://blockchain.info/q/getreceivedbyaddress/{address}',
            'address_info': 'https://blockchain.info/rawaddr/{address}'
        },
        'blockcypher.com': {
            'balance': 'https://api.blockcypher.com/v1/btc/main/addrs/{address}/balance',
            'address_info': 'https://api.blockcypher.com/v1/btc/main/addrs/{address}'
        },
        'blockstream.info': {
            'balance': 'https://blockstream.info/api/address/{address}',
            'address_info': 'https://blockstream.info/api/address/{address}'
        }
    }
    
    @classmethod
    def validate(cls):
        """Validate configuration settings"""
        errors = []
        
        if cls.BLOCKCHAIN_API not in cls.API_ENDPOINTS:
            errors.append(f"Invalid BLOCKCHAIN_API: {cls.BLOCKCHAIN_API}")
        
        if cls.BATCH_SIZE <= 0:
            errors.append("BATCH_SIZE must be positive")
        
        if cls.MAX_PHRASES <= 0:
            errors.append("MAX_PHRASES must be positive")
        
        if cls.API_TIMEOUT <= 0:
            errors.append("API_TIMEOUT must be positive")
        
        if cls.MAX_RETRIES < 0:
            errors.append("MAX_RETRIES must be non-negative")
        
        if errors:
            for error in errors:
                logger.error(error)
            raise ValueError("Configuration validation failed")
        
        return True
    
    @classmethod
    def setup_logging(cls):
        """Setup logging configuration"""
        logger.remove()  # Remove default handler
        
        # Console logging
        logger.add(
            sink=lambda msg: print(msg, end=''),
            level=cls.LOG_LEVEL,
            format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <level>{message}</level>",
            colorize=True
        )
        
        # File logging
        log_file = cls.OUTPUT_DIR / 'application.log'
        logger.add(
            sink=str(log_file),
            level=cls.LOG_LEVEL,
            format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {message}",
            rotation="10 MB",
            retention="30 days"
        )
        
        return logger
    
    @classmethod
    def setup_directories(cls):
        """Create necessary directories"""
        cls.OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        
        # Create subdirectories
        (cls.OUTPUT_DIR / 'logs').mkdir(exist_ok=True)
        (cls.OUTPUT_DIR / 'results').mkdir(exist_ok=True)
        
        return True
    
    @classmethod
    def initialize(cls):
        """Initialize configuration"""
        cls.setup_directories()
        cls.setup_logging()
        cls.validate()
        
        logger.info("Configuration initialized successfully")
        logger.info(f"Using API: {cls.BLOCKCHAIN_API}")
        logger.info(f"Batch size: {cls.BATCH_SIZE}")
        logger.info(f"Max phrases: {cls.MAX_PHRASES}")
        
        return True

# Initialize configuration when module is imported
Config.initialize()