from dataclasses import dataclass


@dataclass(frozen=True)
class PolicyDefaults:
    text: str = """source = ["src/*"]
tests = ["tests/*"]
verify = [["true"]]
red = ["false"]
"""
