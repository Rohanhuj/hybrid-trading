import gymnasium as gym
from gymnasium import spaces
import numpy as np
from env_backtest import bt_simulation_step
from utils_config import StrategyParams

N_PARAMS = 34
MAX_EPISODE_STEPS = 20

class TradingOptimizerEnv(gym.Env):
    """A custom gym environment for a trading strategy optimization problem."""
    # Specify the metadata for render modes
    metadata = {"render_modes": ["human", "rgb_array"], "render_fps": 4}

    def __init__(self, ticker, start_dates, end_date, default_config=None, n_params=N_PARAMS, render_mode=None):
        super().__init__()
        
        # Ensure the render mode is valid
        assert render_mode is None or render_mode in self.metadata["render_modes"]
        self.render_mode = render_mode

        self.n_params = n_params

        # Action space: One action for each configurable parameter.
        # Action 0-33(n_params-1): Change a specific parameter (see config_defaults.json for parameters)
        # Last Action 34(n_params): Do nothing (or represent a termination signal)
        self.action_space = spaces.Discrete(n_params+1) 
        
        # Observation space: The current configuration parameters.
        self.observation_space = spaces.Box(low=-0.0, high=1.0, shape=(n_params,), dtype=np.float32)

        self.ticker = ticker
        self.start_dates = start_dates
        self.end_date = end_date
        
        self.current_step = 0
        self.max_episode_steps = MAX_EPISODE_STEPS # Or whatever termination condition you want

        self.default_config = default_config
        if self.default_config:
            self.state = self.default_config.to_array()
        else:
            # Initial config should be part of the state
            self.state = self.observation_space.sample()
            #self.state = np.array([0.0 for i in range(0,n_params)]) # Null initial config
        
    def _map_state_to_config(self, state):
        """Helper to convert the observation space array back to your StrategyParams object."""
        # This implementation will depend on how your StrategyParams class works.
        # Example:
        config = StrategyParams()
        config.from_array(state)
        print(f"Env map_state_to_config : config = \n{config}")
        return config

    def reset(self, seed=None, options=None):
        super().reset(seed=seed)

        options = options if options is not None else {}

        if 'config' in options:
            # If a config is provided in options, use it
            provided_config = options['config']
            # Ensure the provided config is converted to the standard array format
            self.state = provided_config.to_array()
        else:
            # Otherwise, reset to a random state
            self.state = self.observation_space.sample()

        self.current_step = 0
        print(f"env.reset invoked with state as {self.state}")
        return self.state, {}

    def step(self, action):
        self.current_step += 1
        
        #print(f"Executing step {self.current_step}")
        # Map the action from discrete space to a config parameter change
        if action < self.n_params:
            param_to_change_index = action
            # The logic to change a parameter based on the action
            # For example, simply add a small random value
            change_value = np.random.uniform(-0.2, 0.2)
            self.state[param_to_change_index] += change_value
            self.state = np.clip(self.state, self.observation_space.low, self.observation_space.high)
            print(f"Step {self.current_step}, Changing parameter {param_to_change_index} to {self.state[param_to_change_index]}")
        # Last Action (34) could be a no-op or termination signal
        
        # After updating the state, we run the simulation for this new config
        current_config = self._map_state_to_config(self.state)
        reward = bt_simulation_step(current_config, self.ticker, self.start_dates, self.end_date)
        
        # Define termination conditions
        terminated = False
        truncated = self.current_step >= self.max_episode_steps
        
        info = {}
        
        return self.state, reward, terminated, truncated, info

    def render(self, mode="human"):
        # Implement visualization of your trading state
        if self.render_mode == "human":
            #print(f"Current Step: {self.current_step}, Position: {self.position}") 
            pass

    def close(self):
        pass

# Example of how the MCTS main loop would use the new `step` function
if __name__ == '__main__':
    # Initialize the environment
    env = TradingOptimizerEnv(ticker=MAIN_TICKER, start_dates=['2020-01-01'], end_date='2021-01-01')

    # Example of a single step
    action = 0 # Corresponds to changing the first parameter
    observation, reward, terminated, truncated, info = env.step(action)
    print(f"Action: {action}, New Observation: {observation}, Reward: {reward}")


