import csv
import json
import shlex
import time
from pathlib import Path
from urllib.parse import urlparse, parse_qs, urlencode

import requests
from requests.exceptions import RequestException, ConnectionError, Timeout, SSLError

# ============================================================
# ARKHAM MULTI MARKET MAKER PARSER — EVM ONLY
# ============================================================
# Как работает:
# 1. Для каждого маркет-мейкера кладёшь отдельный Copy as cURL в curl_files/<entity>.txt
#    Например:
#    curl_files/wintermute.txt
#    curl_files/dwf-labs.txt
#    curl_files/gsr.txt
#
# 2. Скрипт проходит по всем txt-файлам в curl_files.
# 3. Entity берётся из имени файла.
# 4. Solana игнорируется.
# 5. На выходе будут отдельные файлы по каждому MM + общая combined база.
#
# ВАЖНО:
# Файлы в curl_files содержат cookies Arkham. Не выкладывай их на GitHub.
# ============================================================


CURL_DIR = Path("curl_files")
OUTPUT_DIR = Path("arkham_output")
OUTPUT_DIR.mkdir(exist_ok=True)

START_OFFSET = 0
LIMIT = 16
MAX_OFFSET = 10000
PAUSE_SECONDS = 5.0
PAUSE_BETWEEN_ENTITIES_SECONDS = 10
RATE_LIMIT_SLEEP_SECONDS = 90
RATE_LIMIT_RETRIES = 6

EVM_ONLY = True
EVM_CHAINS = {
    "ethereum", "eth", "base", "arbitrum_one", "arbitrum", "optimism",
    "bsc", "bnb", "polygon", "avalanche", "avax", "fantom", "blast",
    "linea", "scroll", "zksync", "zksync_era", "mantle", "metis",
    "gnosis", "celo", "moonbeam", "moonriver", "opbnb", "hyperevm",
    "sei", "berachain"
}

EXCHANGES = {
    "binance": "Binance", "bybit": "Bybit", "okx": "OKX", "okex": "OKX",
    "coinbase": "Coinbase", "kraken": "Kraken", "kucoin": "KuCoin",
    "gate.io": "Gate.io", "gate": "Gate.io", "mexc": "MEXC",
    "bitget": "Bitget", "bitfinex": "Bitfinex", "bitstamp": "Bitstamp",
    "crypto.com": "Crypto.com", "cryptocom": "Crypto.com", "gemini": "Gemini",
    "htx": "HTX", "huobi": "HTX", "upbit": "Upbit", "bithumb": "Bithumb",
    "bitmart": "BitMart", "poloniex": "Poloniex", "bitmex": "BitMEX",
    "deribit": "Deribit", "lbank": "LBank", "bingx": "BingX",
    "phemex": "Phemex", "coinex": "CoinEx", "whitebit": "WhiteBIT",
    "bitkub": "Bitkub", "bitrue": "Bitrue", "bitso": "Bitso",
    "korbit": "Korbit", "coinlist": "CoinList", "woo": "WOO",
    "backpack": "Backpack", "hashkey": "HashKey", "bullish": "Bullish",
    "bitvavo": "Bitvavo", "bitpanda": "Bitpanda", "latoken": "LATOKEN",
    "ascendex": "AscendEX", "bitmax": "AscendEX", "digifinex": "DigiFinex",
    "pionex": "Pionex", "xt.com": "XT.com", "deepcoin": "Deepcoin",
    "toobit": "Toobit", "ourbit": "Ourbit", "zoomex": "Zoomex",
    "blofin": "BloFin"
}

DEX_KEYWORDS = {
    "uniswap", "pancakeswap", "sushiswap", "aerodrome", "velodrome",
    "curve", "balancer", "1inch", "kyber", "camelot", "trader joe",
    "hyperswap", "project x", "okx dex", "dex router", "cow protocol",
    "paraswap", "bancor", "dodo", "maverick", "syncswap", "quickswap"
}

