# Sample training data (made up)

`train.jsonl` holds eight made-up question and answer pairs in the chat format most fine-tuning tools
accept (`{"messages": [...]}`). It exists so the MLOps pipeline and `check_dataset.py` have something to
run on. It is far too small to train anything: a real adapter needs hundreds to thousands of reviewed
examples. Never put real customer conversations here, and never in Git.
