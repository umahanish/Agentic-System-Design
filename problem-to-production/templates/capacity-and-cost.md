# Capacity and cost model: <name>

> Stages 2, 3 and 6. Every number has a source and a date. Labs 2 and 3 compute the same tables.

## Traffic

| Input | Value | Source |
|---|---|---|
| Customers | | |
| Share active per day | | |
| Conversations per active customer per day | | |
| Turns per conversation | | |
| Peak-to-average factor | | |
| Seconds per turn (end to end) | | |

| Output | Value |
|---|---|
| Turns per month | |
| Peak turns per second | |
| Turns in flight at peak (Little's law) | |

## Tokens per turn

| Call | Model | Input tokens | of which cached | Output tokens |
|---|---|---|---|---|
| Router | | | | |
| Answer | | | | |

## Cost (prices checked on <date>, source <link>)

| Model mix | Per turn | Per conversation | Per month |
|---|---|---|---|
| | | | |

## Value

| Item | Value | Source |
|---|---|---|
| Value of a contact the agent resolves | | Finance |
| Share handed to people | | |
| Cost of a handed-over contact | | |
| Net value per month | | |

## Self-hosted tier

| Input | Value | Source |
|---|---|---|
| GPU cost per hour | | Quote |
| Output tokens per second per replica within the SLO | | Load test (stage 6) |
| Utilisation | | |
| Fixed cost per month (people, idle zones) | | |
| Cost per million output tokens | | |
| Break-even volume against the API | | |

## Capacity

| Item | Value |
|---|---|
| Replicas for peak, with headroom | |
| Replicas so one zone can fail | |
| Enterprise API tokens per minute at peak | |
| Provider quota today, and the request to raise it | |
