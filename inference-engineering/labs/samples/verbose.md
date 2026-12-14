Great question! It is important to note that there are actually quite a few different things that could potentially be causing this kind of slowdown, so I would recommend that you take a systematic approach when you are investigating it.

First of all, it would probably be a good idea to start by looking at your latency metrics, because the time to first token (TTFT) and the time per output token (TPOT) are being affected by very different parts of the system, and separating them will facilitate a much faster diagnosis of where the regression is actually coming from.

If it turns out that TTFT is the metric that has been increasing, you should check whether the prompt cache hit rate has dropped, since a change that was made to the beginning of the prompt, such as adding a timestamp or reordering the tool definitions, would mean that the cached prefix is no longer being matched and every request is paying for a full prefill.

You might also want to consider checking whether any of the tools have started returning larger results than before, because every token in a tool result is being read again on every later turn of the agent loop, which can add up surprisingly quickly.

If, on the other hand, TPOT and the overall generation time are what is growing, it would be worth utilizing your logs to see whether the number of output tokens per call has gone up, perhaps because a prompt change made the model more verbose than it was before.

Finally, if you are not able to identify the cause quickly, it might be best to initiate a rollback to the previous release while you continue investigating, so that your users are not affected in the meantime.

I hope this helps, and please feel free to let me know if you have any other questions!
