"""Export the 114-input self-play policy for NumPy inference."""

import argparse
from pathlib import Path

import numpy as np
import torch
from rl_sandbox.training.networks import PolicyNetwork


def export(checkpoint: Path, destination: Path) -> None:
    policy = PolicyNetwork(114, 18)
    policy.load_state_dict(
        torch.load(checkpoint, map_location="cpu", weights_only=True)["state_dict"]
    )
    arrays = {name: value.numpy() for name, value in policy.state_dict().items()}
    np.savez(destination, **arrays)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkpoint", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    export(args.checkpoint, args.destination)
