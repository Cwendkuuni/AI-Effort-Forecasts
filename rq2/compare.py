"""Exploratory application of marginal time ratios to individual prior estimates."""
import csv,math
from pathlib import Path
from statistics import mean
base=Path(__file__).resolve().parent
def read(n):
    with (base/'inputs'/(n+'.csv')).open() as f:return list(csv.DictReader(f))
def save(n,rows):
    with (base/(n+'.csv')).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
