"""
Balance checking functionality for Bitcoin addresses
"""

import time
import json
from typing import Optional, Dict, Any, List
from loguru import logger
import requests
from .utils import RetryableSession, RateLimiter, format_balance
from .config import Config

class BalanceChecker:
    """Check Bitcoin address balances using various APIs"""
    
    def __init__(self):
        self.session = RetryableSession(
            max_retries=Config.MAX_RETRIES,
            timeout=Config.API_TIMEOUT
        )
        self.rate_limiter = RateLimiter(delay=Config.RATE_LIMIT_DELAY)
        self.api_endpoints = Config.API_ENDPOINTS.get(Config.BLOCKCHAIN_API, {})
    
    def check_balance(self, address: str) -> Optional[Dict[str, Any]]:
        """
        Check balance for a single Bitcoin address
        
        Args:
            address: Bitcoin address to check
        
        Returns:
            Dictionary with balance information or None if failed
        """
        if not address:
            logger.warning("Empty address provided")
            return None
        
        # Rate limiting
        self.rate_limiter.wait_if_needed()
        
        try:
            # Use the configured API
            if Config.BLOCKCHAIN_API == 'blockchain.info':
                return self._check_blockchain_info(address)
            elif Config.BLOCKCHAIN_API == 'blockcypher.com':
                return self._check_blockcypher(address)
            elif Config.BLOCKCHAIN_API == 'blockstream.info':
                return self._check_blockstream(address)
            else:
                logger.error(f"Unsupported API: {Config.BLOCKCHAIN_API}")
                return None
                
        except Exception as e:
            logger.error(f"Failed to check balance for {address}: {e}")
            return None
    
    def check_balances_batch(self, addresses: List[str]) -> List[Dict[str, Any]]:
        """
        Check balances for multiple addresses
        
        Args:
            addresses: List of Bitcoin addresses to check
        
        Returns:
            List of balance information dictionaries
        """
        results = []
        
        for i, address in enumerate(addresses):
            logger.debug(f"Checking balance for address {i+1}/{len(addresses)}")
            
            balance_info = self.check_balance(address)
            if balance_info:
                results.append(balance_info)
            
            # Small delay between requests to be respectful
            if i < len(addresses) - 1:  # Don't delay after the last one
                time.sleep(Config.RATE_LIMIT_DELAY)
        
        return results
    
    def _check_blockchain_info(self, address: str) -> Optional[Dict[str, Any]]:
        """Check balance using blockchain.info API"""
        url = f"https://blockchain.info/q/getreceivedbyaddress/{address}"
        
        try:
            response = self.session.get(url)
            if not response:
                return None
            
            # Parse response
            satoshis = int(response.text.strip())
            
            return {
                'address': address,
                'satoshis': satoshis,
                'btc': satoshis / 100_000_000,
                'api': 'blockchain.info',
                'timestamp': time.time()
            }
            
        except (ValueError, requests.RequestException) as e:
            logger.error(f"blockchain.info API error for {address}: {e}")
            return None
    
    def _check_blockcypher(self, address: str) -> Optional[Dict[str, Any]]:
        """Check balance using blockcypher.com API"""
        url = f"https://api.blockcypher.com/v1/btc/main/addrs/{address}/balance"
        
        try:
            response = self.session.get(url)
            if not response:
                return None
            
            data = response.json()
            
            # BlockCypher returns balance in satoshis
            satoshis = data.get('balance', 0)
            total_received = data.get('total_received', 0)
            
            return {
                'address': address,
                'satoshis': satoshis,
                'btc': satoshis / 100_000_000,
                'total_received': total_received,
                'api': 'blockcypher.com',
                'timestamp': time.time()
            }
            
        except (json.JSONDecodeError, requests.RequestException, KeyError) as e:
            logger.error(f"blockcypher.com API error for {address}: {e}")
            return None
    
    def _check_blockstream(self, address: str) -> Optional[Dict[str, Any]]:
        """Check balance using blockstream.info API"""
        url = f"https://blockstream.info/api/address/{address}"
        
        try:
            response = self.session.get(url)
            if not response:
                return None
            
            data = response.json()
            
            # BlockStream returns balance in satoshis
            chain_stats = data.get('chain_stats', {})
            satoshis = chain_stats.get('funded_txo_sum', 0) - chain_stats.get('spent_txo_sum', 0)
            
            return {
                'address': address,
                'satoshis': satoshis,
                'btc': satoshis / 100_000_000,
                'api': 'blockstream.info',
                'timestamp': time.time()
            }
            
        except (json.JSONDecodeError, requests.RequestException, KeyError) as e:
            logger.error(f"blockstream.info API error for {address}: {e}")
            return None
    
    def get_address_info(self, address: str) -> Optional[Dict[str, Any]]:
        """
        Get detailed information about a Bitcoin address
        
        Args:
            address: Bitcoin address to query
        
        Returns:
            Dictionary with detailed address information
        """
        if not address:
            return None
        
        self.rate_limiter.wait_if_needed()
        
        try:
            if Config.BLOCKCHAIN_API == 'blockchain.info':
                url = f"https://blockchain.info/rawaddr/{address}"
                response = self.session.get(url)
                if response:
                    return response.json()
            
            elif Config.BLOCKCHAIN_API == 'blockcypher.com':
                url = f"https://api.blockcypher.com/v1/btc/main/addrs/{address}"
                response = self.session.get(url)
                if response:
                    return response.json()
            
            elif Config.BLOCKCHAIN_API == 'blockstream.info':
                url = f"https://blockstream.info/api/address/{address}"
                response = self.session.get(url)
                if response:
                    return response.json()
            
        except Exception as e:
            logger.error(f"Failed to get address info for {address}: {e}")
        
        return None
    
    def filter_wallets_with_balance(self, 
                                  addresses: List[str], 
                                  min_balance: float = 0.0) -> List[Dict[str, Any]]:
        """
        Filter addresses that have a balance above the minimum
        
        Args:
            addresses: List of Bitcoin addresses to check
            min_balance: Minimum balance threshold in BTC
        
        Returns:
            List of wallets with balance information
        """
        found_wallets = []
        min_satoshis = int(min_balance * 100_000_000)
        
        for i, address in enumerate(addresses):
            balance_info = self.check_balance(address)
            
            if balance_info and balance_info['satoshis'] >= min_satoshis:
                found_wallets.append(balance_info)
                logger.success(f"💰 Found wallet with balance: {address} - "
                             f"{format_balance(balance_info['satoshis'])}")
            
            # Progress logging
            if (i + 1) % 10 == 0:
                logger.info(f"Checked {i + 1}/{len(addresses)} addresses...")
        
        return found_wallets
    
    def close(self):
        """Clean up resources"""
        self.session.close()

