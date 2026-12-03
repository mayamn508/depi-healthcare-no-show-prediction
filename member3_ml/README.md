# Member 3: Machine Learning (No-Show Prediction)

**One file does everything: `No_Show_ML.ipynb`.** It loads Member 2's clean data, builds the features, trains and compares 5 models, calibrates the best one, draws the charts, saves the results and predicts one appointment. The notebook is already executed, so you can read the results without running it.

Target: `NoShow` (1 = the patient did NOT attend). Data: 110,521 appointments.

## Run it
- **VS Code / Jupyter:** `pip install -r requirements.txt`, open `No_Show_ML.ipynb`, choose a Python kernel, *Run All*. The data is already in `data/`.
- **Google Colab:** upload `No_Show_ML.ipynb`, *Runtime > Run all*, and upload `data/clean_no_show_appointments.csv` when the first cell asks.
- Takes about 2 to 4 minutes. Results are the same every run (`SEED = 42`).

## Files
| File | Purpose |
|---|---|
| `No_Show_ML.ipynb` | The whole pipeline, with explanations |
| `data/clean_no_show_appointments.csv` | Member 2's cleaned data |
| `model_report.md` | One-page summary: model choice, results, limits |
| `outputs/model_comparison.csv`, `metrics.json` | Metrics of the 5 models and the final model |
| `outputs/test_predictions.csv` | Probability and risk level for each test appointment |
| `outputs/feature_importance.csv`, `model_charts.png` | Feature importance and the four charts |
| `outputs/no_show_model_bundle.joblib` | The saved final model (pipeline, calibration, threshold) |

## Results (test set, 22,080 appointments, split by patient)
| Model | ROC-AUC | Recall | Precision | F1 |
|---|---|---|---|---|
| **Gradient Boosting (selected)** | **0.745** | 0.792 | 0.325 | 0.461 |
| Random Forest | 0.739 | 0.752 | 0.328 | 0.456 |
| Decision Tree | 0.732 | 0.695 | 0.332 | 0.449 |
| Logistic Regression | 0.732 | 0.736 | 0.326 | 0.452 |
| KNN | 0.729 | 0.765 | 0.321 | 0.452 |

Selection used cross-validated AUC on the training set only. Risk levels (calibrated probability): Low below 20% (8.3% actually missed), Medium 20 to 40% (30.2%), High 40% and above (43.5%).

## Note for the dashboard
The dashboard (Member 4) ships with its own copy of the trained model in its `ml/` folder, so it does not need anything from this folder. This notebook shows how that model is trained.
