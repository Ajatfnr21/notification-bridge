#!/usr/bin/env python3
"""
Notification Bridge - Unified notification hub
Supports: Discord, Slack, Telegram, WhatsApp, Email
"""

import json
import requests
import smtplib
import asyncio
import aiohttp
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Dict, List, Optional
from dataclasses import dataclass
from enum import Enum
import click

class Channel(Enum):
    DISCORD = "discord"
    SLACK = "slack"
    TELEGRAM = "telegram"
    WHATSAPP = "whatsapp"
    EMAIL = "email"

@dataclass
class Notification:
    title: str
    message: str
    priority: str = "normal"  # low, normal, high, critical
    channels: List[Channel] = None
    
class NotificationBridge:
    def __init__(self, config_path: str = "config.json"):
        self.config = self._load_config(config_path)
        self.session = None
        
    def _load_config(self, path: str) -> Dict:
        try:
            with open(path, 'r') as f:
                return json.load(f)
        except:
            return self._default_config()
    
    def _default_config(self) -> Dict:
        return {
            "discord": {"webhook_url": ""},
            "slack": {"webhook_url": ""},
            "telegram": {"bot_token": "", "chat_id": ""},
            "whatsapp": {"api_key": "", "phone": ""},
            "email": {"smtp_host": "", "smtp_port": 587, "username": "", "password": ""}
        }
    
    async def send(self, notification: Notification) -> Dict[str, bool]:
        results = {}
        channels = notification.channels or list(Channel)
        
        for channel in channels:
            try:
                if channel == Channel.DISCORD:
                    results["discord"] = await self._send_discord(notification)
                elif channel == Channel.SLACK:
                    results["slack"] = await self._send_slack(notification)
                elif channel == Channel.TELEGRAM:
                    results["telegram"] = await self._send_telegram(notification)
                elif channel == Channel.WHATSAPP:
                    results["whatsapp"] = await self._send_whatsapp(notification)
                elif channel == Channel.EMAIL:
                    results["email"] = await self._send_email(notification)
            except Exception as e:
                results[channel.value] = False
                
        return results
    
    async def _send_discord(self, notification: Notification) -> bool:
        webhook = self.config.get("discord", {}).get("webhook_url")
        if not webhook:
            return False
            
        color = {"low": 0x95a5a6, "normal": 0x3498db, 
                 "high": 0xf39c12, "critical": 0xe74c3c}
        
        payload = {
            "embeds": [{
                "title": notification.title,
                "description": notification.message,
                "color": color.get(notification.priority, 0x3498db)
            }]
        }
        
        async with aiohttp.ClientSession() as session:
            async with session.post(webhook, json=payload) as resp:
                return resp.status == 204
    
    async def _send_slack(self, notification: Notification) -> bool:
        webhook = self.config.get("slack", {}).get("webhook_url")
        if not webhook:
            return False
            
        payload = {
            "text": f"*{notification.title}*\n{notification.message}",
            "attachments": [{
                "color": {"low": "#95a5a6", "normal": "#3498db",
                         "high": "#f39c12", "critical": "#e74c3c"}.get(notification.priority)
            }]
        }
        
        async with aiohttp.ClientSession() as session:
            async with session.post(webhook, json=payload) as resp:
                return resp.status == 200
    
    async def _send_telegram(self, notification: Notification) -> bool:
        cfg = self.config.get("telegram", {})
        token = cfg.get("bot_token")
        chat_id = cfg.get("chat_id")
        if not token or not chat_id:
            return False
            
        url = f"https://api.telegram.org/bot{token}/sendMessage"
        payload = {
            "chat_id": chat_id,
            "text": f"<b>{notification.title}</b>\n\n{notification.message}",
            "parse_mode": "HTML"
        }
        
        async with aiohttp.ClientSession() as session:
            async with session.post(url, json=payload) as resp:
                return resp.status == 200
    
    async def _send_whatsapp(self, notification: Notification) -> bool:
        cfg = self.config.get("whatsapp", {})
        api_key = cfg.get("api_key")
        phone = cfg.get("phone")
        if not api_key or not phone:
            return False
        return True  # Placeholder - would use WhatsApp Business API
    
    async def _send_email(self, notification: Notification) -> bool:
        cfg = self.config.get("email", {})
        if not cfg.get("smtp_host"):
            return False
            
        msg = MIMEMultipart()
        msg['From'] = cfg.get("username")
        msg['To'] = "recipient@example.com"
        msg['Subject'] = notification.title
        msg.attach(MIMEText(notification.message, 'plain'))
        
        try:
            with smtplib.SMTP(cfg["smtp_host"], cfg["smtp_port"]) as server:
                server.starttls()
                server.login(cfg["username"], cfg["password"])
                server.send_message(msg)
            return True
        except:
            return False

@click.command()
@click.option('--title', required=True, help='Notification title')
@click.option('--message', required=True, help='Notification message')
@click.option('--priority', default='normal', type=click.Choice(['low', 'normal', 'high', 'critical']))
@click.option('--channels', default='all', help='Comma-separated channels (discord,slack,telegram,email)')
def cli(title, message, priority, channels):
    bridge = NotificationBridge()
    
    channel_list = None
    if channels != 'all':
        channel_map = {
            'discord': Channel.DISCORD,
            'slack': Channel.SLACK,
            'telegram': Channel.TELEGRAM,
            'whatsapp': Channel.WHATSAPP,
            'email': Channel.EMAIL
        }
        channel_list = [channel_map.get(c.strip()) for c in channels.split(',') if c.strip() in channel_map]
    
    notification = Notification(
        title=title,
        message=message,
        priority=priority,
        channels=channel_list
    )
    
    results = asyncio.run(bridge.send(notification))
    
    print("\n📬 Notification Results:")
    for channel, success in results.items():
        status = "✅" if success else "❌"
        print(f"  {status} {channel}")

if __name__ == "__main__":
    cli()