class TelegramNotifier:
    """Send notifications via Telegram bot"""
    
    def __init__(self, bot_token: str, chat_id: str):
        self.bot_token = bot_token
        self.chat_id = chat_id
        self.base_url = f"https://api.telegram.org/bot{bot_token}"
        self.session = RetryableSession()
    
    def send_message(self, message: str) -> bool:
        """
        Send a message via Telegram
        
        Args:
            message: Message text to send
        
        Returns:
            True if successful, False otherwise
        """
        if not self.bot_token or not self.chat_id:
            logger.warning("Telegram credentials not configured")
            return False
        
        url = f"{self.base_url}/sendMessage"
        params = {
            'chat_id': self.chat_id,
            'text': message,
            'parse_mode': 'Markdown'
        }
        
        try:
            response = self.session.get(url, params=params)
            if response and response.status_code == 200:
                logger.info("Telegram notification sent successfully")
                return True
            else:
                logger.error(f"Failed to send Telegram notification: {response.text if response else 'No response'}")
                return False
                
        except Exception as e:
            logger.error(f"Telegram API error: {e}")
            return False
    
    def send_wallet_found_notification(self, 
                                     mnemonic: str, 
                                     address: str, 
                                     balance_satoshis: int,
                                     additional_info: Dict[str, Any] = None) -> bool:
        """
        Send notification when a wallet with balance is found
        
        Args:
            mnemonic: Mnemonic phrase
            address: Bitcoin address
            balance_satoshis: Balance in satoshis
            additional_info: Additional information to include
        
        Returns:
            True if successful, False otherwise
        """
        balance_btc = balance_satoshis / 100_000_000
        
        message = f"""🚨 **BITCOIN WALLET FOUND** 🚨

💰 **Balance:** {balance_btc:.8f} BTC ({balance_satoshis:,} satoshis)

🏦 **Address:** `{address}`

🔑 **Mnemonic:** `{mnemonic}`

📊 **Value (approx):** ${balance_btc * 50000:.2f} USD (at $50k/BTC)

⚠️ **IMPORTANT:** Save this mnemonic securely - it controls the wallet!

"""
        
        if additional_info:
            message += "📋 **Additional Info:**\n"
            for key, value in additional_info.items():
                message += f"• {key}: {value}\n"
        
        message += f"\n⏰ Found at: {time.strftime('%Y-%m-%d %H:%M:%S UTC', time.gmtime())}"
        
        return self.send_message(message)
    
    def close(self):
        """Clean up resources"""
        self.session.close()