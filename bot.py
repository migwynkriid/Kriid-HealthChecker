import discord
from discord.ext import commands, tasks
import json
import os
import asyncio
from datetime import datetime, timedelta
from dotenv import load_dotenv
import logging

# Load environment variables
load_dotenv()

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class HealthCheckerBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.presences = True
        intents.members = True
        intents.message_content = True
        
        super().__init__(command_prefix='!', intents=intents)
        
        # Store last alert times to implement cooldown
        self.last_alerts = {}
        
        # Configuration files
        self.users_config_file = 'users.json'
        self.alerts_config_file = 'alert.json'
        self.config_file = 'config.json'
        
        # Load configuration and set intervals
        self.load_bot_config()
        
    def load_bot_config(self):
        """Load bot configuration from config.json"""
        config = self.load_config(self.config_file)
        monitoring_config = config.get('monitoring', {})
        
        # Set default values if not found in config
        self.check_interval_minutes = monitoring_config.get('check_interval_minutes', 5)
        self.alert_cooldown_hours = monitoring_config.get('alert_cooldown_hours', 1)
        self.alert_cooldown = timedelta(hours=self.alert_cooldown_hours)
        
        logger.info(f"Configuration loaded: Check interval: {self.check_interval_minutes} minutes, Alert cooldown: {self.alert_cooldown_hours} hours")
        
    def start_monitoring_task(self):
        """Start the monitoring task with configured interval"""
        # Create the task with the configured interval
        self.monitor_users_task = tasks.loop(minutes=self.check_interval_minutes)(self.monitor_users)
        
        # Add before_loop functionality
        @self.monitor_users_task.before_loop
        async def before_monitor_users():
            await self.wait_until_ready()
            logger.info("Starting user monitoring...")
        
    async def setup_hook(self):
        """Called when the bot is starting up"""
        logger.info("Bot is starting up...")
        # Start the monitoring task with configured interval
        self.start_monitoring_task()
        self.monitor_users_task.start()
        
    def load_config(self, filename):
        """Load configuration from JSON file"""
        try:
            with open(filename, 'r') as f:
                return json.load(f)
        except FileNotFoundError:
            logger.error(f"Configuration file {filename} not found!")
            return {}
        except json.JSONDecodeError:
            logger.error(f"Invalid JSON in {filename}!")
            return {}
    
    async def on_ready(self):
        """Called when the bot has successfully connected to Discord"""
        logger.info(f'{self.user} has connected to Discord!')
        logger.info(f'Bot is in {len(self.guilds)} guilds')
        
        # Verify configuration files exist
        if not os.path.exists(self.users_config_file):
            logger.warning(f"{self.users_config_file} not found. Please create it.")
        if not os.path.exists(self.alerts_config_file):
            logger.warning(f"{self.alerts_config_file} not found. Please create it.")
    
    async def monitor_users(self):
        """Monitor users and send alerts if they're offline"""
        try:
            # Load configurations
            users_config = self.load_config(self.users_config_file)
            alerts_config = self.load_config(self.alerts_config_file)
            
            if not users_config or not alerts_config:
                logger.warning("Configuration files are empty or missing. Skipping monitoring cycle.")
                return
            
            # Get users to monitor
            users_to_monitor = users_config.get('users', [])
            alert_recipients = alerts_config.get('alert_users', [])
            
            if not users_to_monitor or not alert_recipients:
                logger.warning("No users to monitor or no alert recipients configured.")
                return
            
            offline_users = []
            
            # Check each user's status
            for user_id in users_to_monitor:
                try:
                    user = self.get_user(int(user_id))
                    if user is None:
                        # Try to fetch user if not in cache
                        user = await self.fetch_user(int(user_id))
                    
                    if user:
                        # Check if user is offline/invisible
                        member_found = False
                        is_online = False
                        
                        # Check across all guilds the bot is in
                        for guild in self.guilds:
                            member = guild.get_member(int(user_id))
                            if member:
                                member_found = True
                                if member.status != discord.Status.offline:
                                    is_online = True
                                    break
                        
                        if member_found and not is_online:
                            offline_users.append({
                                'id': user_id,
                                'name': user.display_name,
                                'username': str(user)
                            })
                        elif not member_found:
                            logger.warning(f"User {user_id} not found in any mutual guilds")
                    else:
                        logger.warning(f"Could not fetch user {user_id}")
                        
                except Exception as e:
                    logger.error(f"Error checking user {user_id}: {e}")
            
            # Send alerts if there are offline users
            if offline_users:
                await self.send_alerts(offline_users, alert_recipients)
            else:
                logger.info("All monitored users are online")
                
        except Exception as e:
            logger.error(f"Error in monitor_users: {e}")
    
    async def send_alerts(self, offline_users, alert_recipients):
        """Send alert messages to configured recipients"""
        current_time = datetime.now()
        
        # Create a key for this alert (based on offline users)
        offline_user_ids = sorted([user['id'] for user in offline_users])
        alert_key = ','.join(offline_user_ids)
        
        # Check if we've already sent an alert for these users within the cooldown period
        if alert_key in self.last_alerts:
            time_since_last_alert = current_time - self.last_alerts[alert_key]
            if time_since_last_alert < self.alert_cooldown:
                logger.info(f"Alert cooldown active. Last alert was {time_since_last_alert} ago.")
                return
        
        # Create embed message
        embed = discord.Embed(
            title="🔴 User Status Alert",
            description="The following monitored users are currently offline:",
            color=discord.Color.red(),
            timestamp=current_time
        )
        
        # Add offline users to embed
        if len(offline_users) == 1:
            user = offline_users[0]
            embed.add_field(
                name="Offline User",
                value=f"**{user['name']}** ({user['username']})\nID: `{user['id']}`",
                inline=False
            )
        else:
            user_list = []
            for user in offline_users:
                user_list.append(f"• **{user['name']}** ({user['username']}) - ID: `{user['id']}`")
            
            embed.add_field(
                name=f"Offline Users ({len(offline_users)})",
                value="\n".join(user_list),
                inline=False
            )
        
        embed.add_field(
            name="ℹ️ Information",
            value="This alert will not be sent again for 1 hour unless the status changes.",
            inline=False
        )
        
        embed.set_footer(text="Kriid Health Checker Bot")
        
        # Send alerts to all configured recipients
        alerts_sent = 0
        for recipient_id in alert_recipients:
            try:
                user = await self.fetch_user(int(recipient_id))
                if user:
                    await user.send(embed=embed)
                    alerts_sent += 1
                    logger.info(f"Alert sent to {user.display_name} ({user.id})")
                else:
                    logger.warning(f"Could not find user {recipient_id} to send alert")
            except discord.Forbidden:
                logger.error(f"Cannot send DM to user {recipient_id} (DMs disabled or blocked)")
            except Exception as e:
                logger.error(f"Error sending alert to {recipient_id}: {e}")
        
        if alerts_sent > 0:
            # Update last alert time
            self.last_alerts[alert_key] = current_time
            logger.info(f"Sent {alerts_sent} alerts for {len(offline_users)} offline users")
        else:
            logger.error("Failed to send any alerts")
    


