# Battosai Improved - Bitcoin Wallet Scanner

⚠️ **IMPORTANT DISCLAIMER**: This tool is for educational and research purposes only. Do not use for malicious purposes or without proper authorization. Always comply with local laws and regulations.

## Overview

Battosai Improved is a refactored and enhanced version of the original Battosai Bitcoin wallet scanner. This version addresses security vulnerabilities, improves code quality, and adds proper error handling and configuration management.

## Features

- ✅ **Security**: No hardcoded secrets, proper configuration management
- ✅ **Clean Code**: No obfuscation, fully readable and documented code
- ✅ **Error Handling**: Comprehensive error handling and recovery
- ✅ **Rate Limiting**: Respects API rate limits to avoid bans
- ✅ **Logging**: Proper logging for debugging and monitoring
- ✅ **Configuration**: Environment-based configuration
- ✅ **Multiple APIs**: Support for multiple blockchain APIs
- ✅ **Progress Tracking**: Real-time progress indicators

## Installation

### Prerequisites

- Python 3.8 or higher
- pip package manager

### Setup

1. Clone the repository:
```bash
git clone <repository-url>
cd Battosai_Improved
```

2. Create a virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Create a `.env` file for configuration:
```bash
cp .env.example .env
```

5. Configure your settings in `.env` (see Configuration section)

## Configuration

Create a `.env` file in the project root:

```env
# API Configuration
BLOCKCHAIN_API=blockchain.info
API_TIMEOUT=30
MAX_RETRIES=3
RATE_LIMIT_DELAY=1

# Telegram Notifications (optional)
TELEGRAM_BOT_TOKEN=your_bot_token_here
TELEGRAM_CHAT_ID=your_chat_id_here

# Application Settings
BATCH_SIZE=100
MAX_PHRASES=1000
BALANCE_THRESHOLD=0
LOG_LEVEL=INFO
```

### Getting API Keys

1. **Blockchain API**: 
   - blockchain.info (free tier available)
   - blockcypher.com (free tier available)
   - blockstream.info (no API key required)

2. **Telegram Bot** (optional):
   - Message @BotFather on Telegram to create a bot
   - Get your bot token and chat ID

## Usage

### Basic Usage

```bash
python main.py
```

### Command Line Options

```bash
python main.py --help
```

Options:
- `--batch-size`: Number of mnemonics to generate per batch (default: 100)
- `--max-phrases`: Maximum number of phrases to check (default: 1000)
- `--balance-threshold`: Minimum balance to consider a wallet as found (default: 0)
- `--output-dir`: Directory to save results (default: ./results)
- `--no-telegram`: Disable Telegram notifications

### Examples

```bash
# Basic scan
python main.py

# Scan with custom batch size
python main.py --batch-size 50 --max-phrases 500

# Scan for wallets with balance > 0.001 BTC
python main.py --balance-threshold 0.001

# Scan without Telegram notifications
python main.py --no-telegram
```

## How It Works

1. **Mnemonic Generation**: Generates cryptographically secure 12-word mnemonic phrases using the BIP39 standard
2. **Address Derivation**: Converts mnemonics to Bitcoin addresses using BIP32/BIP44 derivation paths
3. **Balance Checking**: Queries blockchain APIs to check address balances
4. **Results**: Saves found wallets with balances to results files

## File Structure

```
Battosai_Improved/
├── main.py              # Main application
├── wallet_generator.py  # Mnemonic and address generation
├── balance_checker.py   # API integration for balance checking
├── config.py           # Configuration management
├── utils.py            # Utility functions
├── requirements.txt    # Python dependencies
├── .env.example        # Configuration template
└── README.md           # This file
```

## API Integration

The tool supports multiple blockchain APIs for redundancy:

1. **blockchain.info**: Primary API for balance checking
2. **blockcypher.com**: Backup API option
3. **blockstream.info**: Additional backup option

## Security Features

- No hardcoded API keys or secrets
- Environment-based configuration
- Secure random number generation
- Input validation and sanitization
- Rate limiting to avoid API bans

## Performance Optimizations

- Batch processing for efficiency
- Asynchronous API calls (where supported)
- Memory-efficient processing
- Progress tracking and status updates

## Error Handling

- Comprehensive try-catch blocks
- Automatic retry with exponential backoff
- Graceful degradation when APIs fail
- Detailed logging for debugging

## Output Files

The tool creates several output files in the `results/` directory:

- `found_wallets.txt`: Wallets with non-zero balances
- `all_addresses.txt`: All generated addresses
- `mnemonics.txt`: All generated mnemonic phrases
- `log.txt`: Detailed execution log

## Troubleshooting

### Common Issues

1. **API Timeouts**: Increase `API_TIMEOUT` in `.env`
2. **Rate Limiting**: Increase `RATE_LIMIT_DELAY` in `.env`
3. **Memory Issues**: Reduce `BATCH_SIZE` in `.env`

### Debug Mode

Enable debug logging:
```bash
LOG_LEVEL=DEBUG python main.py
```

## Legal Notice

This tool is provided for educational purposes only. Users are responsible for ensuring compliance with applicable laws and regulations. The authors assume no responsibility for misuse of this software.

## Contributing

Contributions are welcome! Please:

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Acknowledgments

- Bitcoin BIP39 and BIP44 standards
- blockchain.info API
- Python mnemonic library
- Colorama for terminal colors

---

**⚠️ Remember**: Always use this tool responsibly and in compliance with local laws and regulations.