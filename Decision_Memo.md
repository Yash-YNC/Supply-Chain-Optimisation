# When should dispatch change its routing rule?
**To the supply planning lead · 31 December 2026 · Four-week simulation**

## Decision

Keep the existing sequence available for normal demand. Use network optimisation during capacity disruptions and retain a better fixed sequence as a fallback. Obtain quotes for emergency capacity before committing to the disrupted plan.

| Four-week operating case | Cases | Emergency | Fixed-order cost | Optimised cost | Difference |
|---|---:|---:|---:|---:|---:|
| Normal | 72,961 | 0 | ₹79.40 lakh | ₹79.40 lakh | ₹0 |
| Bhiwandi loses 25% capacity | 72,961 | 83 | ₹86.48 lakh | ₹83.46 lakh | ₹3.03 lakh |
| Demand +10%, Bhiwandi loses 25% | 80,262 | 7,062 | ₹141.20 lakh | ₹116.93 lakh | ₹24.27 lakh |

Figures are rounded independently. All scenarios serve the same demand under both policies.

## Why the change works

Under combined pressure, dispatching the first zones cheaply consumes capacity needed later. The optimised plan shifts 5,953 cases from the Chakan–Surat lane to Chakan–Nagpur. Vapi covers more Surat demand. The emergency carrier handles more Thane demand and fewer costly Nagpur cases.

The model still requires 7,062 emergency cases. It cannot replace missing capacity. The ₹24.27 lakh difference depends on the original sequence. Across all 720 fixed orders, the best greedy plan costs ₹118.22 lakh. Compared with that alternative, the incremental advantage is ₹1.29 lakh for this stress event. Use that smaller figure when considering the cost of new planning software. Do not annualise a single disruption.

## Procurement decision

At a 95% cycle-service target, 23 SKUs trigger replenishment. The proposed purchase value is ₹328.78 lakh. Moving every item to 98% raises it to ₹392.70 lakh. Safety stock value increases separately from ₹263.05 lakh to ₹328.41 lakh. These measures overlap and should not be added together.

Review high-value items with long or erratic supply first. Dune delivered 61.94% of 360 orders on time and in full. Inspect late receipts and short shipments before raising buffers across the board.

## What would change this recommendation?

The selected forecast has 17.45% WAPE and a 3.33% underforecast bias. Seasonal regression alone records 17.17% WAPE but underforecasts by 4.22%. Run a new prospective test with shortage costs before changing the selection rule.

For a real pilot, validate route quotes, available stock by hub and carrier commitments. Track delivered cost per case, emergency share, actual service and missed deliveries. Suspend any routing change that improves cost by compromising delivery commitments.

