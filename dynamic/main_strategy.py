from utils_config import *
from indicators_backtesting import Indicators
g_buys = {}
g_sells = {}

class DynamicMA_LotsStrategy(Strategy):
    config = None

    def init(self):

        if not self.config:
            print("Error, no config found for main strategy")
            raise ValueError()
        self.indicators = Indicators(self)
        self.current_lots = 0
        self.in_bull_market_phase = False
        self.in_bear_market_phase = False
        self.consecutive_bear_bars = 0
        self.first_entry_made = False
        self.bars_since_last_entry = 0
        self.bars_initial_warm_up = 0


    def compute_allocation_factors(self):

        self.shares_per_lot = self._calculate_shares_per_lot()
        self.buy_factor = max(self.config.buy_factor_floor, min(self.config.buy_factor_ceiling, self.indicators.trend_strength / self.config.max_trend_strength))
        self.max_possible_shares = self.config.max_lots * self.shares_per_lot if self.shares_per_lot > 0 else 0
        self.current_position_pct = self.position.size / self.max_possible_shares if self.max_possible_shares > 0 else 0
        print(f"shares_per_lot: {self.shares_per_lot} current_position_pct: {truncate_decimal(self.current_position_pct,2)}, max_possible_shares: {self.max_possible_shares}")


    def next(self):

        if np.isnan(self.indicators.long_ma[-1]) or np.isnan(self.indicators.roc[-1]):
            return

        self.bars_since_last_entry += 1
        self.bars_initial_warm_up += 1

        self.indicators.compute(self)
        self.compute_allocation_factors()

        print(f"{self.data.index[-1].strftime('%Y-%m-%d')}, price {truncate_decimal(self.data.Close[-1],2)}, short:long {self.position.is_short}:{self.position.is_long}, position:pct {self.position.size}:{truncate_decimal(self.current_position_pct,2)}, shares_lot {self.shares_per_lot}, buy_factor {truncate_decimal(self.buy_factor,2)}, {self.indicators}")
        
        if self.shares_per_lot == 0:
            return

        cur_date = self.data.index[-1].strftime('%Y-%m-%d')
        self.sell_conditions(cur_date)
        self.buy_conditions(cur_date)


    def sell_conditions(self, cur_date):

        if self.position.is_long:
            if not self.indicators.is_uptrend and not (self.data.Close[-1] > self.indicators.short_ma and self.indicators.roc[-1] > self.config.aggressive_roc_threshold_buy):
                self.consecutive_bear_bars += 1
            else:
                self.consecutive_bear_bars = 0

            if self.indicators.is_death_cross:
                # Factor in the trend strength via buy_factor even on a death cross, if weak don't sell too many as it could be a whipsaw
                shares_to_sell = int(self.position.size * self.config.death_cross_reduction_pct * self.buy_factor) 
                if shares_to_sell > 0:
                    print(f"{self.data.index[-1].strftime('%Y-%m-%d')}, SELL: {shares_to_sell} shares removed on Death Cross.")
                    self.sell(size=shares_to_sell)
                    g_sells[cur_date] = shares_to_sell
                self.in_bear_market_phase = True
                self.in_bull_market_phase = False

            #elif self.position and not self.indicators.is_uptrend and (crossover(self.indicators.signal_line, self.indicators.macd_line) or crossover(0, self.indicators.roc)):
            elif (self.position and self.current_position_pct > self.config.price_long_ma_cross_floor and not self.indicators.is_uptrend and 
            crossover(self.indicators.signal_line, self.indicators.macd_line) and self.indicators.prev_ma_spread_pct - self.indicators.ma_spread_pct > self.config.ma_spread_threshold_strong_trend):
                #shares_to_sell = int(self.position.size * self.config.death_cross_reduction_pct)
                #self.sell(size=shares_to_sell)
                #print(f"{self.data.index[-1].strftime('%Y-%m-%d')}, SELL: {shares_to_sell} shares removed on weakness using MACD crossover.")
                shares_to_sell_weak_trend = int(self.position.size * self.config.weak_trend_reduction_factor * self.buy_factor)
                if shares_to_sell_weak_trend > 0:
                    print(f"{self.data.index[-1].strftime('%Y-%m-%d')}, SELL: {shares_to_sell_weak_trend} shares removed on weakness using MACD crossover.")
                    self.sell(size=shares_to_sell_weak_trend)
                    g_sells[cur_date] = shares_to_sell_weak_trend
                self.in_bear_market_phase = True
                self.in_bull_market_phase = False

            elif self.in_bear_market_phase and self.consecutive_bear_bars >= self.config.bear_market_confirmation_bars and self.indicators.roc[-1] < self.config.moderate_roc_threshold_sell:
                if self.position.size > 0:
                    shares_to_close = self.position.size
                    print(f"{self.data.index[-1].strftime('%Y-%m-%d')}, SELL: {shares_to_close} shares removed on Bear Market Confirmation (FULL EXIT).")
                    self.position.close()
                    g_sells[cur_date] = shares_to_close
                    self.in_bear_market_phase = False
                    self.consecutive_bear_bars = 0

            elif not self.indicators.is_uptrend and self.consecutive_bear_bars >= self.config.weak_trend_hold_bars and self.indicators.roc[-1] < self.config.weak_trend_roc_threshold:
                shares_to_sell_weak_trend_slow = int(self.shares_per_lot * self.config.slow_sell_factor)
                if shares_to_sell_weak_trend_slow > 0 and self.position.size >= shares_to_sell_weak_trend_slow:
                    print(f"{self.data.index[-1].strftime('%Y-%m-%d')}, SELL: {shares_to_sell_weak_trend_slow} shares removed due to weak trend holding exceeded.")
                    self.sell(size=shares_to_sell_weak_trend_slow)
                    g_sells[cur_date] = shares_to_sell_weak_trend_slow

            elif not self.bars_since_last_entry <= self.config.grace_period_after_entry:

                #print(f"price below ma: {self.data.Close[-1] < self.indicators.long_ma[-1]} spread below prev: {self.indicators.ma_spread_pct < self.indicators.prev_ma_spread_pct} roc negative: {self.indicators.roc[-1] < 0} trend above threshold: {self.indicators.trend_strength > self.config.trade_min_trend_strength} price below yesterday: {self.data.Close[-1] < self.data.Close[-2]}")
                if (self.data.Close[-1] < self.indicators.long_ma[-1] and self.indicators.ma_spread_pct < self.indicators.prev_ma_spread_pct 
                and self.indicators.roc[-1] < 0 and self.indicators.trend_strength > self.config.trade_min_trend_strength and self.data.Close[-1] < self.data.Close[-2]):
                    if (self.indicators.is_uptrend or (not self.indicators.is_uptrend and self.data.Close[-1] < self.indicators.short_ma[-1])): # Price below both ma, bearish signal
                        target_floor_pct_shares = int(self.config.max_lots * self.shares_per_lot * self.config.price_long_ma_cross_floor)
                        if self.position.size > target_floor_pct_shares:
                            # Factor in the trend strength via buy_factor even on a death cross, if weak don't sell too many as it could be a whipsaw
                            shares_to_sell_to_floor_pct = int((self.position.size - target_floor_pct_shares) * self.buy_factor)
                            if shares_to_sell_to_floor_pct > 0:
                                print(f"{self.data.index[-1].strftime('%Y-%m-%d')}, SELL: {shares_to_sell_to_floor_pct} shares removed to reduce position to {self.config.price_long_ma_cross_floor*100}% (price below long and short MA).")
                                self.sell(size=shares_to_sell_to_floor_pct)
                                g_sells[cur_date] = shares_to_sell_to_floor_pct
                    else:
                        shares_to_sell_weak_trend = int(self.position.size * self.config.weak_trend_reduction_factor * self.buy_factor)
                        if shares_to_sell_weak_trend > 0:
                            print(f"{self.data.index[-1].strftime('%Y-%m-%d')}, SELL: {shares_to_sell_weak_trend} shares removed due to weakening trend (price below long MA).")
                            self.sell(size=shares_to_sell_weak_trend)
                            g_sells[cur_date] = shares_to_sell_weak_trend

                elif self.config.sell_on_dip_below_short_ma:
                    if (self.data.Close[-1] < self.indicators.short_ma[-1] and self.indicators.price_ma_spread_pct > self.config.price_ma_spread_threshold_strong_trend and 
                    self.indicators.roc[-1] < 0 and self.indicators.roc[-1] < self.indicators.roc[-2] and (self.indicators.prev_ma_spread_pct - self.indicators.ma_spread_pct > self.config.ma_spread_threshold_strong_trend) and 
                    self.indicators.trend_strength > self.config.trade_min_trend_strength and self.data.Close[-1] < self.data.Close[-2]):
                        shares_to_sell_weak_trend = int(self.position.size * self.config.weak_trend_reduction_factor * self.buy_factor)
                        if shares_to_sell_weak_trend > 0:
                            print(f"{self.data.index[-1].strftime('%Y-%m-%d')}, SELL: {shares_to_sell_weak_trend} shares removed due to weakening trend (price below short MA).")
                            self.sell(size=shares_to_sell_weak_trend)
                            g_sells[cur_date] = shares_to_sell_weak_trend

            if self.indicators.is_uptrend and self.in_bear_market_phase:
                self.in_bear_market_phase = False


    def buy_conditions(self, cur_date):

        # Initial entry (only once, after warm-up)
        if not self.position and not self.first_entry_made:
            if (self.indicators.is_uptrend and self.indicators.roc[-1] >= self.config.aggressive_roc_threshold_buy and self.data.Close[-1] > self.indicators.long_ma[-1]) or self.indicators.is_golden_cross:
                shares_to_buy = int(self.shares_per_lot * self.config.golden_cross_addition_pct)
                shares_to_buy = min(shares_to_buy, self.max_possible_shares - self.position.size)
                if shares_to_buy > 0:
                    print(f"{self.data.index[-1].strftime('%Y-%m-%d')}, BUY: {shares_to_buy} shares added as First Entry (Uptrend/Golden Cross).")
                    self.buy(size=shares_to_buy)
                    g_buys[cur_date] = shares_to_buy
                self.in_bull_market_phase = True
                self.first_entry_made = True
                self.bars_since_last_entry = 0
                return
            elif self.indicators.is_uptrend and (self.bars_initial_warm_up >= self.config.initial_trend_check_bars) and (crossover(self.indicators.macd_line, self.indicators.signal_line) or crossover(self.indicators.roc, 0)):
                shares_to_buy = int(self.shares_per_lot * self.config.golden_cross_addition_pct)
                shares_to_buy = min(shares_to_buy, self.max_possible_shares - self.position.size)
                if shares_to_buy > 0:
                    print(f"{self.data.index[-1].strftime('%Y-%m-%d')}, BUY: {shares_to_buy} shares added as First Entry (MACD Crossover).")
                    self.buy(size=shares_to_buy)
                    g_buys[cur_date] = shares_to_buy
                self.in_bull_market_phase = True
                self.first_entry_made = True
                self.bars_since_last_entry = 0
                return

        # Aggressive buy on golden cross if below floor allocation%
        #if self.indicators.is_golden_cross and self.position.is_long and self.current_position_pct <= self.price_long_ma_cross_floor:
        if self.indicators.is_golden_cross or (self.indicators.is_uptrend and self.indicators.trend_strength > self.config.trade_min_trend_strength and (crossover(self.indicators.macd_line, self.indicators.signal_line) or crossover(self.indicators.roc, 0))):
            shares_to_buy = 0
            if self.current_position_pct <= self.config.price_long_ma_cross_floor:
                target_shares = int(self.config.max_lots * self.shares_per_lot * self.config.price_long_ma_cross_floor)
                shares_to_buy = target_shares - self.position.size
                print(f"{self.data.index[-1].strftime('%Y-%m-%d')}, BUY: {shares_to_buy} shares adding aggressively on Golden/MACD/ROC Crossover (below {self.config.price_long_ma_cross_floor*100}%).")
            elif self.position.size < self.max_possible_shares:
                shares_to_buy = int(self.shares_per_lot * self.config.long_ma_cross_buy_factor * self.buy_factor)
                print(f"{self.data.index[-1].strftime('%Y-%m-%d')}, BUY: {shares_to_buy} shares adding aggressively on Golden/MACD/ROC crossover.")
            shares_to_buy = min(shares_to_buy, self.max_possible_shares - self.position.size)
            if shares_to_buy > 0:
                self.buy(size=shares_to_buy)
                self.in_bull_market_phase = True
                self.bars_since_last_entry = 0
                g_buys[cur_date] = shares_to_buy
                return

        # Entry/Re-entry logic e.g. re-entry after a pullback during a confirmed uptrend (if no position)
        if not self.position.is_long and self.first_entry_made and self.indicators.is_uptrend and self.data.Close[-1] > self.indicators.short_ma[-1]:
            shares_to_buy = int(self.shares_per_lot * self.config.long_ma_cross_buy_factor * self.buy_factor)
            shares_to_buy = min(shares_to_buy, self.max_possible_shares - self.position.size)
            if shares_to_buy > 0:
                print(f"{self.data.index[-1].strftime('%Y-%m-%d')}, BUY: {shares_to_buy} shares re-entered on short MA cross during confirmed uptrend.")
                self.buy(size=shares_to_buy)
                self.bars_since_last_entry = 0
                g_buys[cur_date] = shares_to_buy
                return
        """ # This unconfirmed trend logic is really needed only if we are selling on pullbacks
        elif not self.position.is_long and self.first_entry_made and self.indicators.roc[-1] > self.config.ultra_aggressive_roc_threshold_buy and self.data.Close[-1] > self.indicators.short_ma[-1] and self.indicators.price_ma_spread_pct > self.config.price_ma_spread_threshold_strong_trend:
            shares_to_buy = int(self.shares_per_lot * self.config.short_ma_cross_buy_factor * self.buy_factor)
            shares_to_buy = min(shares_to_buy, self.max_possible_shares - self.position.size)
            if shares_to_buy > 0:
                self.buy(size=shares_to_buy)
                self.bars_since_last_entry = 0
                self.first_entry_made = True
                print(f"{self.data.index[-1].strftime('%Y-%m-%d')}, BUY: {shares_to_buy} shares entry/re-entry on short MA cross during un-confirmed uptrend.")
                return
        """

        # Scaling in as position grows (only if first entry already made)
        if self.position.is_long and self.first_entry_made:
            if self.position.size < self.max_possible_shares:
                bought_this_bar = False

                #if self.data.Close[-1] > self.indicators.long_ma[-1] and self.position.size < self.max_possible_shares:
                if self.in_bull_market_phase and self.data.Close[-1] > self.indicators.long_ma[-1] and self.indicators.roc[-1] > self.config.moderate_roc_threshold_buy:
                    #shares_to_buy_slow = int(self.shares_per_lot * self.config.bull_market_addition_factor * self.buy_factor)
                    #if shares_to_buy_slow > 0 and self.position.size < self.max_possible_shares:
                        #self.buy(size=shares_to_buy_slow)
                        #self.bars_since_last_entry = 0
                        #bought_this_bar = True
                        #print(f"{self.data.index[-1].strftime('%Y-%m-%d')}, BUY: {shares_to_buy_slow} shares added on price crossing above long MA.")
                    shares_to_buy = int(self.shares_per_lot * self.config.long_ma_cross_buy_factor * self.buy_factor)
                    shares_to_buy = min(shares_to_buy, self.max_possible_shares - self.position.size)
                    if shares_to_buy > 0:
                        print(f"{self.data.index[-1].strftime('%Y-%m-%d')}, BUY: {shares_to_buy} shares added on price crossing above long MA.")
                        self.buy(size=shares_to_buy)
                        self.bars_since_last_entry = 0
                        bought_this_bar = True
                        g_buys[cur_date] = shares_to_buy
                        return

                if self.data.Close[-1] > self.indicators.short_ma[-1] and not bought_this_bar:
                    if ((self.in_bull_market_phase and self.indicators.roc[-1] > self.config.moderate_roc_threshold_buy and self.indicators.ma_spread_pct > self.config.ma_spread_threshold_strong_trend) or
                    (self.indicators.roc[-1] >= self.config.ultra_aggressive_roc_threshold_buy and self.indicators.price_ma_spread_pct >= self.config.price_ma_spread_threshold_strong_trend and self.indicators.ma_spread_pct > self.indicators.prev_ma_spread_pct)):
                    #(self.indicators.roc[-1] >= self.config.ultra_aggressive_roc_threshold_buy and self.indicators.price_ma_spread_pct >= self.config.price_ma_spread_threshold_strong_trend and (self.indicators.ma_spread_pct - self.indicators.prev_ma_spread_pct) > self.config.ma_spread_threshold_strong_trend)):
                        if self.indicators.ma_spread_pct < 0: # Big bullish indicator if short_ma below long_ma
                            shares_to_buy = int(self.shares_per_lot * self.config.bull_market_addition_factor)
                        else: # Buy slower if short ma above long ma (this happens a fair bit)
                            shares_to_buy = int(self.shares_per_lot * self.config.short_ma_cross_buy_factor * self.buy_factor)
                        shares_to_buy = min(shares_to_buy, self.max_possible_shares - self.position.size)
                        if shares_to_buy > 0 and self.position.size < self.max_possible_shares:
                            print(f"{self.data.index[-1].strftime('%Y-%m-%d')}, BUY: {shares_to_buy} shares added on price crossing above short MA.")
                            self.buy(size=shares_to_buy)
                            self.bars_since_last_entry = 0
                            g_buys[cur_date] = shares_to_buy
                            return

    def _calculate_shares_per_lot(self):
        if self.equity > 0:
            target_cash_per_lot = self.equity / (self.config.max_lots + 1)
            price = self.data.Close[-1]
            if price > 0:
                return int(target_cash_per_lot / price)
        return 0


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

        # Download historical data for main ticker e.g. QQQ, TQQQ, SPY
        data = download_data(ticker, start_date, end_date)

        # Initialize and run the backtest
        bt = Backtest(data, DynamicMA_LotsStrategy, cash=100_000, commission=.002,
                exclusive_orders=False) # exclusive_orders=False allows multiple orders per day for scaling
        strategy_config = StrategyParams()
        strategy_config.load_json()
        stats = bt.run(config=strategy_config) # config (default values)

        print(stats)

        os.makedirs(OUTDIR, exist_ok=True)

        g_trades = {'BUY':g_buys, 'SELL':g_sells}
        with open(f"{OUTDIR}/{ticker}_{start_date}_trades.json", 'w') as json_file:
            json.dump(g_trades, json_file, sort_keys=True, indent=4)

        plot_file = f"{OUTDIR}/{stats._strategy.__class__.__name__}_{ticker}_{start_date}.html"
        bt.plot(filename=plot_file, open_browser=False)
        g_buys = {}
        g_sells = {}

