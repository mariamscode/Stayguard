# stayguard/config.py
import os
from dotenv import load_dotenv

load_dotenv()

XAI_API_KEY = os.getenv("XAI_API_KEY")
APIFY_TOKEN = os.getenv("APIFY_TOKEN")
OLOSTEP_API_KEY = os.getenv("OLOSTEP_API_KEY")
MODE = os.getenv("STAYGUARD_MODE", "live")  # live | replay
MAX_STEPS = 12
USER_AGENT = "StayGuard-Hackathon/0.1 (team contact)"
