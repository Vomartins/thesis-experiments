import json
import os
import sys

identifier = sys.argv[1]
model = sys.argv[2]
file_path = f"db/{identifier}_{model}_summaries.json"

if not os.path.exists(file_path):
    print(f"Error: File {file_path} not found.")
    sys.exit(1)

if os.path.getsize(file_path) == 0:
    print(f"Error: File {file_path} is empty.")
    sys.exit(1)

with open(file_path, "r") as file:
    data = json.load(file)

print(len(data))
