import requests
import csv
from datetime import datetime, timezone
from pathlib import Path
import sys


def collect():
    try:
        r = requests.get(
            'https://futures.kraken.com/derivatives/api/v3/tickers',
            timeout=10
        )
        data = r.json()
        for ticker in data.get('tickers', []):
            if ticker['symbol'] == 'PI_XBTUSD':
                csv_path = Path('data/oi_funding_history.csv')
                write_header = not csv_path.exists()
                with open(csv_path, 'a', newline='') as f:
                    writer = csv.writer(f)
                    if write_header:
                        writer.writerow([
                            'timestamp_utc',
                            'open_interest',
                            'funding_rate',
                            'mark_price',
                            'last_price'
                        ])
                    writer.writerow([
                        datetime.now(timezone.utc).isoformat(),
                        ticker.get('openInterest', ''),
                        ticker.get('fundingRate', ''),
                        ticker.get('markPrice', ''),
                        ticker.get('last', '')
                    ])
                print(f"OI collected: {datetime.now(timezone.utc).isoformat()}")
                return True
    except Exception as e:
        print(f"OI collection error: {e}", file=sys.stderr)
        return False


if __name__ == '__main__':
    collect()
