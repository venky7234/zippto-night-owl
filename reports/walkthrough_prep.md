# Walkthrough preparation

## 1. Explain a cleaning decision
- Logical duplicate IDs: 3,702 extra rows across 3,702 duplicated IDs. The paired timestamps often differ by exactly 5h30 because one is UTC and the other is IST. Deduplicate on order_id after timestamp normalization; do not count the mirrored app/legacy copies as two purchases.
- Timestamp: Z suffix means UTC; naive timestamps interpreted as IST. This makes midnight classification correct.
- Refunds: retain negative GMV as a financial adjustment, but do not charge rider/packaging/store fulfilment costs to refund-only rows.
- Test orders: exclude `is_test=true`.
- City aliases: normalize BLR/Bangalore to Bengaluru, Bombay to Mumbai, Gurgaon to Gurugram and Hyd to Hyderabad.

## 2. Explain margin
Net revenue = 22% × (GMV - discount) + delivery fee.
Contribution = net revenue - rider cost - packaging cost - allocated night store cost.
Night store cost = ₹2,300 per night-enabled store-night / delivered night orders for that store-night.
Night CM = ₹-1,688,592 total, ₹-193 per delivered order.

## 3. Could experiment result be wrong?
- Random assignment counts are nearly balanced; city distribution is similar.
- No session/eligible traffic denominator, so conversion is only assigned-customer order incidence.
- Check assignment compliance, exposure, spillovers, pre-period balance, seasonality and novelty in a full experiment audit.
- Statistical tests are customer-level Welch tests; treatment and control are independent groups. Re-run with bootstrap/robust checks and pre-registered primary outcomes before scaling.

## Important caveat
The original 12 prompts and items table were not part of the uploaded files. Do not claim the provisional 12-question list matches the evaluator's answer key.


## Randomisation check
- Customer counts: 21,098 free-delivery and 20,902 control.
- Pre-assignment order frequency and GMV by customer are checked in `experiment_randomization_check.csv`; city distribution is tested with a chi-square test.
