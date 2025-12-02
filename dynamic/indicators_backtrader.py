from utils_config import *
import backtrader as bt

indicator_keys = ['short_ma', 'long_ma', 'roc', 'macd_line', 'signal_line', 'macd_histogram']
indicator_dict = {key: -1 for key in indicator_keys}

def pandas_ta_indicators(df, config):
    # Add computed indicator columns to dataframe
    indicator_cols = {}
    indicator_cols[f"SMA_{config.short_window}"] = 'short_ma'
    indicator_cols[f"SMA_{config.long_window}"] = 'long_ma'
    indicator_cols[f"ROC_{config.roc_window}"] = 'roc'
    indicator_cols[f"MACD_{config.macd_fast}_{config.macd_slow}_{config.macd_signal}"] = 'macd_line'
    indicator_cols[f"MACDs_{config.macd_fast}_{config.macd_slow}_{config.macd_signal}"] = 'signal_line'
    indicator_cols[f"MACDh_{config.macd_fast}_{config.macd_slow}_{config.macd_signal}"] = 'macd_histogram'

    df.ta.roc(length=config.roc_window, append=True) # e.g. ROC_12
    df.ta.sma(length=config.short_window, append=True) # e.g. SMA_50
    df.ta.sma(length=config.long_window, append=True) # e.g. SMA_200
    df.ta.macd(fast=config.macd_fast, slow=config.macd_slow, signal=config.macd_signal, append=True)

    df.rename(columns = indicator_cols, inplace=True)
    #print(f"Creating Indicators using pandas_ta : {df.columns}")
    return df

class PandasDataWithIndicators(bt.feeds.PandasData):
    lines = tuple(indicator_keys)
    params = tuple(indicator_dict.items())

class ZeroLine(bt.Indicator):
    lines = ('zero_line',)

    # Configure plotting to add a zero line
    plotinfo = dict(
        subplot=True,           # Plot in its own panel
        plotname="Zero Line",   # Set the plot name
        plothlines=[0.0],       # Add a horizontal line at 0.0
        plotlines=dict(
            zero_line=dict(
                ls='--',        # Line style (e.g., dashed)
                alpha=0.5       # Transparency
            )
        )
    )

    def __init__(self):
        # This is where the magic happens: Assign the value 0.0 to the line
        self.lines.zero_line = bt.Max(0.0, 0.0)
        #self.lines.zero_line = 0.0
        #self.lines.zero_line = bt.NumIter(0.0)

"""
class CustomIndicatorsObserver(bt.Observer):
    # The 'score' line will hold the plot-able values
    lines = ('short_ma', 'long_ma', 'roc', 'macd_line', 'signal_line')

    # Configure plotting parameters
    plotinfo = dict(
        plotname='MA,Roc,MACD Indicators', # A friendly name for the plot
        subplot=True,     # Plot in its own panel
        plothlines=dict(
            short_ma=dict(ls='-', color='blue'),
            long_ma=dict(ls='-', color='orange'),
            roc=dict(ls='-', color='pink'),
            macd_line=dict(ls='-', color='cyan'),
            signal_line=dict(ls='-', color='brown'),
        )
    )

    #def __init__(self, **kwargs):
        #super().__init__(**kwargs)

    def next(self):
        self.lines.short_ma = self._owner.indicators.short_ma
        self.lines.long_ma = self._owner.indicators.long_ma
        self.lines.roc = self._owner.indicators.roc
        self.lines.macd_line = self._owner.indicators.macd_line
        self.lines.signal_line = self._owner.indicators.signal_line
"""

