# Model report: No-Show prediction

**Selected model:** Gradient Boosting (`HistGradientBoostingClassifier`) with isotonic probability calibration.
**Why:** highest cross-validated ROC-AUC (0.741 vs 0.738 Random Forest, 0.730 Logistic Regression), best test AUC (0.745), best recall (0.79) and good calibration (mean predicted 20.2% vs actual 20.5%). The gap to the other models is small, so a simpler model such as Logistic Regression would also be defensible if interpretability matters more.

## Method in brief
- Features: age, waiting time (and its log), same-day flag, patient flags, SMS, gender, weekday, neighbourhood, booking hour, and patient history (prior appointments / no-shows from strictly earlier dates only, so no leakage).
- Split 80/20 by patient so no patient is in both sets. Tuning and model selection use 3-fold GroupKFold on the training set only.
- Imbalance (20% no-shows): class weights; decision threshold 0.234 chosen for F1 on training out-of-fold predictions.

## Test performance
ROC-AUC 0.745, PR-AUC 0.378, recall 0.792, precision 0.325, F1 0.461, accuracy 0.621. Confusion matrix: 10,127 true attended, 7,435 false alarms, 940 missed no-shows, 3,578 caught no-shows.

Accuracy (62%) is lower than always predicting "attended" (79.5%) by design: the model is tuned to catch no-shows, so it is a screening tool.

Calibrated probabilities are limited to 1%-80%: the calibration step function can reach exactly 100% on a handful of cases, which would be an unjustified claim.

## Risk levels (calibrated probability)
Low (< 20%): actual no-show rate 8.3% · Medium (20 to 40%): 30.2% · High (>= 40%): 43.5%.

## Main drivers
Waiting time (by far), then age; neighbourhood, SMS, booking hour and prior no-show rate add smaller gains.

## Limitations and responsible use
Moderate predictive power; 32% precision; history window of only six weeks; single city and period (Brazil, 2016); demographic and welfare-related inputs need fairness monitoring; use for prioritising reminders and support, never for refusing or penalising patients; retrain on local data before real use.
