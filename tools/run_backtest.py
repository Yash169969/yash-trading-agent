import argparse, json
from market_data.csv_loader import load_ohlcv_csv
from backtesting.engine import run_stop_target_backtest, BacktestConfig

def main():
    p = argparse.ArgumentParser(description="Run the baseline paper-research backtest on your own OHLCV CSV.")
    p.add_argument("csv", help="CSV with timestamp,open,high,low,close,volume")
    p.add_argument("--capital", type=float, default=1000)
    p.add_argument("--risk", type=float, default=10)
    args = p.parse_args()
    data = load_ohlcv_csv(args.csv)
    result = run_stop_target_backtest(data, BacktestConfig(initial_capital=args.capital, risk_per_trade=args.risk))
    print(json.dumps(result, indent=2, default=str))
if __name__ == "__main__":
    main()
