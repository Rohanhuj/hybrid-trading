from typing import Any

def bear_bars_action(event_type: str, strategy, **kwargs: Any) -> dict[str, Any]:
    # Changes the consecutive_bear_bars counter
    print(f"bear_bars action invoked with args: {event_type}")
    if event_type == 'increment_bear_bars':
        strategy.consecutive_bear_bars += 1
    elif event_type == 'reset_bear_bars':
        strategy.consecutive_bear_bars = 0
    else:
        print(f"bear_bars_action error: received unexpected event {event_type}")
    return {
        "action": "CONTINUE",
        "event_type": event_type,
    }

def market_phase_action(event_type: str, strategy, **kwargs: Any) -> dict[str, Any]:
    # Changes the market_phases (bull vs bear)
    print(f"market_phase action invoked with args: {event_type}")
    if event_type == 'set_bear_market':
        strategy.in_bear_market_phase = True
        strategy.in_bull_market_phase = False
    elif event_type == 'reset_bear_market':
        strategy.in_bear_market_phase = False
    else:
        print(f"market_phase_action error: received unexpected event {event_type}")
    return {
        "action": "CONTINUE",
        "event_type": event_type,
    }

def dynamic_sell_action(event_type: str, strategy, **kwargs: Any) -> dict[str, Any]:
    #Computes a dynamic number of shares to sell based on event_type
    print(f"Dynamic sell action invoked with args: {event_type}")
    shares_to_sell = 0
    if event_type == 'death_cross':
        shares_to_sell = int(strategy.position.size * strategy.config.death_cross_reduction_pct * strategy.buy_factor)
    elif event_type == 'macd_neg_cross':
        shares_to_sell = int(strategy.position.size * strategy.config.weak_trend_reduction_factor * strategy.buy_factor)
        strategy.in_bear_market_phase = True
        strategy.in_bull_market_phase = False
    elif event_type == 'weak_trend':
        shares_to_sell = int(strategy.shares_per_lot * strategy.config.slow_sell_factor)
    elif event_type == 'below_both_ma':
        target_floor_pct_shares = int(
            strategy.config.max_lots * strategy.shares_per_lot * strategy.config.price_long_ma_cross_floor
        )
        if strategy.position.size > target_floor_pct_shares:
            shares_to_sell = int((strategy.position.size - target_floor_pct_shares) * strategy.buy_factor)
    elif event_type == 'below_long_ma':
        shares_to_sell = int(strategy.position.size * strategy.config.weak_trend_reduction_factor * strategy.buy_factor)
    elif event_type == 'below_short_ma':
        shares_to_sell = int(strategy.position.size * strategy.config.weak_trend_reduction_factor * strategy.buy_factor)
    else:
        print(f"dynamic_sell_action error: received unexpected event {event_type}")
    
    if shares_to_sell > 0:
        print(f"{strategy.cur_date}, SELL: removing {shares_to_sell} shares on {event_type}.")

    return {
        "action": "SELL",
        "event_type": event_type,
        "shares_to_sell": shares_to_sell
    }

def dynamic_buy_action(event_type: str, strategy, **kwargs: Any) -> dict[str, Any]:
    #Computes a dynamic number of shares to buy based on event_type
    print(f"Dynamic buy action invoked with args: {event_type}")
    shares_to_buy = 0
    if event_type == 'golden_cross_first_entry':
        shares_to_buy = int(strategy.shares_per_lot * strategy.config.golden_cross_addition_pct)
        shares_to_buy = min(shares_to_buy, strategy.max_possible_shares - strategy.position.size)
        strategy.in_bull_market_phase = True
        strategy.first_entry_made = True
    elif event_type == 'macd_cross_first_entry':
        shares_to_buy = int(strategy.shares_per_lot * strategy.config.golden_cross_addition_pct)
        shares_to_buy = min(shares_to_buy, strategy.max_possible_shares - strategy.position.size)
        strategy.in_bull_market_phase = True
        strategy.first_entry_made = True
    elif event_type == 'golden_macd_cross':
        shares_to_buy = 0
        if strategy.cur_position_pct <= strategy.config.price_long_ma_cross_floor:
            target_shares = int(strategy.config.max_lots * strategy.shares_per_lot * strategy.config.price_long_ma_cross_floor)
            shares_to_buy = target_shares - strategy.position.size
            print(f"{strategy.cur_date}, BUY: {shares_to_buy} shares adding aggressively on Golden/MACD/ROC Crossover (below {strategy.config.price_long_ma_cross_floor*100}%).")
        elif strategy.position.size < strategy.max_possible_shares:
            shares_to_buy = int(strategy.shares_per_lot * strategy.config.long_ma_cross_buy_factor * strategy.buy_factor)
            print(f"{strategy.cur_date}, BUY: {shares_to_buy} shares adding aggressively on Golden/MACD/ROC crossover.")
        shares_to_buy = min(shares_to_buy, strategy.max_possible_shares - strategy.position.size)
        strategy.in_bull_market_phase = True
    elif event_type == 'above_short_ma_no_position':
        shares_to_buy = int(strategy.shares_per_lot * strategy.config.long_ma_cross_buy_factor * strategy.buy_factor)
        shares_to_buy = min(shares_to_buy, strategy.max_possible_shares - strategy.position.size)
    elif event_type == 'above_long_ma':
        shares_to_buy = int(strategy.shares_per_lot * strategy.config.long_ma_cross_buy_factor * strategy.buy_factor)
        shares_to_buy = min(shares_to_buy, strategy.max_possible_shares - strategy.position.size)
    elif event_type == 'above_short_ma':
        if strategy.indicators.ma_spread_pct < 0: # Big bullish indicator if short_ma below long_ma
            shares_to_buy = int(strategy.shares_per_lot * strategy.config.bull_market_addition_factor)
        else: # Buy slower if short ma above long ma (this happens a fair bit)
            shares_to_buy = int(strategy.shares_per_lot * strategy.config.short_ma_cross_buy_factor * strategy.buy_factor)
        shares_to_buy = min(shares_to_buy, strategy.max_possible_shares - strategy.position.size)
    else:
        print(f"dynamic_buy error: received unexpected event {event_type}")

    if shares_to_buy > 0:
        print(f"{strategy.cur_date}, BUY: buying {shares_to_buy} shares on {event_type}.")
        strategy.bars_since_last_entry = 0

    return {
        "action": "BUY",
        "event_type": event_type,
        "shares_to_buy": shares_to_buy
    }

def close_action(event_type: str, strategy, **kwargs: Any) -> dict[str, Any]:
    # Sell all shares
    print(f"Close action invoked with args: {event_type}")
    if event_type == 'bear_market_exit':
        shares_to_sell = strategy.position.size
        strategy.in_bear_market_phase = False
        strategy.consecutive_bear_bars = 0
    else:
        print(f"close_action error: received unexpected event {event_type}")

    if shares_to_sell > 0:
        print(f"{strategy.cur_date}, CLOSE: removing {shares_to_sell} shares on {event_type}.")

    return {
        "action": "CLOSE", 
        "event_type": event_type, 
        "shares_to_sell": shares_to_sell
    }

