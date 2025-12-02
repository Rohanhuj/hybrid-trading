from utils_config import *

class Indicators():
    def __init__(self, strategy):
        strategy.short_ma = strategy.I(self.pandas_ta_sma, strategy.data.Close, strategy.config.short_window)
        strategy.long_ma = strategy.I(self.pandas_ta_sma, strategy.data.Close, strategy.config.long_window)
        strategy.roc = strategy.I(self.pandas_ta_roc, strategy.data.Close, strategy.config.roc_window)
        strategy.macd_results = ta.macd(strategy.data.Close.s, fast=strategy.config.macd_fast, slow=strategy.config.macd_slow, signal=strategy.config.macd_signal, append=False)
        strategy.macd_line = strategy.I(lambda: strategy.macd_results[f'MACD_{strategy.config.macd_fast}_{strategy.config.macd_slow}_{strategy.config.macd_signal}'])
        strategy.signal_line = strategy.I(lambda: strategy.macd_results[f'MACDs_{strategy.config.macd_fast}_{strategy.config.macd_slow}_{strategy.config.macd_signal}'])
        self.is_death_cross = False
        self.is_golden_cross = False
        self.is_uptrend = False
        self.ma_spread_pct = 0.0
        self.prev_ma_spread_pct = 0.0
        self.prev_short_ma = 0
        self.prev_long_ma = 0
        self.price_ma_spread_pct = 0.0
        self.trend_strength = 0.0
        self.set_strategy_indictors(strategy)
    
    def set_strategy_indictors(self, strategy):
        self.short_ma = strategy.short_ma
        self.long_ma = strategy.long_ma
        self.roc = strategy.roc
        self.macd_results = strategy.macd_results
        self.macd_line = strategy.macd_line
        self.signal_line = strategy.signal_line

    def pandas_ta_sma(self, series, length):
        return ta.sma(series.s, length=length)

    def pandas_ta_roc(self, series, length):
        return ta.roc(series.s, length=length)

    def compute(self, strategy):
        self.set_strategy_indictors(strategy)
        self.is_uptrend = strategy.short_ma[-1] > strategy.long_ma[-1]
        self.is_golden_cross = crossover(strategy.short_ma, strategy.long_ma)
        self.is_death_cross = crossover(strategy.long_ma, strategy.short_ma)
        self.ma_spread_pct = (strategy.short_ma[-1] - strategy.long_ma[-1]) / strategy.long_ma[-1]
        self.prev_short_ma = strategy.short_ma[-2]
        self.prev_long_ma = strategy.long_ma[-2]
        if len(strategy.short_ma) >= 2 and strategy.short_ma[-2] is not np.nan and strategy.long_ma[-2] is not np.nan:
            self.prev_ma_spread_pct = (strategy.short_ma[-2] - strategy.long_ma[-2]) / strategy.long_ma[-2]
        else:
            self.prev_ma_spread_pct = 0
        self.price_ma_spread_pct = abs((strategy.data.Close[-1] - strategy.short_ma[-1])) / strategy.short_ma[-1]

        if strategy.roc[-1] is not np.nan and self.ma_spread_pct is not np.nan:
             #self.trend_strength = abs(strategy.roc[-1]) + abs(self.ma_spread_pct * 100)
             # Note : The below definition takes care of a mixed signal from roc vs ma_spread whereas the above definition does not
            self.trend_strength = abs(strategy.config.roc_trend_weight * strategy.roc[-1] + 
                                      (1-strategy.config.roc_trend_weight) * (self.ma_spread_pct * 100)) 
        else:
            self.trend_strength = 0
        #print(self.__dict__)
        #print(f"{self}")

    def __repr__(self):
        outstr='Indicators:'
        params_dict = self.__dict__
        for key in sorted(params_dict.keys()):
            if key not in ['macd_results']:
                if type(params_dict[key]) in [int, bool]:
                    outstr += f"  {key} = {params_dict[key]}"
                elif type(params_dict[key]) == float:
                    outstr += f"  {key} = {truncate_decimal(params_dict[key],2)}"
                elif type(params_dict[key]) == np.bool:
                    outstr += f"  {key} = {bool(params_dict[key])}"
                elif type(params_dict[key]) == np.float64:
                    outstr += f"  {key} = {truncate_decimal(float(params_dict[key]),2)}"
                #elif type(params_dict[key]).__name__ in ('backtesting._util._Indicator', 'backtesting._util._Data'):
                elif type(params_dict[key]).__name__ in ('_Indicator', '_Data'):
                    outstr += f"  {key} = {truncate_decimal(params_dict[key][-1],2)}"

        #print(f"{self.data.index[-1].strftime('%Y-%m-%d')}, price {truncate_decimal(self.data.Close[-1],2)}, uptrend: {self.indicators.is_uptrend}, short:long {self.position.is_short}:{self.position.is_long}, ma(short:long) {truncate_decimal(self.indicators.short_ma[-1],2)}:{truncate_decimal(self.indicators.long_ma[-1],2)}, cross(golden:death) {self.indicators.is_golden_cross}:{self.indicators.is_death_cross}, position:pct {self.position.size}:{truncate_decimal(self.current_position_pct,2)}, shares_lot {self.shares_per_lot}, buy_factor {truncate_decimal(self.buy_factor,2)}, roc {truncate_decimal(self.indicators.roc[-1],2)}, ma_spread_pct(cur:prev) {truncate_decimal(self.indicators.ma_spread_pct,2)}:{truncate_decimal(self.indicators.prev_ma_spread_pct,2)},  trend_strength: {truncate_decimal(self.indicators.trend_strength,1)}")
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
