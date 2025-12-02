from config_setup import *
from main_strategy import *
import pandas as pd
import numpy as np

def bt_calculate_reward(bt_stats):
    """
    Calculates a composite reward score from backtest statistics.

    Args:
        bt_stats (dict): A multi-year or multi-index dict or object containing
                                            the backtest stats (i.e., result from bt.run).
    Returns:
        float: The composite reward score.
    """

    # Sum of weights should ideally be 1 
    weights_by_year = {
            '10-year': 0.2,  # Lowest for oldest
            '5-year': 0.2,
            '3-year': 0.25,
            '1-year': 0.35   # Highest for most recent
    }
    # Sum should total to 1.0 so that when we multiply the weights_by_year, it scales properly
    weights = { 
            "return_pct": 0.85,
            "sharpe_ratio": 0.02,
            "sortino_ratio": 0.01,
            "exposure_pct": 0.06,
            "max_drawdown_pct": 0.06
    }
    
    # Ensure all required stats are present. You might need to adapt column names
    # based on how bt.stats presents them.
    
    # Extract metrics
    # Note: annualized returns might be provided directly for 1,3,5,10yr periods in bt.stats.
    # If not, you'd need to calculate them from total_return over the respective period.
    score_returns = 0
    score_exposure = 0
    score_drawdown = 0
    score_sharpe = 0
    score_sortino = 0

    for year in weights_by_year:
        try:
            key = 'return_pct'
            score_returns += bt_stats[year][key] * weights[key] * weights_by_year[year]
            key = 'sharpe_ratio'
            score_sharpe += bt_stats[year][key] * weights[key] * weights_by_year[year]
            key = 'sortino_ratio'
            score_sortino += bt_stats[year][key] * weights[key] * weights_by_year[year]
            # We use (100 - (stat)) for exposure and max_drawdown pct as we are trying to minimize these
            key = 'exposure_pct'
            if truncate_decimal(bt_stats[year][key],1) != 0.0: # Skip anomalous readings
                score_exposure += (100 - abs(bt_stats[year][key])) * weights[key] * weights_by_year[year]
            key = 'max_drawdown_pct'
            if truncate_decimal(abs(bt_stats[year][key]),1) != 0.0: # Skip anomalous readings
                score_drawdown += (100 + bt_stats[year][key]) * weights[key] * weights_by_year[year]

        except KeyError as e:
            print(f"Stats Data for {year} not found {e}")


    # Normalize/Scale Metrics (Crucial for combining different units and ranges)
    # All scores are positive. Some are percentages... Scale from 0 to 1
    score_returns = score_returns/100
    score_exposure = score_exposure/100
    score_drawdown = score_drawdown/100

    # Combine all scores
    composite_reward = (
        score_returns +
        score_exposure +
        score_drawdown +
        score_sharpe +
        score_sortino
    )

    print(f"Reward scores : composite, returns: {composite_reward, score_returns}")
    print(f"Other Scores : exposure,max_drawdown,sharpe,sortino {score_exposure,score_drawdown,score_sharpe,score_sortino}")
    return composite_reward

# --- Example of how to integrate this into your MCTS simulation step ---

# In your MCTS simulation function:
def bt_simulation_step(config: StrategyParams, ticker, start_dates, end_date):
    # TODO : Generate start_date windows automatically

    bt_stats_dict = {}
    for key,start_date in start_dates.items():
        print(f"Using Start date: {start_date}, End date: {end_date} for ticker: {ticker}")

        # Download historical data for main ticker e.g. QQQ, TQQQ, SPY
        data = download_data(ticker, start_date, end_date)

        # ---- Flatten the multi-level column index from yfinance (still needed for yfinance data) ----
        if isinstance(data.columns, pd.MultiIndex):
            data.columns = data.columns.droplevel(1)

        # Initialize and run the backtest
        bt = Backtest(data, DynamicMA_LotsStrategy, cash=100_000, commission=.002,
                exclusive_orders=False) # exclusive_orders=False allows multiple orders per day for scaling
        stats = bt.run(config=config)

        print(stats)

        bt_stats_dict[key] = {
            "return_pct" : stats["Return (Ann.) [%]"],
            "exposure_pct" : stats["Exposure Time [%]"],
            "sharpe_ratio" : stats["Sharpe Ratio"],
            "sortino_ratio" : stats["Sortino Ratio"],
            "max_drawdown_pct" : stats["Max. Drawdown [%]"]
        }

    print(bt_stats_dict)

    reward = bt_calculate_reward(bt_stats_dict)
    return reward

