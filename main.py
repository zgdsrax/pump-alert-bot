#!/usr/bin/env python3
"""
Pump Alert Bot - Main Entry Point

Usage:
    python main.py                    # Start bot with scheduler
    python main.py --once             # Run single scan and exit
    python main.py --interval 30      # Scan every 30 minutes
"""

from src.bot import PumpAlertBot

if __name__ == "__main__":
    PumpAlertBot()