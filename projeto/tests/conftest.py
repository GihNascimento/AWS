import json
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))


def make_event(body):
    if isinstance(body, dict):
        return {"body": json.dumps(body)}
    return {"body": body}


def make_event_raw(body):
    return {"body": body}
