from utils_config import *
import backtrader as bt
from indicators_backtrader import Indicators, pandas_ta_indicators, PandasDataWithIndicators
from other_indicators import *
from helpers import *
from main_strategy_actions import *
from plot_backtrader import plot_data
import logging
#logging.basicConfig(level=logging.DEBUG)

def get_static_methods(classname):
    """
    Returns a dictionary of static methods from a class.
    """
    static_methods = {}
    for name, value in classname.__dict__.items():
        if isinstance(value, staticmethod):
            # The staticmethod object's function is stored in its __func__ attribute
            # Filter out private methods (those starting with __)
            if not name.startswith('__'):
                static_methods[name] = value.__func__
    return static_methods

class DynamicMA_LotsStrategy(bt.Strategy):
    params = (
        ('config', None),
    )

    def __init__(self):
        self.config = self.p.config
        if not self.config:
            print("Error, no config found for main strategy")
            raise ValueError()
        #self.data = self.datas[0] 
        self.indicators = Indicators(self)
        self.current_lots = 0
        self.in_bull_market_phase = False
        self.in_bear_market_phase = False
        self.consecutive_bear_bars = 0
        self.first_entry_made = False
        self.bars_since_last_entry = 0
        self.bars_initial_warm_up = 0
        self.position_pct = {}
        self.balance_value = {}
        self.buys = {}
        self.sells = {}


    def compute_allocation_factors(self):
        self.shares_per_lot = self._calculate_shares_per_lot()
        self.buy_factor = max(self.config.buy_factor_floor, min(self.config.buy_factor_ceiling, self.indicators.trend_strength / self.config.max_trend_strength))
        self.max_possible_shares = self.config.max_lots * self.shares_per_lot if self.shares_per_lot > 0 else 0
        self.cur_position_pct = self.position.size / self.max_possible_shares if self.max_possible_shares > 0 else 0
        print(f"shares_per_lot: {self.shares_per_lot} self.cur_position_pct: {truncate_decimal(self.cur_position_pct,2)}, max_possible_shares: {self.max_possible_shares}, bear_market_bars: {self.consecutive_bear_bars}")


    def next(self):
        if np.isnan(self.indicators.long_ma[0]) or np.isnan(self.indicators.roc[0]):
            return

        self.bars_since_last_entry += 1
        self.bars_initial_warm_up += 1

        cur_datetime = bt.num2date(self.data.datetime[0])
        self.cur_date = cur_datetime.strftime('%Y-%m-%d')
        self.indicators.compute(self)
        self.compute_allocation_factors()
        self.position_pct[self.cur_date] = self.cur_position_pct
        self.balance_value[self.cur_date] = self.broker.getvalue()

        print(f"{self.cur_date}, price {truncate_decimal(self.data.close[0],2)}, short:long {(self.position.size < 0)}:{(self.position.size>0)}, position:pct {self.position.size}:{truncate_decimal(self.cur_position_pct,2)}, shares_lot {self.shares_per_lot}, buy_factor {truncate_decimal(self.buy_factor,2)}, {self.indicators}")
        
        if self.shares_per_lot == 0:
            return

        self.prep_sell_rules()
        self.sell_rules()
        self.buy_rules()

    def prep_sell_rules(self):
        result = None

        if (POSITION(self) and
                ( not UPTREND(self) and
                not (PRICE_ABOVE_SHORT_MA(self) and
                 ROC_ABOVE_AGGRESSIVE_THRESHOLD(self)))):
            result = bear_bars_action('increment_bear_bars', self)

        elif (POSITION(self) and
                (UPTREND(self) or 
                 (PRICE_ABOVE_SHORT_MA(self) and ROC_ABOVE_AGGRESSIVE_THRESHOLD(self)))):
            result = bear_bars_action('reset_bear_bars', self)

        if (POSITION(self) and
                DEATH_CROSS(self)):
            result = market_phase_action('set_bear_market', self)

        elif (POSITION(self) and
                UPTREND(self) and
                BEAR_MARKET(self)):
            result = market_phase_action('reset_bear_market', self)

        print(f"Prep-sell Rules: Execution Result: {result}")

    def sell_rules(self):
        result = None

        if (POSITION(self) and
                DEATH_CROSS(self) and
                (PRICE_BELOW_SHORT_MA(self) or
                not ROC_ABOVE_AGGRESSIVE_THRESHOLD(self))):
            result = dynamic_sell_action('death_cross', self)

        elif (POSITION_ABOVE_FLOOR(self) and
                not UPTREND(self) and
                not DEATH_CROSS(self) and
                MACD_NEG_CROSS(self) and
                PRICE_FALLING(self) and
                ROC_BELOW_ZERO(self) and ROC_FALLING(self) and
                MA_SPREAD_FALLING_STRONG(self) and
                MACD_ABOVE_ZERO(self)):
            result = dynamic_sell_action('macd_neg_cross', self)

        elif (POSITION(self) and
                BEAR_MARKET(self) and
                BEAR_MARKET_BARS_EXCEEDED(self) and
                ROC_BELOW_MODERATE_THRESHOLD_SELL(self)):
            result = close_action('bear_market_exit', self)

        elif (POSITION(self) and
                not UPTREND(self) and
                WEAK_TREND_HOLD_BARS_EXCEEDED(self) and
                ROC_BELOW_WEAK_TREND_THRESHOLD(self)):
            result = dynamic_sell_action('weak_trend', self)

        elif (POSITION(self) and
                ENTRY_GRACE_BARS_EXCEEDED(self) and
                PRICE_FALLING(self) and PRICE_BELOW_LONG_MA(self) and
                #MA_SPREAD_FALLING(self) and
                MA_SPREAD_FALLING_STRONG(self) and
                ROC_BELOW_MODERATE_THRESHOLD_SELL(self) and ROC_FALLING(self) and
                TRADABLE_TREND_STRENGTH(self) and
                (UPTREND(self) or
                 (not UPTREND(self) and PRICE_BELOW_SHORT_MA(self)))):
            result = dynamic_sell_action('below_both_ma', self)

        elif (POSITION(self) and
                ENTRY_GRACE_BARS_EXCEEDED(self) and
                PRICE_FALLING(self) and PRICE_BELOW_LONG_MA(self) and
                #MA_SPREAD_FALLING(self) and
                MA_SPREAD_FALLING_STRONG(self) and
                ROC_BELOW_MODERATE_THRESHOLD_SELL(self) and ROC_FALLING(self) and
                TRADABLE_TREND_STRENGTH(self) and
                (not UPTREND(self) and not PRICE_BELOW_SHORT_MA(self))):
            result = dynamic_sell_action('below_long_ma', self)

        elif (SELL_DIP_BELOW_SHORT_MA(self) and POSITION(self) and
                ENTRY_GRACE_BARS_EXCEEDED(self) and
                PRICE_FALLING(self) and PRICE_BELOW_SHORT_MA(self) and
                PRICE_MA_SPREAD_STRONG(self) and
                ROC_BELOW_MODERATE_THRESHOLD_SELL(self) and ROC_FALLING(self) and
                TRADABLE_TREND_STRENGTH(self) and
                MA_SPREAD_FALLING_STRONG(self)):
            result = dynamic_sell_action('below_short_ma', self)

        print(f"Sell Rules: Execution Result: {result}")
        if result and "shares_to_sell" in result and result["shares_to_sell"] > 0:
            if result["action"] == "SELL":
                self.sell(size=result['shares_to_sell'])
                self.sells[self.cur_date] = [result['shares_to_sell'], result["event_type"]]
            elif result["action"] == "CLOSE":
                self.close()
                self.sells[self.cur_date] = [result['shares_to_sell'], result["event_type"]]

    def buy_rules(self):
        result = None

        if (not POSITION(self) and
                not FIRST_ENTRY_DONE(self) and
                (GOLDEN_CROSS(self) or
                 (UPTREND(self) and
                 ROC_ABOVE_AGGRESSIVE_THRESHOLD(self) and PRICE_ABOVE_LONG_MA(self)))):
            result = dynamic_buy_action('golden_cross_first_entry', self)

        elif (not POSITION(self) and
                not FIRST_ENTRY_DONE(self) and
                UPTREND(self) and
                INITIAL_WARM_UP_DONE(self) and
                ((MACD_BELOW_ZERO(self) and MACD_POS_CROSS(self)) or
                 ROC_POS_CROSS(self))):
            result = dynamic_buy_action('macd_cross_first_entry', self)

        elif (GOLDEN_CROSS(self) or
                (UPTREND(self) and
                 TRADABLE_TREND_STRENGTH(self) and
                 ((MACD_BELOW_ZERO(self) and MACD_POS_CROSS(self)) or ROC_POS_CROSS(self)))):
            result = dynamic_buy_action('golden_macd_cross', self)

        elif (not POSITION(self) and
                FIRST_ENTRY_DONE(self) and
                UPTREND(self) and
                PRICE_ABOVE_SHORT_MA(self)):
            result = dynamic_buy_action('above_short_ma_no_position', self)

        elif (POSITION(self) and
                FIRST_ENTRY_DONE(self) and
                POSITION_BELOW_MAX(self) and
                BULL_MARKET(self) and
                PRICE_ABOVE_LONG_MA(self) and
                ROC_ABOVE_MODERATE_THRESHOLD_BUY(self)):
            result = dynamic_buy_action('above_long_ma', self)

        elif (POSITION(self) and POSITION_BELOW_MAX(self) and
                FIRST_ENTRY_DONE(self) and
                PRICE_ABOVE_SHORT_MA(self) and
                ((BULL_MARKET(self) and
                  ROC_ABOVE_MODERATE_THRESHOLD_BUY(self) and
                  MA_SPREAD_TREND_STRONG(self)) or
                 (ROC_ABOVE_ULTRA_AGGRESSIVE_THRESHOLD(self) and
                  PRICE_MA_SPREAD_STRONG(self) and
                  MA_SPREAD_RISING(self)))):
            result = dynamic_buy_action('above_short_ma', self)

        print(f"Buy Rules: Execution Result: {result}")
        if result and "shares_to_buy" in result and result["shares_to_buy"] > 0:
            if result["action"] == "BUY":
                self.buy(size=result["shares_to_buy"])
                self.buys[self.cur_date] = [result['shares_to_buy'], result["event_type"]]


    def _calculate_shares_per_lot(self):
        if self.broker.getvalue() > 0:
            target_cash_per_lot = self.broker.getvalue() / (self.config.max_lots + 1)
            price = self.data.close[0]
            if price > 0:
                return int(target_cash_per_lot / price)
        return 0

    def notify_order(self, order):
        if order.status in [order.Submitted, order.Accepted]:
            return

        if order.status in [order.Completed]:
            if order.isbuy():
                self.log(
                    'BUY EXECUTED, Price: %.2f, Size: %.2f' %
                    (order.executed.price, order.executed.size)
                )
            elif order.issell():
                self.log(
                    'SELL EXECUTED, Price: %.2f, Size: %.2f' %
                    (order.executed.price, order.executed.size)
                )
        elif order.status in [order.Canceled, order.Margin, order.Rejected]:
            self.log('Order Canceled/Margin/Rejected')

        self.order = None

    def log(self, txt, dt=None):
        dt = dt or self.datas[0].datetime.date(0)
        print('%s, %s' % (dt.isoformat(), txt))


