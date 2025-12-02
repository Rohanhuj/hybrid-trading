
def POSITION(strategy):
    return strategy.position.size > 0

def POSITION_ABOVE_FLOOR(strategy):
    return strategy.cur_position_pct > strategy.config.price_long_ma_cross_floor

def POSITION_BELOW_MAX(strategy):
    return strategy.position.size < strategy.max_possible_shares

def UPTREND(strategy):
    return strategy.indicators.is_uptrend

def BEAR_MARKET(strategy):
    return strategy.in_bear_market_phase

def BULL_MARKET(strategy):
    return strategy.in_bull_market_phase

def DEATH_CROSS(strategy):
    return strategy.indicators.is_death_cross

def GOLDEN_CROSS(strategy):
    return strategy.indicators.is_golden_cross

def PRICE_RISING(strategy):
    return strategy.data.close[0] > strategy.data.close[-1]

def PRICE_FALLING(strategy):
    return strategy.data.close[0] < strategy.data.close[-1]

def PRICE_ABOVE_SHORT_MA(strategy):
    return strategy.data.close[0] > strategy.indicators.short_ma[0]

def PRICE_BELOW_SHORT_MA(strategy):
    return strategy.data.close[0] < strategy.indicators.short_ma[0]

def PRICE_ABOVE_LONG_MA(strategy):
    return strategy.data.close[0] > strategy.indicators.long_ma[0]

def PRICE_BELOW_LONG_MA(strategy):
    return strategy.data.close[0] < strategy.indicators.long_ma[0]

def MA_SPREAD_RISING(strategy):
    return strategy.indicators.ma_spread_pct > strategy.indicators.prev_ma_spread_pct

def MA_SPREAD_FALLING(strategy):
    return strategy.indicators.ma_spread_pct < strategy.indicators.prev_ma_spread_pct

def MA_SPREAD_FALLING_STRONG(strategy):
    return strategy.indicators.prev_ma_spread_pct - strategy.indicators.ma_spread_pct > strategy.config.ma_spread_threshold_strong_trend

def MA_SPREAD_RISING_STRONG(strategy):
    return strategy.indicators.ma_spread_pct - strategy.indicators.prev_ma_spread_pct > strategy.config.ma_spread_threshold_strong_trend

def MA_SPREAD_TREND_STRONG(strategy):
    return strategy.indicators.ma_spread_pct > strategy.config.ma_spread_threshold_strong_trend

def PRICE_MA_SPREAD_STRONG(strategy):
    return strategy.indicators.price_ma_spread_pct > strategy.config.price_ma_spread_threshold_strong_trend

def ROC_ABOVE_ZERO(strategy):
    return strategy.indicators.roc[0] > 0

def ROC_BELOW_ZERO(strategy):
    return strategy.indicators.roc[0] < 0

def ROC_NEG_CROSS(strategy):
    return strategy.indicators.roc_neg_cross

def ROC_POS_CROSS(strategy):
    return strategy.indicators.roc_pos_cross

def ROC_RISING(strategy):
    return strategy.indicators.roc[0] > strategy.indicators.roc[-1]

def ROC_FALLING(strategy):
    return strategy.indicators.roc[0] < strategy.indicators.roc[-1]

def ROC_BELOW_WEAK_TREND_THRESHOLD(strategy):
    return strategy.indicators.roc[0] < strategy.config.weak_trend_roc_threshold

def ROC_BELOW_MODERATE_THRESHOLD_SELL(strategy):
    return strategy.indicators.roc[0] < strategy.config.moderate_roc_threshold_sell

def ROC_ABOVE_MODERATE_THRESHOLD_BUY(strategy):
    return strategy.indicators.roc[0] > strategy.config.moderate_roc_threshold_buy

def ROC_ABOVE_AGGRESSIVE_THRESHOLD(strategy):
    return strategy.indicators.roc[0] > strategy.config.aggressive_roc_threshold_buy

def ROC_ABOVE_ULTRA_AGGRESSIVE_THRESHOLD(strategy):
    return strategy.indicators.roc[0] > strategy.config.ultra_aggressive_roc_threshold_buy

def MACD_NEG_CROSS(strategy):
    return strategy.indicators.macd_signal_neg_cross

def MACD_POS_CROSS(strategy):
    return strategy.indicators.macd_signal_pos_cross

def TRADABLE_TREND_STRENGTH(strategy):
    return strategy.indicators.trend_strength > strategy.config.trade_min_trend_strength

def SELL_DIP_BELOW_SHORT_MA(strategy):
    return strategy.config.sell_on_dip_below_short_ma

def INITIAL_WARM_UP_DONE(strategy):
    return strategy.bars_initial_warm_up >= strategy.config.initial_trend_check_bars

def FIRST_ENTRY_DONE(strategy):
    return strategy.first_entry_made

def ENTRY_GRACE_BARS_EXCEEDED(strategy):
    return strategy.bars_since_last_entry > strategy.config.grace_period_after_entry

def BEAR_MARKET_BARS_EXCEEDED(strategy):
    return strategy.consecutive_bear_bars >= strategy.config.bear_market_confirmation_bars

def WEAK_TREND_HOLD_BARS_EXCEEDED(strategy):
    return strategy.consecutive_bear_bars >= strategy.config.weak_trend_hold_bars

def MACD_ABOVE_ZERO(strategy):
    return strategy.indicators.signal_line[0] > 0

def MACD_BELOW_ZERO(strategy):
    return strategy.indicators.signal_line[0] < 0
