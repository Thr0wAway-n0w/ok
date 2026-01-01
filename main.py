"""
Battosai Improved - Main Application
Bitcoin wallet scanner with improved security and functionality
"""

import os
import sys
import time
import signal
from pathlib import Path
from typing import List, Dict, Any, Optional
import click
from colorama import init, Fore, Back, Style
from loguru import logger

# Import our modules
from config import Config
from wallet_generator import WalletGenerator
from balance_checker import BalanceChecker, TelegramNotifier
from utils import (
    Statistics, Timer, RateLimiter, format_balance, 
    validate_bitcoin_address, save_to_file, read_from_file,
    create_progress_bar, get_timestamp, seconds_to_hms
)

# Initialize colorama for cross-platform color support
init(autoreset=True)

class BattosaiImproved:
    """Main application class"""
    
    def __init__(self):
        self.wallet_generator = WalletGenerator()
        self.balance_checker = BalanceChecker()
        self.telegram_notifier = None
        self.statistics = Statistics()
        self.timer = Timer()
        self.running = False
        
        # Setup Telegram notifier if configured
        if Config.TELEGRAM_BOT_TOKEN and Config.TELEGRAM_CHAT_ID:
            self.telegram_notifier = TelegramNotifier(
                Config.TELEGRAM_BOT_TOKEN,
                Config.TELEGRAM_CHAT_ID
            )
            logger.info("📱 Telegram notifications enabled")
        else:
            logger.info("📱 Telegram notifications disabled")
    
    def display_banner(self):
        """Display application banner"""
        banner = f"""
{Fore.CYAN}╔══════════════════════════════════════════════════════════════════════════════╗
║                         {Fore.YELLOW}⚔️  BATTOSAI IMPROVED  ⚔️{Fore.CYAN}                         ║
║                     {Fore.GREEN}Bitcoin Wallet Scanner v2.0{Fore.CYAN}                         ║
║                                                                              ║
║  {Fore.WHITE}A secure and efficient Bitcoin wallet scanner for educational purposes{Fore.CYAN}   ║
║  {Fore.RED}USE RESPONSIBLY - FOLLOW ALL LAWS AND REGULATIONS{Fore.CYAN}                     ║
╚══════════════════════════════════════════════════════════════════════════════╝{Style.RESET_ALL}

"""
        print(banner)
    
    def display_menu(self):
        """Display main menu"""
        menu = f"""
{Fore.YELLOW}📋 AVAILABLE ACTIONS:{Style.RESET_ALL}

  {Fore.GREEN}1.{Style.RESET_ALL} Start wallet scanning
  {Fore.GREEN}2.{Style.RESET_ALL} Generate mnemonics only
  {Fore.GREEN}3.{Style.RESET_ALL} Check existing addresses
  {Fore.GREEN}4.{Style.RESET_ALL} Configuration info
  {Fore.GREEN}5.{Style.RESET_ALL} Exit

"""
        print(menu)
    
    def signal_handler(self, signum, frame):
        """Handle interrupt signals gracefully"""
        logger.warning("\n🛑 Received interrupt signal. Shutting down gracefully...")
        self.running = False
    
    def generate_mnemonics_batch(self, count: int) -> List[str]:
        """Generate a batch of mnemonic phrases"""
        logger.info(f"📝 Generating {count} mnemonic phrases...")
        
        mnemonics = self.wallet_generator.generate_batch(count, strength=128)
        
        # Save to file
        mnemonics_file = Config.OUTPUT_DIR / 'mnemonics.txt'
        for mnemonic in mnemonics:
            save_to_file(str(mnemonics_file), mnemonic)
        
        logger.success(f"✅ Generated and saved {len(mnemonics)} mnemonics")
        return mnemonics
    
    def derive_addresses(self, mnemonics: List[str]) -> List[str]:
        """Derive Bitcoin addresses from mnemonics"""
        logger.info(f"🏗️  Deriving Bitcoin addresses from {len(mnemonics)} mnemonics...")
        
        addresses = []
        for i, mnemonic in enumerate(mnemonics):
            address = self.wallet_generator.derive_legacy_address(mnemonic)
            if address:
                addresses.append(address)
                
                # Progress indicator
                if (i + 1) % 10 == 0 or (i + 1) == len(mnemonics):
                    progress = (i + 1) / len(mnemonics) * 100
                    logger.info(f"   Progress: {progress:.1f}% ({i + 1}/{len(mnemonics)})")
        
        # Save addresses
        addresses_file = Config.OUTPUT_DIR / 'addresses.txt'
        for address in addresses:
            save_to_file(str(addresses_file), address)
        
        logger.success(f"✅ Derived {len(addresses)} addresses")
        return addresses
    
    def scan_wallets(self, batch_size: Optional[int] = None, 
                    max_phrases: Optional[int] = None,
                    balance_threshold: Optional[float] = None):
        """Main wallet scanning function"""
        batch_size = batch_size or Config.BATCH_SIZE
        max_phrases = max_phrases or Config.MAX_PHRASES
        balance_threshold = balance_threshold or Config.BALANCE_THRESHOLD
        
        logger.info(f"🔍 Starting wallet scan...")
        logger.info(f"   Batch size: {batch_size}")
        logger.info(f"   Max phrases: {max_phrases}")
        logger.info(f"   Balance threshold: {balance_threshold} BTC")
        logger.info(f"   Using API: {Config.BLOCKCHAIN_API}")
        
        self.running = True
        self.timer.start()
        
        total_generated = 0
        found_wallets = []
        
        try:
            while self.running and total_generated < max_phrases:
                # Calculate batch size for this iteration
                current_batch_size = min(batch_size, max_phrases - total_generated)
                
                # Generate mnemonics
                mnemonics = self.generate_mnemonics_batch(current_batch_size)
                if not mnemonics:
                    logger.error("Failed to generate mnemonics")
                    break
                
                # Derive addresses
                addresses = self.derive_addresses(mnemonics)
                if not addresses:
                    logger.error("Failed to derive addresses")
                    break
                
                # Check balances
                logger.info(f"💰 Checking balances for {len(addresses)} addresses...")
                for i, (mnemonic, address) in enumerate(zip(mnemonics, addresses)):
                    if not self.running:
                        break
                    
                    # Check balance
                    balance_info = self.balance_checker.check_balance(address)
                    self.statistics.increment_api_calls()
                    
                    if balance_info:
                        balance_satoshis = balance_info['satoshis']
                        balance_btc = balance_info['btc']
                        
                        self.statistics.increment_checked()
                        
                        # Check if wallet has significant balance
                        if balance_satoshis > 0:
                            self.statistics.increment_found(balance_satoshis)
                            
                            # Log found wallet
                            logger.success(f"🎯 WALLET FOUND! {address} - "
                                         f"{format_balance(balance_satoshis)}")
                            
                            # Save found wallet
                            found_wallet = {
                                'mnemonic': mnemonic,
                                'address': address,
                                'balance_satoshis': balance_satoshis,
                                'balance_btc': balance_btc,
                                'timestamp': get_timestamp()
                            }
                            found_wallets.append(found_wallet)
                            
                            # Save to file
                            self._save_found_wallet(found_wallet)
                            
                            # Send Telegram notification
                            if self.telegram_notifier:
                                self.telegram_notifier.send_wallet_found_notification(
                                    mnemonic, address, balance_satoshis
                                )
                            
                            # Check if we should stop on first find
                            if hasattr(Config, 'STOP_ON_FIRST_FIND') and Config.STOP_ON_FIRST_FIND:
                                logger.info("🛑 Stopping on first wallet found (configured)")
                                self.running = False
                                break
                        
                        # Progress indicator
                        if (i + 1) % 10 == 0:
                            progress = (i + 1) / len(addresses) * 100
                            logger.info(f"   Batch progress: {progress:.1f}% ({i + 1}/{len(addresses)})")
                    
                    else:
                        self.statistics.increment_errors()
                        logger.warning(f"❌ Failed to check balance for {address}")
                
                total_generated += current_batch_size
                
                # Show progress
                self._display_progress(total_generated, max_phrases)
                
                # Small delay between batches
                if self.running and total_generated < max_phrases:
                    logger.info(f"⏸️  Taking a {Config.RATE_LIMIT_DELAY}s break between batches...")
                    time.sleep(Config.RATE_LIMIT_DELAY)
        
        except KeyboardInterrupt:
            logger.warning("🛑 Scan interrupted by user")
        
        except Exception as e:
            logger.error(f"❌ Scan error: {e}")
        
        finally:
            self.timer.stop()
            self._display_final_results(found_wallets)
            self.balance_checker.close()
            if self.telegram_notifier:
                self.telegram_notifier.close()
    
    def check_existing_addresses(self, addresses_file: str):
        """Check balances for existing addresses from file"""
        if not os.path.exists(addresses_file):
            logger.error(f"❌ File not found: {addresses_file}")
            return
        
        logger.info(f"📂 Loading addresses from {addresses_file}...")
        addresses = read_from_file(addresses_file)
        
        if not addresses:
            logger.error("❌ No valid addresses found in file")
            return
        
        logger.info(f"🔍 Checking {len(addresses)} addresses...")
        
        self.running = True
        self.timer.start()
        found_wallets = []
        
        try:
            for i, address in enumerate(addresses):
                if not self.running:
                    break
                
                # Validate address format
                if not validate_bitcoin_address(address):
                    logger.warning(f"⚠️  Invalid address format: {address}")
                    continue
                
                # Check balance
                balance_info = self.balance_checker.check_balance(address)
                self.statistics.increment_api_calls()
                
                if balance_info:
                    balance_satoshis = balance_info['satoshis']
                    self.statistics.increment_checked()
                    
                    if balance_satoshis > 0:
                        self.statistics.increment_found(balance_satoshis)
                        
                        logger.success(f"💰 Found balance! {address} - "
                                     f"{format_balance(balance_satoshis)}")
                        
                        found_wallet = {
                            'address': address,
                            'balance_satoshis': balance_satoshis,
                            'balance_btc': balance_info['btc'],
                            'timestamp': get_timestamp()
                        }
                        found_wallets.append(found_wallet)
                        
                        self._save_found_wallet(found_wallet)
                
                else:
                    self.statistics.increment_errors()
                
                # Progress indicator
                if (i + 1) % 10 == 0 or (i + 1) == len(addresses):
                    progress = (i + 1) / len(addresses) * 100
                    logger.info(f"   Progress: {progress:.1f}% ({i + 1}/{len(addresses)})")
        
        except KeyboardInterrupt:
            logger.warning("🛑 Check interrupted by user")
        
        finally:
            self.timer.stop()
            self._display_final_results(found_wallets)
            self.balance_checker.close()
    
    def _save_found_wallet(self, wallet: Dict[str, Any]):
        """Save found wallet to file"""
        found_file = Config.OUTPUT_DIR / 'found_wallets.txt'
        
        wallet_str = json.dumps(wallet, indent=2)
        save_to_file(str(found_file), wallet_str)
        
        # Also save in a more readable format
        readable_file = Config.OUTPUT_DIR / 'found_wallets_readable.txt'
        readable_entry = f"""
{'='*60}
FOUND WALLET - {wallet['timestamp']}
{'='*60}
Address: {wallet['address']}
Balance: {format_balance(wallet['balance_satoshis'])}
"""
        if 'mnemonic' in wallet:
            readable_entry += f"Mnemonic: {wallet['mnemonic']}\n"
        
        save_to_file(str(readable_file), readable_entry.strip(), mode='a')
    
    def _display_progress(self, current: int, total: int):
        """Display scanning progress"""
        progress_pct = current / total * 100
        elapsed = self.timer.elapsed_str()
        
        logger.info(f"\n📊 PROGRESS UPDATE:")
        logger.info(f"   Generated: {current}/{total} ({progress_pct:.1f}%)")
        logger.info(f"   Elapsed: {elapsed}")
        
        self.statistics.print_stats()
    
    def _display_final_results(self, found_wallets: List[Dict[str, Any]]):
        """Display final scan results"""
        print(f"\n{Fore.CYAN}{'='*70}{Style.RESET_ALL}")
        print(f"{Fore.YELLOW}🏁 SCAN COMPLETED{Style.RESET_ALL}")
        print(f"{Fore.CYAN}{'='*70}{Style.RESET_ALL}\n")
        
        # Statistics
        stats = self.statistics.get_stats()
        
        print(f"{Fore.GREEN}📊 FINAL STATISTICS:{Style.RESET_ALL}")
        print(f"   Total Checked: {stats['total_checked']:,}")
        print(f"   Wallets Found: {stats['total_found']:,}")
        print(f"   Total Balance: {format_balance(stats['total_balance'])}")
        print(f"   Errors: {stats['errors']:,}")
        print(f"   API Calls: {stats['api_calls']:,}")
        print(f"   Time Elapsed: {stats['elapsed_str']}")
        print(f"   Average Rate: {stats['rate_per_second']:.2f} addresses/second")
        print()
        
        # Found wallets
        if found_wallets:
            print(f"{Fore.GREEN}💰 WALLETS WITH BALANCE:{Style.RESET_ALL}")
            for i, wallet in enumerate(found_wallets, 1):
                print(f"\n   {i}. Address: {wallet['address']}")
                print(f"      Balance: {format_balance(wallet['balance_satoshis'])}")
                if 'mnemonic' in wallet:
                    print(f"      Mnemonic: {wallet['mnemonic']}")
                print(f"      Found: {wallet['timestamp']}")
        else:
            print(f"{Fore.YELLOW}💸 No wallets with balance found{Style.RESET_ALL}")
        
        print(f"\n{Fore.CYAN}{'='*70}{Style.RESET_ALL}\n")
        
        # Output files
        print(f"{Fore.BLUE}📁 Output Files:{Style.RESET_ALL}")
        print(f"   Results: {Config.OUTPUT_DIR}")
        print(f"   Found wallets: {Config.OUTPUT_DIR / 'found_wallets.txt'}")
        print(f"   Readable results: {Config.OUTPUT_DIR / 'found_wallets_readable.txt'}")
        print()
    
    def display_config_info(self):
        """Display current configuration"""
        print(f"\n{Fore.CYAN}⚙️  CONFIGURATION INFO:{Style.RESET_ALL}\n")
        print(f"   Blockchain API: {Config.BLOCKCHAIN_API}")
        print(f"   API Timeout: {Config.API_TIMEOUT}s")
        print(f"   Max Retries: {Config.MAX_RETRIES}")
        print(f"   Rate Limit Delay: {Config.RATE_LIMIT_DELAY}s")
        print(f"   Batch Size: {Config.BATCH_SIZE}")
        print(f"   Max Phrases: {Config.MAX_PHRASES}")
        print(f"   Balance Threshold: {Config.BALANCE_THRESHOLD} BTC")
        print(f"   Log Level: {Config.LOG_LEVEL}")
        print(f"   Output Directory: {Config.OUTPUT_DIR}")
        print(f"   Telegram Notifications: {'Enabled' if self.telegram_notifier else 'Disabled'}")
        print()

