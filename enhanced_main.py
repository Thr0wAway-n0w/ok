"""
Enhanced Battosai Main Application
Improved wallet discovery with better efficiency and comprehensive logging
"""

import os
import sys
import time
import signal
import json
import random
from pathlib import Path
from typing import List, Dict, Any, Optional
import click
from colorama import init, Fore, Back, Style
from loguru import logger

# Import enhanced modules
from config import Config
from enhanced_wallet_generator import EnhancedWalletGenerator
from enhanced_balance_checker import EnhancedBalanceChecker
from balance_checker import TelegramNotifier
from utils import (
    Statistics, Timer, RateLimiter, format_balance, 
    validate_bitcoin_address, save_to_file, read_from_file,
    create_progress_bar, get_timestamp, seconds_to_hms
)

# Initialize colorama for cross-platform color support
init(autoreset=True)

class EnhancedBattosai:
    """Enhanced main application with improved wallet discovery"""
    
    def __init__(self):
        self.wallet_generator = EnhancedWalletGenerator()
        self.balance_checker = EnhancedBalanceChecker()
        self.telegram_notifier = None
        self.statistics = Statistics()
        self.timer = Timer()
        self.running = False
        self.discovery_stats = {
            'total_mnemonics': 0,
            'total_addresses': 0,
            'found_wallets': [],
            'start_time': time.time()
        }
        
        # Setup Telegram notifier if configured
        if Config.TELEGRAM_BOT_TOKEN and Config.TELEGRAM_CHAT_ID:
            self.telegram_notifier = TelegramNotifier(
                Config.TELEGRAM_BOT_TOKEN,
                Config.TELEGRAM_CHAT_ID
            )
            self.balance_checker.telegram_notifier = self.telegram_notifier
            logger.info("📱 Telegram notifications enabled")
        else:
            logger.info("📱 Telegram notifications disabled")
    
    def display_banner(self):
        """Display enhanced application banner"""
        banner = f"""
{Fore.CYAN}╔══════════════════════════════════════════════════════════════════════════════╗
║                         {Fore.YELLOW}⚔️  BATTOSAI ENHANCED  ⚔️{Fore.CYAN}                         ║
║                     {Fore.GREEN}Bitcoin Wallet Discovery v3.0{Fore.CYAN}                      ║
║                                                                              ║
║  {Fore.WHITE}Enhanced wallet discovery with improved efficiency and targeting{Fore.CYAN}        ║
║  {Fore.YELLOW}Multiple strategies • Multi-threading • Enhanced logging{Fore.CYAN}              ║
║  {Fore.RED}USE RESPONSIBLY - FOLLOW ALL LAWS AND REGULATIONS{Fore.CYAN}                     ║
╚══════════════════════════════════════════════════════════════════════════════╝{Style.RESET_ALL}

"""
        print(banner)
    
    def display_enhanced_menu(self):
        """Display enhanced main menu"""
        menu = f"""
{Fore.YELLOW}📋 ENHANCED DISCOVERY MODES:{Style.RESET_ALL}

  {Fore.GREEN}1.{Style.RESET_ALL} ⚡ Fast Discovery (Multi-threaded batch processing)
  {Fore.GREEN}2.{Style.RESET_ALL} 🎯 Smart Targeting (Pattern-based generation)
  {Fore.GREEN}3.{Style.RESET_ALL} 🔍 Comprehensive Scan (Multiple addresses per mnemonic)
  {Fore.GREEN}4.{Style.RESET_ALL} 🧪 Custom Word Pool Scan
  {Fore.GREEN}5.{Style.RESET_ALL} 📂 Check Existing Addresses
  {Fore.GREEN}6.{Style.RESET_ALL} ⚙️  Configuration & Statistics
  {Fore.GREEN}7.{Style.RESET_ALL} 🚪 Exit

"""
        print(menu)
    
    def signal_handler(self, signum, frame):
        """Handle interrupt signals gracefully"""
        logger.warning("\n🛑 Received interrupt signal. Shutting down gracefully...")
        self.running = False
        if hasattr(self.balance_checker, 'running'):
            self.balance_checker.running = False
    
    def fast_discovery(self, batch_size: int = None, max_batches: int = None):
        """
        Fast discovery mode with multi-threading
        
        Args:
            batch_size: Number of mnemonics per batch
            max_batches: Maximum number of batches to process
        """
        batch_size = batch_size or Config.BATCH_SIZE
        max_batches = max_batches or 10  # Default to 10 batches
        
        logger.info(f"⚡ Starting FAST DISCOVERY mode...")
        logger.info(f"   Batch size: {batch_size} mnemonics")
        logger.info(f"   Max batches: {max_batches}")
        logger.info(f"   Addresses per mnemonic: 20")
        logger.info(f"   Total addresses to check: {batch_size * 20 * max_batches:,}")
        
        self.running = True
        self.timer.start()
        
        try:
            for batch_num in range(max_batches):
                if not self.running:
                    break
                
                logger.info(f"\n📊 BATCH {batch_num + 1}/{max_batches}")
                
                # Generate batch with multiple addresses per mnemonic
                batch_results = self.wallet_generator.generate_and_derive_batch(
                    batch_size, 
                    addresses_per_mnemonic=20,
                    generation_strategy='standard'
                )
                
                if not batch_results:
                    logger.error("❌ Failed to generate batch")
                    continue
                
                # Check all addresses in the batch
                found_in_batch = self.balance_checker.check_mnemonic_batch(
                    batch_results, 
                    addresses_per_mnemonic=20,
                    max_workers=5
                )
                
                # Update discovery stats
                self.discovery_stats['total_mnemonics'] += len(batch_results)
                self.discovery_stats['total_addresses'] += len(batch_results) * 20
                self.discovery_stats['found_wallets'].extend(found_in_batch)
                
                # Progress update
                self._display_discovery_progress()
                
                # Small delay between batches
                if self.running and batch_num < max_batches - 1:
                    logger.info(f"⏸️  Taking a {Config.RATE_LIMIT_DELAY}s break between batches...")
                    time.sleep(Config.RATE_LIMIT_DELAY)
        
        except KeyboardInterrupt:
            logger.warning("🛑 Discovery interrupted by user")
        
        except Exception as e:
            logger.error(f"❌ Discovery error: {e}")
        
        finally:
            self.timer.stop()
            self._display_final_discovery_results()
    
    def smart_targeting(self, batch_size: int = None, max_batches: int = None):
        """
        Smart targeting with pattern-based generation
        
        Args:
            batch_size: Number of mnemonics per batch
            max_batches: Maximum number of batches to process
        """
        batch_size = batch_size or Config.BATCH_SIZE
        max_batches = max_batches or 10
        
        logger.info(f"🎯 Starting SMART TARGETING mode...")
        logger.info(f"   Using pattern-based mnemonic generation")
        logger.info(f"   Strategies: simple, nature, tech, food")
        logger.info(f"   Batch size: {batch_size}")
        logger.info(f"   Max batches: {max_batches}")
        
        self.running = True
        self.timer.start()
        
        try:
            for batch_num in range(max_batches):
                if not self.running:
                    break
                
                # Choose strategy for this batch
                strategies = ['simple', 'nature', 'tech', 'food', 'biased']
                strategy = random.choice(strategies)
                
                logger.info(f"\n📊 BATCH {batch_num + 1}/{max_batches} - Strategy: {strategy.upper()}")
                
                # Generate batch with specific strategy
                batch_results = []
                for _ in range(batch_size):
                    if strategy == 'biased':
                        mnemonic = self.wallet_generator.generate_biased_mnemonic(bias_factor=0.4)
                    else:
                        mnemonic = self.wallet_generator.generate_pattern_based_mnemonic(strategy)
                    
                    # Derive multiple addresses
                    addresses = self.wallet_generator.derive_multiple_addresses(mnemonic, num_addresses=10)
                    
                    batch_results.append({
                        'mnemonic': mnemonic,
                        'addresses': addresses,
                        'generation_strategy': strategy,
                        'timestamp': time.time()
                    })
                
                # Check addresses
                found_in_batch = self.balance_checker.check_mnemonic_batch(
                    batch_results, 
                    addresses_per_mnemonic=10,
                    max_workers=5
                )
                
                # Update stats
                self.discovery_stats['total_mnemonics'] += len(batch_results)
                self.discovery_stats['total_addresses'] += len(batch_results) * 10
                self.discovery_stats['found_wallets'].extend(found_in_batch)
                
                # Progress update
                self._display_discovery_progress()
                
                # Break if we found something significant
                if len(found_in_batch) > 0 and hasattr(Config, 'STOP_ON_FIRST_FIND') and Config.STOP_ON_FIRST_FIND:
                    logger.success(f"🎯 Found {len(found_in_batch)} wallets - stopping as configured")
                    break
                
                # Delay between batches
                if self.running and batch_num < max_batches - 1:
                    time.sleep(Config.RATE_LIMIT_DELAY)
        
        except KeyboardInterrupt:
            logger.warning("🛑 Smart targeting interrupted by user")
        
        except Exception as e:
            logger.error(f"❌ Smart targeting error: {e}")
        
        finally:
            self.timer.stop()
            self._display_final_discovery_results()
    
    def comprehensive_scan(self, batch_size: int = None, max_mnemonics: int = None):
        """
        Comprehensive scan with maximum address coverage per mnemonic
        
        Args:
            batch_size: Number of mnemonics per batch
            max_mnemonics: Maximum mnemonics to generate
        """
        batch_size = batch_size or 50  # Smaller batches for comprehensive scan
        max_mnemonics = max_mnemonics or Config.MAX_PHRASES
        addresses_per_mnemonic = 100  # Check many addresses per mnemonic
        
        logger.info(f"🔍 Starting COMPREHENSIVE SCAN mode...")
        logger.info(f"   This mode checks {addresses_per_mnemonic} addresses per mnemonic")
        logger.info(f"   Batch size: {batch_size} mnemonics")
        logger.info(f"   Max mnemonics: {max_mnemonics:,}")
        logger.info(f"   Total addresses: {batch_size * addresses_per_mnemonic:,} per batch")
        logger.info(f"   This may take a while...")
        
        self.running = True
        self.timer.start()
        
        total_processed = 0
        
        try:
            while self.running and total_processed < max_mnemonics:
                current_batch_size = min(batch_size, max_mnemonics - total_processed)
                
                logger.info(f"\n📊 PROCESSING MNEMONICS {total_processed + 1}-{total_processed + current_batch_size}")
                
                # Generate batch with maximum address derivation
                batch_results = self.wallet_generator.generate_and_derive_batch(
                    current_batch_size, 
                    addresses_per_mnemonic=addresses_per_mnemonic,
                    generation_strategy='standard'
                )
                
                if not batch_results:
                    logger.error("❌ Failed to generate batch")
                    break
                
                # Comprehensive checking
                found_in_batch = self.balance_checker.check_mnemonic_batch(
                    batch_results, 
                    addresses_per_mnemonic=addresses_per_mnemonic,
                    max_workers=10  # More workers for comprehensive scan
                )
                
                # Update stats
                self.discovery_stats['total_mnemonics'] += len(batch_results)
                self.discovery_stats['total_addresses'] += len(batch_results) * addresses_per_mnemonic
                self.discovery_stats['found_wallets'].extend(found_in_batch)
                
                total_processed += current_batch_size
                
                # Progress update
                self._display_discovery_progress()
                
                # Check if we should continue
                if len(found_in_batch) > 0:
                    logger.success(f"🎯 Found {len(found_in_batch)} wallets in this batch!")
                    if hasattr(Config, 'STOP_ON_FIRST_FIND') and Config.STOP_ON_FIRST_FIND:
                        logger.info("🛑 Stopping on first find as configured")
                        break
                
                # Longer delay for comprehensive scan
                if self.running and total_processed < max_mnemonics:
                    logger.info(f"⏸️  Taking a {Config.RATE_LIMIT_DELAY * 2}s break...")
                    time.sleep(Config.RATE_LIMIT_DELAY * 2)
        
        except KeyboardInterrupt:
            logger.warning("🛑 Comprehensive scan interrupted by user")
        
        except Exception as e:
            logger.error(f"❌ Comprehensive scan error: {e}")
        
        finally:
            self.timer.stop()
            self._display_final_discovery_results()
    
    def custom_word_pool_scan(self, word_pool_file: str = None):
        """
        Scan using custom word pool
        
        Args:
            word_pool_file: File containing custom word pool (one word per line)
        """
        # Default word pool if no file provided
        if not word_pool_file:
            word_pool = [
                'bitcoin', 'crypto', 'wallet', 'money', 'rich', 'gold', 'silver',
                'treasure', 'fortune', 'wealth', 'success', 'dream', 'hope',
                'future', 'past', 'present', 'time', 'life', 'love', 'peace',
                'happy', 'joy', 'smile', 'friend', 'family', 'home', 'safe'
            ]
            logger.info(f"🧪 Using default word pool of {len(word_pool)} words")
        else:
            try:
                word_pool = read_from_file(word_pool_file)
                logger.info(f"🧪 Loaded {len(word_pool)} words from {word_pool_file}")
            except Exception as e:
                logger.error(f"❌ Failed to load word pool: {e}")
                return
        
        if len(word_pool) < 12:
            logger.error(f"❌ Word pool must have at least 12 words (found {len(word_pool)})")
            return
        
        logger.info(f"🧪 Starting CUSTOM WORD POOL scan...")
        logger.info(f"   Word pool size: {len(word_pool)}")
        logger.info(f"   This will generate combinations of these words")
        
        self.running = True
        self.timer.start()
        
        try:
            # Generate mnemonics from word pool
            combinations = 200  # Generate 200 combinations
            mnemonics = self.wallet_generator.generate_from_word_pool(word_pool, combinations)
            
            if not mnemonics:
                logger.error("❌ Failed to generate mnemonics from word pool")
                return
            
            logger.info(f"✅ Generated {len(mnemonics)} mnemonics from word pool")
            
            # Prepare batch results
            batch_results = []
            for mnemonic in mnemonics:
                addresses = self.wallet_generator.derive_multiple_addresses(mnemonic, num_addresses=20)
                batch_results.append({
                    'mnemonic': mnemonic,
                    'addresses': addresses,
                    'generation_strategy': 'word_pool',
                    'timestamp': time.time()
                })
            
            # Check addresses
            found_wallets = self.balance_checker.check_mnemonic_batch(
                batch_results, 
                addresses_per_mnemonic=20,
                max_workers=5
            )
            
            # Update stats
            self.discovery_stats['total_mnemonics'] += len(batch_results)
            self.discovery_stats['total_addresses'] += len(batch_results) * 20
            self.discovery_stats['found_wallets'].extend(found_wallets)
            
            # Progress update
            self._display_discovery_progress()
        
        except KeyboardInterrupt:
            logger.warning("🛑 Word pool scan interrupted by user")
        
        except Exception as e:
            logger.error(f"❌ Word pool scan error: {e}")
        
        finally:
            self.timer.stop()
            self._display_final_discovery_results()
    
    def check_existing_addresses_enhanced(self, addresses_file: str):
        """Enhanced version of checking existing addresses"""
        if not os.path.exists(addresses_file):
            logger.error(f"❌ File not found: {addresses_file}")
            return
        
        logger.info(f"📂 Loading addresses from {addresses_file}...")
        addresses = read_from_file(addresses_file)
        
        if not addresses:
            logger.error("❌ No valid addresses found in file")
            return
        
        # Filter valid addresses
        valid_addresses = [addr for addr in addresses if validate_bitcoin_address(addr)]
        
        logger.info(f"🔍 Checking {len(valid_addresses)} valid addresses...")
        logger.info(f"   Skipped {len(addresses) - len(valid_addresses)} invalid addresses")
        
        self.running = True
        self.timer.start()
        
        try:
            # Prepare for checking
            addresses_to_check = [(addr, "unknown", 0) for addr in valid_addresses]
            
            # Check addresses
            found_wallets = self.balance_checker.check_balances_batch_threaded(
                addresses_to_check, 
                max_workers=10
            )
            
            # Update stats
            self.discovery_stats['total_addresses'] += len(valid_addresses)
            self.discovery_stats['found_wallets'].extend(found_wallets)
            
            logger.success(f"✅ Checked {len(valid_addresses)} addresses")
            logger.info(f"   Found: {len(found_wallets)} wallets with balance")
        
        except KeyboardInterrupt:
            logger.warning("🛑 Address checking interrupted by user")
        
        except Exception as e:
            logger.error(f"❌ Address checking error: {e}")
        
        finally:
            self.timer.stop()
            self._display_final_discovery_results()
    
    def _display_discovery_progress(self):
        """Display discovery progress"""
        elapsed = self.timer.elapsed_str()
        found_count = len(self.discovery_stats['found_wallets'])
        
        print(f"\n{Fore.CYAN}📊 DISCOVERY PROGRESS:{Style.RESET_ALL}")
        print(f"   Elapsed: {elapsed}")
        print(f"   Mnemonics Generated: {self.discovery_stats['total_mnemonics']:,}")
        print(f"   Addresses Checked: {self.discovery_stats['total_addresses']:,}")
        print(f"   Wallets Found: {found_count}")
        
        # Show balance checker stats
        self.balance_checker.print_statistics()
        
        # Show recent finds
        if found_count > 0:
            recent_finds = self.discovery_stats['found_wallets'][-3:]  # Last 3
            print(f"\n{Fore.GREEN}💰 RECENT FINDS:{Style.RESET_ALL}")
            for i, wallet in enumerate(recent_finds[-3:], 1):
                print(f"   {i}. {wallet['address']} - {format_balance(wallet['balance_satoshis'])}")
        
        print()
    
    def _display_final_discovery_results(self):
        """Display final discovery results"""
        print(f"\n{Fore.CYAN}{'='*70}{Style.RESET_ALL}")
        print(f"{Fore.YELLOW}🏁 DISCOVERY SESSION COMPLETED{Style.RESET_ALL}")
        print(f"{Fore.CYAN}{'='*70}{Style.RESET_ALL}\n")
        
        elapsed = self.timer.elapsed_str()
        found_wallets = self.discovery_stats['found_wallets']
        
        print(f"{Fore.GREEN}📊 FINAL STATISTICS:{Style.RESET_ALL}")
        print(f"   Total Mnemonics: {self.discovery_stats['total_mnemonics']:,}")
        print(f"   Total Addresses: {self.discovery_stats['total_addresses']:,}")
        print(f"   Wallets Found: {len(found_wallets)}")
        print(f"   Time Elapsed: {elapsed}")
        
        if found_wallets:
            total_balance = sum(wallet['balance_satoshis'] for wallet in found_wallets)
            print(f"   Total Balance: {format_balance(total_balance)}")
            
            btc_price_usd = 50000  # Approximate
            usd_value = (total_balance / 100_000_000) * btc_price_usd
            print(f"   Estimated Value: ${usd_value:,.2f} USD")
        
        print(f"\n{Fore.GREEN}🔍 DISCOVERY STRATEGIES USED:{Style.RESET_ALL}")
        print(f"   • Standard generation with bias towards common words")
        print(f"   • Pattern-based generation (simple, nature, tech, food)")
        print(f"   • Multiple addresses per mnemonic (10-100 addresses)")
        print(f"   • Multi-threaded balance checking")
        print(f"   • Multi-API fallback support")
        
        if found_wallets:
            print(f"\n{Fore.GREEN}💰 ALL FOUND WALLETS:{Style.RESET_ALL}")
            for i, wallet in enumerate(found_wallets, 1):
                print(f"\n   {i}. Address: {wallet['address']}")
                print(f"      Balance: {format_balance(wallet['balance_satoshis'])}")
                print(f"      Mnemonic: {wallet['mnemonic']}")
                print(f"      Index: {wallet['address_index']}")
                print(f"      Found: {wallet['found_at']}")
        
        print(f"\n{Fore.CYAN}{'='*70}{Style.RESET_ALL}\n")
        
        # Output files information
        print(f"{Fore.BLUE}📁 OUTPUT FILES:{Style.RESET_ALL}")
        print(f"   Results directory: {Config.OUTPUT_DIR}")
        print(f"   Found wallets JSON: {Config.OUTPUT_DIR / 'found_wallets_detailed.json'}")
        print(f"   Readable results: {Config.OUTPUT_DIR / 'found_wallets_readable.txt'}")
        print(f"   Session log: {Config.OUTPUT_DIR / 'application.log'}")
        print()
    
    def display_configuration(self):
        """Display current configuration and statistics"""
        print(f"\n{Fore.CYAN}⚙️  CURRENT CONFIGURATION:{Style.RESET_ALL}\n")
        
        print(f"{Fore.YELLOW}API Configuration:{Style.RESET_ALL}")
        print(f"   Primary API: {Config.BLOCKCHAIN_API}")
        print(f"   API Timeout: {Config.API_TIMEOUT}s")
        print(f"   Max Retries: {Config.MAX_RETRIES}")
        print(f"   Rate Limit Delay: {Config.RATE_LIMIT_DELAY}s")
        
        print(f"\n{Fore.YELLOW}Discovery Settings:{Style.RESET_ALL}")
        print(f"   Batch Size: {Config.BATCH_SIZE}")
        print(f"   Max Phrases: {Config.MAX_PHRASES:,}")
        print(f"   Balance Threshold: {Config.BALANCE_THRESHOLD} BTC")
        
        print(f"\n{Fore.YELLOW}Advanced Features:{Style.RESET_ALL}")
        print(f"   Multi-threading: ✅ Enabled")
        print(f"   Multi-API support: ✅ {', '.join(['blockchain.info', 'blockcypher.com', 'blockstream.info'])}")
        print(f"   Telegram notifications: {'✅ Enabled' if self.telegram_notifier else '❌ Disabled'}")
        print(f"   Enhanced logging: ✅ Enabled")
        print(f"   Pattern generation: ✅ Enabled")
        print(f"   Bias generation: ✅ Enabled")
        
        print(f"\n{Fore.YELLOW}Wallet Generator Statistics:{Style.RESET_ALL}")
        gen_stats = self.wallet_generator.get_statistics()
        print(f"   Total Generated: {gen_stats['total_generated']:,}")
        print(f"   Unique Mnemonics: {gen_stats['unique_mnemonics']:,}")
        
        print(f"\n{Fore.YELLOW}Balance Checker Statistics:{Style.RESET_ALL}")
        checker_stats = self.balance_checker.get_statistics()
        print(f"   Total Checked: {checker_stats['total_checked']:,}")
        print(f"   Found with Balance: {checker_stats['found_with_balance']:,}")
        print(f"   API Calls: {checker_stats['api_calls']:,}")
        print()

