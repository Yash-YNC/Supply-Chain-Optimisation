# Supply Chain Optimisation | Yash Chaudhari

How should a distributor reroute shipments when demand rises and a warehouse loses capacity?

[Open the interactive demo](https://yashchaudhari.netlify.app/cases/06_supply) or download and extract the ZIP and open **index.html** in a browser.

Independent AI-assisted case study using synthetic data.

## 60-second walkthrough

1. Compare the two dispatch costs under the opening stress test.
2. Reset both shocks to zero and compare again.
3. Review forecast errors and the recommendation in Decision_Memo.md.

## Reproduce the checks

Run the following from the repository root with Node.js 18+ and Python 3.11.

```sh
python -m pip install -r requirements.txt
python analyse.py
node test_dashboard.js
```

## Distribution planning for western India
**Yash Chaudhari · Supply chain analytics · Independent AI-assisted case study**

A distributor needs a four-week dispatch plan, a replenishment list and a supplier review. This exercise uses fictional orders, demand, capacities and prices. No employer records or realised benefits are represented.

## Review in three minutes

1. Open index.html offline. The opening view is a stress test, with demand 10% above forecast and Bhiwandi capacity down 25%. Compare the cost of two plans for the same number of cases. See Decision_Memo.md for the recommendation.
2. Change demand and capacity loss to zero. Explain why the cost gap disappears.
3. Open Forecast. Compare aggregate bias with absolute error. The lowest-error challenger differs from the model-selection rule committed before testing.
4. Change Inventory from 95% to 98%. Compare buffer investment with immediate order spend. Filter for A items supplied by Dune.
5. Review Suppliers. Export CSV downloads the selected route rows, weekly performance, inventory rows or vendor scores. The dashboard embeds results, so filters work without a server.

## Rebuild

Test environment: Python 3.12, NumPy 2.3.5, pandas 2.2.3 and SciPy 1.17.0. Use a clean virtual environment. Run these commands in the extracted directory.

```sh
python -m pip install -r requirements.txt
python analyse.py
node test_dashboard.js
```

The supplied CSV files are sufficient. Optional `python simulate.py` regenerates and overwrites fictional source files from seed 2076. Run it before analysis if testing the entire pipeline. Run Python with assertions enabled. The optional Node test uses only built-in modules and simulated controls. The exported HTML needs no Node or Python. Changes to the HTML template take effect after rerunning analysis. The dashboard commentary is written for the supplied dataset.

## Data contract

| File | Grain and units |
|---|---|
| data/demand.csv | One Sunday-ending week × SKU × market. Cases represent unconstrained demand. 156 weeks ending 27 December 2026. |
| data/items.csv | One SKU. Cost in ₹ per case, order cost in ₹ per order, holding rate per year. On-hand, confirmed inbound and backorders are cases. |
| data/orders.csv | One completed purchase order. ISO dates and ordered versus received cases. A partial receipt is treated as a final short delivery. |
| data/lanes.csv | One hub-market pair. Freight ₹ per standard case. Capacity repeats on each lane and is counted once per hub per week. |
| results/validation.csv | All candidate predictions for 6 validation folds, with training cutoff and horizon. |
| results/holdout.csv, selected.csv | Three candidate predictions and the locked selections, respectively, across three four-week test folds. Error = forecast minus actual. |
| results/forecast.csv | Weekly cases by SKU for the four Sundays from 3 to 24 January 2027. |
| results/inventory.csv | SKU × cycle-service assumption. Lead times in weeks, CV and thresholds as fractions, amounts in ₹. |
| results/supplier_scorecard.csv | Vendor-level reliability. Average and 90th percentile lead time in days. |
| results/routes.csv, scenarios.csv | Route allocations and weekly totals for each demand uplift and Bhiwandi capacity reduction, expressed in percentage points. |
| results/base_dispatch.csv | Base scenario SKU × hub × zone allocations. Ties are allocated in SKU order because costs are SKU-independent. |
| results/priority_test.csv | All 720 fixed market sequences evaluated for the four-week disruption. |
| results/checks.txt | Pipeline controls. Run output is regenerated with every build. |

## Forecast design

Demand combines trend, two annual harmonics, varying noise, occasional level shifts and randomized geographic splits. The regression family therefore has a structural advantage in this simulation. Compare against real unconstrained orders before generalising.

The first 120 weeks initialise training. Fit again after every four-week window. During weeks 121–144, minimise summed absolute error per SKU across 24 predictions. Freeze these choices before weeks 145–156. The candidate set comprises the same week one year ago, the prior eight-week mean, and linear regression on time plus annual and semiannual sine and cosine terms. Earlier test observations become available for later refits. No future outcomes enter a fold's training set.

MAE is average absolute error. RMSE is the square root of average squared error. WAPE is total absolute error divided by total demand. Signed bias divides total signed error by demand. The test unit is one SKU-week. Aggregating first would hide offsetting misses.

## Stock policy

- Rank 52-week usage × unit cost. Cumulative value share before a row determines A below 80%, B below 95%, otherwise C. XYZ uses the standard deviation of weekly demand divided by its mean. X ends at 0.20 and Y at 0.40.
- Forecast weekly demand μ is the four-week average. Annualise as 52μ. Economic order quantity = √(2 × annual cases × order cost / annual holding cost per case).
- Let L be mean lead weeks, σL its standard deviation and σe the standard deviation of the 12 out-of-sample weekly forecast errors. Safety stock = ceiling of z × √(Lσe² + μ²σL²), with z the normal quantile of cycle service. The errors inform forward policy only. They do not independently validate service achievement.
- Reorder point = ceiling of μL + safety stock. Position = on hand + on order − backorders. When position is at or below the trigger, propose the larger of one EOQ or enough to exceed the trigger by one case. Assumes continuous review and no supplier minimums.
- Bias, autocorrelation, correlated supply disruptions and intermittent demand can undermine the buffer estimate. Validate empirically before setting procurement budgets. OTIF is the proportion of orders both on time and in full.

## Allocation model

For each week and scenario, minimise the sum of lane rate × cases. Each market must receive its demand. Each hub has a dispatch ceiling. Variables are nonnegative. The emergency carrier is limited to the exact aggregate shortfall and costs ₹275 above the highest internal lane price for each market. All lane choices are available. This is a transportation LP with integer supplies and demands. Check integrality after rounding by reconciling quantities and objective to solver output.

Each SKU forecast is scaled by the demand shock and rounded to whole cases. Split cases by trailing 13-week market mix with largest-remainder rounding. Fixed-order greedy fills one market at a time from its cheapest remaining source. The default order is Mumbai, Thane, Nashik, Pune, Surat, Nagpur. All 720 permutations are also tested, holding priority fixed across four weeks of the +10% / −25% scenario.

The network assumes pooled inventory. No depot-specific stock limits, truck fixed costs, travel windows or delivery failures are priced. Procurement service targets change the inventory calculations only. The solver does not claim feasibility for individual vehicles.

