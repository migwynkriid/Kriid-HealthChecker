# Kriid Health Checker Discord Bot

A fully configurable Discord bot that monitors user online status and sends alerts when monitored users go offline.

## Features

- 🔍 **User Monitoring**: Continuously monitors specified Discord users' online status
- 📨 **Direct Message Alerts**: Sends DM alerts to configured recipients when users go offline
- ⏰ **Cooldown System**: Prevents spam by implementing a 1-hour cooldown between alerts
- 🎨 **Rich Embeds**: Beautiful Discord embed messages for alerts
- ⚙️ **Fully Configurable**: JSON-based configuration for easy management
- 🔒 **Secure**: Uses environment variables for sensitive data
- 📊 **Manual Commands**: Bot commands for manual status checks and monitoring

## Setup Instructions

### 1. Prerequisites

- Python 3.8 or higher
- A Discord bot token (see [Discord Developer Portal](https://discord.com/developers/applications))

### 2. Installation

1. Clone or download this repository
2. Install required dependencies:
   ```bash
   pip install -r requirements.txt
   ```

### 3. Discord Bot Setup

1. Go to the [Discord Developer Portal](https://discord.com/developers/applications)
2. Create a new application and bot
3. Copy the bot token
4. Enable the following bot permissions:
   - Send Messages
   - Use Slash Commands
   - Read Message History
   - View Channels
   - Send Messages in Threads

5. Enable the following privileged gateway intents:
   - Presence Intent
   - Server Members Intent
   - Message Content Intent

### 4. Configuration

#### 4.1 Bot Settings

Edit `config.json` to configure monitoring intervals:

```json
{
  "monitoring": {
    "check_interval_minutes": 5,
    "alert_cooldown_hours": 1
  }
}
```

- `check_interval_minutes`: How often to check user status (default: 5 minutes)
- `alert_cooldown_hours`: How long to wait before sending another alert for the same offline users (default: 1 hour)

#### 4.2 Environment Variables

Edit the `.env` file and replace `YOUR_DISCORD_BOT_TOKEN_HERE` with your actual bot token:

```env
DISCORD_TOKEN=your_actual_bot_token_here
```

#### 4.3 Users Configuration

Edit `users.json` to specify which Discord users to monitor:

```json
{
  "users": [
    "123456789012345678",
    "987654321098765432"
  ]
}
```

**How to get Discord User IDs:**
1. Enable Developer Mode in Discord (User Settings > Advanced > Developer Mode)
2. Right-click on a user and select "Copy User ID"

#### 4.4 Alert Recipients Configuration

Edit `alert.json` to specify who should receive alerts:

```json
{
  "alert_users": [
    "111222333444555666",
    "777888999000111222"
  ]
}
```

### 5. Running the Bot

```bash
python bot.py
```

The bot will:
- Connect to Discord
- Start monitoring users every 5 minutes
- Send alerts when monitored users go offline
- Respect the 1-hour cooldown period

## Bot Commands

The bot includes several commands for manual control (only available to users listed in `alert.json`):

- `!check` - Manually trigger a user status check
- `!status` - Show bot status and configuration information

## How It Works

1. **Monitoring Loop**: The bot checks user status every 5 minutes
2. **Status Detection**: Checks if monitored users are online across all mutual servers
3. **Alert Generation**: Creates rich embed messages when users are detected as offline
4. **Cooldown Management**: Prevents duplicate alerts for the same offline users within 1 hour
5. **Direct Messaging**: Sends alerts via DM to all configured alert recipients

## Alert Features

- **Rich Embeds**: Beautiful Discord embed messages with timestamps
- **User Information**: Shows offline user names, usernames, and IDs
- **Batch Alerts**: Groups multiple offline users into a single alert
- **Cooldown Indicator**: Informs recipients about the 1-hour cooldown period

## Troubleshooting

### Common Issues

1. **Bot not detecting users**: 
   - Ensure the bot shares at least one server with the monitored users
   - Check that Presence Intent is enabled

2. **Cannot send DMs**:
   - Users must allow DMs from server members
   - Check that alert recipient IDs are correct

3. **Bot not starting**:
   - Verify the Discord token in `.env` file
   - Check that all required permissions are granted

### Logs

The bot provides detailed logging information to help with troubleshooting:
- Connection status
- Configuration file validation
- User status check results
- Alert sending status
- Error messages

## File Structure

```
Kriid-HealthChecker/
├── bot.py              # Main bot script
├── config.json         # Bot configuration (intervals and settings)
├── users.json          # Users to monitor configuration
├── alert.json          # Alert recipients configuration
├── .env               # Environment variables (Discord token)
├── requirements.txt   # Python dependencies
└── README.md         # This file
```

## Security Notes

- Never share your Discord bot token
- Keep the `.env` file secure and don't commit it to version control
- The `.gitignore` file should include `.env` to prevent accidental commits

## License

This project is licensed under the terms specified in the LICENSE file.

## Support

If you encounter any issues or need help setting up the bot, please check the troubleshooting section above or review the logs for error messages.