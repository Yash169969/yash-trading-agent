import argparse, json
from market_data.csv_loader import load_ohlcv_csv
from agent.patterns import detect_candles, detect_structure

def main():
    p = argparse.ArgumentParser()
    p.add_argument("csv")
    args = p.parse_args()
    df = load_ohlcv_csv(args.csv)
    print(json.dumps({"candles": detect_candles(df), "structure": detect_structure(df)}, indent=2))
if __name__ == "__main__":
    main()
