from utils_config import *
g_buys = {}
g_sells = {}

# Define the ADX, EMA, ROC momentum strategy with Trailing Stop
class EnhancedMomentumStrategy(SignalStrategy, TrailingStrategy):
    ema_short_period = 20
    ema_long_period = 45
    adx_period = 12
    roc_period = 10
    trailing_stop_pct = 0.05 # 5% trailing stop loss
    roc_positive_threshold = 4
    roc_drop_delta_threshold = 5
    adx_strength_threshold = 20
    adx_weakness_threshold = 15

    def init(self):
        super().init()
        # Precompute indicators using pandas_ta
        # EMAs for trend direction and crossover signals
        self.ema_short = self.I(ta.ema, self.data.Close.s, length=self.ema_short_period, name="EMA_Short")
        self.ema_long = self.I(ta.ema, self.data.Close.s, length=self.ema_long_period, name="EMA_Long")

        # ADX for trend strength confirmation
        def get_adx(high, low, close, length):
            adx_df = ta.adx(high=high, low=low, close=close, length=length, append=False)
            return adx_df[f'ADX_{length}'] if adx_df is not None and not adx_df.empty else None
        self.adx = self.I(get_adx, self.data.High.s, self.data.Low.s, self.data.Close.s, self.adx_period, name="ADX")

        # ROC for momentum confirmation
        self.roc = self.I(ta.roc, self.data.Close.s, length=self.roc_period, name="ROC")
        self.set_trailing_pct(self.trailing_stop_pct)
        self.max_lots = 1
        
    def next(self):
        # Ensure indicators have enough data points to be calculated
        if len(self.data.Close) < max(self.ema_long_period, self.adx_period, self.roc_period):
            return
            
        shares_per_lot = self._calculate_shares_per_lot()
        if shares_per_lot == 0:
            return
        max_possible_shares = self.max_lots * shares_per_lot if shares_per_lot > 0 else 0

        print(f"{self.data.index[-1].strftime('%Y-%m-%d')}, ema_short: {int(self.ema_short[-1])}, ema_long: {int(self.ema_long[-1])}, position {self.position.size}, roc: {int(self.roc[-1])}, adx: {truncate_decimal(self.adx[-1],2)}, price {truncate_decimal(self.data.Close[-1],1)}")
        # Buy condition:
        # 1. Price is above the long EMA (confirming overall trend)
        # 2. Short EMA is above Long EMA (intermediate trend up)
        # 3. ADX confirms trend strength (ADX > 25)
        # 4. ROC confirms positive momentum (ROC > 0)
        # 5. Price crosses above Short EMA (entry trigger)
        if not self.position:
            if (self.data.Close[-1] > self.ema_long[-1] and       # Overall trend up
                self.ema_short[-1] > self.ema_long[-1] and        # Intermediate trend up
                self.adx[-1] > self.adx_strength_threshold and    # Trend is strong
                self.roc[-1] > self.roc_positive_threshold and         # Momentum is positive
                self.data.Close[-1] > self.ema_short[-1] and      # Price above short EMA
                self.data.Close[-2] <= self.ema_short[-2]):       # Price crossed up Short EMA
                
                # Buy with a trailing stop-loss
                self.buy()
                # Set the trailing stop loss immediately after buying
                #self.set_trailing_sl(self.trailing_stop_pct)
                print(f"{self.data.index[-1].strftime('%Y-%m-%d')}, BUY position, overall trend check, price {truncate_decimal(self.data.Close[-1],1)}")
                g_buys[self.data.index[-1].strftime('%Y-%m-%d')] = max_possible_shares
            elif crossover(self.ema_short[-1],self.ema_long[-1]) and (self.roc[-1] > self.roc_positive_threshold or crossover(self.roc[-1],0)):
                # Buy with a trailing stop-loss
                self.buy()
                # Set the trailing stop loss immediately after buying
                #self.set_trailing_sl(self.trailing_stop_pct)
                print(f"{self.data.index[-1].strftime('%Y-%m-%d')}, BUY position, golden(ema) cross and roc threshold/crossover, price {truncate_decimal(self.data.Close[-1],1)}")
                g_buys[self.data.index[-1].strftime('%Y-%m-%d')] = max_possible_shares

        if self.position:
            # Sell conditions (if not already stopped out by trailing stop):
            # 1. Price crosses below the Short EMA
            if self.data.Close[-1] < self.ema_short[-1] and self.data.Close[-2] >= self.ema_short[-2]:
                self.position.close()
                print(f"{self.data.index[-1].strftime('%Y-%m-%d')}, SELL (close) position, below ema short price {truncate_decimal(self.data.Close[-1],1)}")
                g_sells[self.data.index[-1].strftime('%Y-%m-%d')] = max_possible_shares
            # 2. ADX drops below threshold (trend weakening significantly)
            elif self.adx[-1] < self.adx_weakness_threshold:
                self.position.close()
                print(f"{self.data.index[-1].strftime('%Y-%m-%d')}, SELL (close) position, weakening adx trend, price {truncate_decimal(self.data.Close[-1],1)}")
                g_sells[self.data.index[-1].strftime('%Y-%m-%d')] = max_possible_shares
            # 3. ROC turns negative
            #elif self.roc[-1] < self.roc_positive_threshold or (self.roc[-2] > self.roc[-1] and self.roc[-2] - self.roc[-1] > self.roc_drop_delta_threshold) :
            elif crossover(0, self.roc[-1]) or self.roc[-1] < self.roc_positive_threshold or (self.roc[-2] > self.roc[-1] and self.roc[-2] - self.roc[-1] > self.roc_drop_delta_threshold) :
                self.position.close()
                print(f"{self.data.index[-1].strftime('%Y-%m-%d')}, SELL (close) position, roc negative/weakness, price {truncate_decimal(self.data.Close[-1],1)}")
                g_sells[self.data.index[-1].strftime('%Y-%m-%d')] = max_possible_shares

    def _calculate_shares_per_lot(self):
        if self.equity > 0:
            target_cash_per_lot = self.equity / (self.max_lots + 1)
            price = self.data.Close[-1]
            if price > 0:
                return int(target_cash_per_lot / price)
        return 0


if __name__ == "__main__":
    for start_date in START_DATES:
        ticker = INV_TICKER
        # --- Backtesting setup ---
        print(f"Using Start date: {start_date}, End date: {END_DATE} for ticker: {ticker}")

        # Download historical data for Inverted/short ticker e.g. SQQQ
        data = download_data(ticker, start_date, END_DATE)

        # ---- Flatten the multi-level column index from yfinance (still needed for yfinance data) ----
        if isinstance(data.columns, pd.MultiIndex):
            data.columns = data.columns.droplevel(1)

        # Initialize and run the backtest
        bt = Backtest(data, EnhancedMomentumStrategy, cash=100_000, commission=.002,
                exclusive_orders=False) # exclusive_orders=False allows multiple orders per day for scaling
        stats = bt.run()

        os.makedirs(OUTDIR, exist_ok=True)

        g_trades = {'BUY':g_buys, 'SELL':g_sells}
        with open(f"{OUTDIR}/{ticker}_{start_date}_trades_shortidx.json", 'w') as json_file:
            json.dump(g_trades, json_file, indent=4)

        print(stats)

        plot_file = f"{OUTDIR}/{stats._strategy.__class__.__name__}_{ticker}_{start_date}.html"
        bt.plot(filename=plot_file, open_browser=False)