KNOWN_MARKET_MAKERS = {
    "wintermute": "Wintermute",
    "gsr": "GSR",
    "gsr markets": "GSR",
    "jump": "Jump Trading / Jump Crypto",
    "jump trading": "Jump Trading / Jump Crypto",
    "jump crypto": "Jump Trading / Jump Crypto",
    "cumberland": "Cumberland / DRW",
    "drw": "Cumberland / DRW",
    "dwf": "DWF Labs",
    "dwf labs": "DWF Labs",
    "b2c2": "B2C2",
    "flow traders": "Flow Traders",
    "flowdesk": "Flowdesk",
    "keyrock": "Keyrock",
    "amber": "Amber Group",
    "amber group": "Amber Group",
    "falconx": "FalconX",
    "kairon": "Kairon Labs",
    "kairon labs": "Kairon Labs",
    "cls global": "CLS Global",
    "gravity team": "Gravity Team",
    "acheron": "Acheron Trading",
    "acheron trading": "Acheron Trading",
    "portofino": "Portofino Technologies",
    "gotbit": "Gotbit",
    "qcp": "QCP Capital",
    "qcp capital": "QCP Capital",
    "auros": "Auros",
    "caladan": "Caladan",
    "altonomy": "Altonomy",
}

KNOWN_FUNDS = {
    "a16z": "a16z / Andreessen Horowitz",
    "andreessen horowitz": "a16z / Andreessen Horowitz",
    "paradigm": "Paradigm",
    "polychain": "Polychain Capital",
    "multicoin": "Multicoin Capital",
    "dragonfly": "Dragonfly",
    "pantera": "Pantera Capital",
    "delphi": "Delphi Digital",
    "framework": "Framework Ventures",
    "hashed": "Hashed",
    "electric capital": "Electric Capital",
    "coinbase ventures": "Coinbase Ventures",
    "binance labs": "Binance Labs",
    "animoca": "Animoca Brands",
    "cms": "CMS Holdings",
    "cms holdings": "CMS Holdings",
    "alameda": "Alameda Research",
    "alameda research": "Alameda Research",
    "galaxy": "Galaxy Digital",
    "galaxy digital": "Galaxy Digital",
    "blocktower": "BlockTower Capital",
    "standard crypto": "Standard Crypto",
    "variant": "Variant Fund",
    "mechanism": "Mechanism Capital",
    "spartan": "Spartan Group",
    "iosg": "IOSG Ventures",
    "ngc": "NGC Ventures",
    "1kx": "1kx",
    "coinfund": "CoinFund",
    "dcg": "Digital Currency Group",
}


def is_evm_chain(chain):
    return bool(chain) and chain.lower() in EVM_CHAINS


def normalize_exchange_type(exchange, suffix):
    return exchange.lower().replace(".", "").replace(" ", "_").replace("-", "_") + "_" + suffix


def find_known(text, mapping):
    text = text.lower()
    for alias, canonical in sorted(mapping.items(), key=lambda x: len(x[0]), reverse=True):
        if alias in text:
            return canonical
    return None


def detect_wallet_type(label_name=None, entity_name=None, entity_id=None, predicted_name=None):
    text = f"{label_name or ''} {entity_name or ''} {entity_id or ''} {predicted_name or ''}".lower()

    known_mm = find_known(text, KNOWN_MARKET_MAKERS)
    known_fund = find_known(text, KNOWN_FUNDS)

    exchange = None
    for k, v in EXCHANGES.items():
        if k in text:
            exchange = v
            break

    is_dex = any(k in text for k in DEX_KEYWORDS)

    if exchange and "deposit" in text:
        return normalize_exchange_type(exchange, "deposit"), exchange, known_mm, known_fund
    if exchange and "hot" in text:
        return normalize_exchange_type(exchange, "hot_wallet"), exchange, known_mm, known_fund
    if exchange and "cold" in text:
        return normalize_exchange_type(exchange, "cold_wallet"), exchange, known_mm, known_fund
    if "cold" in text:
        return "cold_wallet", exchange, known_mm, known_fund
    if "hot" in text:
        return "hot_wallet", exchange, known_mm, known_fund
    if "deposit" in text:
        return "exchange_deposit", exchange, known_mm, known_fund
    if "market maker" in text:
        return "market_maker_wallet", exchange, known_mm, known_fund
    if known_mm:
        return "known_market_maker", exchange, known_mm, known_fund
    if known_fund:
        return "known_fund", exchange, known_mm, known_fund
    if exchange:
        return "cex_counterparty", exchange, known_mm, known_fund
    if is_dex:
        return "dex_counterparty", None, known_mm, known_fund
    return "unknown", None, known_mm, known_fund


