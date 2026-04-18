# Notification Bridge

Unified notification hub supporting Discord, Slack, Telegram, WhatsApp, and Email.

## Features
- Multi-channel notifications
- Priority levels (low, normal, high, critical)
- Async sending for performance
- CLI interface
- Configurable per-channel

## Usage

```bash
# Install dependencies
pip install -r requirements.txt

# Configure
Edit config.json with your API credentials

# Send notification
python main.py --title "Alert" --message "Server down" --priority critical --channels discord,slack
```