@click.command()
@click.option('--batch-size', type=int, help='Number of mnemonics per batch')
@click.option('--max-phrases', type=int, help='Maximum phrases to generate')
@click.option('--balance-threshold', type=float, help='Minimum balance threshold (BTC)')
@click.option('--check-file', type=str, help='Check addresses from file instead of generating')
@click.option('--no-interactive', is_flag=True, help='Run in non-interactive mode')
@click.option('--config-only', is_flag=True, help='Show configuration and exit')
def main(batch_size, max_phrases, balance_threshold, check_file, no_interactive, config_only):
    """
    Battosai Improved - Bitcoin Wallet Scanner
    
    A secure and efficient Bitcoin wallet scanner for educational purposes.
    
    ⚠️  IMPORTANT: This tool is for educational and research purposes only.
    Always comply with local laws and regulations.
    """
    
    try:
        app = BattosaiImproved()
        
        # Handle config-only mode
        if config_only:
            app.display_config_info()
            return
        
        # Display banner
        app.display_banner()
        
        # Setup signal handlers
        signal.signal(signal.SIGINT, app.signal_handler)
        signal.signal(signal.SIGTERM, app.signal_handler)
        
        # Check file mode
        if check_file:
            logger.info(f"📂 Checking addresses from file: {check_file}")
            app.check_existing_addresses(check_file)
            return
        
        # Interactive or direct mode
        if no_interactive:
            # Run directly with provided parameters
            app.scan_wallets(batch_size, max_phrases, balance_threshold)
        else:
            # Interactive mode
            while True:
                app.display_menu()
                
                choice = input(f"{Fore.YELLOW}Enter your choice (1-5): {Style.RESET_ALL}").strip()
                
                if choice == '1':
                    # Start scanning
                    app.scan_wallets(batch_size, max_phrases, balance_threshold)
                    
                elif choice == '2':
                    # Generate mnemonics only
                    count = input(f"{Fore.YELLOW}How many mnemonics to generate? {Style.RESET_ALL}").strip()
                    try:
                        count = int(count) if count else 100
                        mnemonics = app.generate_mnemonics_batch(count)
                        logger.success(f"✅ Generated {len(mnemonics)} mnemonics")
                    except ValueError:
                        logger.error("❌ Invalid number")
                
                elif choice == '3':
                    # Check existing addresses
                    file_path = input(f"{Fore.YELLOW}Enter file path with addresses: {Style.RESET_ALL}").strip()
                    if file_path:
                        app.check_existing_addresses(file_path)
                
                elif choice == '4':
                    # Show config info
                    app.display_config_info()
                
                elif choice == '5':
                    # Exit
                    print(f"\n{Fore.GREEN}👋 Goodbye!{Style.RESET_ALL}\n")
                    break
                
                else:
                    logger.warning("❌ Invalid choice. Please try again.")
    
    except Exception as e:
        logger.error(f"❌ Application error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    import json  # Import here to avoid circular imports
    main()