from decimal import Decimal, ROUND_DOWN
import random
import math

MCTS_START_DATES = {
    "10-year": "2014-07-01", 
    "5-year": "2019-07-01", 
    "3-year": "2021-07-01", 
    "1-year": "2024-07-01"
}
MCTS_MAX_ITER = 1000
TOLERANCE = 1e-9 # A common small value for floating-point comparisons
EXPLORE_PARAM = 1.4
#MCTS_HC_MAX_ITER = 20
MCTS_HC_MAX_ITER = 2
MAX_HC_STEPS = 10
#MAX_HC_STEPS = 5

ShortWindow = {
    'default': 35,
    'min': 20,
    'max': 60,
    'step_size': 5
}
LongWindow = {
    'default': 150,
    'min': 125,
    'max': 250,
    'step_size': 5
}
RocWindow = {
    'default': 10,
    'min': 5,
    'max': 20,
    'step_size': 1
}
MacdFast = {
    'default': 12,
    'min': 5,
    'max': 20,
    'step_size': 1
}
MacdSlow = {
    'default': 26,
    'min': 20,
    'max': 40,
    'step_size': 2
}
MacdSignal = {
    'default': 9,
    'min': 5,
    'max': 25,
    'step_size': 1
}
MaxLots = {
    'default': 5,
    'min': 1,
    'max': 10,
    'step_size': 1
}
InitialTrendCheckBars = {
    'default': 5,
    'min': 1,
    'max': 20,
    'step_size': 1
}
BearMarketConfirmationBars = {
    'default': 90,
    'min': 30,
    'max': 150,
    'step_size': 30
}
WeakTrendHoldBars = {
    'default': 90,
    'min': 30,
    'max': 120,
    'step_size': 10
}
GracePeriodAfterEntry = {
    'default': 5,
    'min': 1,
    'max': 20,
    'step_size': 1
}
SellOnDipBelowShortMa = {
    'default': True,
}
GoldenCrossAdditionPct = {
    'default': 1.0,
    'min': 0.0,
    'max': 1.0,
    'step_size': 0.1
}
DeathCrossReductionPct = {
    'default': 0.5,
    'min': 0.0,
    'max': 1.0,
    'step_size': 0.1
}
LongMaCrossBuyFactor = {
    'default': 0.8,
    'min': 0.0,
    'max': 1.0,
    'step_size': 0.1
}
ShortMaCrossBuyFactor = {
    'default': 0.6,
    'min': 0.0,
    'max': 1.0,
    'step_size': 0.1
}
BearMarketReductionFactor = {
    'default': 0.2,
    'min': 0.0,
    'max': 1.0,
    'step_size': 0.1
}
BullMarketAdditionFactor = {
    'default': 0.8,
    'min': 0.0,
    'max': 1.0,
    'step_size': 0.1
}
WeakTrendReductionFactor = {
    'default': 0.1,
    'min': 0.0,
    'max': 1.0,
    'step_size': 0.005
}
SlowSellFactor = {
    'default': 0.05,
    'min': 0.0,
    'max': 1.0,
    'step_size': 0.005
}
MaSpreadThresholdStrongTrend = {
    'default': 0.005,
    'min': 0.0,
    'max': 0.2,
    'step_size': 0.005
}
PriceMaSpreadThresholdWeakTrend = {
    'default': 0.025,
    'min': 0.0,
    'max': 0.2,
    'step_size': 0.005
}
PriceMaSpreadThresholdStrongTrend = {
    'default': 0.05,
    'min': 0.0,
    'max': 0.5,
    'step_size': 0.025
}
ModerateRocThresholdBuy = {
    'default': 0.5,
    'min': 0.0,
    'max': 5,
    'step_size': 0.025
}
ModerateRocThresholdSell = {
    'default': -2.0,
    'min': -10.0,
    'max': 0.0,
    'step_size': 0.5
}
AggressiveRocThresholdBuy = {
    'default': 1.0,
    'min': 0.0,
    'max': 10.0,
    'step_size': 0.5
}
UltraAggressiveRocThresholdBuy = {
    'default': 5.0,
    'min': 0.0,
    'max': 20,
    'step_size': 0.5
}
WeakTrendRocThreshold = {
    'default': 1.0,
    'min': 0.0,
    'max': 5.0,
    'step_size': 0.5
}
PriceLongMaCrossFloor = {
    'default': 0.5,
    'min': 0.0,
    'max': 1.0,
    'step_size': 0.1
}
BuyFactorFloor = {
    'default': 0.2,
    'min': 0.1,
    'max': 1.0,
    'step_size': 0.1
}
BuyFactorCeiling = {
    'default': 1.0,
    'min': 0.5,
    'max': 1.0,
    'step_size': 0.5
}
MaxTrendStrength = {
    'default': 30.0,
    'min': 10.0,
    'max': 50.0,
    'step_size': 2.0
}
TradeMinTrendStrength = {
    'default': 10.0,
    'min': 1.0,
    'max': 15.0,
    'step_size': 1.0
}
RocTrendWeight = {
    'default': 0.4,
    'min': 0.0,
    'max': 1.0,
    'step_size': 0.05
}


