from config_setup import *
from gym_env_trading import TradingOptimizerEnv
from env_backtest import *
from utils_config import prompt_ticker, MAIN_TICKER, END_DATE
import gymnasium as gym
from stable_baselines3 import DQN
from stable_baselines3.common.vec_env import DummyVecEnv

N_PARAMS = len(StrategyParams().get_config_params().keys())
OUTDIR = "tuning-output"
DQN_BUFSIZE = 1000
DQN_TIMESTEPS = 1000
DQN_MODEL_FILE = "dqn_trading_strategy.zip"


def train_dqn_agent(ticker, start_dates, end_date, initial_config, 
                    n_params=N_PARAMS, render_mode="rgb_array", 
                    model_path=DQN_MODEL_FILE, total_timesteps=DQN_TIMESTEPS):
    """
    Creates, trains, and saves a DQN agent.
    """
    gym_env = TradingOptimizerEnv(
            ticker=ticker,
            start_dates=start_dates, 
            end_date=end_date, 
            default_config=initial_config,
            n_params=n_params,
            render_mode=render_mode
    )

    env = DummyVecEnv([lambda: gym_env])

    # Create a DQN model
    model = DQN('MlpPolicy', env, verbose=1, learning_rate=0.0001, buffer_size=DQN_BUFSIZE,
                exploration_fraction=0.1, exploration_final_eps=0.02)

    # Train the agent
    print("Starting DQN training...")
    model.learn(total_timesteps=total_timesteps)
    print("Training finished.")

    # Save the trained model
    model.save(model_path)
    print(f"Model saved to {model_path}")

def run_inference(ticker, start_dates, end_date, config, 
                  n_params=N_PARAMS, render_mode="human", 
                  model_path=DQN_MODEL_FILE):

    gym_env = TradingOptimizerEnv(
            ticker=ticker,
            start_dates=start_dates, 
            end_date=end_date, 
            default_config=config,
            n_params=n_params,
            render_mode=render_mode
    )

    env = DummyVecEnv([lambda: gym_env])

    #Loads a saved model and runs a single inference episode.
    if not os.path.exists(model_path):
        print(f"Error: Model file not found at {model_path}")
        return

    print(f"Loading model from {model_path}...")
    model = DQN.load(model_path, env=env)

    print("Running inference with loaded model...")
    obs = env.reset()
    done = False
    total_reward = 0
    while not done:
        # Use predict with deterministic=True for reliable inference
        action, _states = model.predict(obs, deterministic=True)
        obs, reward, terminated, truncated = env.step(action)
        total_reward += reward[0] # Reward comes as a list from DummyVecEnv
        done = terminated[0] or truncated[0]
        env.render()

    print(f"Total reward on inference run: {total_reward}")

# Function to evaluate the policy's performance on a specific configuration
def eval_policy_on_config(ticker, start_dates, end_date, config, 
                              n_params=N_PARAMS, render_mode="human", 
                              model_path=DQN_MODEL_FILE, num_episodes=5):
    """
    Evaluates a trained model on a specific configuration over multiple episodes.
    """
    gym_env = TradingOptimizerEnv(ticker=ticker,
                                    start_dates=start_dates, 
                                    end_date=end_date, 
                                    default_config=config,
                                    n_params=n_params,
                                    render_mode=render_mode
    )

    env = DummyVecEnv([lambda: gym_env])

    if not os.path.exists(model_path):
        print(f"Error: Model file not found at {model_path}")
        return

    print(f"Loading model from {model_path}...")
    model = DQN.load(model_path, env=env)

    print("Running inference with loaded model...")
    total_rewards = []

    for _ in range(num_episodes):
        obs = env.reset()
        done = False
        episode_reward = 0
        while not done:
            action, _ = model.predict(obs, deterministic=True)
            obs, reward, terminated, truncated = env.step(action)
            episode_reward += reward[0]
            done = terminated or truncated
        total_rewards.append(episode_reward)

    mean_reward = np.mean(total_rewards)
    print(f"Mean reward for config '{config}': {mean_reward}")
    return mean_reward


if __name__ == '__main__':
    # Ticker and start date options setup
    parser = argparse.ArgumentParser(description="Execute DQN Reinforcement Learning algorithm using simulated backtesting for optimal main strategy config")
    parser.add_argument("-t", "--ticker", help="Ticker of ETF/Stock to backtest strategy e.g. QQQ, NVDA")
    parser.add_argument("-r", "--run_training", action="store_true", default=False, help="Train the model")
    parser.add_argument("--verbose", action="store_true", default=True, help="Enable verbose output (Note : currently not supported, verbose always enabled).")
    args = parser.parse_args()

    if args.ticker:
        ticker = args.ticker
    else:
        ticker = MAIN_TICKER

    start_dates = MCTS_START_DATES
    end_date = END_DATE

    initial_config = StrategyParams() # Initialize with defaults
    initial_config.load_json() # Useful only if current defaults are different from original defaults
    print(f"Initialized StrategyParams config object as {initial_config}")

    #print(f"Initial Config: {initial_config}")
    #os.makedirs(OUTDIR, exist_ok=True)
    #timestamp = datetime.datetime.now().strftime("%Y-%m-%d:%H:%M:%S")

    if args.run_training:
        # --- Training ---
        train_dqn_agent(ticker, start_dates, end_date, initial_config)

    # --- Inference ---
    # Run an inference episode with the saved model
    #run_inference(ticker, start_dates, end_date, initial_config)
    eval_policy_on_config(ticker, start_dates, end_date, initial_config)

