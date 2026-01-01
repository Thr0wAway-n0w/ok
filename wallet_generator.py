"""
Bitcoin wallet generation functionality
"""

import hashlib
from typing import Optional, List
from mnemonic import Mnemonic
import bip32utils
from loguru import logger

class WalletGenerator:
    """Generate Bitcoin wallets from mnemonic phrases"""
    
    def __init__(self, language: str = "english"):
        self.mnemo = Mnemonic(language)
        self.language = language
    
    def generate_mnemonic(self, strength: int = 128) -> str:
        """
        Generate a new mnemonic phrase
        
        Args:
            strength: Entropy strength (128, 160, 192, 224, or 256 bits)
                     128 bits = 12 words, 256 bits = 24 words
        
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
            
            # Derive key using BIP44 path: m/44'/0'/account'/0/index
            # For legacy addresses (P2PKH)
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
    
    def derive_segwit_address(self, mnemonic: str, passphrase: str = "",
                            account: int = 0, index: int = 0) -> Optional[str]:
        """
        Derive a SegWit Bitcoin address (P2WPKH) from mnemonic
        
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
            
            # Derive key using BIP84 path: m/84'/0'/account'/0/index
            # For native SegWit addresses (P2WPKH)
            bip32_child_key = (bip32_root_key
                             .ChildKey(84 + 0x80000000)  # Purpose
                             .ChildKey(0 + 0x80000000)    # Coin type (Bitcoin)
                             .ChildKey(account + 0x80000000)  # Account
                             .ChildKey(0)  # Change (external)
                             .ChildKey(index))  # Address index
            
            # Get public key
            pub_key = bip32_child_key.PublicKey()
            
            # Calculate SegWit address
            return self._pubkey_to_segwit_address(pub_key)
            
        except Exception as e:
            logger.error(f"Failed to derive SegWit address from mnemonic: {e}")
            return None
    
    def derive_addresses(self, mnemonic: str, passphrase: str = "", 
                        num_addresses: int = 1, address_type: str = "legacy") -> List[str]:
        """
        Derive multiple Bitcoin addresses from mnemonic
        
        Args:
            mnemonic: Mnemonic phrase
            passphrase: Optional passphrase
            num_addresses: Number of addresses to generate
            address_type: 'legacy' or 'segwit'
        
        Returns:
            List of Bitcoin addresses
        """
        addresses = []
        
        for i in range(num_addresses):
            if address_type == "legacy":
                address = self.derive_legacy_address(mnemonic, passphrase, index=i)
            elif address_type == "segwit":
                address = self.derive_segwit_address(mnemonic, passphrase, index=i)
            else:
                logger.error(f"Unknown address type: {address_type}")
                continue
            
            if address:
                addresses.append(address)
        
        return addresses
    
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
    
    def _pubkey_to_segwit_address(self, pubkey: bytes) -> str:
        """Convert public key to native SegWit address (P2WPKH)"""
        # For native SegWit, we use Bech32 encoding
        # This is a simplified version - in production, use proper Bech32 implementation
        
        # SHA256 of public key for P2WPKH
        sha256_hash = hashlib.sha256(pubkey).digest()
        
        # This is a placeholder - proper SegWit address derivation
        # requires Bech32 encoding which is complex to implement from scratch
        # For production use, consider using libraries like segwit_addr
        
        logger.warning("SegWit address derivation requires Bech32 implementation")
        return None
    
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
    
    def generate_batch(self, count: int, strength: int = 128) -> List[str]:
        """
        Generate multiple mnemonic phrases
        
        Args:
            count: Number of mnemonics to generate
            strength: Entropy strength for each mnemonic
        
        Returns:
            List of mnemonic phrases
        """
        mnemonics = []
        
        for _ in range(count):
            try:
                mnemonic = self.generate_mnemonic(strength)
                mnemonics.append(mnemonic)
            except Exception as e:
                logger.error(f"Failed to generate mnemonic: {e}")
                continue
        
        logger.info(f"Generated {len(mnemonics)} mnemonic phrases")
        return mnemonics
    
    def validate_batch(self, mnemonics: List[str]) -> List[str]:
        """
        Validate multiple mnemonic phrases
        
        Args:
            mnemonics: List of mnemonic phrases to validate
        
        Returns:
            List of valid mnemonic phrases
        """
        valid_mnemonics = []
        
        for mnemonic in mnemonics:
            if self.validate_mnemonic(mnemonic):
                valid_mnemonics.append(mnemonic)
            else:
                logger.warning(f"Invalid mnemonic skipped: {mnemonic}")
        
        logger.info(f"Validated {len(valid_mnemonics)}/{len(mnemonics)} mnemonics")
        return valid_mnemonics