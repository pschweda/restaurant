# Strategy roadmap

## Case contract
A courier competes on price + 0.30 * ETA, subject to hidden customer willingness to pay. Profit equals revenue less 0.05 EUR per driven cell, including empty repositioning. Waiting is free. Orders are appended FIFO; existing deliveries continue after minute 720. The courier instance persists across days.

Use only documented inputs and in-memory state. Do not infer opponents' exact ETA from positions: their queues are unknown. Winning prices are selected observations, not direct observations of willingness to pay. An expired order does not reveal the customer's exact reservation price.

## Development batches
1. Establish baseline and validate official API; measure 20- and 100-day results.
2. Estimate restaurant/time-of-day demand with smoothed counts and fallback for sparse observations. Optimize waiting positions over feasible cells with repositioning cost and anticipated demand.
3. Compute incremental route distance using the documented queue schema; add opportunity cost of occupied capacity. Avoid double charging sunk queued mileage.
4. Learn competitive pricing and award probabilities from historical observations. Optimize expected contribution under uncertain rival queues and willingness to pay.
5. Jointly tune pricing and positioning across distinct seeds and markets when supported. Reserve unseen scenarios for final evaluation; avoid fitting to practice city.
6. Finalize a single readable submission file and prepare code interview explanations.

## Evaluation
Record version, market/seed if available, days, profit, revenue, fuel, completed orders, profit/day and runtime. Compare paired runs if the official simulator supports identical seeds. Otherwise repeat independently and report variability. Never claim improvements from mock tests. Use the platform sparingly (10 uploads/group/day).

## Open questions
Official practice package is not yet available in the repository. Confirm exact queue entries, constructor behavior, random seed options and simulator invocation before integration. The initial cost proxy follows the provided example; it overcounts incremental distance when existing orders are queued.
