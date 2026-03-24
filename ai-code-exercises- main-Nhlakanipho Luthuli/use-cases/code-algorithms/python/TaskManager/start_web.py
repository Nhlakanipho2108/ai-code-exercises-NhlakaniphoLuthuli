#!/usr/bin/env python3
"""
Launcher script for Task Manager Web Interface
"""

import sys
import os

# Add current directory to path so we can import local modules
sys.path.insert(0, os.path.dirname(__file__))

from web import run_server

if __name__ == '__main__':
    print("Starting Task Manager Web Interface...")
    print("Make sure you have Python 3.11 or higher installed.")
    print("Open http://localhost:8000 in your browser after the server starts.")
    print()

    try:
        run_server()
    except KeyboardInterrupt:
        print("\nServer stopped by user.")
    except Exception as e:
        print(f"Error starting server: {e}")
        print("Make sure all required files are present and Python dependencies are met.")</content>
<parameter name="filePath">c:\Users\Andile\Downloads\ai-code-exercises-main (1)\ai-code-exercises-main\use-cases\code-algorithms\python\TaskManager\start_web.py