if __name__ == "__main__":
    # Ticker and start date options setup
    parser = argparse.ArgumentParser(description="Execute main strategy simulation for ETF/Stocks using backtesting")
    parser.add_argument("-c", "--custom", action="store_true", default=False, help="Allow input of custom ticker symbol and start date")
    parser.add_argument("-t", "--ticker", help="Ticker of ETF/Stock to backtest strategy e.g. QQQ, NVDA")
    parser.add_argument("-s", "--start_date", help="Start date of lookback window for backtest in YYYY-MM-DD format e.g. 2021-07-01 (End date is assumed to be current. Start of trading during the lookback window is a few months later, due to warm-up time required for moving average calculations.)")
    parser.add_argument("-v", "--verbose", action="store_true", default=True, help="Enable verbose output (Note : currently not supported, verbose always enabled).")
    args = parser.parse_args()

    start_date = None
    if args.custom:
        ticker, start_date = prompt_ticker_and_date()
    elif args.ticker:
        ticker = args.ticker
    else:
        ticker = MAIN_TICKER

    if not start_date:
        if args.start_date:
            start_dates = [args.start_date]
        else:
            start_dates = START_DATES
    else:
        start_dates = [start_date]

    end_date = END_DATE

    for start_date in start_dates:
        print(f"Using Start date: {start_date}, End date: {end_date} for ticker: {ticker}")

        strategy_config = StrategyParams()
        strategy_config.load_json()

        # Download historical data for main ticker e.g. QQQ, TQQQ, SPY
        yf_df = download_data(ticker, start_date, end_date)
        df = pandas_ta_indicators(yf_df, strategy_config)
        data = PandasDataWithIndicators(dataname=df)
        data.name = 'CustomDataFeed'
        
        cerebro = bt.Cerebro()
        cerebro.addstrategy(DynamicMA_LotsStrategy, config=strategy_config)

        cerebro.adddata(data)

        cerebro.broker.setcash(INITIAL_CASH)
        cerebro.broker.setcommission(commission=0.002)
        cerebro.addanalyzer(bt.analyzers.Returns, _name='returns')
        cerebro.addanalyzer(bt.analyzers.DrawDown, _name='drawdown')
        cerebro.addanalyzer(bt.analyzers.SharpeRatio_A, _name='sharpe', riskfreerate=0.01)

        print('Starting Portfolio Value: %.2f' % cerebro.broker.getvalue())

        results = cerebro.run()

        print('Final Portfolio Value: %.2f' % cerebro.broker.getvalue())

        stats = results[0]

        returns_analysis = stats.analyzers.returns.get_analysis()
        print(f"Total Return: {returns_analysis['rtot']:.2%}")
        print(f"Annualized Return: {returns_analysis['rnorm100']/100:.2%}")

        drawdown_analysis = stats.analyzers.drawdown.get_analysis()
        print(f"Max Drawdown Pct: {drawdown_analysis['max']['drawdown']/100:.2%}")

        sharpe_analysis = stats.analyzers.sharpe.get_analysis()
        print(f"Sharpe Ratio (Annualized): {sharpe_analysis['sharperatio']:.2f}")

        os.makedirs(OUTDIR, exist_ok=True)

        trades_dict = {'BUY':stats.buys, 'SELL':stats.sells}
        with open(f"{OUTDIR}/{ticker}_{start_date}_bt_trades.json", 'w') as json_file:
            json.dump(trades_dict, json_file, sort_keys=True, indent=4)

        df_other_indicators = compute_other_indicators(yf_df, ticker, end_date)
        plot_data(ticker, start_date, df.copy(), stats,
                  df_other_indicators)

