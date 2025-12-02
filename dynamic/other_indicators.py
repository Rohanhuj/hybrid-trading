from utils_config import *
#from ta import add_all_ta_features
from ta.trend import EMAIndicator, ADXIndicator, MACD, CCIIndicator
from ta.momentum import RSIIndicator
from ta.volatility import BollingerBands

EMA_WINDOW = 20
RSI_WINDOW = 14
BBANDS_WINDOW = 20
BBANDS_DEVIATIONS = 2
ADX_WINDOW = 14
CCI_WINDOW = 20
OTHER_INDICATORS = ['EMA', 'RSI', 'BBANDS', 'ADX', 'CCI']

def compute_other_indicators(df_historical: pd.DataFrame, ticker, end_date, indicators = OTHER_INDICATORS):
    if df_historical.empty:
        raise ValueError("Empty price data provided")
        
    required_cols = ['Open', 'High', 'Low', 'Close', 'Volume']
    missing_cols = [col for col in required_cols if col not in df_historical.columns]
    if missing_cols:
        raise KeyError("Missing required columns: {missing_cols}")
        
    if not set(indicators).issubset(set(OTHER_INDICATORS)):
        raise ValueError("Unsupported indicators requested: {set(OTHER_INDICATORS) - set(indicators)}")

    result_df = df_historical.copy(deep=True)
    for indicator in indicators:
        # Calculate using ta library with explicit type casting
        if indicator == 'EMA':
            result_df[indicator] = EMAIndicator(close=df_historical['Close'], window=EMA_WINDOW).ema_indicator()
        elif indicator == 'RSI':
            result_df[indicator] = RSIIndicator(close=df_historical['Close'], window=RSI_WINDOW).rsi()
        elif indicator == 'BBANDS':
            bb_indicator = BollingerBands(close=df_historical['Close'], window=BBANDS_WINDOW, window_dev=BBANDS_DEVIATIONS)
            result_df['BBANDS_UPPER'] = bb_indicator.bollinger_hband()
            result_df['BBANDS_MIDDLE'] = bb_indicator.bollinger_mavg()
            result_df['BBANDS_LOWER'] = bb_indicator.bollinger_lband()
        elif indicator == 'ADX':
            result_df[indicator] = ADXIndicator(high=df_historical['High'], low=df_historical['Low'], close=df_historical['Close'], window=ADX_WINDOW).adx()
        elif indicator == 'CCI':
            result_df[indicator] = CCIIndicator(high=df_historical['High'], low=df_historical['Low'], close=df_historical['Close'], window=CCI_WINDOW).cci()
                
    return result_df
