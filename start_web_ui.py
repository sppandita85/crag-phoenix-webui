#!/usr/bin/env python3
"""
Startup script for CRAG Web UI
"""

import sys
import os

# Add the current directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from web_ui.app import CRAGWebUI

if __name__ == "__main__":
    print("🚀 Starting CRAG Web UI...")
    print("📱 Web interface will be available at: http://localhost:8081")
    print("🔌 Press Ctrl+C to stop the server")
    print("-" * 50)
    
    try:
        web_ui = CRAGWebUI()
        web_ui.run(host="0.0.0.0", port=8081)
    except KeyboardInterrupt:
        print("\n🛑 Web UI stopped by user")
    except Exception as e:
        print(f"❌ Error starting Web UI: {e}")
        sys.exit(1)
