# Healthcare Appointment & No-Show Prediction

An end-to-end DEPI Data Science project for analyzing healthcare appointments and identifying appointments with a higher risk of no-show. The project combines SQL data modeling, data cleaning and exploratory analysis, patient-grouped machine learning, a calibrated prediction model, an interactive Dash dashboard, and Docker deployment.

> Educational screening project only. It is not a clinical decision system and must not be used to deny or penalize patient care.

## Project overview

The project uses the Medical Appointment No Shows dataset from Vitória, Brazil. The processed dataset contains 110,521 appointments, with a no-show rate of 20.19%.

The pipeline:

1. Builds a relational SQLite database from appointment data.
2. Cleans and explores the data.
3. Engineers scheduling and patient-history features using only information from earlier appointment dates.
4. Compares five classification models using patient-grouped validation.
5. Calibrates the selected model's probabilities and assigns Low, Medium, and High risk bands.
6. Presents analytics and predictions in an interactive dashboard.

## Dashboard features

The Dash application has five tabs:

- **Overview:** appointment volume, attendance, and no-show trends.
- **Patients & appointments:** rates by age group, gender, appointment type, health and social factors, and SMS reminders.
- **Geography:** neighbourhood comparisons by appointment volume and no-show rate.
- **EDA insights:** key findings and correlations.
- **Prediction:** live risk scoring, model performance, and held-out test results.

Shared filters include appointment date, neighbourhood, and appointment type. Appointment type is derived from booking lead time; it is not a clinical category in the source data.

## Model results

The selected model is Histogram Gradient Boosting with isotonic probability calibration. The patient-grouped held-out test results are:

| Metric | Result |
| --- | ---: |
| ROC-AUC | 0.745 |
| Recall | 0.792 |
| Precision | 0.325 |
| F1-score | 0.461 |

The train/test split is grouped by patient so the same patient does not appear in both sets. Threshold selection and model selection use training data only. Precision is modest, so many appointments flagged as higher risk will still be attended.

## Technology

Python, SQLite, pandas, scikit-learn, Plotly Dash, Docker, and Gunicorn.

## Run the dashboard with Docker

1. Start Docker Desktop and wait until its Engine is running.
2. Open a terminal at the project root and run:

   ```bash
   cd member4_dashboard
   docker compose up --build
   ```

3. Open [http://localhost:8050](http://localhost:8050).

To stop the dashboard, press `Ctrl+C`, then run:

```bash
docker compose down
```

The Docker image includes the dashboard's SQLite database and saved model from `member4_dashboard/`.

## Run dashboard tests

From the `member4_dashboard/` directory:

```bash
python tests/test_data.py
```

The optional browser checks use Playwright. See `member4_dashboard/README.md` for setup instructions.

## Repository structure

```text
member1_sql/          Database schema, build scripts, and analysis queries
member2_preprocess/   Data cleaning and EDA notebook
member3_ml/           Model notebook, model report, and training outputs
member4_dashboard/    Dash app, Docker files, tests, database, and model
README.md             Project overview and setup instructions
.gitignore
```

Project reports, the presentation, infographic, and demo video can be placed in a root-level `docs/` folder.

## Data source and reuse

Source: [Medical Appointment No Shows on Kaggle](https://www.kaggle.com/datasets/joniarroba/noshowappointments). Review the dataset page's current license and terms before redistributing the CSV or database, and retain the original attribution. The dataset contains appointment-level records and patient identifiers.

The source data covers one city and a short period in Brazil in 2016. Model performance may not generalize to other clinics or populations. Re-evaluate calibration and fairness before using any model with new data.
