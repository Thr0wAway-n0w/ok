#!/usr/bin/env python3
"""
Example usage of Battosai Enhanced
Demonstrates the enhanced wallet discovery features
"""

import time
import sys
from pathlib import Path

# Add the current directory to the path
sys.path.insert(0, str(Path(__file__).parent))

from config import Config
from enhanced_wallet_generator import EnhancedWalletGenerator
from enhanced_balance_checker import EnhancedBalanceChecker
from utils import format_balance

def demonstrate_enhanced_features():
    """Demonstrate the enhanced features of Battosai"""
    
    print("🚀 Battosai Enhanced - Feature Demonstration\n")
    
    # Initialize components
    generator = EnhancedWalletGenerator()
    checker = EnhancedBalanceChecker()
    
    print("1. 🎯 Enhanced Wallet Generation Strategies\n")
    
    # Standard generation
    print("   Standard Generation:")
    mnemonic_standard = generator.generate_mnemonic()
    print(f"   {mnemonic_standard}\n")
    
    # Biased generation
    print("   Biased Generation (towards common words):")
    mnemonic_biased = generator.generate_biased_mnemonic(bias_factor=0.3)
    print(f"   {mnemonic_biased}\n")
    
    # Pattern-based generation
    print("   Pattern-Based Generation:")
    strategies = ['simple', 'nature', 'tech', 'food']
    for strategy in strategies:
        mnemonic_pattern = generator.generate_pattern_based_mnemonic(strategy)
        print(f"   {strategy.upper()}: {mnemonic_pattern}")
    
    print("\n2. 🔑 Address Derivation\n")
    
    # Derive multiple addresses from one mnemonic
    test_mnemonic = "abandon ability able about above absent absorb abstract absurd abuse access accident"
    print(f"   Test Mnemonic: {test_mnemonic}\n")
    
    print("   Deriving multiple addresses:")
    addresses = generator.derive_multiple_addresses(test_mnemonic, num_addresses=5)
    
    for i, (address, index) in enumerate(addresses, 1):
        print(f"   {i}. Address #{index}: {address}")
    
    print("\n3. 📊 Batch Generation and Processing\n")
    
    # Generate a small batch
    print("   Generating batch of 5 mnemonics with 3 addresses each...")
    batch_results = generator.generate_and_derive_batch(
        count=5, 
        addresses_per_mnemonic=3,
        generation_strategy='standard'
    )
    
    print(f"   Generated {len(batch_results)} mnemonics\n")
    
    for i, result in enumerate(batch_results, 1):
        print(f"   Mnemonic {i}: {result['mnemonic'][:50]}...")
        print(f"   Addresses: {len(result['addresses'])} derived\n")
    
    print("4. 💾 Saving Results\n")
    
    # Save batch to file
    output_file = Config.OUTPUT_DIR / 'example_batch.json'
    generator.save_batch_to_file(batch_results, str(output_file))
    print(f"   Saved batch to: {output_file}\n")
    
    print("5. 🔍 Balance Checking (Demo)\n")
    
    # Demonstrate balance checking setup
    print("   Balance checker initialized with:")
    print(f"   - Primary API: {Config.BLOCKCHAIN_API}")
    print(f"   - Max retries: {Config.MAX_RETRIES}")
    print(f"   - Rate limiting: {Config.RATE_LIMIT_DELAY}s delay")
    print(f"   - Multiple API fallback enabled\n")
    
    # Show statistics
    stats = generator.get_statistics()
    print("6. 📈 Generation Statistics\n")
    print(f"   Total Generated: {stats['total_generated']}")
    print(f"   Unique Mnemonics: {stats['unique_mnemonics']}")
    print(f"   Common Word Matches: {stats['common_word_matches']}\n")
    
    print("7. 🎨 Enhanced Display Example\n")
    
    # Simulate found wallet display
    example_wallet = {
        'mnemonic': 'abandon ability able about above absent absorb abstract absurd abuse access accident',
        'address': '1A1zP1eP5QGefi2DMPTfTL5SLmv7DivfNa',
        'address_index': 0,
        'balance_satoshis': 50000000,  # 0.5 BTC
        'balance_btc': 0.5,
        'api_used': 'blockchain.info',
        'found_at': '2024-01-15 14:23:45 UTC',
        'timestamp': time.time()
    }
    
    print("   Example found wallet display:")
    print("   🎉 WALLET WITH BALANCE FOUND! 🎉")
    print(f"   💰 BALANCE: {format_balance(example_wallet['balance_satoshis'])}")
    print(f"   🏦 ADDRESS: {example_wallet['address']}")
    print(f"   🔑 MNEMONIC: {example_wallet['mnemonic']}")
    print(f"   📍 ADDRESS INDEX: {example_wallet['address_index']}")
    print(f"   🌐 API USED: {example_wallet['api_used']}")
    print(f"   ⏰ FOUND AT: {example_wallet['found_at']}")
    print(f"   💵 ESTIMATED VALUE: $25,000.00 USD (at $50,000/BTC)\n")
    
    print("8. 📝 Custom Word Pool Example\n")
    
    # Custom word pool demonstration
    custom_words = [
        'bitcoin', 'crypto', 'wallet', 'money', 'rich', 'gold',
        'treasure', 'fortune', 'success', 'future', 'wealth', 'prosperity'
    ]
    
    custom_mnemonics = generator.generate_from_word_pool(custom_words, combinations=3)
    print(f"   Generated {len(custom_mnemonics)} mnemonics from custom word pool:")
    for i, mnemonic in enumerate(custom_mnemonics, 1):
        print(f"   {i}. {mnemonic}")
    
    print("\n9. 🎓 Discovery Strategies Summary\n")
    
    print("   Available strategies:")
    print("   • STANDARD: Cryptographically secure random generation")
    print("   • BIASED: Bias towards common English words")
    print("   • PATTERN: Simple, nature, tech, food patterns")
    print("   • WORD_POOL: Custom word combinations")
    print("   • COMPREHENSIVE: Multiple addresses per mnemonic")
    print("   • MULTI-THREADED: Parallel processing for speed\n")
    
    print("10. 🔐 Security Reminder\n")
    
    print("   ⚠️  IMPORTANT SECURITY NOTES:")
    print("   • Never share mnemonics you find")
    print("   • Use environment variables for API keys")
    print("   • Be respectful of API rate limits")
    print("   • This tool is for educational purposes only")
    print("   • Finding funded wallets is extremely unlikely")
    print("   • Always follow local laws and regulations\n")
    
    print("✅ Demonstration complete!")
    print(f"📁 Check {Config.OUTPUT_DIR} for generated files")
    print("🚀 Run 'python enhanced_main.py' to start discovery\n")