def parse_curl(curl_text):
    curl_text = curl_text.replace("\\\n", " ")
    parts = shlex.split(curl_text)
    url = None
    headers = {}
    cookie = None

    i = 0
    while i < len(parts):
        part = parts[i]
        if part == "curl" and i + 1 < len(parts):
            url = parts[i + 1]
            i += 2
            continue
        if part in ("-H", "--header") and i + 1 < len(parts):
            h = parts[i + 1]
            if ":" in h:
                k, v = h.split(":", 1)
                headers[k.strip()] = v.strip()
            i += 2
            continue
        if part in ("-b", "--cookie") and i + 1 < len(parts):
            cookie = parts[i + 1]
            i += 2
            continue
        i += 1

    if cookie:
        headers["cookie"] = cookie
    if not url:
        raise ValueError("URL not found in cURL.")
    return url, headers


def build_url(original_url, offset):
    parsed = urlparse(original_url)
    query = parse_qs(parsed.query)
    query["limit"] = [str(LIMIT)]
    query["offset"] = [str(offset)]
    return f"{parsed.scheme}://{parsed.netloc}{parsed.path}?{urlencode(query, doseq=True)}"


def fetch_page(url, headers):
    """
    Safe request wrapper.
    Handles:
    - 429 rate limit
    - connection reset WinError 10054
    - timeout / SSL / temporary network errors

    Returns JSON or None.
    """
    for attempt in range(RATE_LIMIT_RETRIES + 1):
        try:
            r = requests.get(url, headers=headers, timeout=45)

            if r.status_code == 429:
                print(f"429 rate limit. Sleep {RATE_LIMIT_SLEEP_SECONDS}s. Attempt {attempt + 1}/{RATE_LIMIT_RETRIES + 1}")
                time.sleep(RATE_LIMIT_SLEEP_SECONDS)
                continue

            if r.status_code != 200:
                print(f"Error {r.status_code}: {r.text[:500]}")
                return None

            try:
                return r.json()
            except Exception:
                print("Not JSON:", r.text[:500])
                return None

        except (ConnectionError, Timeout, SSLError, RequestException) as e:
            wait = min(30 * (attempt + 1), 180)
            print(f"Network error: {type(e).__name__}. Sleep {wait}s and retry. Attempt {attempt + 1}/{RATE_LIMIT_RETRIES + 1}")
            time.sleep(wait)
            continue

    print("Request failed after retries.")
    return None


def save_csv(path, rows):
    rows = list(rows)
    if not rows:
        print(f"No data for {path.name}")
        return
    keys = sorted(set().union(*(r.keys() for r in rows)))
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)


def update_row(store, key, row):
    old = store.get(key)
    if old:
        row["transfers_seen"] = old.get("transfers_seen", 0) + row.get("transfers_seen", 1)
    store[key] = row


