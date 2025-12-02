import random
import math
from collections import defaultdict
from config_setup import *
from env_backtest import *
from decimal import Decimal, ROUND_HALF_UP
from utils_config import prompt_ticker, MAIN_TICKER, END_DATE
from copy import deepcopy

class ConfigNode:
    """A node in the MCTS tree representing a strategy configuration."""
    def __init__(self, config: StrategyParams, parent=None):
        self.config = config
        self.parent = parent
        self.children = []
        self.wins = 0
        self.visits = 0
        self.max_reward = 0

    def get_uct_score(self, exploration_weight=1.0):
        """Calculate the UCT score for selection."""
        if self.visits == 0:
            return float('inf')
        return (self.wins / self.visits) + exploration_weight * math.sqrt(math.log(self.parent.visits) / self.visits)

def setRandomValue(config_param: ConfigParam):
    if config_param.getType() == bool:
        config_param.val = random.choice([True,False])
    elif config_param.getType() == int:
        config_param.val = random.randrange(config_param.getSettings()['min'], config_param.getSettings()['max']+1, config_param.getSettings()['step_size'])
    elif config_param.getType() == float:
        # Calculate the number of discrete steps
        tmp_decimal = Decimal(config_param.getSettings()['max'] - config_param.getSettings()['min']) / Decimal(config_param.getSettings()['step_size'])
        rounded_decimal = tmp_decimal.quantize(Decimal('1'), rounding=ROUND_HALF_UP)
        num_steps = int(rounded_decimal)
        # Generate a random integer from 0 to num_steps
        random_step = random.randint(0, num_steps)
        # Scale the random step back to the float range
        config_param.val = config_param.getSettings()['min'] + random_step * config_param.getSettings()['step_size']
    return config_param

def changeParamValue(config_param: ConfigParam, max_change_steps_allowed = 2):
    current_value = config_param.getValue()
    if config_param.getType() == bool:
        config_param.setValue(not current_value)
    elif config_param.getType() in [int, float]:
        tmp_decimal = Decimal(config_param.getSettings()['max'] - config_param.getSettings()['min']) / Decimal(config_param.getSettings()['step_size'])
        rounded_decimal = tmp_decimal.quantize(Decimal('1'), rounding=ROUND_HALF_UP)
        max_steps = int(rounded_decimal)

        tmp_decimal = Decimal(current_value - config_param.getSettings()['min']) / Decimal(config_param.getSettings()['step_size'])
        rounded_decimal = tmp_decimal.quantize(Decimal('1'), rounding=ROUND_HALF_UP)
        curr_steps = int(rounded_decimal)

        direction_weights = [curr_steps, max_steps - curr_steps]
        direction = random.choices([-1,1], weights=direction_weights, k=1)[0]

        change_steps = random.randint(1, max_change_steps_allowed)
        if direction == -1 and change_steps > curr_steps:
            change_steps = 1
        elif direction == 1 and change_steps > (max_steps - curr_steps):
            change_steps = 1
        config_param.val = current_value + (direction * change_steps * config_param.getSettings()['step_size'])
    print(f"Changing config param to {config_param.val}")
    return config_param

def get_all_nodes(root):
    nodes = []
    stack = [root]
    while stack:
        curr = stack.pop()
        if curr:
            nodes.append(curr)
            for child in curr.children:
                stack.append(child)
    print(f"all_nodes found {len(nodes)} nodes")
    return nodes

def mcts(initial_config, ticker, start_dates, end_date, max_iterations):
    """Monte Carlo Tree Search implementation."""
    root = ConfigNode(initial_config)
    
    for _ in range(max_iterations):
        # Selection: Traverse the tree to find the best node to expand.
        node = root
        while node.children:
            node = max(node.children, key=lambda c: c.get_uct_score())

        # Expansion: Expand the chosen node by creating a new child for a possible action.
        if node.visits > 0 and len(node.children) < 5:  # Limit expansion for simplicity
            new_config = StrategyParams(deepcopy(node.config))
            print(f"Initialized StrategyParams config object as {new_config}")
            param_to_change = new_config.pick_random_param()
            config_param = changeParamValue(new_config.get_param(param_to_change))
            new_config.set_param_value(param_to_change, config_param.getValue())

            child = ConfigNode(new_config, parent=node)
            node.children.append(child)
            node = child
        
        # Simulation: Run a backtest for the new configuration.
        reward = bt_simulation_step(node.config, ticker, start_dates, end_date)

        node.max_reward = reward
        
        # Backpropagation: Update wins and visits up the tree.
        while node:
            node.visits += 1
            node.wins += reward
            node = node.parent
            
    # After all iterations, return the best configuration found.
    #best_child = max(root.children, key=lambda c: c.wins / c.visits if c.visits > 0 else 0)
    #luckiest_child = max(root.children, key=lambda c: c.max_reward)
    #return best_child.config, (best_child.wins / best_child.visits), luckiest_child.config, luckiest_child.max_reward

    all_nodes = get_all_nodes(root)
    best_win_ratio = 0.0
    best_nodes = [root]
    for node in all_nodes:
        if node.visits and math.isclose(Decimal(node.wins / node.visits), Decimal(best_win_ratio), abs_tol=TOLERANCE):
            best_nodes.append(node)
        elif node.visits and (node.wins / node.visits) > best_win_ratio:
            best_win_ratio = node.wins / node.visits
            best_nodes = [node]

    luckiest_reward = 0.0
    luckiest_nodes = [root]
    for node in all_nodes:
        if math.isclose(Decimal(node.max_reward), Decimal(luckiest_reward), abs_tol=TOLERANCE):
            luckiest_nodes.append(node)
        elif node.max_reward > luckiest_reward:
            luckiest_reward = node.max_reward
            luckiest_nodes = [node]
    return [node.config for node in best_nodes], best_win_ratio, [node.config for node in luckiest_nodes], luckiest_reward

if __name__ == "__main__":
    # Ticker and start date options setup
    parser = argparse.ArgumentParser(description="Execute MCTS using main strategy simulated backtesting for optimal results")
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

    best_configs, best_return, luckiest_configs, luckiest_return = mcts(
            initial_config, 
            ticker, 
            start_dates, 
            end_date, 
            #max_iterations=20
            max_iterations=MCTS_MAX_ITER
    )

    #print(f"Initial Config: {initial_config}")
    OUTDIR = "tuning-output"
    os.makedirs(OUTDIR, exist_ok=True)
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d:%H:%M:%S")

    for index,config in enumerate(best_configs):
        print(f"Optimal Config {index} found by MCTS: {config}")
        save_file = f"{OUTDIR}/mcts_best_config_{index}_{timestamp}_{ticker}.json"
        print(f"Saving best config found by MCTS as: {save_file}")
        config.save_json(json_file=save_file)
    print(f"Approximate optimal reward/return: {best_return:.2f}")

    for index,config in enumerate(luckiest_configs):
        print(f"Luckiest (Max Reward) Config {index} found by MCTS: {config}")
        save_file = f"{OUTDIR}/mcts_luckiest_config_{index}_{timestamp}_{ticker}.json"
        print(f"Saving luckiest (max reward) config found by MCTS as: {save_file}")
        config.save_json(json_file=save_file)
    print(f"Approximate maximum reward/return: {luckiest_return:.2f}")

