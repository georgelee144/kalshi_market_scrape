import time
import requests
import pendulum
import pandas as pd
from kalshi_secrets_helper import sign_pss_text, read_key_file, load_private_key

API_KEY_FILE_PATH = "api_key.txt"
RSA_KEY_FILE_PATH = "rsa_key.txt"


def create_headers(url):
    timestamp = str(int(time.time() * 1000))
    string_to_sign = f"{timestamp}get{url}"
    api_key = read_key_file(API_KEY_FILE_PATH)
    decoded_rsa_key = load_private_key(read_key_file(RSA_KEY_FILE_PATH))

    return {
        "KALSHI-ACCESS-KEY": api_key,
        "KALSHI-ACCESS-TIMESTAMP": timestamp,
        "KALSHI-ACCESS-SIGNATURE": sign_pss_text(decoded_rsa_key, string_to_sign),
        "Content-Type": "application/json",
    }


def make_request(**kwargs):
    url = "https://api.elections.kalshi.com/trade-api/v2/markets"
    query_params = {k: v for k, v in kwargs.items()}
    headers = create_headers(url=url)
    response = requests.get(url, headers=headers, params=query_params)
    if response.ok:
        return response.json()
    else:
        return {}


def get_all_kalshi_markets():
    all_market_data = []
    cursor = None
    while True:
        data = make_request(
            limit=1000,
            cursor=cursor,
            status="open",
            max_close_ts=int(pendulum.today().add(months=1).timestamp()),
            min_close_ts=int(pendulum.today().add(weeks=1).timestamp()),
        )
        cursor = data.get("cursor", None)
        markets = data.get("markets", [])
        all_market_data.extend(
            [
                m
                for m in markets
                if m["volume"] > 1000 and m["no_ask"] != 100 and m["yes_ask"] != 100
            ]
        )

        if not cursor or len(markets) == 0:
            break

    return all_market_data


def make_csv(all_market_data):
    df = pd.DataFrame(all_market_data)

    df.to_csv(
        f"kalishi_current_market_{pendulum.today().to_datetime_string().replace(':', '-')}.csv",
        index=False,
    )

    return


def main():
    all_market_data = get_all_kalshi_markets()
    make_csv(all_market_data=all_market_data)
    return


if __name__ == "__main__":
    main()