class Indicators():
    def __init__(self, strategy):
        print(f"Indicators init: strategy data lines = {strategy.data.lines}")
        print(f"Indicators init: strategy data params = {strategy.data.params}")
        strategy.short_ma = strategy.data.short_ma
        strategy.long_ma = strategy.data.long_ma
        strategy.roc = strategy.data.roc
        strategy.macd_line = strategy.data.macd_line
        strategy.signal_line = strategy.data.signal_line
        strategy.zero_line = ZeroLine()
        strategy.ma_crossover = bt.indicators.CrossOver(strategy.short_ma, strategy.long_ma)
        strategy.macd_crossover = bt.indicators.CrossOver(strategy.macd_line, strategy.signal_line)
        strategy.roc_crossover = bt.indicators.CrossOver(strategy.roc, strategy.zero_line)

        self.is_death_cross = False
        self.is_golden_cross = False
        self.is_uptrend = False
        self.ma_spread_pct = 0.0
        self.prev_ma_spread_pct = 0.0
        self.prev_short_ma = 0
        self.prev_long_ma = 0
        self.price_ma_spread_pct = 0.0
        self.trend_strength = 0.0
        self.roc_pos_cross = False
        self.roc_neg_cross = False
        self.macd_signal_pos_cross = False
        self.macd_signal_neg_cross = False
        self.set_strategy_indictors(strategy)
    
    def set_strategy_indictors(self, strategy):
        self.short_ma = strategy.short_ma
        self.long_ma = strategy.long_ma
        self.roc = strategy.roc
        self.macd_line = strategy.macd_line
        self.signal_line = strategy.signal_line
        self.zero_line = strategy.zero_line

    def compute(self, strategy):
        self.set_strategy_indictors(strategy)
        self.is_uptrend = strategy.short_ma[0] > strategy.long_ma[0]
        self.is_death_cross = False
        self.is_golden_cross = False
        self.macd_signal_pos_cross = False
        self.macd_signal_neg_cross = False
        self.roc_pos_cross = False
        self.roc_neg_cross = False
        if strategy.ma_crossover > 0:
            self.is_golden_cross = True
        elif strategy.ma_crossover < 0:
            self.is_death_cross = True
        if strategy.macd_crossover > 0:
            self.macd_signal_pos_cross = True
        elif strategy.macd_crossover < 0:
            self.macd_signal_neg_cross = True
        if strategy.roc_crossover > 0:
            self.roc_pos_cross = True
        elif strategy.roc_crossover < 0:
            self.roc_neg_cross = True
        self.ma_spread_pct = (strategy.short_ma[0] - strategy.long_ma[0]) / strategy.long_ma[0]
        self.prev_short_ma = strategy.short_ma[-1]
        self.prev_long_ma = strategy.long_ma[-1]
        if len(strategy.short_ma) >= 2 and strategy.short_ma[-1] is not np.nan and strategy.long_ma[-1] is not np.nan:
            self.prev_ma_spread_pct = (strategy.short_ma[-1] - strategy.long_ma[-1]) / strategy.long_ma[-1]
        else:
            self.prev_ma_spread_pct = 0
        self.price_ma_spread_pct = abs((strategy.data.close[0] - strategy.short_ma[0])) / strategy.short_ma[0]

        if strategy.roc[0] is not np.nan and self.ma_spread_pct is not np.nan:
             #self.trend_strength = abs(strategy.roc[0]) + abs(self.ma_spread_pct * 100)
             # Note : The below definition takes care of a mixed signal from roc vs ma_spread whereas the above definition does not
            self.trend_strength = abs(strategy.config.roc_trend_weight * strategy.roc[0] + 
                                      (1-strategy.config.roc_trend_weight) * (self.ma_spread_pct * 100)) 
        else:
            self.trend_strength = 0

    def __repr__(self):
        outstr='Indicators:'
        params_dict = self.__dict__
        for key in sorted(params_dict.keys()):
            if type(params_dict[key]) in [int, bool]:
                outstr += f"  {key} = {params_dict[key]}"
            elif type(params_dict[key]) == float:
                outstr += f"  {key} = {truncate_decimal(params_dict[key],2)}"
            elif type(params_dict[key]) == np.bool:
                outstr += f"  {key} = {bool(params_dict[key])}"
            elif type(params_dict[key]) == np.float64:
                outstr += f"  {key} = {truncate_decimal(float(params_dict[key]),2)}"
            #elif type(params_dict[key]).__name__ in ('_Indicator', '_Data'):
            elif type(params_dict[key]).__name__ in ('LineBuffer', 'backtrader.lineseries.LineSeries', 'backtrader.indicators.macd.MACD'):
                outstr += f"  {key} = {truncate_decimal(params_dict[key][0],2)}"
            elif type(params_dict[key]).__name__ in ('SMA'):
                outstr += f"  {key} = {truncate_decimal(params_dict[key][0],2)}"
            elif type(params_dict[key]).__name__ in ('ZeroLine'):
                #outstr += f"  {key} = {truncate_decimal(params_dict[key][0],1)}"
                pass # Do nothing since value is always zero
            else:
                print(f"Unknown type {type(params_dict[key]).__name__}")

        #print(f"{self.data.index[-1].strftime('%Y-%m-%d')}, price {truncate_decimal(self.data.close[-0],2)}, uptrend: {self.indicators.is_uptrend}, short:long {self.position.is_short}:{self.position.is_long}, ma(short:long) {truncate_decimal(self.indicators.short_ma[-1],2)}:{truncate_decimal(self.indicators.long_ma[-1],2)}, cross(golden:death) {self.indicators.is_golden_cross}:{self.indicators.is_death_cross}, position:pct {self.position.size}:{truncate_decimal(self.current_position_pct,2)}, shares_lot {self.shares_per_lot}, buy_factor {truncate_decimal(self.buy_factor,2)}, roc {truncate_decimal(self.indicators.roc[-1],2)}, ma_spread_pct(cur:prev) {truncate_decimal(self.indicators.ma_spread_pct,2)}:{truncate_decimal(self.indicators.prev_ma_spread_pct,2)},  trend_strength: {truncate_decimal(self.indicators.trend_strength,1)}")
        return outstr

