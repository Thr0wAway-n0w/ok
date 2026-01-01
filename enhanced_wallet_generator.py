"""
Enhanced Bitcoin wallet generation with improved discovery strategies
"""

import hashlib
import random
import time
from typing import Optional, List, Dict, Any, Tuple
from mnemonic import Mnemonic
import bip32utils
from loguru import logger
import json

class EnhancedWalletGenerator:
    """Enhanced wallet generator with improved discovery strategies"""
    
    def __init__(self, language: str = "english"):
        self.mnemo = Mnemonic(language)
        self.language = language
        
        # Common English words that might appear in mnemonics
        self.common_words = [
            'abandon', 'ability', 'able', 'about', 'above', 'absent', 'absorb', 'abstract',
            'absurd', 'abuse', 'access', 'accident', 'account', 'accuse', 'achieve', 'acid',
            'acoustic', 'acquire', 'across', 'action', 'actor', 'actress', 'actual', 'adapt',
            'add', 'addict', 'address', 'adjust', 'admit', 'adult', 'advance', 'advice',
            'aerobic', 'affair', 'afford', 'afraid', 'again', 'agent', 'agree', 'ahead',
            'aim', 'air', 'airport', 'aisle', 'alarm', 'album', 'alcohol', 'alert',
            'alien', 'all', 'alley', 'allow', 'almost', 'alone', 'alpha', 'already',
            'also', 'alter', 'always', 'amateur', 'amazing', 'among', 'amount', 'amused',
            'analyst', 'anchor', 'ancient', 'anger', 'angle', 'angry', 'animal', 'ankle',
            'announce', 'annual', 'another', 'answer', 'antenna', 'antique', 'anxiety',
            'any', 'apart', 'apology', 'appear', 'apple', 'approve', 'april', 'arch',
            'arctic', 'area', 'arena', 'argue', 'arise', 'arm', 'armed', 'armor',
            'army', 'around', 'arrange', 'arrest', 'arrive', 'arrow', 'art', 'artefact',
            'artist', 'artwork', 'aspect', 'assault', 'asset', 'assist', 'assume', 'asthma',
            'athlete', 'atom', 'attack', 'attend', 'attitude', 'attract', 'auction', 'audit',
            'august', 'aunt', 'author', 'auto', 'autumn', 'average', 'avocado', 'avoid',
            'awake', 'aware', 'away', 'baby', 'bachelor', 'bacon', 'badge', 'bag',
            'balance', 'balcony', 'ball', 'bamboo', 'banana', 'banner', 'bare', 'bargain',
            'barrel', 'base', 'basic', 'basket', 'battle', 'beach', 'bean', 'beauty',
            'because', 'become', 'beef', 'before', 'begin', 'behave', 'behind', 'believe',
            'below', 'belt', 'bench', 'benefit', 'berry', 'beside', 'best', 'betray',
            'better', 'between', 'beyond', 'bicycle', 'bid', 'bike', 'bind', 'biology',
            'bird', 'birth', 'bitter', 'black', 'blade', 'blame', 'blanket', 'blast',
            'bleak', 'bless', 'blind', 'blood', 'bloom', 'blossom', 'blouse', 'blue',
            'blur', 'blush', 'board', 'boat', 'body', 'boil', 'bomb', 'bond', 'bone',
            'bonus', 'book', 'boost', 'border', 'boring', 'borrow', 'boss', 'bottom',
            'bounce', 'bow', 'brain', 'brand', 'brass', 'brave', 'bread', 'breeze',
            'brick', 'bridge', 'brief', 'bright', 'bring', 'brisk', 'broccoli', 'broken'
        ]
        
        # Load wordlist for enhanced generation
        self.wordlist = self.mnemo.wordlist
        
        # Statistics for optimization
        self.generation_stats = {
            'total_generated': 0,
            'unique_mnemonics': set(),
            'common_word_matches': 0
        }
    
    def generate_biased_mnemonic(self, bias_factor: float = 0.3) -> str:
        """
        Generate mnemonic with bias towards common English words
        This slightly increases probability of generating memorable mnemonics
        
        Args:
            bias_factor: How much to bias towards common words (0.0 = no bias, 1.0 = always common)
        
        Returns:
            Mnemonic phrase
        """
        # Generate random entropy
        strength = 128  # 12 words
        entropy_bytes = random.getrandbits(strength).to_bytes(strength // 8, 'big')
        
        # Convert to mnemonic
        mnemonic = self.mnemo.to_mnemonic(entropy_bytes)
        words = mnemonic.split()
        
        # Apply bias by replacing some words with common words
        if bias_factor > 0:
            for i in range(len(words)):
                if random.random() < bias_factor:
                    # Replace with a random common word
                    if self.common_words:
                        words[i] = random.choice(self.common_words)
        
        # Reconstruct and validate
        biased_mnemonic = ' '.join(words)
        
        # Ensure it's still a valid mnemonic
        if self.validate_mnemonic(biased_mnemonic):
            return biased_mnemonic
        else:
            # Fallback to standard generation
            return self.generate_mnemonic(strength)
    
    def generate_pattern_based_mnemonic(self, pattern: str = None) -> str:
        """
        Generate mnemonic following common patterns people might use
        
        Args:
            pattern: Optional pattern to follow (e.g., "simple", "nature", "tech")
        
        Returns:
            Mnemonic phrase
        """
        patterns = {
            'simple': ['cat', 'dog', 'sun', 'moon', 'star', 'tree', 'car', 'house', 'book', 'water', 'fire', 'earth'],
            'nature': ['tree', 'river', 'mountain', 'ocean', 'forest', 'flower', 'bird', 'cloud', 'storm', 'sunset', 'garden', 'field'],
            'tech': ['computer', 'internet', 'digital', 'virtual', 'network', 'system', 'program', 'software', 'hardware', 'server', 'client', 'database'],
            'food': ['apple', 'banana', 'orange', 'pizza', 'bread', 'cheese', 'tomato', 'potato', 'chicken', 'coffee', 'chocolate', 'honey']
        }
        
        if pattern and pattern in patterns:
            # Use pattern words but ensure valid mnemonic structure
            pattern_words = patterns[pattern]
            selected_words = random.sample(pattern_words, min(12, len(pattern_words)))
            
            # Fill remaining slots with random words
            while len(selected_words) < 12:
                random_word = random.choice(self.wordlist)
                if random_word not in selected_words:
                    selected_words.append(random_word)
            
            # Shuffle to avoid obvious patterns
            random.shuffle(selected_words)
            mnemonic = ' '.join(selected_words)
            
            # Validate and regenerate if needed
            if self.validate_mnemonic(mnemonic):
                return mnemonic
        
        # Fallback to biased generation
        return self.generate_biased_mnemonic()
    
    def generate_mnemonic_with_checksum(self, strength: int = 128, 
                                      custom_words: List[str] = None) -> str:
        """
        Generate mnemonic with optional custom words
        
        Args:
            strength: Entropy strength
            custom_words: List of custom words to include
        
        Returns:
            Valid mnemonic phrase
        """
        # Generate base mnemonic
        mnemonic = self.generate_mnemonic(strength)
        
        if custom_words:
            words = mnemonic.split()
            
            # Replace some words with custom words
            num_replacements = min(len(custom_words), 4)  # Max 4 custom words
            positions = random.sample(range(12), num_replacements)
            
            for i, pos in enumerate(positions):
                if i < len(custom_words):
                    # Check if custom word is in wordlist
                    if custom_words[i] in self.wordlist:
                        words[pos] = custom_words[i]
            
            # Reconstruct and validate
            modified_mnemonic = ' '.join(words)
            if self.validate_mnemonic(modified_mnemonic):
                return modified_mnemonic
        
        return mnemonic
    
    def generate_mnemonic(self, strength: int = 128) -> str:
        """
        Generate a standard mnemonic phrase
        
        Args:
            strength: Entropy strength (128, 160, 192, 224, or 256 bits)
        
        Returns:
            Mnemonic phrase as string
        """
        return self.mnemo.generate(strength=strength)
    
    def validate_mnemonic(self, mnemonic: str) -> bool:
        """
        Validate a mnemonic phrase
        
        Args:
            mnemonic: Mnemonic phrase to validate
        
        Returns:
            True if valid, False otherwise
        """
        try:
            return self.mnemo.check(mnemonic)
        except Exception as e:
            logger.debug(f"Mnemonic validation failed: {e}")
            return False
    
    def mnemonic_to_seed(self, mnemonic: str, passphrase: str = "") -> bytes:
        """
        Convert mnemonic to seed
        
        Args:
            mnemonic: Mnemonic phrase
            passphrase: Optional passphrase for additional security
        
        Returns:
            Seed bytes
        """
        return self.mnemo.to_seed(mnemonic, passphrase=passphrase)
    
    def derive_legacy_address(self, mnemonic: str, passphrase: str = "", 
                            account: int = 0, index: int = 0) -> Optional[str]:
        """
        Derive a legacy Bitcoin address (P2PKH) from mnemonic
        
        Args:
            mnemonic: Mnemonic phrase
            passphrase: Optional passphrase
            account: BIP44 account number
            index: BIP44 address index
        
        Returns:
            Bitcoin address or None if derivation fails
        """
        try:
            # Validate mnemonic first
            if not self.validate_mnemonic(mnemonic):
                logger.warning(f"Invalid mnemonic: {mnemonic}")
                return None
            
            # Generate seed from mnemonic
            seed = self.mnemonic_to_seed(mnemonic, passphrase)
            
            # Create BIP32 root key
            bip32_root_key = bip32utils.BIP32Key.fromEntropy(seed)
            
            # Derive the private key using BIP44 path for legacy Bitcoin addresses
            # m/44'/0'/account'/0/index
            bip32_child_key = (bip32_root_key
                             .ChildKey(44 + 0x80000000)  # Purpose
                             .ChildKey(0 + 0x80000000)    # Coin type (Bitcoin)
                             .ChildKey(account + 0x80000000)  # Account
                             .ChildKey(0)  # Change (external)
                             .ChildKey(index))  # Address index
            
            # Get public key
            pub_key = bip32_child_key.PublicKey()
            
            # Calculate legacy address
            return self._pubkey_to_legacy_address(pub_key)
            
        except Exception as e:
            logger.error(f"Failed to derive address from mnemonic: {e}")
            return None
    
    def derive_multiple_addresses(self, mnemonic: str, passphrase: str = "", 
                                num_addresses: int = 20) -> List[Tuple[str, int]]:
        """
        Derive multiple addresses from a single mnemonic
        This increases chances of finding a wallet with balance
        
        Args:
            mnemonic: Mnemonic phrase
            passphrase: Optional passphrase
            num_addresses: Number of addresses to derive
        
        Returns:
            List of (address, index) tuples
        """
        addresses = []
        
        for index in range(num_addresses):
            address = self.derive_legacy_address(mnemonic, passphrase, index=index)
            if address:
                addresses.append((address, index))
        
        return addresses
    
    def generate_and_derive_batch(self, count: int, addresses_per_mnemonic: int = 20,
                                generation_strategy: str = 'standard') -> List[Dict[str, Any]]:
        """
        Generate mnemonics and derive multiple addresses from each
        
        Args:
            count: Number of mnemonics to generate
            addresses_per_mnemonic: Number of addresses to derive from each mnemonic
            generation_strategy: 'standard', 'biased', 'pattern_based'
        
        Returns:
            List of dictionaries with mnemonic and derived addresses
        """
        results = []
        
        for i in range(count):
            # Generate mnemonic based on strategy
            if generation_strategy == 'biased':
                mnemonic = self.generate_biased_mnemonic()
            elif generation_strategy == 'pattern_based':
                pattern = random.choice(['simple', 'nature', 'tech', 'food'])
                mnemonic = self.generate_pattern_based_mnemonic(pattern)
            else:
                mnemonic = self.generate_mnemonic()
            
            # Derive multiple addresses
            addresses = self.derive_multiple_addresses(mnemonic, num_addresses=addresses_per_mnemonic)
            
            result = {
                'mnemonic': mnemonic,
                'addresses': addresses,
                'generation_strategy': generation_strategy,
                'timestamp': time.time()
            }
            
            results.append(result)
            
            # Update statistics
            self.generation_stats['total_generated'] += 1
            self.generation_stats['unique_mnemonics'].add(mnemonic)
            
            # Log progress
            if (i + 1) % 10 == 0:
                logger.info(f"Generated {i + 1}/{count} mnemonics with {addresses_per_mnemonic} addresses each")
        
        logger.success(f"✅ Generated {len(results)} mnemonics with {addresses_per_mnemonic} addresses each")
        logger.info(f"   Total unique mnemonics: {len(self.generation_stats['unique_mnemonics'])}")
        
        return results
    
    def generate_from_word_pool(self, word_pool: List[str], combinations: int = 100) -> List[str]:
        """
        Generate mnemonics using a pool of specified words
        This can be used to test specific word combinations
        
        Args:
            word_pool: List of words to use
            combinations: Number of combinations to generate
        
        Returns:
            List of valid mnemonics
        """
        mnemonics = []
        
        for _ in range(combinations):
            # Select 12 random words from the pool
            if len(word_pool) >= 12:
                selected_words = random.sample(word_pool, 12)
            else:
                # If not enough words, repeat from pool
                selected_words = []
                while len(selected_words) < 12:
                    selected_words.extend(word_pool)
                selected_words = selected_words[:12]
            
            # Shuffle and create mnemonic
            random.shuffle(selected_words)
            mnemonic = ' '.join(selected_words)
            
            # Validate
            if self.validate_mnemonic(mnemonic):
                mnemonics.append(mnemonic)
        
        logger.info(f"Generated {len(mnemonics)} valid mnemonics from word pool of {len(word_pool)} words")
        return mnemonics
    
    def _pubkey_to_legacy_address(self, pubkey: bytes) -> str:
        """Convert public key to legacy Bitcoin address (P2PKH)"""
        # SHA256 of public key
        sha256_hash = hashlib.sha256(pubkey).digest()
        
        # RIPEMD160 of SHA256 hash
        ripemd160 = hashlib.new('ripemd160', sha256_hash).digest()
        
        # Add version byte (0x00 for mainnet)
        versioned_payload = b'\x00' + ripemd160
        
        # Calculate checksum
        checksum = hashlib.sha256(hashlib.sha256(versioned_payload).digest()).digest()[:4]
        
        # Create address bytes
        address_bytes = versioned_payload + checksum
        
        # Convert to Base58Check
        return self._base58_encode(address_bytes)
    
    def _base58_encode(self, data: bytes) -> str:
        """Encode bytes to Base58Check"""
        alphabet = '123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz'
        
        # Convert bytes to integer
        num = int.from_bytes(data, 'big')
        
        # Convert to base58
        result = []
        while num > 0:
            num, remainder = divmod(num, 58)
            result.append(alphabet[remainder])
        
        # Add padding for leading zeros
        padding = sum(1 for byte in data if byte == 0)
        result.extend(['1'] * padding)
        
        # Reverse and join
        return ''.join(reversed(result))
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get generation statistics"""
        return {
            'total_generated': self.generation_stats['total_generated'],
            'unique_mnemonics': len(self.generation_stats['unique_mnemonics']),
            'common_word_matches': self.generation_stats['common_word_matches']
        }
    
    def save_batch_to_file(self, batch_results: List[Dict[str, Any]], 
                          filename: str, include_private_keys: bool = False):
        """
        Save batch results to file
        
        Args:
            batch_results: Results from generate_and_derive_batch
            filename: Output filename
            include_private_keys: Whether to include private keys (DANGEROUS!)
        """
        try:
            with open(filename, 'w', encoding='utf-8') as f:
                for result in batch_results:
                    entry = {
                        'mnemonic': result['mnemonic'],
                        'addresses': [addr for addr, idx in result['addresses']],
                        'generation_strategy': result['generation_strategy'],
                        'timestamp': result['timestamp']
                    }
                    
                    if include_private_keys:
                        # WARNING: Including private keys is extremely dangerous!
                        # Only enable this for testing with disposable wallets
                        logger.warning("⚠️  Private keys requested - this is dangerous!")
                        # Add private key derivation here if absolutely necessary
                    
                    f.write(json.dumps(entry) + '\n')
            
            logger.success(f"✅ Saved {len(batch_results)} mnemonic batches to {filename}")
            
        except Exception as e:
            logger.error(f"❌ Failed to save batch results: {e}")
    
    def load_batch_from_file(self, filename: str) -> List[Dict[str, Any]]:
        """Load batch results from file"""
        results = []
        
        try:
            with open(filename, 'r', encoding='utf-8') as f:
                for line in f:
                    try:
                        entry = json.loads(line.strip())
                        
                        # Reconstruct addresses format
                        addresses = [(addr, i) for i, addr in enumerate(entry.get('addresses', []))]
                        
                        result = {
                            'mnemonic': entry['mnemonic'],
                            'addresses': addresses,
                            'generation_strategy': entry.get('generation_strategy', 'unknown'),
                            'timestamp': entry.get('timestamp', time.time())
                        }
                        
                        results.append(result)
                    except json.JSONDecodeError:
                        continue
            
            logger.success(f"✅ Loaded {len(results)} batches from {filename}")
            
        except Exception as e:
            logger.error(f"❌ Failed to load batch results: {e}")
        
        return results