def create_sample_word_pool():
    """Create a sample word pool file"""
    
    sample_words = [
        'bitcoin', 'cryptocurrency', 'blockchain', 'digital', 'virtual',
        'money', 'wealth', 'fortune', 'treasure', 'gold', 'silver',
        'investment', 'trading', 'market', 'exchange', 'wallet',
        'private', 'secure', 'safe', 'protected', 'hidden',
        'future', 'success', 'prosperity', 'abundance', 'rich'
    ]
    
    word_pool_file = Config.OUTPUT_DIR / 'sample_word_pool.txt'
    
    try:
        with open(word_pool_file, 'w') as f:
            for word in sample_words:
                f.write(f"{word}\n")
        
        print(f"✅ Created sample word pool: {word_pool_file}")
        print(f"   Contains {len(sample_words)} words related to cryptocurrency and wealth\n")
        
    except Exception as e:
        print(f"❌ Failed to create sample word pool: {e}\n")

def main():
    """Main demonstration function"""
    
    # Ensure output directory exists
    Config.setup_directories()
    
    print("🎯 Battosai Enhanced - Example Usage")
    print("="*50)
    print()
    
    # Run demonstration
    demonstrate_enhanced_features()
    
    # Create sample files
    print("📁 Creating Sample Files:")
    print("-" * 30)
    create_sample_word_pool()
    
    print("\n🎉 Setup Complete!")
    print("\nNext steps:")
    print("1. Review the .env.example file")
    print("2. Create your .env configuration")
    print("3. Run: python enhanced_main.py")
    print("4. Choose a discovery mode")
    print("5. Start exploring!")

if __name__ == "__main__":
    main()