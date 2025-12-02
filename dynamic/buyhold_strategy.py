from utils_config import *

class BuyAndHoldStrategy(Strategy):
    config = None

    def init(self):
        if not self.config:
            print("Error, no config found for strategy")
            raise ValueError()

    def next(self):
        if not self.position:
            print(f"{self.data.index[-1].strftime('%Y-%m-%d')}, buying and holding full position")
            self.buy()


if __name__ == "__main__":
    for start_date in START_DATES:
        ticker = BUYHOLD_TICKER
        print(f"Using Start date: {start_date}, End date: {END_DATE} for ticker: {ticker}")

        data = download_data(ticker, start_date, END_DATE)

        # Initialize and run the backtest for ticker
        strategy_config = StrategyParams()
        strategy_config.load_json()
        comparison_start_time = data.index[strategy_config.long_window]
        bt_buyhold = Backtest(data[comparison_start_time:], BuyAndHoldStrategy, cash=100_000, commission=.002,
                    exclusive_orders=False)
        stats_buyhold = bt_buyhold.run(config=strategy_config) # Pass in the config (default values)

        # Print the backtest results
        print(stats_buyhold)

        # Plot the results
        #bt_buyhold.plot()

        ticker = MAIN_TICKER
        print(f"Using Start date: {start_date}, End date: {END_DATE} for ticker: {ticker}")

        data = download_data(ticker, start_date, END_DATE)

        # Initialize and run the backtest for ticker
        strategy_config = StrategyParams()
        strategy_config.load_json()
        comparison_start_time = data.index[strategy_config.long_window]
        bt_buyhold = Backtest(data[comparison_start_time:], BuyAndHoldStrategy, cash=100_000, commission=.002,
                    exclusive_orders=False)
        stats_buyhold = bt_buyhold.run(config=strategy_config) # Pass in the config (default values)

        # Print the backtest results
        print(stats_buyhold)

        # Plot the results
        #bt_buyhold.plot()

