import time
from functools import wraps


PRICES = {
    "claude-opus-5-5": {
        "input": 4.000, 
        "output": 20.000,
        "cache_read": 0.200,
        "cache_write": 5.000,
    },
    "claude-sonnet-5-5": {
        "input": 2.000, 
        "output": 10.000,
        "cache_read": 0.100,
        "cache_write": 2.500,
    },
    "claude-haiku-5-5": {
        "input": 0.100, 
        "output": 0.500,
        "cache_read": 0.010,
        "cache_write": 0.125,
    },
}

def track_usage(func):
    @wraps(func)
    def wrapper(*args, **kwargs):

        start = time.perf_counter()
        result = func(*args, **kwargs)
        elapsed = time.perf_counter() - start

        usage = result["usage"]
        price = PRICES[result["model"]]

        cache_read = usage.cache_read_input_tokens or 0
        cache_write = usage.cache_creation_input_tokens or 0

        cost = (
            usage.input_tokens * price["input"]
            + usage.output_tokens * price["output"]
            + cache_read * price["cache_read"]
            + cache_write * price["cache_write"]
        ) / 1_000_000

        result["usage"] = {
            "input_tokens": usage.input_tokens,
            "output_tokens": usage.output_tokens,
            "cache_read_tokens": cache_read,
            "cache_write_tokens": cache_write,
            "cost_usd": round(cost, 5),
            "seconds": round(elapsed, 2),
        }

        return result
    
    return wrapper
