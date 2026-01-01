"""
Enhanced balance checker with multi-threading and optimized API usage
"""

import time
import json
import asyncio
import aiohttp
import threading
from typing import Optional, Dict, Any, List, Tuple
from concurrent.futures import ThreadPoolExecutor, as_completed
from loguru import logger
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from .config import Config
from .utils import format_balance, validate_bitcoin_address, Timer

class EnhancedBalanceChecker:
    """Enhanced balance checker with multi-threading and optimized API usage"""
    
    def __init__(self):
        self.session = self._create_session()
        self.api_endpoints = Config.API_ENDPOINTS.get(Config.BLOCKCHAIN_API, {})
        self.rate_limiter = threading.Lock()
        self.request_timestamps = []
        self.max_requests_per_second = 2  # Conservative rate limit
        
        # Multi-API support for redundancy
        self.apis = [
            'blockchain.info',
            'blockcypher.com',
            'blockstream.info'
        ]
        
        # Statistics
        self.stats = {
            'total_checked': 0,
            'found_with_balance': 0,
            'api_calls': 0,
            'errors': 0,
            'rate_limit_hits': 0
        }
    
    def _create_session(self) -> requests.Session:
        """Create HTTP session with retry logic"""
        session = requests.Session()
        
        retry_strategy = Retry(
            total=Config.MAX_RETRIES,
            status_forcelist=[429, 500, 502, 503, 504],
            method_whitelist=["HEAD", "GET", "OPTIONS"],
            backoff_factor=2
        )
        
        adapter = HTTPAdapter(max_retries=retry_strategy)
        session.mount("http://", adapter)
        session.mount("https://", adapter)
        
        return session
    
    def _rate_limit(self):
        """Implement rate limiting to avoid API bans"""
        with self.rate_limiter:
            now = time.time()
            
            # Remove timestamps older than 1 second
            self.request_timestamps = [ts for ts in self.request_timestamps if now - ts < 1]
            
            # Check if we've hit the rate limit
            if len(self.request_timestamps) >= self.max_requests_per_second:
                # Wait until the oldest request is 1 second old
                wait_time = 1 - (now - self.request_timestamps[0])
                if wait_time > 0:
                    logger.debug(f"Rate limiting: waiting {wait_time:.2f} seconds")
                    time.sleep(wait_time)
                    now = time.time()
                    self.request_timestamps = [ts for ts in self.request_timestamps if now - ts < 1]
            
            # Add current timestamp
            self.request_timestamps.append(now)
    
    def check_balance_single(self, address: str, use_api: str = None) -> Optional[Dict[str, Any]]:
        """
        Check balance for a single Bitcoin address
        
        Args:
            address: Bitcoin address to check
            use_api: Specific API to use (defaults to configured API)
        
        Returns:
            Dictionary with balance information or None if failed
        """
        if not address:
            logger.warning("Empty address provided")
            return None
        
        if not validate_bitcoin_address(address):
            logger.warning(f"Invalid Bitcoin address format: {address}")
            return None
        
        # Rate limiting
        self._rate_limit()
        
        # Choose API
        api_to_use = use_api or Config.BLOCKCHAIN_API
        
        try:
            if api_to_use == 'blockchain.info':
                return self._check_blockchain_info(address)
            elif api_to_use == 'blockcypher.com':
                return self._check_blockcypher(address)
            elif api_to_use == 'blockstream.info':
                return self._check_blockstream(address)
            else:
                logger.error(f"Unsupported API: {api_to_use}")
                return None
                
        except Exception as e:
            logger.error(f"Failed to check balance for {address}: {e}")
            self.stats['errors'] += 1
            return None
    
    def check_balance_with_fallback(self, address: str) -> Optional[Dict[str, Any]]:
        """
        Check balance with automatic fallback to different APIs
        
        Args:
            address: Bitcoin address to check
        
        Returns:
            Balance information or None if all APIs fail
        """
        for api in self.apis:
            result = self.check_balance_single(address, use_api=api)
            if result:
                return result
            
            # Small delay between API attempts
            time.sleep(0.5)
        
        return None
    
    def check_balances_batch_threaded(self, 
                                    addresses_with_mnemonics: List[Tuple[str, str, int]], 
                                    max_workers: int = 5) -> List[Dict[str, Any]]:
        """
        Check balances for multiple addresses using threading
        
        Args:
            addresses_with_mnemonics: List of (address, mnemonic, index) tuples
            max_workers: Maximum number of worker threads
        
        Returns:
            List of wallets with balance information
        """
        found_wallets = []
        total_addresses = len(addresses_with_mnemonics)
        
        logger.info(f"🔍 Checking {total_addresses} addresses with {max_workers} workers...")
        
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            # Submit all tasks
            future_to_address = {
                executor.submit(self.check_balance_with_fallback, addr_info[0]): addr_info 
                for addr_info in addresses_with_mnemonics
            }
            
            # Process completed tasks
            completed = 0
            for future in as_completed(future_to_address):
                if not self.running:
                    break
                
                addr_info = future_to_address[future]
                address, mnemonic, index = addr_info
                
                try:
                    balance_info = future.result(timeout=30)
                    self.stats['api_calls'] += 1
                    
                    if balance_info:
                        balance_satoshis = balance_info['satoshis']
                        self.stats['total_checked'] += 1
                        
                        if balance_satoshis > 0:
                            self.stats['found_with_balance'] += 1
                            
                            # Create found wallet entry
                            found_wallet = {
                                'mnemonic': mnemonic,
                                'address': address,
                                'address_index': index,
                                'balance_satoshis': balance_satoshis,
                                'balance_btc': balance_info['btc'],
                                'api_used': balance_info.get('api', 'unknown'),
                                'timestamp': time.time(),
                                'found_at': time.strftime('%Y-%m-%d %H:%M:%S UTC', time.gmtime())
                            }
                            
                            found_wallets.append(found_wallet)
                            
                            # Immediate notification for found wallets
                            self._notify_wallet_found(found_wallet)
                            
                            # Log with emphasis
                            self._log_wallet_found(found_wallet)
                    
                    else:
                        self.stats['errors'] += 1
                
                except Exception as e:
                    logger.error(f"Error checking {address}: {e}")
                    self.stats['errors'] += 1
                
                # Progress update
                completed += 1
                if completed % 10 == 0 or completed == total_addresses:
                    progress_pct = completed / total_addresses * 100
                    logger.info(f"   Progress: {progress_pct:.1f}% ({completed}/{total_addresses})")
                    logger.info(f"   Found so far: {len(found_wallets)} wallets with balance")
        
        return found_wallets
    
    def check_mnemonic_batch(self, 
                           mnemonic_batch: List[Dict[str, Any]], 
                           addresses_per_mnemonic: int = 20,
                           max_workers: int = 5) -> List[Dict[str, Any]]:
        """
        Check all addresses from a batch of mnemonics
        
        Args:
            mnemonic_batch: List of mnemonic dictionaries from enhanced generator
            addresses_per_mnemonic: Number of addresses to check per mnemonic
            max_workers: Maximum worker threads
        
        Returns:
            List of found wallets with balance
        """
        # Prepare all addresses to check
        addresses_to_check = []
        
        for batch_item in mnemonic_batch:
            mnemonic = batch_item['mnemonic']
            addresses = batch_item.get('addresses', [])
            
            # Use pre-derived addresses or derive them
            if addresses:
                for address, index in addresses:
                    addresses_to_check.append((address, mnemonic, index))
            else:
                # Derive addresses on the fly (less efficient)
                from .enhanced_wallet_generator import EnhancedWalletGenerator
                temp_generator = EnhancedWalletGenerator()
                derived_addresses = temp_generator.derive_multiple_addresses(
                    mnemonic, num_addresses=addresses_per_mnemonic
                )
                for address, index in derived_addresses:
                    addresses_to_check.append((address, mnemonic, index))
        
        logger.info(f"📊 Prepared {len(addresses_to_check)} addresses to check")
        
        # Check all addresses
        return self.check_balances_batch_threaded(addresses_to_check, max_workers)
    
    def _check_blockchain_info(self, address: str) -> Optional[Dict[str, Any]]:
        """Check balance using blockchain.info API"""
        url = f"https://blockchain.info/q/getreceivedbyaddress/{address}"
        
        try:
            response = self.session.get(url, timeout=Config.API_TIMEOUT)
            response.raise_for_status()
            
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
            logger.debug(f"blockchain.info API error for {address}: {e}")
            return None
    
    def _check_blockcypher(self, address: str) -> Optional[Dict[str, Any]]:
        """Check balance using blockcypher.com API"""
        url = f"https://api.blockcypher.com/v1/btc/main/addrs/{address}/balance"
        
        try:
            response = self.session.get(url, timeout=Config.API_TIMEOUT)
            response.raise_for_status()
            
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
            
        except (requests.RequestException, KeyError) as e:
            logger.debug(f"blockcypher.com API error for {address}: {e}")
            return None
    
    def _check_blockstream(self, address: str) -> Optional[Dict[str, Any]]:
        """Check balance using blockstream.info API"""
        url = f"https://blockstream.info/api/address/{address}"
        
        try:
            response = self.session.get(url, timeout=Config.API_TIMEOUT)
            response.raise_for_status()
            
            data = response.json()
            
            # BlockStream returns balance in satoshis
            chain_stats = data.get('chain_stats', {})
            mempool_stats = data.get('mempool_stats', {})
            
            funded_txo_sum = chain_stats.get('funded_txo_sum', 0) + mempool_stats.get('funded_txo_sum', 0)
            spent_txo_sum = chain_stats.get('spent_txo_sum', 0) + mempool_stats.get('spent_txo_sum', 0)
            satoshis = funded_txo_sum - spent_txo_sum
            
            return {
                'address': address,
                'satoshis': satoshis,
                'btc': satoshis / 100_000_000,
                'api': 'blockstream.info',
                'timestamp': time.time()
            }
            
        except (requests.RequestException, KeyError) as e:
            logger.debug(f"blockstream.info API error for {address}: {e}")
            return None
    
    def _log_wallet_found(self, wallet: Dict[str, Any]):
        """Enhanced logging when wallet with balance is found"""
        print(f"\n{Fore.GREEN}{'='*70}{Style.RESET_ALL}")
        print(f"{Fore.YELLOW}🎉 WALLET WITH BALANCE FOUND! 🎉{Style.RESET_ALL}")
        print(f"{Fore.GREEN}{'='*70}{Style.RESET_ALL}\n")
        
        print(f"{Fore.CYAN}💰 BALANCE:{Style.RESET_ALL} {format_balance(wallet['balance_satoshis'])}")
        print(f"{Fore.CYAN}🏦 ADDRESS:{Style.RESET_ALL} {wallet['address']}")
        print(f"{Fore.CYAN}🔑 MNEMONIC:{Style.RESET_ALL} {wallet['mnemonic']}")
        print(f"{Fore.CYAN}📍 ADDRESS INDEX:{Style.RESET_ALL} {wallet['address_index']}")
        print(f"{Fore.CYAN}🌐 API USED:{Style.RESET_ALL} {wallet['api_used']}")
        print(f"{Fore.CYAN}⏰ FOUND AT:{Style.RESET_ALL} {wallet['found_at']}")
        
        # Calculate approximate USD value (using rough BTC price)
        btc_price_usd = 50000  # This is approximate, update as needed
        usd_value = wallet['balance_btc'] * btc_price_usd
        print(f"{Fore.CYAN}💵 ESTIMATED VALUE:{Style.RESET_ALL} ${usd_value:,.2f} USD (at ${btc_price_usd:,}/BTC)")
        
        print(f"\n{Fore.GREEN}{'='*70}{Style.RESET_ALL}\n")
        
        # Also log to file with all details
        self._save_detailed_wallet(wallet)
    
    def _save_detailed_wallet(self, wallet: Dict[str, Any]):
        """Save detailed wallet information to file"""
        try:
            # Save to main found wallets file
            found_file = Config.OUTPUT_DIR / 'found_wallets_detailed.json'
            
            with open(found_file, 'a', encoding='utf-8') as f:
                json.dump(wallet, f, indent=2)
                f.write('\n')
            
            # Save human-readable version
            readable_file = Config.OUTPUT_DIR / 'found_wallets_readable.txt'
            
            with open(readable_file, 'a', encoding='utf-8') as f:
                f.write(f"\n{'='*70}\n")
                f.write(f"FOUND WALLET - {wallet['found_at']}\n")
                f.write(f"{'='*70}\n\n")
                f.write(f"BALANCE: {format_balance(wallet['balance_satoshis'])}\n")
                f.write(f"ADDRESS: {wallet['address']}\n")
                f.write(f"MNEMONIC: {wallet['mnemonic']}\n")
                f.write(f"ADDRESS INDEX: {wallet['address_index']}\n")
                f.write(f"API USED: {wallet['api_used']}\n")
                f.write(f"FOUND AT: {wallet['found_at']}\n\n")
                
                # Add QR code data for easy importing
                f.write(f"QR IMPORT DATA:\n")
                f.write(f"  Bitcoin URI: bitcoin:{wallet['address']}\n")
                f.write(f"  BIP39 Mnemonic: {wallet['mnemonic']}\n\n")
                
                # Add warning
                f.write("⚠️  WARNING: Keep this mnemonic secure! Anyone with access to\n")
                f.write("    this mnemonic can control the wallet and steal funds!\n\n")
                
                f.write(f"{'='*70}\n")
            
            logger.success(f"💾 Detailed wallet information saved to files")
            
        except Exception as e:
            logger.error(f"❌ Failed to save wallet details: {e}")
    
    def _notify_wallet_found(self, wallet: Dict[str, Any]):
        """Send notifications for found wallet"""
        # Telegram notification
        if hasattr(self, 'telegram_notifier') and self.telegram_notifier:
            try:
                from .balance_checker import TelegramNotifier
                if isinstance(self.telegram_notifier, TelegramNotifier):
                    self.telegram_notifier.send_wallet_found_notification(
                        wallet['mnemonic'],
                        wallet['address'],
                        wallet['balance_satoshis']
                    )
            except Exception as e:
                logger.error(f"Telegram notification failed: {e}")
        
        # Console notification is already handled in _log_wallet_found
        pass
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get checking statistics"""
        return self.stats.copy()
    
    def print_statistics(self):
        """Print current statistics"""
        print(f"\n{Fore.CYAN}📊 CHECKING STATISTICS:{Style.RESET_ALL}")
        print(f"   Total Checked: {self.stats['total_checked']:,}")
        print(f"   Found with Balance: {self.stats['found_with_balance']:,}")
        print(f"   API Calls Made: {self.stats['api_calls']:,}")
        print(f"   Errors: {self.stats['errors']:,}")
        print(f"   Rate Limit Hits: {self.stats['rate_limit_hits']:,}")
        print()
    
    def close(self):
        """Clean up resources"""
        self.session.close()
        logger.info("🔌 Enhanced balance checker closed")