from datasets import load_dataset

# import pandas as pd

ds = load_dataset("alanwgt/fipex-veiculos-brasil").save_to_disk(
    "/home/bg/dev/fipex-bot/data/raw"
)