def extract(transfers, entity_id):
    mm, special, known, cp, tokens = {}, {}, {}, {}, {}

    for tx in transfers:
        tx_chain = tx.get("chain")
        if EVM_ONLY and not is_evm_chain(tx_chain):
            continue

        tx_hash = tx.get("transactionHash")
        timestamp = tx.get("blockTimestamp")

        token_addr = tx.get("tokenAddress")
        if token_addr:
            key = f"{tx_chain}:{token_addr}".lower()
            old = tokens.get(key, {})
            tokens[key] = {
                "chain": tx_chain,
                "token_address": token_addr,
                "token_symbol": tx.get("tokenSymbol"),
                "token_name": tx.get("tokenName"),
                "transfers_seen": old.get("transfers_seen", 0) + 1,
                "last_seen_time": timestamp,
            }

        for side in ("fromAddress", "toAddress"):
            info = tx.get(side)
            if not info:
                continue

            address = info.get("address")
            chain = info.get("chain")
            if EVM_ONLY and not is_evm_chain(chain):
                continue

            entity = info.get("arkhamEntity") or {}
            label = info.get("arkhamLabel") or {}
            predicted = info.get("predictedEntity") or {}

            current_entity_id = entity.get("id")
            current_entity_name = entity.get("name")
            label_name = label.get("name")
            predicted_name = predicted.get("name")

            wallet_type, exchange, known_mm, known_fund = detect_wallet_type(
                label_name, current_entity_name, current_entity_id, predicted_name
            )

            row = {
                "base_entity": entity_id,
                "chain": chain,
                "address": address,
                "entity_name": current_entity_name or predicted_name,
                "entity_id": current_entity_id or predicted.get("id"),
                "entity_type": entity.get("type") or predicted.get("type"),
                "label": label_name,
                "wallet_type": wallet_type,
                "exchange": exchange,
                "known_market_maker": known_mm,
                "known_fund": known_fund,
                "contract": info.get("contract"),
                "side": side,
                "source": "arkham_cookie_curl",
                "transfers_seen": 1,
                "last_seen_tx": tx_hash,
                "last_seen_time": timestamp,
            }

            if current_entity_id == entity_id:
                row["market_maker"] = current_entity_name
                key = f"{entity_id}:{chain}:{address}".lower()
                update_row(mm, key, row)

                if "hot" in wallet_type or "cold" in wallet_type or "deposit" in wallet_type or exchange:
                    update_row(special, key, row)
            else:
                if address:
                    key = f"{entity_id}:{chain}:{address}".lower()
                    update_row(cp, key, row)

                    if known_mm or known_fund:
                        update_row(known, key, row)

    return mm, special, known, cp, tokens