# Bot commands for manual control
@commands.command(name='check')
async def manual_check(ctx):
    """Manually trigger a user status check"""
    if ctx.author.id in [int(uid) for uid in ctx.bot.load_config(ctx.bot.alerts_config_file).get('alert_users', [])]:
        await ctx.send("🔍 Manually triggering user status check...")
        await ctx.bot.monitor_users()
        await ctx.send("✅ Status check completed!")
    else:
        await ctx.send("❌ You don't have permission to use this command.")

@commands.command(name='status')
async def bot_status(ctx):
    """Show bot status and configuration info"""
    if ctx.author.id in [int(uid) for uid in ctx.bot.load_config(ctx.bot.alerts_config_file).get('alert_users', [])]:
        users_config = ctx.bot.load_config(ctx.bot.users_config_file)
        alerts_config = ctx.bot.load_config(ctx.bot.alerts_config_file)
        
        embed = discord.Embed(
            title="🤖 Bot Status",
            color=discord.Color.blue(),
            timestamp=datetime.now()
        )
        
        embed.add_field(
            name="Monitored Users",
            value=str(len(users_config.get('users', []))),
            inline=True
        )
        
        embed.add_field(
            name="Alert Recipients",
            value=str(len(alerts_config.get('alert_users', []))),
            inline=True
        )
        
        embed.add_field(
            name="Monitoring Active",
            value="✅ Yes" if hasattr(ctx.bot, 'monitor_users_task') and ctx.bot.monitor_users_task.is_running() else "❌ No",
            inline=True
        )
        
        embed.add_field(
            name="Active Cooldowns",
            value=str(len(ctx.bot.last_alerts)),
            inline=True
        )
        
        embed.add_field(
            name="Check Interval",
            value=f"{ctx.bot.check_interval_minutes} minutes",
            inline=True
        )
        
        embed.add_field(
            name="Alert Cooldown",
            value=f"{ctx.bot.alert_cooldown_hours} hours",
            inline=True
        )
        
        await ctx.send(embed=embed)
    else:
        await ctx.send("❌ You don't have permission to use this command.")

# Create bot instance
bot = HealthCheckerBot()

# Add commands to bot
bot.add_command(manual_check)
bot.add_command(bot_status)

if __name__ == "__main__":
    # Get Discord token from environment
    token = os.getenv('DISCORD_TOKEN')
    
    if not token:
        logger.error("DISCORD_TOKEN not found in environment variables!")
        logger.error("Please create a .env file with your Discord bot token.")
        exit(1)
    
    try:
        bot.run(token)
    except discord.LoginFailure:
        logger.error("Invalid Discord token!")
    except Exception as e:
        logger.error(f"Error starting bot: {e}")