"""
Stock Market (ETF/Stock) Indicator Design Principles :

  -  Indicators are like sensors and their movement/action is modelled via events that are triggered when they cross certain thresholds

  -  Some indicators are computed as series (e.g. sma, macd i.e. they are formula or function based) or they can be computed iteratively 
     upon the next value becoming available in the series (e.g. in next() block during back-testing)

  -  Indicators can be simple or complex (compound or combinatorial)

    - Simple Indicators : These are indicators that use data alongwith some configuration parameter e.g. a window to compute a value 
      (e.g. sma, or macd). The basic programming types to model them can be bool, int, float.

    - Complex Indicators : These are combinatorial by definition i.e. they require some function/logic to be computed and typically
      require other simple indicator values to be computed first in order for their value to be derived (e.g. is_uptrend)
      Again the basic programming type to model these can be bool, int, float. But these can also be multi-dimensional.

  - Conditions are derived from indicators (simple or complex) in order to generate an event or a buy/sell signal/trigger:

    - Conditional clauses are typically of the form :

    - Compute indicator (simple first followed by complex)

    - Generate a clause that checks (if, then, else, not) for some threshold crossing (e.g. 0 cross, or high-watermark, low-watermark etc)

    - Combine multiple conditional clauses using logical operators (if, then, else, not) to trigger an event or not

    - Based on a single event or a succession of events, trigger a recommended action buy/sell etc.

    - A whole other area is portfolio allocation, or position scaling, i.e. how much to buy/sell, or what price to set stop-loss at etc.
      - At a minimum the conditional event trigger should also indicate the confidence level and/or strength factor, such
        that it can signal/influence the buy/sell factor (e.g. weak signal implies slow or no action etc.)

An interesting question is how to model macroeconomic scenarios/factors or market regime situations (high market volatility) and how they
can affect these indicators, thresholds, conditions, and position/allocation factors. My view is that the algorithm should be implemented
in such a way that market conditions should largely just impact the threshold/config criteria i.e. if market regime changes, we 
the algorithm should be smart enought to simply switch to using a new set of threshold values, and using a new indicator selection mask 
(e.g. use ema instead of sma, or use different lookback window sizes for ma computation).
"""
