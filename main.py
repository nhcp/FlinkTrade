# ─────────────────────────────────────────────
#  main.py  —  Flask app entry point
#  Run this to start the web dashboard
# ─────────────────────────────────────────────

import os
from app import create_app

app = create_app()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    debug = os.environ.get("FLASK_ENV") != "production"
    print("=" * 50)
    print(f"  FlinkTrade Dashboard — port {port}")
    print("=" * 50)
    app.run(debug=debug, host="0.0.0.0", port=port)
