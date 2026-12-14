Measure TTFT and TPOT separately. They point to different causes.

If TTFT went up:

1. Check the prompt cache hit rate.
2. Look for a new timestamp or a new tool order at the top of the prompt. Either change breaks the cached prefix.
3. Check the size of each tool result. The agent reads every tool result again on each later turn.

If TPOT or total time went up:

1. Compare the output tokens per call before and after the release.
2. Look for a prompt change that made the answers longer.

If you do not find the cause in one hour, roll back to the previous release. Continue the investigation after the rollback.
