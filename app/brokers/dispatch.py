from . import mexc_client, weex_client

_CLIENTS = {
    'MEXC': mexc_client,
    'WEEX': weex_client,
}


class BrokerNotSupported(ValueError):
    pass


def get_account_balance(broker: str, api_key: str, secret_key: str, passphrase: str | None = None) -> dict:
    client = _CLIENTS.get(broker)
    if not client:
        raise BrokerNotSupported(broker)
    return client.get_account_balance(api_key, secret_key, passphrase)


def get_symbol_price(broker: str, symbol: str) -> dict:
    """Public last-price lookup — no credentials involved. See each
    client's get_symbol_price() docstring for the endpoint used."""
    client = _CLIENTS.get(broker)
    if not client:
        raise BrokerNotSupported(broker)
    return client.get_symbol_price(symbol)
