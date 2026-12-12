#!/bin/bash
set -e
echo "=== ClinifyBot VPS Auto-Installer ==="
read -p "Enter Telegram BOT_TOKEN (from @BotFather): " BOT_TOKEN
read -p "Enter OWNER_CHAT_ID (from @userinfobot): " OWNER_CHAT_ID
read -p "Enter CLINIC_NAME: " CLINIC_NAME

mkdir -p ~/clinifybot
curl -sSL https://raw.githubusercontent.com/rohit0mg/clinifybot-india/main/bot.py -o ~/clinifybot/bot.py
chmod +x ~/clinifybot/bot.py

cat << ENV > ~/clinifybot/.env
BOT_TOKEN=$BOT_TOKEN
OWNER_CHAT_ID=$OWNER_CHAT_ID
CLINIC_NAME=$CLINIC_NAME
ENV

nohup bash -c 'set -a; source ~/clinifybot/.env; set +a; python3 ~/clinifybot/bot.py' > ~/clinifybot/bot.log 2>&1 &
echo "ClinifyBot is now running 24/7 in the background! Logs: ~/clinifybot/bot.log"