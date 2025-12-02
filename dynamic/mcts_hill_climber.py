import copy
import random
from config_setup import *
from gym_env_trading import TradingOptimizerEnv
from env_backtest import *
from utils_config import prompt_ticker, MAIN_TICKER, END_DATE

n_params = len(StrategyParams().get_config_params().keys())
OUTDIR = "tuning-output"

# Node class remains the same as in the previous example
class Node:
    """A node in the MCTS tree."""
    def __init__(self, state, parent=None):
        self.state = state
        self.parent = parent
        self.children = {}  # Action -> Node mapping
        self.visit_count = 0
        self.cumulative_reward = 0

def select_child(node, exploration_param):
    """Select a child node based on the UCB1 formula."""
    best_child = None
    best_ucb_score = -float('inf')
    
    for child in node.children.values():
        if child.visit_count == 0:
            return child
            
        ucb_score = (child.cumulative_reward / child.visit_count) + \
                    exploration_param * math.sqrt(math.log(node.visit_count) / child.visit_count)
        
        if ucb_score > best_ucb_score:
            best_ucb_score = ucb_score
            best_child = child
            
    return best_child

def backpropagate(node, reward):
    """Update node statistics from the rollout result."""
    while node:
        node.visit_count += 1
        node.cumulative_reward += reward
        node = node.parent

def is_terminal(env, state):
    """Check if a state is terminal. This requires a small hack."""
    temp_env = copy.deepcopy(env)
    temp_env.state = state
    
    # We step with a dummy action to see if it terminates.
    _, _, terminated, truncated, _ = temp_env.step(temp_env.action_space.sample())
    return terminated or truncated


def mcts_save_config(ticker, config, best_reward=None):
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d:%H:%M:%S")
    if best_reward:
        save_file = f"{OUTDIR}/mcts_hc_luckiest_{best_reward}_{timestamp}_{ticker}.json"
        print(f"Saving luckiest (max reward) config found by MCTS-HC as: {save_file}")
        config.save_json(json_file=save_file)
    else:
        save_file = f"{OUTDIR}/mcts_hc_best_config_{timestamp}_{ticker}.json"
        print(f"Saving best config found by MCTS-HC as: {save_file}")
        config.save_json(json_file=save_file)

# FIXME: The `hill_climbing_playout` may need to be adapted for this environment
# to step using the new custom environment's action space.
def hill_climbing_playout(env, state, max_hc_steps=MAX_HC_STEPS):
    temp_env = copy.deepcopy(env)
    temp_env.state = state
    episode_reward = 0
    terminated = False
    truncated = False
    luckiest_config = None
    max_reward = 0

    for _ in range(max_hc_steps):
        if terminated or truncated:
            break
        
        possible_actions = range(temp_env.action_space.n)
        best_reward = -float('inf')
        best_action = None

        # Determine the greedy action by trying each action
        for action in possible_actions:
            temp_env_step = copy.deepcopy(temp_env)
            _, reward, _, _, _ = temp_env_step.step(action)
            if reward > best_reward:
                best_reward = reward
                best_action = action
                best_config = temp_env_step._map_state_to_config(temp_env_step.state)
                print(f"Hill Climber Updated : best action {best_action} best_reward {best_reward} best config {best_config}")
                if best_reward > max_reward: # Update max reward/config if absolute best state
                    max_reward = best_reward
                    luckiest_config = best_config
        
        # FIXME: Not sure what this extra action-step achieves to help the hill climbing algo
        if best_action is not None:
            _, reward, terminated, truncated, _ = temp_env.step(best_action)
            episode_reward += reward

    print(f"Hill Climber : episode ended reward {episode_reward}")
    return episode_reward, luckiest_config, max_reward

def mcts_hybrid_rollout(env, initial_config, iterations=MCTS_HC_MAX_ITER, exploration_param=EXPLORE_PARAM):
    initial_state, _ = env.reset(options={'config': initial_config})
    root_node = Node(initial_state)
    best_exp_reward = 0
    luckiest_config = None
    max_reward = 0

    for _ in range(iterations):
        node = root_node
        while node.children:
            node = select_child(node, exploration_param)
        
        # Expansion Stage
        best_exp_action = None
        if not is_terminal(env, node.state):
            for action in range(env.action_space.n):
                temp_env = copy.deepcopy(env)
                temp_env.state = node.state
                next_state, exp_reward, _, _, _ = temp_env.step(action)
                if exp_reward > max_reward: # Update max reward/config if absolute best state
                    max_reward = exp_reward
                    luckiest_config = temp_env._map_state_to_config(temp_env.state)
                
                # Check for existing children and add if new
                child_exists = False
                for child in node.children.values():
                    if np.array_equal(child.state, next_state):
                        child_exists = True
                        break
                if not child_exists:
                    node.children[action] = Node(next_state, parent=node)
        
        if node.children:
            unvisited_children = [child for child in node.children.values() if child.visit_count == 0]
            if unvisited_children:
                rollout_node = random.choice(unvisited_children)
            else:
                rollout_node = select_child(node, exploration_param)
        else:
            rollout_node = node
        
        # Use our custom hill-climbing playout
        reward, hc_luckiest_config, hc_max_reward = hill_climbing_playout(env, rollout_node.state)
        if hc_max_reward > max_reward:
            max_reward = hc_max_reward
            luckiest_config = hc_luckiest_config
        
        backpropagate(rollout_node, reward)

    best_state = max(root_node.children.values(), key=lambda n: n.visit_count).state
    return best_state, luckiest_config, max_reward


if __name__ == '__main__':
    # Ticker and start date options setup
    parser = argparse.ArgumentParser(description="Execute hybrid MCTS + hill climbing using simulated backtesting for optimal main strategy config")
    parser.add_argument("-t", "--ticker", help="Ticker of ETF/Stock to backtest strategy e.g. QQQ, NVDA")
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
    os.makedirs(OUTDIR, exist_ok=True)
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d:%H:%M:%S")

    # Initialize the environment with the default config
    env = TradingOptimizerEnv(
            ticker=ticker, 
            start_dates=start_dates, 
            end_date=end_date, 
            default_config=initial_config,
            n_params=n_params
    )

    # Run the hybrid MCTS algorithm, passing the initial config
    best_state, luckiest_config, max_reward = mcts_hybrid_rollout(
            env, 
            initial_config, 
            #iterations=2
            iterations=MCTS_HC_MAX_ITER
    )
    best_config = env._map_state_to_config(best_state)

    print(f"MCTS-HC Optimal Config found near: {best_config}")
    mcts_save_config(ticker, best_config)
    if luckiest_config and max_reward > 0:
        print(f"MCTS-HC Max Reward (Luckiest) config found as: {luckiest_config}")
        mcts_save_config(ticker, luckiest_config, best_reward=max_reward)