def truncate_decimal(number, decimals):
    """
    Truncates a number to a specified number of decimal places
    with high precision.
    """
    # Create a quantization exponent
    exponent = Decimal("1e-" + str(decimals))

    # Convert the number to a Decimal and quantize with ROUND_DOWN
    decimal_number = Decimal(str(number))
    return decimal_number.quantize(exponent, rounding=ROUND_DOWN)


class ConfigParam():

    def __init__(self, type_, settings):
        if type_ not in [int, float, bool]:
            raise ValueError(f"Incorrect type {type_}. Supported types are int, float and bool")
        self.type = type_
        self.settings = settings
        self.val = settings['default']

    def getValue(self):
        return self.val

    def getScaledFloatValue(self): # Uses min-max and returns normalized float value from 0.0 to 1.0
        if self.type == bool:
            return float(self.val)
        elif self.type in [int, float]:
            range_extent = self.settings['max'] - self.settings['min']
            return (self.val - self.settings['min']) / range_extent
        return None

    def setScaledFloatValue(self, val_fp): # Converts a normalized float into a discretized value based on min,max,steps
        val_fp = float(val_fp)
        if self.type == bool:
            new_val = bool(val_fp >= 0.5)
        elif self.type in [int, float]:
            range_extent = self.settings['max'] - self.settings['min']
            val_steps = round((val_fp * range_extent) / self.settings['step_size'])
            discrete_value = self.settings['min'] + val_steps * self.settings['step_size']
            discrete_value = max(self.settings['min'], min(self.settings['max'], discrete_value)) # Clamp value in range
            if self.type == int:
                new_val = int(discrete_value)
            else:
                new_val = discrete_value
        else:
            raise TypeError(f"ConfigParam has unsupported type")
        #print(f"Config param : float_value={val_fp}, old-value={self.val}, new-value={new_val}")
        self.val = new_val

    def getType(self):
        return self.type

    def getSettings(self):
        return self.settings

    def setValue(self, value):
        # TODO: Add code to validate the value, based on self.type
        if self.type == bool:
            if type(value) != bool:
                raise ValueError(f"ConfigParam failed: set boolean value {value}, non-boolean error")
        elif self.type == int:
            if not (self.settings['min'] <= value <= self.settings['max']):
                raise ValueError(f"ConfigParam failed: to set integer value {value}, range check error")
            if (value - self.settings['min']) % self.settings['step_size'] != 0:
                raise ValueError(f"ConfigParam Failed: set integer value {value}, discrete step check error")
        elif self.type == float:
            if not (truncate_decimal(self.settings['min'],5) <= truncate_decimal(value,5) <= truncate_decimal(self.settings['max'],5)):
                raise ValueError(f"ConfigParam Failed: set float value {value}, range check error")
            remainder = Decimal(value - self.settings['min']) % Decimal(self.settings['step_size'])
            if not (math.isclose(remainder, 0.0, abs_tol=TOLERANCE) or math.isclose(remainder, self.settings['step_size'], abs_tol=TOLERANCE)):
                raise ValueError(f"ConfigParam Failed: set float value {value}, discrete step check error")
        else:
            raise ValueError(f"ConfigParam Failed: invalid type {self.type} found")
        self.val = value

    def resetDefault(self):
        self.val = self.settings['default']


