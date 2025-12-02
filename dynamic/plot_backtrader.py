from utils_config import *

def plot_data(ticker, start_date, df_plot, bt_stats, df_other_indicators, filename=None):

    buys = bt_stats.buys
    sells = bt_stats.sells
    position_pct = bt_stats.position_pct
    balance_value = bt_stats.balance_value
    buys_dict = {pd.to_datetime(k): v[1] for k, v in buys.items()}
    sells_dict = {pd.to_datetime(k): v[1] for k, v in sells.items()}
    position_pct_dict = {pd.to_datetime(k): truncate_decimal(v*100, 2) for k, v in position_pct.items()}
    balance_gain_pct_dict = {pd.to_datetime(k): truncate_decimal(v*100/INITIAL_CASH, 2) for k, v in balance_value.items()}
    pd_buys = pd.Series(buys_dict).reindex(df_plot.index, fill_value=np.nan)
    pd_sells = pd.Series(sells_dict).reindex(df_plot.index, fill_value=np.nan)
    pd_position_pct = pd.Series(position_pct_dict).reindex(df_plot.index, fill_value=np.nan)
    pd_balance_gain_pct = pd.Series(balance_gain_pct_dict).reindex(df_plot.index, fill_value=np.nan)
    #print(f"df_plot columns are : {df_plot.columns}")

    # Create subplots, one for the main chart and one for the MACD
    fig = make_subplots(rows=4, cols=1, shared_xaxes=True,
            vertical_spacing=0.01,
            row_width=[0.5, 0.3, 0.3, 0.5], # Adjust row ratios for spacing
            specs=[[{"secondary_y": False}], [{"secondary_y": True}], [{"secondary_y": False}], [{"secondary_y": False}]]
    )

    # Add OHLC Candlestick trace to the first subplot
    fig.add_trace(
            go.Candlestick(
                x=df_plot.index, 
                open=df_plot['Open'],
                high=df_plot['High'],
                low=df_plot['Low'],
                close=df_plot['Close'], 
                name='Price'
            ),
            row=1, col=1
    )

    # Add buy/sell markers to the first subplot
    non_null_buys = pd_buys.notna()
    buy_marker_x = df_plot[non_null_buys].index
    buy_marker_y = df_plot[non_null_buys]['Close']
    buy_labels = pd_buys[non_null_buys]
    fig.add_trace(
            go.Scatter(
                    x=buy_marker_x, y=buy_marker_y, mode='markers',
                    marker=dict(symbol='triangle-up', size=10, color='limegreen'),
                    name='Buy Signal',
                    customdata=buy_labels,
                    hovertemplate="(%{x}, Price: %{y})<br>"
                                  "Buy Signal: %{customdata}<br>"
                                   "<extra></extra>"
            ),
            row=1, col=1
    )
    
    #print(f"buy_marker_x type = {type(buy_marker_x)}, value = {buy_marker_x}")
    #print(f"pd_buys type = {type(pd_buys[non_null_buys])}, value = {pd_buys[non_null_buys]}")
    #for key in buy_marker_x:
        #fig.add_annotation(
                #x=key, y=buy_marker_y[key], 
                #text=pd_buys[non_null_buys][key],
                #showarrow=False, 
                #font=dict(size=10, color="darkgray"),
                #xanchor="left",
                #row=1, col=1
        #)

    non_null_sells = pd_sells.notna()
    sell_marker_x = df_plot[non_null_sells].index
    sell_marker_y = df_plot[non_null_sells]['Close']
    sell_labels = pd_sells[non_null_sells]
    fig.add_trace(
            go.Scatter(
                    x=sell_marker_x, y=sell_marker_y, mode='markers',
                    marker=dict(symbol='triangle-down', size=10, color='mediumvioletred'),
                    name='Sell Signal',
                    customdata=sell_labels,
                    hovertemplate="(%{x}, Price: %{y})<br>"
                                  "Sell Signal: %{customdata}<br>"
                                   "<extra></extra>"
            ),
            row=1, col=1
    )

    #for key in sell_marker_x:
        #fig.add_annotation(
                #x=key, y=sell_marker_y[key], 
                #text=pd_sells[non_null_sells][key], 
                #showarrow=False, 
                #font=dict(size=10, color="darkgray"),
                #xanchor="left",
                #row=1, col=1
        #)

    # Add MA lines to first sublot
    fig.add_trace(
            go.Scatter(x=df_plot.index, y=df_plot['short_ma'], name='Short MA', line_color='mediumturquoise'),
            row=1, col=1
    )
    fig.add_trace(
            go.Scatter(x=df_plot.index, y=df_plot['long_ma'], name='Long MA', line_color='plum'),
            row=1, col=1
    )

    # Plot portfolio balance as a gain % in second subplot
    fig.add_trace(
            go.Scatter(
                x=df_plot.index, y=pd_balance_gain_pct,
                mode='lines',
                fill='tozeroy',
                name='Balance Gain %',
                line=dict(color='indianred'),
                fillcolor='lightsalmon',
                opacity=0.8
            ),
            row=2, col=1,
            secondary_y=False
    )

    # Plot position pct in second subplot
    fig.add_trace(
            go.Scatter(
                x=df_plot.index, y=pd_position_pct,
                mode='lines',
                fill='tozeroy',
                name='Position %',
                line=dict(color='mediumseagreen'),
                fillcolor='lightgreen',
                opacity=0.8
            ),
            row=2, col=1,
            secondary_y=False
    )

    # One day in milliseconds = 86400000
    daily_width_ms = 86400000
    # Plot volume in second subplot
    fig.add_trace(
            go.Bar(x=df_plot.index, y=df_plot['Volume'], name='Volume', marker_color='navy', width=daily_width_ms),
            row=2, col=1,
            secondary_y=True
    )

    # Add ROC line to the third subplot
    fig.add_trace(
            go.Scatter(x=df_plot.index, y=df_plot['roc'], name='ROC', line_color='orange'),
            row=3, col=1
    )
    # Add MACD lines to the third subplot
    fig.add_trace(
            go.Scatter(x=df_plot.index, y=df_plot['macd_line'], name='MACD Line', line_color='blue'),
            row=3, col=1
    )
    fig.add_trace(
            go.Scatter(x=df_plot.index, y=df_plot['signal_line'], name='MACD Signal', line_color='lightsteelblue'),
            row=3, col=1
    )
    # Add RSI line to the third subplot
    fig.add_trace(
            go.Scatter(x=df_plot.index, y=df_other_indicators['RSI'], name='RSI', line_color='teal'),
            row=3, col=1
    )
    # Add ADX lines to the third subplot
    fig.add_trace(
            go.Scatter(x=df_plot.index, y=df_other_indicators['ADX'], name='ADX', line_color='mediumpurple'),
            row=3, col=1
    )

    # Add EMA line to the fourth subplot
    fig.add_trace(
            go.Scatter(x=df_plot.index, y=df_other_indicators['EMA'], name='EMA', line_color='olive'),
            row=4, col=1
    )
    # Add Bollinger Bands lines to the fourth subplot
    fig.add_trace(
            go.Scatter(x=df_plot.index, y=df_other_indicators['BBANDS_UPPER'], name='Bollinger Band - Upper', line_color='tan'),
            row=4, col=1
    )
    fig.add_trace(
            go.Scatter(x=df_plot.index, y=df_other_indicators['BBANDS_LOWER'], name='Bollinger Band - Lower', line_color='peru'),
            row=4, col=1
    )

    # Update layout for a cleaner look
    fig.update_layout(
        title=f"{ticker} Backtest Chart, Start date - {start_date}",
        xaxis_rangeslider_visible=False, # Hide the default range slider on the x-axis
        xaxis=dict(autorange=True),
        yaxis=dict(autorange=True),
        height=700,
        bargap=0
        #template='plotly_white'
    )

    plot_file = filename
    if not plot_file:
        plot_file = f"{OUTDIR}/{bt_stats.__class__.__name__}_{ticker}_{start_date}_bt.html"
    fig.write_html(plot_file)

