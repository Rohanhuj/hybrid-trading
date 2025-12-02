from utils_config import *
from main_strategy_rule_engine import *
from other_indicators import *
from plot_backtrader import plot_data


def get_signal_for_inference(ticker, bt_stats, df_other_indicators=None):
    """
    Uses data provided and replicates the strategy logic
    to generate a buy/sell/hold signal for the next day.
    """

    # FIXME : Change this sample code here to re-use the actual buy/sell conditional logic to
    # generate the trade recommendation/event

    cur_datetime = bt.num2date(bt_stats.data.datetime[0])
    cur_date = cur_datetime.strftime('%Y-%m-%d')

    #print(f"{cur_date}, price {truncate_decimal(bt_stats.data.close[0],2)}, short:long {(bt_stats.position.size < 0)}:{(bt_stats.position.size>0)}, position:pct {bt_stats.position.size}:{truncate_decimal(bt_stats.position_pct,2)}, shares_lot {bt_stats.shares_per_lot}, buy_factor {truncate_decimal(bt_stats.buy_factor,2)}, {bt_stats.indicators}")
    #print(f"Inference for {ticker}: {bt_stats.indicators}")

    # FIXME : Use other indicators for inference here as well
    # Check for a crossover, which is your trading signal
    if bt_stats.indicators.prev_short_ma <= bt_stats.indicators.prev_long_ma and bt_stats.indicators.short_ma[0] > bt_stats.indicators.long_ma[0]:
        return "BUY"
    elif bt_stats.indicators.prev_long_ma <= bt_stats.indicators.prev_short_ma and bt_stats.indicators.long_ma[0] > bt_stats.indicators.short_ma[0]:
        return "SELL"
    else:
        return "HOLD"


if __name__ == "__main__":
    # Ticker and start date options setup
    parser = argparse.ArgumentParser(description="Execute main strategy simulation for ETF/Stocks using backtesting")
    parser.add_argument("-t", "--ticker", help="Ticker of ETF/Stock to backtest strategy e.g. QQQ, NVDA")
    parser.add_argument("-s", "--start_date", help="Start date of lookback window for inference in YYYY-MM-DD format e.g. 2021-07-01 (End date is assumed to be current. Start of trading during the lookback window is a few months later, due to warm-up time required for moving average calculations.)")
    parser.add_argument("-v", "--verbose", action="store_true", default=True, help="Enable verbose output (Note : currently not supported, verbose always enabled).")
    args = parser.parse_args()

    if args.ticker:
        ticker = args.ticker
    else:
        ticker = MAIN_TICKER

    if args.start_date:
        start_date = args.start_date
    else:
        start_date = "2025-01-01"

    end_date = END_DATE

    strategy_config = StrategyParams()
    strategy_config.load_json()

    # Download historical data for main ticker e.g. QQQ, TQQQ, SPY
    yf_df_historical = download_data(ticker, start_date, end_date)
    # Download historical data for main ticker e.g. QQQ, TQQQ, SPY
    yf_df_latest = download_data_latest(ticker)
    yf_df_today = yf_df_latest.iloc[-1:] # Get current data from latest as today's data

    # Convert timestamp to be timezone naive otherwise data from today doesn't mix well with historical
    today_index = list(yf_df_today.index)
    last_aware_index = today_index[-1]
    last_naive_index = last_aware_index.tz_localize(None)
    today_index[-1] = last_naive_index
    yf_df_today.index = pd.Index(today_index)

    # Append latest data row from today's data to historical data (till yesterday)
    yf_df = pd.concat([yf_df_historical, yf_df_today]) # Keep today's timestamp intact

    df = pandas_ta_indicators(yf_df, strategy_config)
    data = PandasDataWithIndicators(dataname=df)
    data.name = 'CustomDataFeed'

    cerebro = bt.Cerebro()
    cerebro.addstrategy(DynamicMA_LotsStrategy, config=strategy_config)

    cerebro.adddata(data)

    cerebro.broker.setcash(100000.0)
    cerebro.broker.setcommission(commission=0.002)
    cerebro.addanalyzer(bt.analyzers.Returns, _name='returns')
    cerebro.addanalyzer(bt.analyzers.DrawDown, _name='drawdown')
    cerebro.addanalyzer(bt.analyzers.SharpeRatio_A, _name='sharpe', riskfreerate=0.01)

    print('Starting Portfolio Value: %.2f' % cerebro.broker.getvalue())

    results = cerebro.run()

    print('Final Portfolio Value: %.2f' % cerebro.broker.getvalue())

    stats = results[0]

    #returns_analysis = stats.analyzers.returns.get_analysis()
    #print(f"Total Return: {returns_analysis['rtot']:.2%}")
    #print(f"Annualized Return: {returns_analysis['rnorm100']/100:.2%}")

    #drawdown_analysis = stats.analyzers.drawdown.get_analysis()
    #print(f"Max Drawdown Pct: {drawdown_analysis['max']['drawdown']/100:.2%}")

    #sharpe_analysis = stats.analyzers.sharpe.get_analysis()
    #print(f"Sharpe Ratio (Annualized): {sharpe_analysis['sharperatio']:.2f}")

    df_other_indicators  = compute_other_indicators(yf_df, ticker, end_date)

    daily_signal = get_signal_for_inference(ticker, stats, df_other_indicators=df_other_indicators)
    print(f"Daily signal for {ticker}: {daily_signal}")

    os.makedirs(OUTDIR, exist_ok=True)

    plot_file = f"{OUTDIR}/{stats.__class__.__name__}_{ticker}_{start_date}_btinf.html"
    plot_data(ticker, start_date, df.copy(), stats, df_other_indicators, 
              filename=plot_file)

