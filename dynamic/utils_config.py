import os, random
import argparse
import pandas as pd
import numpy as np
import yfinance as yf
from decimal import Decimal, ROUND_DOWN
from datetime import datetime, timedelta
import datetime
import pandas_ta as ta # Import pandas_ta
import json
#import matplotlib as mpl
#mpl.use('Agg', force=True)
#import matplotlib.pyplot as plt
#plt.ioff()
#import mpld3
#import mplfinance as mpf
import plotly.graph_objects as go
from plotly.subplots import make_subplots

# Patch for the numpy.bool8 deprecation
if not hasattr(np, 'bool8'):
    np.bool8 = np.bool_

from backtesting import Strategy, Backtest
from backtesting.lib import SignalStrategy, TrailingStrategy
from backtesting.lib import crossover
from backtesting.test import SMA
from config_setup import ConfigParams, truncate_decimal

# Use a recent date for live data fetching
START_DATES = ["2015-01-01", "2021-07-01", "2022-07-01"]
#START_DATES = ["2025-02-15"]
# Using today's date for 'end' parameter 
END_DATE = (datetime.date.today() - datetime.timedelta(days=0)).strftime('%Y-%m-%d')

#Define ticker
MAIN_TICKER = "TQQQ" # Default settings are tuned for this. Can replace with QQQ or SPY etc...
INV_TICKER = "SQQQ"
BUYHOLD_TICKER = "QQQ"
INITIAL_CASH = 100000.0
OUTDIR = "output"


DEFAULT_JSON_CONFIG_FILE="config_defaults.json"

# Parameters used for both main and inverted/short strategies
class StrategyParams():
    _config = None

    def __init__(self, otherConfig=None):
        if otherConfig:
            self._config = otherConfig._config
        else:
            self._config = ConfigParams() # Initialize with defaults
        #print("Init new StrategyParams config object")
        #print(self.__repr__())

    def __repr__(self):
        outstr='StrategyParams:\n'
        params_dict = vars(self._config)
        for key in sorted(params_dict.keys()):
            outstr += f"  {key} = {params_dict[key].val}\n"
        return outstr

    def get_config_params(self):
        return vars(self._config)

    def from_array(self, array_np):
        params_dict = vars(self._config)
        keys = sorted(params_dict.keys())
        index = 0
        for value in array_np:
            self._config.__dict__[keys[index]].setScaledFloatValue(value)
            index += 1

    def to_array(self):
        to_list = []
        params_dict = vars(self._config)
        for key in sorted(params_dict.keys()):
            to_list.append(params_dict[key].getScaledFloatValue())
        return np.array(to_list)

    def load_json(self, json_file=DEFAULT_JSON_CONFIG_FILE):
        with open(json_file, 'r') as json_f:
            load_dict = json.load(json_f)
        for key,value in load_dict.items():
            self.set_param_value(key, value)

    def save_json(self, json_file=DEFAULT_JSON_CONFIG_FILE):
        with open(json_file, 'w') as json_f:
            dump_dict = {}
            for key,value in vars(self._config).items():
                dump_dict[key] = value.val
            json.dump(dump_dict, json_f, indent=4)

    def pick_random_param(self):
        pick = random.choice(list(vars(self._config).keys()))
        print(f"StrategyParams (config param to change): {pick}")
        return pick

    def get_param(self, key):
        return vars(self._config)[key]

    def set_param_value(self, key, value):
        self._config.__dict__[key].setValue(value)

    @property
    def short_window(self):
        return self._config.short_window.val

    @property
    def long_window(self):
        return self._config.long_window.val

    @property
    def roc_window(self):
        return self._config.roc_window.val

    @property
    def max_lots(self):
        return self._config.max_lots.val

    @property
    def initial_trend_check_bars(self):
        return self._config.initial_trend_check_bars.val

    @property
    def macd_fast(self):
        return self._config.macd_fast.val

    @property
    def macd_slow(self):
        return self._config.macd_slow.val

    @property
    def macd_signal(self):
        return self._config.macd_signal.val

    @property
    def roc_trend_weight(self):
        return self._config.roc_trend_weight.val

    @property
    def bear_market_confirmation_bars(self):
        return self._config.bear_market_confirmation_bars.val

    @property
    def weak_trend_hold_bars(self):
        return self._config.weak_trend_hold_bars.val

    @property
    def grace_period_after_entry(self):
        return self._config.grace_period_after_entry.val

    @property
    def sell_on_dip_below_short_ma(self):
        return self._config.sell_on_dip_below_short_ma.val

    @property
    def golden_cross_addition_pct(self):
        return self._config.golden_cross_addition_pct.val

    @property
    def death_cross_reduction_pct(self):
        return self._config.death_cross_reduction_pct.val

    @property
    def long_ma_cross_buy_factor(self):
        return self._config.long_ma_cross_buy_factor.val

    @property
    def short_ma_cross_buy_factor(self):
        return self._config.short_ma_cross_buy_factor.val

    @property
    def bear_market_reduction_factor(self):
        return self._config.bear_market_reduction_factor.val

    @property
    def bull_market_addition_factor(self):
        return self._config.bull_market_addition_factor.val

    @property
    def weak_trend_reduction_factor(self):
        return self._config.weak_trend_reduction_factor.val

    @property
    def slow_sell_factor(self):
        return self._config.slow_sell_factor.val

    @property
    def ma_spread_threshold_strong_trend(self):
        return self._config.ma_spread_threshold_strong_trend.val

    @property
    def price_ma_spread_threshold_weak_trend(self):
        return self._config.price_ma_spread_threshold_weak_trend.val

    @property
    def price_ma_spread_threshold_strong_trend(self):
        return self._config.price_ma_spread_threshold_strong_trend.val

    @property
    def moderate_roc_threshold_buy(self):
        return self._config.moderate_roc_threshold_buy.val

    @property
    def moderate_roc_threshold_sell(self):
        return self._config.moderate_roc_threshold_sell.val

    @property
    def aggressive_roc_threshold_buy(self):
        return self._config.aggressive_roc_threshold_buy.val

    @property
    def ultra_aggressive_roc_threshold_buy(self):
        return self._config.ultra_aggressive_roc_threshold_buy.val

    @property
    def max_trend_strength(self):
        return self._config.max_trend_strength.val

    @property
    def trade_min_trend_strength(self):
        return self._config.trade_min_trend_strength.val

    @property
    def weak_trend_roc_threshold(self):
        return self._config.weak_trend_roc_threshold.val

    @property
    def price_long_ma_cross_floor(self):
        return self._config.price_long_ma_cross_floor.val

    @property
    def buy_factor_floor(self):
        return self._config.buy_factor_floor.val

    @property
    def buy_factor_ceiling(self):
        return self._config.buy_factor_ceiling.val