def process_entity(curl_path):
    entity_id = curl_path.stem.strip()
    print("\n" + "=" * 70)
    print(f"PROCESS ENTITY: {entity_id}")
    print("=" * 70)

    curl_text = curl_path.read_text(encoding="utf-8").strip()
    if not curl_text or "curl " not in curl_text:
        print(f"Skip {curl_path.name}: invalid cURL")
        return {}, {}, {}, {}, {}, []

    original_url, headers = parse_curl(curl_text)

    all_transfers = []
    all_mm, all_special, all_known, all_cp, all_tokens = {}, {}, {}, {}, {}

    for offset in range(START_OFFSET, MAX_OFFSET, LIMIT):
        url = build_url(original_url, offset)
        print(f"{entity_id}: offset={offset} limit={LIMIT}")

        data = fetch_page(url, headers)
        if not data:
            print(f"{entity_id}: stopped")
            break

        transfers = data.get("transfers", [])
        count = data.get("count")
        print(f"{entity_id}: transfers={len(transfers)} count={count}")

        if not transfers:
            break

        evm_transfers = [tx for tx in transfers if is_evm_chain(tx.get("chain"))] if EVM_ONLY else transfers
        all_transfers.extend(evm_transfers)

        mm, special, known, cp, tokens = extract(transfers, entity_id)

        for k, v in mm.items():
            update_row(all_mm, k, v)
        for k, v in special.items():
            update_row(all_special, k, v)
        for k, v in known.items():
            update_row(all_known, k, v)
        for k, v in cp.items():
            update_row(all_cp, k, v)
        for k, v in tokens.items():
            old = all_tokens.get(k)
            if old:
                v["transfers_seen"] += old.get("transfers_seen", 0)
            all_tokens[k] = v

        if isinstance(count, int) and offset + LIMIT >= count:
            break

        time.sleep(PAUSE_SECONDS)

    # per-entity outputs
    (OUTPUT_DIR / f"{entity_id}_market_maker_addresses_evm.json").write_text(
        json.dumps({entity_id: list(all_mm.values())}, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    (OUTPUT_DIR / f"{entity_id}_special_wallets_evm.json").write_text(
        json.dumps({entity_id: list(all_special.values())}, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    (OUTPUT_DIR / f"{entity_id}_known_mm_fund_counterparties_evm.json").write_text(
        json.dumps(list(all_known.values()), indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    save_csv(OUTPUT_DIR / f"{entity_id}_addresses_evm.csv", all_mm.values())
    save_csv(OUTPUT_DIR / f"{entity_id}_special_wallets_evm.csv", all_special.values())
    save_csv(OUTPUT_DIR / f"{entity_id}_known_mm_fund_counterparties_evm.csv", all_known.values())
    save_csv(OUTPUT_DIR / f"{entity_id}_counterparties_evm.csv", all_cp.values())
    save_csv(OUTPUT_DIR / f"{entity_id}_tokens_evm.csv", all_tokens.values())

    print(f"{entity_id}: DONE | mm={len(all_mm)} special={len(all_special)} known={len(all_known)} cp={len(all_cp)} tokens={len(all_tokens)}")
    return all_mm, all_special, all_known, all_cp, all_tokens, all_transfers


def main():
    CURL_DIR.mkdir(exist_ok=True)
    curl_files = sorted(CURL_DIR.glob("*.txt"))

    if not curl_files:
        print("No cURL files found in curl_files/")
        print("Create files like curl_files/wintermute.txt, curl_files/dwf-labs.txt, curl_files/gsr.txt")
        return

    combined_mm, combined_special, combined_known, combined_cp, combined_tokens = {}, {}, {}, {}, {}

    for i, curl_path in enumerate(curl_files, start=1):
        mm, special, known, cp, tokens, transfers = process_entity(curl_path)

        combined_mm.update(mm)
        combined_special.update(special)
        combined_known.update(known)
        combined_cp.update(cp)
        combined_tokens.update(tokens)

        if i < len(curl_files):
            print(f"Pause between entities: {PAUSE_BETWEEN_ENTITIES_SECONDS}s")
            time.sleep(PAUSE_BETWEEN_ENTITIES_SECONDS)

    # combined outputs
    combined_json = {}
    for row in combined_mm.values():
        base = row.get("base_entity") or "unknown"
        combined_json.setdefault(base, []).append(row)

    (OUTPUT_DIR / "combined_market_makers_evm.json").write_text(
        json.dumps(combined_json, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    (OUTPUT_DIR / "combined_special_wallets_evm.json").write_text(
        json.dumps(list(combined_special.values()), indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    (OUTPUT_DIR / "combined_known_mm_fund_counterparties_evm.json").write_text(
        json.dumps(list(combined_known.values()), indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    save_csv(OUTPUT_DIR / "combined_market_makers_evm.csv", combined_mm.values())
    save_csv(OUTPUT_DIR / "combined_special_wallets_evm.csv", combined_special.values())
    save_csv(OUTPUT_DIR / "combined_known_mm_fund_counterparties_evm.csv", combined_known.values())
    save_csv(OUTPUT_DIR / "combined_counterparties_evm.csv", combined_cp.values())
    save_csv(OUTPUT_DIR / "combined_tokens_evm.csv", combined_tokens.values())

    print("\nALL DONE")
    print(f"Combined MM rows: {len(combined_mm)}")
    print(f"Combined special wallets: {len(combined_special)}")
    print(f"Combined known MM/fund counterparties: {len(combined_known)}")
    print(f"Combined counterparties: {len(combined_cp)}")
    print(f"Combined tokens: {len(combined_tokens)}")
    print(f"Saved to: {OUTPUT_DIR.resolve()}")


if __name__ == "__main__":
    main()