@click.command()
@click.option('--mode', type=click.Choice(['fast', 'smart', 'comprehensive', 'wordpool', 'check']), 
              help='Discovery mode to use')
@click.option('--batch-size', type=int, help='Number of mnemonics per batch')
@click.option('--max-batches', type=int, help='Maximum batches to process')
@click.option('--word-pool-file', type=str, help='File with custom word pool')
@click.option('--addresses-file', type=str, help='File with addresses to check')
@click.option('--no-interactive', is_flag=True, help='Run in non-interactive mode')
@click.option('--config-info', is_flag=True, help='Show configuration and exit')
def main(mode, batch_size, max_batches, word_pool_file, addresses_file, no_interactive, config_info):
    """
    Enhanced Battosai - Bitcoin Wallet Discovery Tool
    
    ⚡ Fast • 🎯 Smart • 🔍 Comprehensive Discovery Modes
    
    ⚠️  IMPORTANT: This tool is for educational and research purposes only.
    Always comply with local laws and regulations.
    
    Examples:
    
    
    # Fast discovery mode
    python enhanced_main.py --mode fast --batch-size 100 --max-batches 5
    
    
    # Smart targeting mode
    python enhanced_main.py --mode smart --batch-size 50 --max-batches 10
    
    
    # Comprehensive scan
    python enhanced_main.py --mode comprehensive --batch-size 25 --max-batches 20
    
    
    # Custom word pool scan
    python enhanced_main.py --mode wordpool --word-pool-file my_words.txt
    
    
    # Check existing addresses
    python enhanced_main.py --mode check --addresses-file addresses.txt
    """
    
    try:
        app = EnhancedBattosai()
        
        # Handle config-info mode
        if config_info:
            app.display_configuration()
            return
        
        # Display banner
        app.display_banner()
        
        # Setup signal handlers
        signal.signal(signal.SIGINT, app.signal_handler)
        signal.signal(signal.SIGTERM, app.signal_handler)
        
        # Non-interactive mode
        if no_interactive and mode:
            logger.info(f"🚀 Running in non-interactive mode: {mode.upper()}")
            
            if mode == 'fast':
                app.fast_discovery(batch_size, max_batches)
            elif mode == 'smart':
                app.smart_targeting(batch_size, max_batches)
            elif mode == 'comprehensive':
                app.comprehensive_scan(batch_size, max_batches)
            elif mode == 'wordpool':
                app.custom_word_pool_scan(word_pool_file)
            elif mode == 'check':
                app.check_existing_addresses_enhanced(addresses_file)
            else:
                logger.error(f"❌ Unknown mode: {mode}")
                sys.exit(1)
            
            return
        
        # Interactive mode
        while True:
            app.display_enhanced_menu()
            
            choice = input(f"{Fore.YELLOW}Enter your choice (1-7): {Style.RESET_ALL}").strip()
            
            if choice == '1':
                # Fast Discovery
                app.fast_discovery()
                
            elif choice == '2':
                # Smart Targeting
                app.smart_targeting()
                
            elif choice == '3':
                # Comprehensive Scan
                app.comprehensive_scan()
                
            elif choice == '4':
                # Custom Word Pool
                file_path = input(f"{Fore.YELLOW}Enter word pool file path (or press Enter for default): {Style.RESET_ALL}").strip()
                app.custom_word_pool_scan(file_path if file_path else None)
                
            elif choice == '5':
                # Check Existing Addresses
                file_path = input(f"{Fore.YELLOW}Enter addresses file path: {Style.RESET_ALL}").strip()
                if file_path:
                    app.check_existing_addresses_enhanced(file_path)
                else:
                    logger.warning("❌ No file path provided")
                
            elif choice == '6':
                # Configuration & Statistics
                app.display_configuration()
                
            elif choice == '7':
                # Exit
                print(f"\n{Fore.GREEN}👋 Goodbye!{Style.RESET_ALL}\n")
                break
                
            else:
                logger.warning("❌ Invalid choice. Please try again.")
    
    except Exception as e:
        logger.error(f"❌ Application error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    main()