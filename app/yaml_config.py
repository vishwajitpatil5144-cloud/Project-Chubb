from pathlib import Path
import yaml

ROOT=Path(__file__).resolve().parents[1]

def load_yaml(name):
    path=ROOT/"config"/name
    return yaml.safe_load(path.read_text(encoding="utf-8"))

def campuses():
    return load_yaml("campuses.yaml")["campuses"]

def rules():
    return load_yaml("rules.yaml")

def departments():
    return load_yaml("departments.yaml")["departments"]