class ConfigParams():
    def __init__(self):
    # ConfigParam with a name, value, type, and default, and min(ge), max(le)
        self.short_window = ConfigParam(type_=int, settings=ShortWindow)
        self.long_window = ConfigParam(type_=int, settings=LongWindow)
        self.roc_window = ConfigParam(type_=int, settings=RocWindow)
        self.max_lots = ConfigParam(type_=int, settings=MaxLots)
        self.initial_trend_check_bars = ConfigParam(type_=int, settings=InitialTrendCheckBars)
        self.macd_fast = ConfigParam(type_=int, settings=MacdFast)
        self.macd_slow = ConfigParam(type_=int, settings=MacdSlow)
        self.macd_signal = ConfigParam(type_=int, settings=MacdSignal)
        self.roc_trend_weight = ConfigParam(type_=float, settings=RocTrendWeight)

        self.bear_market_confirmation_bars = ConfigParam(type_=int, settings=BearMarketConfirmationBars)
        self.weak_trend_hold_bars = ConfigParam(type_=int, settings=WeakTrendHoldBars)
        self.grace_period_after_entry = ConfigParam(type_=int, settings=GracePeriodAfterEntry)

        self.sell_on_dip_below_short_ma = ConfigParam(type_=bool, settings=SellOnDipBelowShortMa)

        self.golden_cross_addition_pct = ConfigParam(type_=float, settings=GoldenCrossAdditionPct)
        self.death_cross_reduction_pct = ConfigParam(type_=float, settings=DeathCrossReductionPct)
        self.long_ma_cross_buy_factor = ConfigParam(type_=float, settings=LongMaCrossBuyFactor)
        self.short_ma_cross_buy_factor = ConfigParam(type_=float, settings=ShortMaCrossBuyFactor)
        self.bear_market_reduction_factor = ConfigParam(type_=float, settings=BearMarketReductionFactor)
        self.bull_market_addition_factor = ConfigParam(type_=float, settings=BullMarketAdditionFactor)
        self.weak_trend_reduction_factor = ConfigParam(type_=float, settings=WeakTrendReductionFactor)
        self.slow_sell_factor = ConfigParam(type_=float, settings=SlowSellFactor)

        self.ma_spread_threshold_strong_trend = ConfigParam(type_=float, settings=MaSpreadThresholdStrongTrend)
        self.price_ma_spread_threshold_weak_trend = ConfigParam(type_=float, settings=PriceMaSpreadThresholdWeakTrend)
        self.price_ma_spread_threshold_strong_trend = ConfigParam(type_=float, settings=PriceMaSpreadThresholdStrongTrend)
        self.moderate_roc_threshold_buy = ConfigParam(type_=float, settings=ModerateRocThresholdBuy)
        self.moderate_roc_threshold_sell = ConfigParam(type_=float, settings=ModerateRocThresholdSell)
        self.aggressive_roc_threshold_buy = ConfigParam(type_=float, settings=AggressiveRocThresholdBuy)
        self.ultra_aggressive_roc_threshold_buy = ConfigParam(type_=float, settings=UltraAggressiveRocThresholdBuy)
        self.max_trend_strength = ConfigParam(type_=float, settings=MaxTrendStrength)
        self.trade_min_trend_strength = ConfigParam(type_=float, settings=TradeMinTrendStrength)
        self.weak_trend_roc_threshold = ConfigParam(type_=float, settings=WeakTrendRocThreshold)
        self.price_long_ma_cross_floor = ConfigParam(type_=float, settings=PriceLongMaCrossFloor)
        self.buy_factor_floor = ConfigParam(type_=float, settings=BuyFactorFloor)
        self.buy_factor_ceiling = ConfigParam(type_=float, settings=BuyFactorCeiling)

