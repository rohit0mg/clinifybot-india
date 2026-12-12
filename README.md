# ClinifyBot - Clinic Appointment & Lead Capture System

Zero-investment, production-ready appointment bot for Dental and Skin Aesthetic clinics.

## Quick Setup on Linux VPS (3 Commands)

1. Get a free bot token from `@BotFather` on Telegram and your chat ID from `@userinfobot`.
2. Run the bot:
```bash
export BOT_TOKEN="your_bot_token_here"
export OWNER_CHAT_ID="your_chat_id_here"
export CLINIC_NAME="Your Clinic Name"
python3 bot.py
```
3. To keep it running 24/7 on your VPS:
```bash
nohup python3 bot.py > bot.log 2>&1 &
```