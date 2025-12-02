# Hybrid Trading Research Sandbox

**What this is.** A playground for experimenting with rule‑based equity/ETF strategies, backtesting, and automated parameter search. The repo includes a Backtrader rule engine (current), an earlier Backtesting.py implementation, inverse/short and buy‑and‑hold baselines, Monte Carlo Tree Search (MCTS) tuners, and reinforcement‑learning experiments (custom Gym env + DQN). Yahoo Finance provides data; Plotly HTML charts and trade logs are written under `output/`.

## Repo layout
- `main_strategy_rule_engine.py` — Backtrader strategy with dynamic lot sizing, MA/ROC/MACD signals, and Plotly reporting.
- `main_strategy.py` — Earlier Backtesting.py version of the same dynamic MA/ROC idea (kept for comparison).
- `main_strategy_actions.py`, `helpers.py`, `indicators_backtrader.py`, `other_indicators.py`, `plot_backtrader.py` — Rule helpers, indicator computation, and charting.
- `inv_strategy.py` — Inverse/short momentum strategy (e.g., SQQQ) using ADX/EMA/ROC plus trailing stops.
- `buyhold_strategy.py` — Buy‑and‑hold baseline.
- `config_setup.py`, `utils_config.py`, `config_defaults.json`, `default-configs/` — Parameter schema, defaults, and saved hand‑tuned configs.
- `mcts_config_tuner.py`, `mcts_hill_climber.py`, `mcts_backtest.py` — MCTS and hybrid hill‑climbing tuners around a multi‑horizon reward.
- `gym_env_trading.py`, `dqn_rl_trading.py`, `ppo_rl_trading.py` — Gym environment plus RL training/inference entry points.
- `env_backtest.py` — Reward calculation for tuners/RL.
- `run-strategies.sh` — Quick runner for main, inverse, and buy‑hold strategies.
- Outputs: `output/` (plots, trade JSON) and `tuning-output/` (saved tuned configs).

## Setup
1. Python 3.10+ recommended.
2. Install deps: `pip install -r requirements.txt`
3. Internet is required to fetch Yahoo Finance data (use VPN/proxy if blocked).

## Quick start
- Backtrader rule engine (default TQQQ, multiple start dates):
  - `python main_strategy_rule_engine.py`
- Custom ticker/start:
  - `python main_strategy_rule_engine.py -t NVDA -s 2022-01-01`
- Run all baselines:
  - `bash run-strategies.sh`
- Outputs land in `output/<TICKER>_<START>_bt_trades.json` and a Plotly HTML chart in `output/`.

## Configuring the strategy
- Defaults live in `config_defaults.json`; alternative hand‑tuned sets are under `default-configs/`.
- Load or modify via `StrategyParams.load_json(...)` (see `utils_config.py`).
- Key knobs: MA windows, ROC window/weights, buy/sell factors, trend thresholds, max lots, grace/hold bars, dip‑sell toggle, and `price_long_ma_cross_floor`/`buy_factor_floor`/`buy_factor_ceiling` for sizing behavior.

## Rule engine highlights (Backtrader)
- Indicators: short/long SMA, ROC, MACD line/signal, trend strength blend (ROC + MA spread), and price/MA spreads.
- Buys: golden cross or strong uptrend with ROC/MACD confirmation; scaling when above short/long MAs. Position size uses `shares_per_lot` and a dynamic `buy_factor` capped by floors/ceilings.
- Sells: death cross trims, MACD negative cross with weakening spread, bear‑market confirmation (close), weak‑trend timeouts, and dip‑below‑MA trims. Some events toggle bull/bear flags and reset counters.

## Backtesting (legacy Backtesting.py)
- `python main_strategy.py [-t TQQQ] [-s 2022-01-01]` prints stats and writes `output/<TICKER>_<START>_trades.json`.
- `buyhold_strategy.py` and `inv_strategy.py` follow the same CLI pattern.

## Visualization
- Plotly HTML in `output/`: price candles with MA overlays, buy/sell markers, position %, balance gain %, ROC/MACD/RSI/ADX, EMA, and Bollinger Bands. Open locally in a browser.

## Tuning & RL
- MCTS tuner: `python mcts_config_tuner.py [-t TQQQ]` (multi‑horizon reward; saves configs to `tuning-output/`).
- Hybrid MCTS + hill climbing: `python mcts_hill_climber.py [-t TQQQ]`.
- Gym env: `gym_env_trading.py` defines discrete actions over normalized config space.
- DQN training: `python dqn_rl_trading.py -r` (model saved to `dqn_trading_strategy.zip`; inference/eval paths included). `ppo_rl_trading.py` is available if you want to swap algorithms.

## Data & outputs
- Data: Yahoo Finance via `yfinance` (multi‑index columns are flattened).
- Trades: JSON with buy/sell dates and share counts.
- Plots: HTML saved under `output/`; tuner configs under `tuning-output/`.

## Notes
- Research/education only; no live trading or real capital management.
- RL/tuning scripts can be compute‑heavy—tune `MCTS_MAX_ITER`, `DQN_TIMESTEPS`, etc., before running.
- `sell_on_dip_below_short_ma` and threshold changes can materially alter churn and drawdowns—adjust cautiously.