# A helper function for a cleaner initial trend check
def is_rising(series, period):
    if len(series) < period:
        return False
    return all(series[-i] > series[-i-1] for i in range(1, period))

# Helper function to download ticker data from yahoo finance
def download_data(ticker, start_date, end_date):
    data = yf.download(ticker, start=start_date, end=end_date) 
    # ---- FIX: Flatten the multi-level column index from yfinance (still needed for yfinance data) ----
    if isinstance(data.columns, pd.MultiIndex):
        data.columns = data.columns.droplevel(1)
    return data

def download_data_latest(ticker, period="1d", interval="15m"):
    data = yf.download(ticker, period=period, interval=interval) 
    # ---- FIX: Flatten the multi-level column index from yfinance (still needed for yfinance data) ----
    if isinstance(data.columns, pd.MultiIndex):
        data.columns = data.columns.droplevel(1)
    return data

def prompt_user(prompt: str):
    try:
        return input(prompt)
    except EOFError:
        return ""

def prompt_ticker(default_ticker=MAIN_TICKER):
    ticker=None
    ticker = prompt_user(f"Enter ETF/stock ticker symbol [Default: {default_ticker}]: ").strip().upper()
    if not ticker:
        print(f"No ticker symbol entered, proceeding with default ticker {default_ticker}")
        ticker = default_ticker
    return ticker

def parse_date(label: str) -> str:
    while True:
        value = prompt_user(f"Enter a single {label} date in YYYY-MM-DD format [Default: {START_DATES}]: ").strip()
        if not value:
            break # Return with empty start date, implies defaults will be used
        try:
            datetime.datetime.strptime(value, "%Y-%m-%d")
            return value
        except ValueError:
            print("Invalid date format. Expected YYYY-MM-DD, e.g. 2025-05-28")


#Prompt the user for a stock ticker and date range.
#Returns: (ticker, start_date, end_date is used to validate the start_dates)
def prompt_ticker_and_date(end_date=END_DATE):
    ticker = prompt_ticker()
    start_date = None
    start_date = parse_date("start")
    if start_date:
        # Validate ordering
        while datetime.datetime.strptime(start_date, "%Y-%m-%d") > datetime.datetime.strptime(end_date, "%Y-%m-%d"):
            print(f"Start date is after end date {end_date}. Please re-enter.")
            start_date = parse_date("start")

    return ticker, start_date

