"""Python 3.10 compatibility entry point for current BS-RoFormer-Infer."""
import sys

try:
    import tomllib  # Python 3.11+
except ModuleNotFoundError:
    import tomli as tomllib

    sys.modules["tomllib"] = tomllib

from bs_roformer.inference import main

if __name__ == "__main__":
    main()
